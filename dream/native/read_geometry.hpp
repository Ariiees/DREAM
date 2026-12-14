#pragma once
#include "read_image.hpp"
#include <bit>
#include <atomic>
#include <immintrin.h>
#include <cmath>
#include <map>
#include <numbers>
#include <unordered_map>

namespace wire {
constexpr double radians=std::numbers::pi / 180.0;

inline void xor_lane(Output out,size_t stride,size_t lane,Bytes delta) {
    size_t i=0;
    for(;i+32<=delta.size();i+=32) {
        __m256i v=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(delta.data()+i));
        if(_mm256_testz_si256(v,v))continue;
        for(size_t j=0;j<32;++j)out[(i+j)*stride+lane]^=delta[i+j];
    }
    for(;i<delta.size();++i)out[i*stride+lane]^=delta[i];
}

struct Field {
    size_t offset=0, width=0;
    char kind='u';
    Field()=default;
    Field(const Json& spec,size_t stride) {
        offset=spec.at(0);auto type=spec.at(1).get<std::string>();
        width=word_width(type);kind=type[type.size()-2];
        require(type[0]!='>' && offset<=stride && width<=stride-offset,"point field outside row");
    }
    void put(Output row,double value) const {
        if(!width)return;
        uint64_t v;
        if(kind=='f' && width==4)v=std::bit_cast<uint32_t>(float(value));
        else if(kind=='f' && width==8)v=std::bit_cast<uint64_t>(value);
        else v=uint64_t(value);
        std::memcpy(row.data()+offset,&v,width);
    }
    template<class Value> void column(Output points,size_t stride,size_t count,Value get) const {
        if(!width)return;
        auto write=[&]<typename T>() {
            for(size_t i=0;i<count;++i) {
                T value=T(get(i));
                std::memcpy(points.data()+i*stride+offset,&value,sizeof(T));
            }
        };
        if(kind=='f' && width==4)write.template operator()<float>();
        else if(kind=='f' && width==8)write.template operator()<double>();
        else if(width==1)write.template operator()<uint8_t>();
        else if(width==2)write.template operator()<uint16_t>();
        else if(width==4)write.template operator()<uint32_t>();
        else write.template operator()<uint64_t>();
    }
    double number(Bytes row) const {
        if(kind=='f')return width==4?double(load<float>(row,offset)):load<double>(row,offset);
        return double(bits(row,offset,width));
    }
};

struct PlaneField {
    size_t first,width;
    uint64_t get(const State& s,size_t i,bool per_point,bool row_order=false) const {
        uint64_t v=0;
        for(size_t k=0;k<(width+1)/2;++k) {
            const auto& p=s.planes.at(first+k);
            uint64_t word=per_point?p.point(i,row_order):p.at(i);
            v|=word<<(16*k);
        }
        return v;
    }
};

struct Projection {
    size_t stride,period,time_step,transpose_width;
    bool difference,float_range,float_trig,float_product;
    double tick,quantum,range_scale;
    std::vector<double> offsets,origins,range_offsets,translation,ce,se,dt;
    std::vector<uint16_t> rings;
    std::array<Field,7> roles;
    std::vector<Field> extras;
    std::vector<std::pair<Field,Field>> aliases;
    Buffer pad;
    bool blank_pad;
    std::vector<size_t> offset_source;
    inline static std::atomic<uint64_t> next_serial{0};
    uint64_t serial=++next_serial;
    explicit Projection(const Json& ir) {
        const auto& b=ir.at("layout");const auto& m=ir.at("projection");
        stride=b.at("stride");period=m.at("period");time_step=m.at("time_stride");
        require(stride>0 && stride<=256 && period && time_step,"point geometry");
        transpose_width=b.at("traversal")=="transpose"?size_t(b.at("width")):0;
        difference=ir.at("beam_difference");quantum=m.at("quantum_m");tick=m.at("azimuth_tick_deg");
        range_scale=b.at("range_scale");
        const auto& op=m.at("arithmetic");
        require(op.at("angle_formula")=="direct" && op.at("angular_units")=="degrees" &&
                m.value("table_tick",0.0)==0,"unsupported projection arithmetic");
        float_trig=op.at("trig")=="f32";float_product=op.at("products")=="f32";float_range=op.at("distance")=="f32";
        std::array<std::string,7> names={"x","y","z","intensity","ring","time","range"};
        for(size_t k=0;k<names.size();++k)
            if(b.at("roles").contains(names[k]))roles[k]=Field(b["roles"][names[k]],stride);
        for(auto& e:b.at("unbound"))extras.emplace_back(e,stride);
        for(auto& [offset,alias]:b.at("aliases").items()) {
            Field dest(Json::array({std::stoul(offset),alias.at(0)}),stride);
            aliases.emplace_back(dest,Field(b.at("roles").at(alias.at(1).get<std::string>()),stride));
        }
        pad.resize(stride);
        for(size_t k=0;k<b.at("pad").size();++k)pad.at(b["pad"][k])=b.at("pad_values").at(k);
        offsets=m.at("azimuth_offsets_deg").get<decltype(offsets)>();rings=m.at("rings").get<decltype(rings)>();dt=m.at("time_offsets_s").get<decltype(dt)>();
        if(dt.empty())dt.resize(time_step);
        origins=m.value("origin",origins);range_offsets=m.value("range_offset_m",range_offsets);
        if(m.contains("translation"))for(const auto& xyz:m.at("translation"))
            for(double v:xyz)translation.push_back(v);
        for(double e:m.at("elevations_deg")) {
            ce.push_back(float_trig?double(std::cos(float(e)*float(radians))):std::cos(e*radians));
            se.push_back(float_trig?double(std::sin(float(e)*float(radians))):std::sin(e*radians));
        }
        blank_pad=std::all_of(pad.begin(),pad.end(),[](uint8_t b){return b==0;});
        std::map<uint64_t,size_t> distinct;
        for(size_t j=0;j<offsets.size();++j)
            offset_source.push_back(distinct.emplace(std::bit_cast<uint64_t>(offsets[j]),j).first->second);
        require(ce.size()==period && offsets.size()==period && rings.size()==period && dt.size()==time_step &&
                (range_offsets.empty()||range_offsets.size()==period) && (origins.empty()||origins.size()==3) &&
                (translation.empty()||translation.size()==3*period),"projection table dimensions");
    }
    struct Bearing {
        bool valid = false;
        uint64_t key = 0;
        std::vector<double> cosine, sine;
        double ox = 0, oy = 0, oz = 0;
    };
    static uint64_t hash_angle(uint64_t key) {
        return ((key^(key>>32))*11400714819323198485ull)>>52;
    }
    const Bearing& bearing(uint64_t key, double az) const {
        struct Cache {uint64_t model=0;std::vector<Bearing> entries;};
        thread_local Cache cache;
        if(cache.model!=serial) {
            cache.entries.clear();cache.entries.resize(4096);cache.model=serial;
        }
        auto& b=cache.entries[hash_angle(key)];
        if(b.valid && b.key==key)return b;
        b.key=key;b.valid=true;b.cosine.resize(period);b.sine.resize(period);
        for(size_t j=0;j<period;++j) {
            auto same=offset_source[j];
            if(same<j){b.cosine[j]=b.cosine[same];b.sine[j]=b.sine[same];continue;}
            if(float_trig) {
                float a=(float(az)+float(offsets[j]))*float(radians);
                b.cosine[j]=std::cos(a);b.sine[j]=std::sin(a);
            } else {
                double a=(az+offsets[j])*radians;
                b.cosine[j]=std::cos(a);b.sine[j]=std::sin(a);
            }
        }
        if(!origins.empty()) {
            double c=std::cos(az*radians),sn=std::sin(az*radians);
            b.ox=origins[0]*c-origins[1]*sn;b.oy=origins[0]*sn+origins[1]*c;b.oz=origins[2];
        }
        return b;
    }
    void render(State& s,Codecs& codecs,Bytes corr,Output out) const {
        require(out.size()%stride==0,"projection output extent");
        size_t count=out.size()/stride;
        require(!transpose_width || count%transpose_width==0,"point traversal shape");
        if(!count)return;
        size_t angle_width=tick==0?8:tick==.01?2:4;
        PlaneField angle{2,angle_width}, clock{2+angle_width/2,8};
        const size_t groups=(count+period-1)/period;
        for(size_t k=0;k<s.planes.size();++k)if(k<2 || k>=clock.first+4)
            require(s.planes[k].h==period && s.planes[k].w==groups,"projection state grid dimensions");
        require(s.planes.size()>=clock.first+4 && s.planes[0].width==2 && s.planes[1].width==1,
                "projection range and intensity planes");
        s.correction(codecs,corr,out.size());
        thread_local Buffer arranged;
        Output points=out;
        if(transpose_width){arranged.resize(out.size());points=arranged;}
        if(blank_pad)std::memset(points.data(),0,points.size());
        else {
            std::memcpy(points.data(),pad.data(),stride);
            for(size_t done=stride;done<points.size();done*=2)
                std::memcpy(points.data()+done,points.data(),std::min(done,points.size()-done));
        }

        thread_local std::vector<uint16_t> range;
        range.resize(count);
        const auto* words=s.planes[0].bytes.data();
        for(size_t j=0;j<period;++j) {
            uint16_t previous=0;
            for(size_t g=0,i=j;i<count;++g,i+=period) {
                uint16_t q;
                std::memcpy(&q,words+2*(j*groups+g),2);
                if(difference){q+=previous;previous=q;}
                range[i]=q;
            }
        }
        auto mul=[&](double a,double b){return float_product?double(float(a)*float(b)):a*b;};
        auto coordinates=[&]<typename Axis>() {
            for(size_t g=0,first=0;first<count;++g,first+=period) {
                auto key=angle.get(s,g,false);
                double az=tick==0?std::bit_cast<double>(key):double(key)*tick;
                const auto& b=bearing(key,az);
                for(size_t j=0;j<std::min(period,count-first);++j) {
                    size_t i=first+j;
                    uint16_t q=range[i];
                    double xyz[3]={};
                    if(q) {
                        double r=float_range?double(q*float(quantum)):q*quantum;
                        if(!range_offsets.empty())r=float_range?double(float(r)+float(range_offsets[j])):r+range_offsets[j];
                        double xy=mul(r,ce[j]);
                        xyz[0]=mul(xy,b.cosine[j])+b.ox;xyz[1]=mul(xy,b.sine[j])+b.oy;xyz[2]=mul(r,se[j])+b.oz;
                        if(!translation.empty())for(size_t d=0;d<3;++d)xyz[d]+=translation[j*3+d];
                    }
                    auto row=points.subspan(i*stride,stride);
                    for(size_t d=0;d<3;++d) {
                        if constexpr(std::is_void_v<Axis>)roles[d].put(row,xyz[d]);
                        else {Axis value=Axis(xyz[d]);std::memcpy(row.data()+roles[d].offset,&value,sizeof(value));}
                    }
                }
            }
        };
        auto all_axes=[&](size_t n){return std::all_of(roles.begin(),roles.begin()+3,
                [&](const Field& f){return f.kind=='f' && f.width==n;});};
        if(all_axes(4))coordinates.template operator()<float>();
        else if(all_axes(8))coordinates.template operator()<double>();
        else coordinates.template operator()<void>();

        auto state_index=[&](size_t i){return (i%period)*groups+i/period;};
        const auto& intensity=s.planes[1].bytes;
        roles[3].column(points,stride,count,[&](size_t i){return intensity[state_index(i)];});
        roles[4].column(points,stride,count,[&](size_t i){return rings[i%period];});
        if(roles[5].width) {
            thread_local std::vector<double> times;
            times.resize((count+time_step-1)/time_step);
            for(size_t j=0;j<times.size();++j)times[j]=std::bit_cast<double>(clock.get(s,j,false));
            roles[5].column(points,stride,count,[&](size_t i){return times[i/time_step]+dt[i%time_step];});
        }
        roles[6].column(points,stride,count,[&](size_t i){return std::round(range[i]*quantum*range_scale);});
        for(const auto& [dest,src]:aliases)
            dest.column(points,stride,count,[&](size_t i){return src.number(points.subspan(i*stride,stride));});
        size_t k=clock.first+4;
        for(const auto& f:extras){
            PlaneField field{k,f.width};
            for(size_t i=0;i<count;++i){
                uint64_t value=field.get(s,state_index(i),false);
                std::memcpy(points.data()+i*stride+f.offset,&value,f.width);
            }
            k+=(f.width+1)/2;
        }
        for(size_t lane=0;!s.repair.empty() && lane<stride;++lane)
            xor_lane(points,stride,lane,Bytes(s.repair).subspan(lane*count,count));
        if(transpose_width){
            size_t height=count/transpose_width;
            for(size_t i=0;i<count;++i)
                std::memcpy(out.data()+((i%height)*transpose_width+i/height)*stride,points.data()+i*stride,stride);
        }
    }
};

struct RangeGeometry {
    size_t stride,range_width,az_width,rows,cols;
    std::array<Field,3> axes;
    Field ring,clock,source;
    std::vector<double> ce,se,theta,phase;
    std::vector<size_t> side,xyz;
    std::string organization;
    double scale,offset,angle_tick,step,angular_rate;
    struct Group {size_t count=0; double sum=0,base=0;};
    struct Firing {size_t plane_index,beam;double time;int64_t key;Group* group;};
    explicit RangeGeometry(const Json& p) {
        stride=p.at("stride");require(stride && stride<=256,"point stride");
        ring=Field(p.at("ring"),stride);range_width=word_width(p.at("qtype"));
        scale=p.at("range_scale");offset=p.at("range_offset");angle_tick=p.at("angle_tick");
        require(angle_tick>0,"angular step");
        az_width=std::lround(360/angle_tick)<65536?2:4;
        organization=p.at("organization");rows=p.value("rows",0u);cols=p.value("cols",0u);
        step=p.value("firing_step",0.);angular_rate=p.value("angular_rate",0.);
        if(organization=="time") {
            clock=Field(p.at("clock"),stride);
            require(step>0 && clock.kind=='f',"firing clock layout");
        } else require((organization=="rows" || organization=="columns") && rows && cols,"organized grid");
        if(!p.at("range_source").is_null())source=Field(p["range_source"],stride);
        for(size_t d=0;d<3;++d) {
            axes[d]=Field(p["axes"].at(d),stride);
            for(size_t j=0;j<axes[d].width;++j)xyz.push_back(axes[d].offset+j);
        }
        for(size_t b=0;b<stride;++b) {
            if(std::find(xyz.begin(),xyz.end(),b)==xyz.end() && !(b>=source.offset && b<source.offset+source.width))
                side.push_back(b);
        }
        for(const auto& f:{ring,clock})
            for(size_t j=0;j<f.width;++j)require(std::find(side.begin(),side.end(),f.offset+j)!=side.end(),
                                                "missing measured beam or clock byte");
        theta=p.at("theta").get<decltype(theta)>();phase=p.value("phase",std::vector<double>(theta.size()));
        for(double e:p.at("elevation")){ce.push_back(std::cos(e));se.push_back(std::sin(e));}
        require(ce.size()==theta.size() && phase.size()==theta.size(),"beam table dimensions");
    }
    void render(State& s,Codecs& codecs,Bytes corr,Output out) const {
        require(out.size()%stride==0,"range output extent");size_t count=out.size()/stride;
        bool row_order=organization=="rows";
        PlaneField q{0,range_width}, az{(range_width+1)/2,az_width};
        size_t side_start=az.first+(az_width+1)/2;
        require(s.planes.size()==side_start+side.size(),"range side fields");
        const auto& grid=s.planes[0];
        for(size_t j=0;j<s.planes.size();++j)if(j<az.first || j>=side_start)
            require(s.planes[j].h==grid.h && s.planes[j].w==grid.w,"range point plane shape");
        require(count<=product(grid.h,grid.w),"range state grid extent");
        auto point_index=[&](size_t i){return row_order?i:(i%grid.h)*grid.w+i/grid.h;};
        // Restore all measured byte lanes once, including the beam and clock.
        for(size_t j=0;j<side.size();++j){
            const auto& p=s.planes[side_start+j];
            require(p.width==1,"range side plane width");
            size_t off=side[j];
            if(row_order)for(size_t i=0;i<count;++i)out[i*stride+off]=p.bytes[i];
            else for(size_t b=0;b<grid.h;++b)
                for(size_t g=0,i=b;i<count;i+=grid.h,++g)out[i*stride+off]=p.bytes[b*grid.w+g];
        }
        auto beam_for=[&](size_t i){
            uint64_t v=0;
            std::memcpy(&v,out.data()+i*stride+ring.offset,ring.width);
            return size_t(v);
        };
        thread_local std::vector<Firing> firings;
        firings.clear();
        std::vector<Group> bins;
        std::unordered_map<int64_t,Group> sparse;
        if(organization=="time" && count) {
            double tmin=std::numeric_limits<double>::infinity();
            firings.reserve(count);
            for(size_t i=0;i<count;++i) {
                size_t beam=beam_for(i);
                double t=clock.number(out.subspan(i*stride,stride));
                require(std::isfinite(t) && beam<theta.size(),"invalid firing clock or beam");
                firings.push_back({point_index(i),beam,t,0,nullptr});tmin=std::min(tmin,t);
            }
            int64_t first=INT64_MAX,last=INT64_MIN;
            for(auto& f:firings){
                double key=std::nearbyint((f.time-tmin)/step-phase[f.beam]);
                require(key>=double(INT64_MIN) && key< -double(INT64_MIN),"firing bin outside integer range");
                f.key=int64_t(key);first=std::min(first,f.key);last=std::max(last,f.key);
            }
            auto span=uint64_t(last)-uint64_t(first);
            size_t rank=0;
            auto finish=[&](Group& g){
                g.sum/=g.count;g.base=(double(az.get(s,rank++,false))*angle_tick)*radians;
            };
            if(span<product(count,4)) {
                bins.resize(span+1);
                for(auto& f:firings) {
                    auto& g=bins[uint64_t(f.key)-uint64_t(first)];
                    g.sum+=f.time;++g.count;f.group=&g;
                }
                for(auto& g:bins)if(g.count)finish(g);
            } else {
                std::vector<int64_t> keys;
                for(auto& f:firings){
                    auto [it,added]=sparse.try_emplace(f.key);
                    if(added)keys.push_back(f.key);
                    auto& g=it->second;g.sum+=f.time;++g.count;f.group=&g;
                }
                std::sort(keys.begin(),keys.end());
                for(auto key:keys)finish(sparse.at(key));
            }
        } else if(organization!="time")require(count==product(rows,cols),"organized range extent");
        s.correction(codecs,corr,product(xyz.size(),count));
        for(size_t i=0;i<count;++i) {
            auto row=out.subspan(i*stride,stride);
            size_t index=firings.empty()?point_index(i):firings[i].plane_index;
            size_t beam=firings.empty()?beam_for(i):firings[i].beam;
            require(beam<theta.size(),"unseen beam");
            double angle;
            if(!firings.empty()) {
                const auto& f=firings[i];
                angle=(f.group->base+theta[beam])+angular_rate*(f.time-f.group->sum);
            } else {
                size_t group=row_order?i%cols:i/rows;
                angle=(double(az.get(s,group,false))*angle_tick)*radians+theta[beam];
            }
            auto range=q.get(s,index,false);
            double distance=range?double(range)*scale+offset:0.;
            double horiz=distance*ce[beam];
            double values[]={horiz*std::cos(angle),horiz*std::sin(angle),distance*se[beam]};
            for(size_t d=0;d<3;++d) {
                auto& f=axes[d];
                uint64_t value=f.width==4?std::bit_cast<uint32_t>(float(values[d])):std::bit_cast<uint64_t>(values[d]);
                std::memcpy(row.data()+f.offset,&value,f.width);
            }
            if(source.width)std::memcpy(row.data()+source.offset,&range,source.width);
        }
        for(size_t k=0;!s.repair.empty() && k<xyz.size();++k)
            xor_lane(out,stride,xyz[k],Bytes(s.repair).subspan(k*count,count));
    }
};
} // namespace wire
