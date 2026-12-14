#pragma once
#include "read_planes.hpp"
#include <array>
#include <immintrin.h>

namespace wire {
inline size_t word_width(const std::string& dtype) {
    require(dtype.size()>=2 && (dtype.back()=='1' || dtype.back()=='2' || dtype.back()=='4' || dtype.back()=='8'),
            "unsupported scalar width");
    return dtype.back()-'0';
}
inline uint64_t bits(Bytes b, size_t off, size_t n) {
    require(n<=8 && off<=b.size() && n<=b.size()-off,"word extent");
    uint64_t v=0;std::memcpy(&v,b.data()+off,n);return v;
}
template<class Word> inline Word read_word(Bytes data,size_t i) {
    Word value;
    std::memcpy(&value,data.data()+i*sizeof(Word),sizeof(Word));
    return value;
}
template<class Word,class Index,class TableWord> void lookup_words(
    Bytes table,const Plane& ranks,const Plane* low_plane,unsigned low_bits,Output out) {
    size_t n=out.size()/sizeof(Word),entries=table.size()/sizeof(TableWord);
    require(entries && ranks.bytes.size()==product(n,sizeof(Index)),"depth table or rank extent");
    if(entries<=std::numeric_limits<Index>::max()){
        Index largest=0;
        for(size_t i=0;i<n;++i)largest=std::max(largest,read_word<Index>(ranks.bytes,i));
        require(largest<entries,"depth rank outside dictionary");
    }
    auto emit=[&]<typename Low>(){
        for(size_t i=0;i<n;++i){
            auto rank=read_word<Index>(ranks.bytes,i);
            Word value=Word(read_word<TableWord>(table,rank));
            if constexpr(!std::is_void_v<Low>)
                value=Word((uint64_t(value)<<low_bits)|read_word<Low>(low_plane->bytes,i));
            std::memcpy(out.data()+i*sizeof(Word),&value,sizeof(Word));
        }
    };
    if(!low_plane){emit.template operator()<void>();return;}
    require(low_plane->bytes.size()==product(n,low_plane->width),"depth low-word extent");
    if(low_plane->width==1)emit.template operator()<uint8_t>();
    else emit.template operator()<uint16_t>();
}
template<class Emit> inline void word_type(size_t width,Emit emit) {
    switch(width){
        case 1:emit.template operator()<uint8_t>();break;
        case 2:emit.template operator()<uint16_t>();break;
        case 4:emit.template operator()<uint32_t>();break;
        case 8:emit.template operator()<uint64_t>();break;
        default:throw std::runtime_error("unsupported word width");
    }
}

struct FixedColor {
    int sy, top, left, shift, bias, channels, alpha;
    bool reverse;
    bool half_even, simd_safe;
    int add;
    enum Site {point,center,cosited};
    Site horizontal,vertical;
    std::array<std::array<int,3>,3> matrix;
    std::array<int,3> offset;
    static Site site(std::string name) {
        if(name=="point")return point;
        if(name=="center")return center;
        require(name=="cosited" || name=="left","chroma sampling site");
        return cosited;
    }
    explicit FixedColor(const Json& p) {
        sy=p.at("grid")[0];require(sy==1 || sy==2,"chroma row period");
        top=(sy-int(p.at("grid")[1])%sy)%sy;left=(2-int(p.at("grid")[2])%2)%2;
        channels=p.at("shape")[2];reverse=p.at("reverse");
        require(channels==3 || channels==4,"colour channels");
        alpha=p.at("alpha").is_null()?-1:int(p["alpha"]);
        horizontal=site(p.at("horizontal"));vertical=site(p.at("vertical"));
        matrix=p.at("coefficients");offset=p.at("offset");
        shift=p.at("k");bias=p.at("bias");const auto rule=p.at("rule").get<std::string>();
        require(shift>0 && shift<31,"fixed colour shift");
        half_even=rule=="half-even";
        add=rule=="floor" || half_even?0:rule=="half-up"?(1<<(shift-1)):bias;
        simd_safe=true;
        for(const auto& c:matrix) {
            long double bound=std::abs(int64_t(add));
            for(size_t j=0;j<3;++j)bound+=static_cast<long double>(std::abs(int64_t(c[j])))*
                std::max(std::abs(int64_t(offset[j])),std::abs(int64_t(255)-offset[j]));
            if(bound>INT32_MAX)simd_safe=false;
        }
    }
    static int interp(Site site, unsigned position, unsigned len, auto sample) {
        unsigned j=position/2;require(j<len,"chroma sample index");
        int a=sample(j);
        if(site==point)return a;
        if(site==center) {
            unsigned neighbor=position%2?std::min(j+1,len-1):(j?j-1:0);
            return (3*a+sample(neighbor)+2)/4;
        }
        return position%2?(a+sample(std::min(j+1,len-1))+1)/2:a;
    }
    int chroma(const Plane& p,unsigned y,unsigned x) const {
        auto row=[&](unsigned j){return interp(horizontal,x,p.w,[&](unsigned k){return p.bytes[size_t(j)*p.w+k];});};
        return sy==1?row(y):interp(vertical,y,p.h,row);
    }
    template<bool HalfEven>
    int quantize(int64_t v) const {
        const int64_t scale=int64_t(1)<<shift;
        int64_t q;
        if constexpr(HalfEven){
            q=v>>shift;
            auto r=v&(scale-1);
            q+=(r>scale/2 || (r==scale/2 && (q&1)));
        } else q=(v+add)>>shift;
        return int(std::clamp<int64_t>(q,0,255));
    }
    void render(const State& s,size_t h,size_t w,Output out) const {
        const auto& y=s.planes.at(0);const auto& u=s.planes.at(1);const auto& v=s.planes.at(2);
        require(y.width==1 && u.width==1 && v.width==1 && w+left<=y.w && h+top<=y.h &&
                v.w==u.w && v.h==u.h && (w+left+1)/2<=u.w && (h+top+sy-1)/sy<=u.h,
                "colour plane dimensions");
        if(channels==4 && alpha<0)
            require(s.planes.size()==4 && s.planes[3].width==1 && s.planes[3].bytes.size()==h*w,
                    "colour alpha plane dimensions");
        const bool direct=horizontal==point && (sy==1 || vertical==point);
        thread_local Buffer chroma_u,chroma_v;
        chroma_u.resize(w);chroma_v.resize(w);
        auto rows=[&]<bool HalfEven>() {
            const int scale=1<<shift;
            const __m256i half=_mm256_set1_epi32(scale/2),one=_mm256_set1_epi32(1);
            const __m128i amount=_mm_cvtsi32_si128(shift);
            for(size_t row=0;row<h;++row){
                size_t yy=row+top;
                const auto* yp=y.bytes.data()+yy*y.w+left;
                const auto* up=u.bytes.data()+(yy/sy)*u.w;
                const auto* vp=v.bytes.data()+(yy/sy)*v.w;
                if(direct)for(size_t x=0;x<w;++x){
                    chroma_u[x]=up[(x+left)/2];chroma_v[x]=vp[(x+left)/2];
                } else for(size_t x=0;x<w;++x){
                    chroma_u[x]=chroma(u,yy,x+left);chroma_v[x]=chroma(v,yy,x+left);
                }
                auto* pixel=out.data()+row*w*channels;
                size_t x=0;
                if(simd_safe)for(;x+8<=w;x+=8) {
                    const uint8_t* src[]={yp,chroma_u.data(),chroma_v.data()};
                    __m256i values[3];
                    for(size_t j=0;j<3;++j)values[j]=_mm256_sub_epi32(
                        _mm256_cvtepu8_epi32(_mm_loadl_epi64(reinterpret_cast<const __m128i*>(src[j]+x))),
                        _mm256_set1_epi32(offset[j]));
                    alignas(16) uint8_t rgb[3][8];
                    for(size_t k=0;k<3;++k){
                        const auto& c=matrix[reverse?2-k:k];
                        auto value=_mm256_mullo_epi32(values[0],_mm256_set1_epi32(c[0]));
                        for(size_t j=1;j<3;++j)value=_mm256_add_epi32(value,
                            _mm256_mullo_epi32(values[j],_mm256_set1_epi32(c[j])));
                        __m256i q;
                        if constexpr(HalfEven){
                            q=_mm256_sra_epi32(value,amount);
                            auto rem=_mm256_and_si256(value,_mm256_set1_epi32(scale-1));
                            auto tie=_mm256_and_si256(_mm256_cmpeq_epi32(rem,half),q);
                            auto bump=_mm256_and_si256(_mm256_or_si256(_mm256_cmpgt_epi32(rem,half),tie),one);
                            q=_mm256_add_epi32(q,bump);
                        } else q=_mm256_sra_epi32(_mm256_add_epi32(value,_mm256_set1_epi32(add)),amount);
                        q=_mm256_min_epi32(_mm256_max_epi32(q,_mm256_setzero_si256()),_mm256_set1_epi32(255));
                        auto word=_mm_packus_epi32(_mm256_castsi256_si128(q),_mm256_extracti128_si256(q,1));
                        _mm_storel_epi64(reinterpret_cast<__m128i*>(rgb[k]),_mm_packus_epi16(word,word));
                    }
                    for(size_t j=0;j<8;++j){
                        for(int k=0;k<3;++k)pixel[(x+j)*channels+k]=rgb[k][j];
                        if(channels==4)pixel[(x+j)*4+3]=alpha<0?s.planes[3].bytes[row*w+x+j]:alpha;
                    }
                }
                for(;x<w;++x){
                    int64_t values[]={int64_t(yp[x])-offset[0],int64_t(chroma_u[x])-offset[1],int64_t(chroma_v[x])-offset[2]};
                    for(size_t k=0;k<3;++k){
                        const auto& c=matrix[reverse?2-k:k];
                        pixel[x*channels+k]=quantize<HalfEven>(values[0]*c[0]+values[1]*c[1]+values[2]*c[2]);
                    }
                    if(channels==4)pixel[x*channels+3]=alpha<0?s.planes[3].bytes[row*w+x]:alpha;
                }
            }
        };
        if(half_even)rows.template operator()<true>();else rows.template operator()<false>();
        if(!s.repair.empty())for(size_t i=0;i<out.size();++i)out[i]^=s.repair[i];
    }
};

inline void image(const Json& p, const FixedColor* color, Codecs& codecs,
                  State& s, Bytes corr, Output out) {
    const auto& shape=p.at("shape");
    size_t h=shape[0], w=shape[1], channels=shape[2], width=word_width(shape[3]);
    size_t count=product(h,w);
    require(out.size()==product(product(count,channels),width),"image output shape");
    s.correction(codecs,corr,out.size());
    auto variant=p.at("variant").get<std::string>();
    if(color){color->render(s,h,w,out);return;}
    auto apply_repair=[&]{
        if(!s.repair.empty())for(size_t i=0;i<out.size();++i)out[i]^=s.repair[i];
    };
    if(variant=="lanes") {
        const auto& ops=p.at("lanes");require(ops.size()==channels,"lane count");
        word_type(width,[&]<typename Word>(){
            for(size_t lane=0;lane<channels;++lane){
                auto write=[&](auto value){
                    for(size_t i=0;i<count;++i){
                        Word word=Word(value(i));
                        std::memcpy(out.data()+(i*channels+lane)*width,&word,width);
                    }
                };
                const auto& op=ops[lane];
                if(op[0]=="copy"){
                    const auto& plane=s.planes.at(size_t(op[1]));
                    require(plane.bytes.size()==product(count,plane.width),"lane extent");
                    if(plane.width==1)write([&](size_t i){return plane.bytes[i];});
                    else write([&](size_t i){return read_word<uint16_t>(plane.bytes,i);});
                } else {uint64_t value=op[1];write([&](size_t){return value;});}
            }
        });
        apply_repair();return;
    }
    require(channels==1,"expected scalar image");
    const auto& ranks=s.planes.at(0);
    if(variant=="quantize") {
        require(s.table.size()==16 && ranks.bytes.size()==product(count,ranks.width),"quantization extent");
        uint64_t origin=load<uint64_t>(s.table),step=load<uint64_t>(s.table,8);
        word_type(width,[&]<typename Word>(){
            auto render=[&]<typename Index>(){
                for(size_t i=0;i<count;++i){
                    Word v=Word(origin+step*read_word<Index>(ranks.bytes,i));
                    std::memcpy(out.data()+i*width,&v,width);
                }
            };
            if(ranks.width==1)render.template operator()<uint8_t>();else render.template operator()<uint16_t>();
        });
        apply_repair();return;
    }
    bool split=variant=="split_lookup";
    require(split || variant=="lookup","unsupported image-state program");
    int low=split?int(p.at("low_bits")):0;
    size_t item=split?(low==16?2:4):width;
    require(!split || low==16 || low==8,"split index width");
    auto table=s.table;
    auto type=pop<uint8_t>(table);
    Buffer dictionary;
    if(type=='Z') {
        auto size=ZSTD_getFrameContentSize(table.data(),table.size());
        require(size<=65536*item,"dictionary extent");
        dictionary.resize(size);codecs.inflate(table,dictionary);table=dictionary;
    } else require(type=='R',"dictionary encoding");
    require(table.size()%item==0,"dictionary alignment");
    const auto* low_plane=split?&s.planes.at(1):nullptr;
    auto expand=[&]<typename Word,typename Index>(){
        if(split && low==16)lookup_words<Word,Index,uint16_t>(table,ranks,low_plane,low,out);
        else if(split)lookup_words<Word,Index,uint32_t>(table,ranks,low_plane,low,out);
        else lookup_words<Word,Index,Word>(table,ranks,nullptr,0,out);
    };
    word_type(width,[&]<typename Word>(){
        if(ranks.width==1)expand.template operator()<Word,uint8_t>();
        else expand.template operator()<Word,uint16_t>();
    });
    apply_repair();
}
} // namespace wire
