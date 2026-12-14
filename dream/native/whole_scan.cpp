#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <nlohmann/json.hpp>
#include <zstd.h>
#include <fcntl.h>
#include <unistd.h>
#include <numeric>
#include <array>
#include <memory>
#include <stdexcept>
#include <chrono>
#include <atomic>
#include <immintrin.h>
#include "lidar_model.cpp"
#include "lidar_correction.cpp"
using Json=nlohmann::json;
using Bytes=std::vector<uint8_t>;
using Clock=std::chrono::steady_clock;
static void check(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
static std::atomic<uint64_t> next_serial{0};
struct Model {
    uint64_t serial=++next_serial;
    Layout l{}; size_t per=0,step=0; double quantum=0,grid=0; bool ft=false,fp=false,fd=false,diff=false,valid=false;
    std::vector<double> elev,az,dt,origin,translation,radial;
    std::vector<uint16_t> rings; Bytes pad;
    std::vector<std::pair<int,int>> extra;
    explicit Model(const Json& prog){
        if(prog.value("mode","")!="projection")return;
        auto ir=prog.at("program").at("ir"), b=ir.at("layout"),m=ir.at("projection"),op=m.at("arithmetic");
        if(b["traversal"]!="record"||!b["aliases"].empty()||!op.is_object()||op["angle_formula"]!="direct"||op["angular_units"]!="degrees")return;
        auto types=std::map<std::string,int>{{"|u1",1},{"<u2",2},{"<u4",3},{"<f4",4},{"<f8",5}};
        static const int widths[]={0,1,2,4,4,8};
        l.width=b.at("stride");if(l.width<1||l.width>256)return;
        const std::array<std::string,7> roles={"x","y","z","intensity","ring","time","range"};
        for(int k=0;k<7;k++){
            l.offsets[k]=-1;
            if(!b["roles"].contains(roles[k]))continue;
            auto v=b["roles"][roles[k]];if(!types.count(v[1]))return;
            l.offsets[k]=v[0];l.types[k]=types[v[1]];
            if(l.offsets[k]<0||l.offsets[k]+widths[l.types[k]]>l.width)return;
        }
        pad.resize(l.width);
        for(size_t k=0;k<b["pad"].size();k++)pad.at(b["pad"][k].get<size_t>())=b["pad_values"].at(k);
        for(auto v:b["unbound"]){if(!types.count(v[1]))return;
            int off=v[0],width=widths[types[v[1]]];if(off<0||off+width>l.width)return;extra.emplace_back(off,width);}
        per=m.at("period");step=m.at("time_stride");quantum=m.at("quantum_m");grid=m.at("azimuth_tick_deg");
        elev=m.at("elevations_deg").get<std::vector<double>>();az=m.at("azimuth_offsets_deg").get<std::vector<double>>();
        rings=m.at("rings").get<std::vector<uint16_t>>();dt=m.at("time_offsets_s").get<std::vector<double>>();
        if(dt.empty())dt.resize(step);
        if(!per||!step||elev.size()!=per||az.size()!=per||rings.size()!=per||dt.size()!=step)return;
        origin=m.value("origin",origin);radial=m.value("range_offset_m",radial);
        if(m.contains("translation"))for(auto trip:m["translation"])for(double x:trip)translation.push_back(x);
        if((origin.size()&&origin.size()!=3)||(radial.size()&&radial.size()!=per)||(translation.size()&&translation.size()!=3*per))return;
        l.origin=origin.empty()?nullptr:origin.data();l.range_offset=radial.empty()?nullptr:radial.data();l.translation=translation.empty()?nullptr:translation.data();
        l.range_scale=b.at("range_scale");l.table_tick=m.value("table_tick",0.);
        ft=op["trig"]=="f32";fp=op["products"]=="f32";fd=op["distance"]=="f32";diff=ir.at("beam_difference");valid=true;
    }
};
struct Row{
    uint64_t off=0;uint32_t n=0,pre=0,post=0,bytes=0;int pid=0,mode=0;
    std::vector<std::vector<uint32_t>> sizes;
};
struct Scratch{
    ZSTD_DCtx* z=ZSTD_createDCtx();Bytes input,amp,az;
    std::vector<uint16_t> q;std::vector<double> time;
    std::vector<std::vector<Bytes>> parts;std::vector<std::vector<uint32_t>> idx;
    ~Scratch(){ZSTD_freeDCtx(z);}
    void inflate(const uint8_t* src,size_t size,void* dst,size_t n){
        check(ZSTD_decompressDCtx(z,dst,n,src,size)==n,"entropy extent mismatch");
    }
};
static thread_local Scratch scratch;

// Tables are keyed by the exact encoded azimuth. Values use the serialized
// program's trig precision and rounding before the SIMD products.
struct Bearing {
    uint64_t key=0;bool valid=false;
    std::vector<double> cs,sn;
    double ox=0,oy=0,oz=0;
};
struct Tables {
    const Model* model=nullptr;
    std::vector<Bearing> rows;
    std::vector<double> ce,se;
    std::vector<float> lutC,lutS;
    void reset(const Model& m){
        model=&m;rows.clear();rows.resize(4096);ce.resize(m.per);se.resize(m.per);
        int count=m.l.table_tick?std::lround(360/m.l.table_tick):0;
        lutC.resize(count);lutS.resize(count);
        for(int i=0;i<count;i++){double a=i*m.l.table_tick*kRadians;lutC[i]=std::cos(a);lutS[i]=std::sin(a);}
        for(size_t j=0;j<m.per;j++)trig(m,m.elev[j],0,ce[j],se[j]);
    }
    void trig(const Model& m,double a,double offset,double& c,double& s){
        if(!lutC.empty()){
            int idx=std::lround((a+offset)/m.l.table_tick)%int(lutC.size());if(idx<0)idx+=lutC.size();
            c=lutC[idx];s=lutS[idx];
        } else if(m.ft){
            float x=(float(a)+float(offset))*float(kRadians);c=std::cos(x);s=std::sin(x);
        } else {double x=(a+offset)*kRadians;c=std::cos(x);s=std::sin(x);}
    }
    Bearing& get(const Model& m,double a){
        uint64_t key;memcpy(&key,&a,8);
        auto hash=(key^(key>>32))*11400714819323198485ull;
        auto& b=rows[hash>>(64-12)];
        if(b.valid&&b.key==key)return b;
        b.valid=true;b.key=key;b.cs.resize(m.per);b.sn.resize(m.per);
        for(size_t j=0;j<m.per;j++)trig(m,a,m.az[j],b.cs[j],b.sn[j]);
        if(m.l.origin){
            double c=std::cos(a*kRadians),s=std::sin(a*kRadians);
            b.ox=m.origin[0]*c-m.origin[1]*s;b.oy=m.origin[0]*s+m.origin[1]*c;b.oz=m.origin[2];
        }
        return b;
    }
};
// A table belongs to one immutable compiled model, across all scans on a worker.
static thread_local std::vector<std::pair<uint64_t,Tables>> table_bank;
static Tables& tables_for(const Model& m){
    for(auto& entry:table_bank)if(entry.first==m.serial)return entry.second;
    if(table_bank.size()>=8)table_bank.erase(table_bank.begin());
    table_bank.emplace_back(m.serial,Tables{});auto& t=table_bank.back().second;t.reset(m);return t;
}
// Exact specialization of a serialized operator layout. Other layouts retain the
// fully general scatter loop below. Four float coordinate rows are transposed
// into contiguous XYZI words before the eight-point XOR tile is committed.
static bool packed_xyz(const Model& m){
    static constexpr int off[]={0,4,8,12,16,18,-1},type[]={4,4,4,4,2,5};
    return m.l.width==26 && std::equal(off,off+7,m.l.offsets) && std::equal(type,type+6,m.l.types)
           && m.extra.empty() && !m.l.translation && !m.l.range_offset;
}
template<bool FloatProduct> static void packed_tile(const Model& m,Scratch& s,uint8_t* out,
        size_t i,size_t j,const Bearing& b,Tables& tab,size_t count,const uint8_t* corr,size_t rank){
    for(size_t l=0;l<8;l+=4){
        auto q=_mm_cvtepu16_epi32(_mm_loadl_epi64((const __m128i*)(s.q.data()+i+l)));
        auto live=_mm_castsi128_ps(_mm_cmpgt_epi32(q,_mm_setzero_si128()));
        auto rf=_mm_mul_ps(_mm_cvtepi32_ps(q),_mm_set1_ps(float(m.quantum)));
        __m256d r=m.fd?_mm256_cvtps_pd(rf):_mm256_mul_pd(_mm256_cvtepi32_pd(q),_mm256_set1_pd(m.quantum));
        auto mul=[](__m256d a,__m256d v){if constexpr(FloatProduct)return _mm256_cvtps_pd(_mm_mul_ps(_mm256_cvtpd_ps(a),_mm256_cvtpd_ps(v)));else return _mm256_mul_pd(a,v);};
        auto xy=mul(r,_mm256_loadu_pd(tab.ce.data()+j+l));
        auto pack=[&](__m256d a,double origin){return _mm_and_ps(live,_mm256_cvtpd_ps(_mm256_add_pd(a,_mm256_set1_pd(origin))));};
        auto x=pack(mul(xy,_mm256_loadu_pd(b.cs.data()+j+l)),b.ox);
        auto y=pack(mul(xy,_mm256_loadu_pd(b.sn.data()+j+l)),b.oy);
        auto z=pack(mul(r,_mm256_loadu_pd(tab.se.data()+j+l)),b.oz);
        uint32_t amps;memcpy(&amps,s.amp.data()+i+l,4);
        auto amp=_mm_cvtepi32_ps(_mm_cvtepu8_epi32(_mm_cvtsi32_si128(amps)));
        _MM_TRANSPOSE4_PS(x,y,z,amp);
        _mm_storeu_ps((float*)(out+26*(i+l)),x);_mm_storeu_ps((float*)(out+26*(i+l+1)),y);
        _mm_storeu_ps((float*)(out+26*(i+l+2)),z);_mm_storeu_ps((float*)(out+26*(i+l+3)),amp);
    }
    const size_t phase=i%m.step;double time=s.time[i/m.step];
    for(size_t l=0;l<8;l++){auto dst=out+26*(i+l);store(dst+16,m.rings[j+l]);store(dst+18,time+m.dt[phase+l]);}
    for(size_t byte=0;byte<24;byte+=8)xor_eight_planes(out+26*i+byte,corr+byte*count+rank,count);
    for(size_t l=0;l<8;l++){out[(i+l)*26+24]^=corr[24*count+rank+l];out[(i+l)*26+25]^=corr[25*count+rank+l];}
}
static void fused(const Model& m,Scratch& s,uint8_t* out,size_t n,const Row& row){
    auto& tables=tables_for(m);bool packed=packed_xyz(m);
    for(size_t sec=0;sec<row.sizes.size();sec++){
        auto& idx=s.idx[sec];if(idx.empty())continue;
        auto& parts=s.parts[sec];auto& corr=parts.back();size_t count=idx.size();
        for(size_t k=0;k<count;){
            size_t i=idx[k],j=i%m.per,group=i/m.per;
            auto& b=tables.get(m,angle_degrees(s.az.data(),group,m.grid));
            if(packed && k+8<=count && j+8<=m.per && i%m.step+8<=m.step && idx[k+7]==i+7){
                if(m.fp)packed_tile<true>(m,s,out,i,j,b,tables,count,corr.data(),k);
                else packed_tile<false>(m,s,out,i,j,b,tables,count,corr.data(),k);
                k+=8;continue;
            }
            size_t lanes=1;
            if(j+4<=m.per&&k+4<=count&&idx[k+3]==i+3)lanes=4;
            alignas(32) double x[4],y[4],z[4];
            if(lanes==4){
                __m128i q=_mm_cvtepu16_epi32(_mm_loadl_epi64((const __m128i*)(s.q.data()+i)));

                __m256d r=m.fd?_mm256_cvtps_pd(_mm_mul_ps(_mm_cvtepi32_ps(q),_mm_set1_ps(float(m.quantum)))):
                    _mm256_mul_pd(_mm256_cvtepi32_pd(q),_mm256_set1_pd(m.quantum));
                if(m.l.range_offset){auto off=_mm256_loadu_pd(m.radial.data()+j);r=m.fd?_mm256_cvtps_pd(_mm_add_ps(_mm256_cvtpd_ps(r),_mm256_cvtpd_ps(off))):_mm256_add_pd(r,off);}
                auto mul=[&](__m256d a,__m256d v){return m.fp?_mm256_cvtps_pd(_mm_mul_ps(_mm256_cvtpd_ps(a),_mm256_cvtpd_ps(v))):_mm256_mul_pd(a,v);};
                auto xy=mul(r,_mm256_loadu_pd(tables.ce.data()+j));
                _mm256_store_pd(x,mul(xy,_mm256_loadu_pd(b.cs.data()+j)));
                _mm256_store_pd(y,mul(xy,_mm256_loadu_pd(b.sn.data()+j)));
                _mm256_store_pd(z,mul(r,_mm256_loadu_pd(tables.se.data()+j)));
            }else{
                double r=m.fd?double(float(s.q[i])*float(m.quantum)):s.q[i]*m.quantum;
                if(m.l.range_offset)r=m.fd?double(float(r)+float(m.radial[j])):r+m.radial[j];
                auto mul=[&](double a,double v){return m.fp?double(float(a)*float(v)):a*v;};
                double xy=mul(r,tables.ce[j]);x[0]=mul(xy,b.cs[j]);y[0]=mul(xy,b.sn[j]);z[0]=mul(r,tables.se[j]);
            }
            for(size_t l=0;l<lanes;l++){
                size_t t=i+l,beam=j+l;auto* dst=out+t*m.l.width;memcpy(dst,m.pad.data(),m.l.width);
                const auto q=s.q[t];double xyz[]={x[l],y[l],z[l]};
                if(m.l.origin){xyz[0]+=b.ox;xyz[1]+=b.oy;xyz[2]+=b.oz;}
                for(int d=0;d<3;d++)scalar(dst,m.l,d,q?xyz[d]+(m.l.translation?m.translation[3*beam+d]:0.):0.);
                scalar(dst,m.l,3,s.amp[t]);scalar(dst,m.l,4,m.rings[beam]);
                scalar(dst,m.l,5,s.time[t/m.step]+m.dt[t%m.step]);scalar(dst,m.l,6,std::round(q*m.quantum*m.l.range_scale));
                for(size_t a=0;a<m.extra.size();a++){auto [off,w]=m.extra[a];memcpy(dst+off,parts[6+a].data()+(k+l)*w,w);}
                for(int byte=0;byte<m.l.width;byte++)dst[byte]^=corr[byte*count+k+l];
            }k+=lanes;
        }
    }
}

static void retire_model(PyObject* capsule) {
    delete static_cast<Model*>(PyCapsule_GetPointer(capsule, "dream.model"));
}
static PyObject* bind_model(PyObject*, PyObject* value) {
    try {
        auto model=std::make_unique<Model>(Json::parse(PyBytes_AsString(value)));
        if(!model->valid) Py_RETURN_NONE;
        return PyCapsule_New(model.release(),"dream.model",retire_model);
    } catch(const std::exception& e) { PyErr_SetString(PyExc_ValueError,e.what());return nullptr; }
}

static void render_scan(const Model& m,const uint8_t* state,size_t bytes,const uint8_t* correction,
                        size_t corr_size,uint8_t* out,size_t body) {
    size_t n=body/m.l.width;
    check(n*m.l.width==body && n%m.per==0 && n%m.step==0,"scan alignment");
    size_t blocks=4+m.extra.size(), offset=4*blocks;
    check(bytes>=offset,"short scan header");
    auto& s=scratch;
    auto read_plane=[&](size_t k,void* dest,size_t length) {
        uint32_t compressed=0;memcpy(&compressed,state+4*k,4);
        check(offset+compressed<=bytes,"short plane");
        s.inflate(state+offset,compressed,dest,length);offset+=compressed;
    };
    s.q.resize(n);s.amp.resize(n);s.az.resize(n/m.per*(m.grid==0?8:m.grid==.01?2:4));s.time.resize(n/m.step);
    read_plane(0,s.q.data(),2*n);read_plane(1,s.amp.data(),n);read_plane(2,s.az.data(),s.az.size());
    read_plane(3,s.time.data(),8*s.time.size());
    if(m.diff) for(size_t i=m.per;i<n;i++)s.q[i]+=s.q[i-m.per];
    s.parts.resize(1);auto& parts=s.parts.front();parts.resize(7+m.extra.size());
    for(size_t i=0;i<m.extra.size();i++){
        auto& v=parts[6+i];v.resize(n*m.extra[i].second);read_plane(4+i,v.data(),v.size());
    }
    check(offset==bytes,"trailing scan bytes");
    parts.back().resize(body);s.inflate(correction,corr_size,parts.back().data(),body);
    s.idx.resize(1);auto& order=s.idx.front();
    if(order.size()!=n){order.resize(n);std::iota(order.begin(),order.end(),0u);}
    Row row;row.sizes.resize(1);fused(m,s,out,n,row);
}
static PyObject* render_whole(PyObject*,PyObject* args) {
    PyObject* cap;Py_buffer st,cr,pre,post;Py_ssize_t n;
    if(!PyArg_ParseTuple(args,"Oy*y*y*y*n",&cap,&st,&cr,&pre,&post,&n))return nullptr;
    auto* m=static_cast<Model*>(PyCapsule_GetPointer(cap,"dream.model"));
    PyObject* result=nullptr;
    if(m && n>=pre.len+post.len)result=PyBytes_FromStringAndSize(nullptr,n);
    if(result){
        auto* dest=reinterpret_cast<uint8_t*>(PyBytes_AS_STRING(result));
        std::string error;
        Py_BEGIN_ALLOW_THREADS
        try {
            memcpy(dest,pre.buf,pre.len);memcpy(dest+n-post.len,post.buf,post.len);
            render_scan(*m,static_cast<uint8_t*>(st.buf),st.len,static_cast<uint8_t*>(cr.buf),
                        cr.len,dest+pre.len,n-pre.len-post.len);
        } catch(const std::exception& e) {error=e.what();}
        Py_END_ALLOW_THREADS
        if(!error.empty()){Py_CLEAR(result);PyErr_SetString(PyExc_ValueError,error.c_str());}
    } else if(!PyErr_Occurred())PyErr_SetString(PyExc_ValueError,"invalid wire extent");
    PyBuffer_Release(&st);PyBuffer_Release(&cr);PyBuffer_Release(&pre);PyBuffer_Release(&post);
    return result;
}
static PyMethodDef api[]={{"bind",bind_model,METH_O,nullptr},{"render",render_whole,METH_VARARGS,nullptr},{nullptr}};
static PyModuleDef whole_module={PyModuleDef_HEAD_INIT,"whole_scan",nullptr,-1,api};
PyMODINIT_FUNC PyInit_whole_scan(){return PyModule_Create(&whole_module);}
