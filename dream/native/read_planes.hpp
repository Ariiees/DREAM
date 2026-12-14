#pragma once

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <ctime>
#include <map>
#include <limits>
#include <memory>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>


#include <emmintrin.h>
#include <nlohmann/json.hpp>
#include <zstd.h>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavutil/mem.h>
}

namespace wire {
using Json = nlohmann::json;
using Bytes = std::span<const uint8_t>;
using Output = std::span<uint8_t>;
using Buffer = std::vector<uint8_t>;

inline void require(bool value, const char* message) {
    if (!value) throw std::runtime_error(message);
}
inline Bytes take(Bytes& source, size_t size) {
    require(size <= source.size(), "truncated encoded section");
    auto value = source.first(size);
    source = source.subspan(size);
    return value;
}
template<class T> inline T load(Bytes source, size_t offset=0) {
    require(offset<=source.size() && sizeof(T)<=source.size()-offset, "truncated scalar");
    T value;
    std::memcpy(&value, source.data()+offset, sizeof(T));
    return value;
}
template<class T> inline T pop(Bytes& source) { return load<T>(take(source,sizeof(T))); }
inline size_t product(size_t a, size_t b) {
    require(!a || b<=std::numeric_limits<size_t>::max()/a, "shape overflow");
    return a*b;
}

inline void interleave_bytes(Bytes planes,Output out,size_t stride) {
    require(stride && planes.size()==out.size() && out.size()%stride==0,"byte plane extent");
    const size_t count=out.size()/stride;
    for(size_t base=0;base<count;base+=8) {
        size_t lane=0;
        if(count-base>=8)for(;lane+8<=stride;lane+=8) {
            __m128i a[4];
            for(size_t j=0;j<4;++j) {
                const auto* p=planes.data()+(lane+2*j)*count+base;
                a[j]=_mm_unpacklo_epi8(_mm_loadl_epi64(reinterpret_cast<const __m128i*>(p)),
                                       _mm_loadl_epi64(reinterpret_cast<const __m128i*>(p+count)));
            }
            const __m128i lo=_mm_unpacklo_epi16(a[0],a[1]),hi=_mm_unpackhi_epi16(a[0],a[1]);
            const __m128i l2=_mm_unpacklo_epi16(a[2],a[3]),h2=_mm_unpackhi_epi16(a[2],a[3]);
            const __m128i pairs[]={_mm_unpacklo_epi32(lo,l2),_mm_unpackhi_epi32(lo,l2),
                                   _mm_unpacklo_epi32(hi,h2),_mm_unpackhi_epi32(hi,h2)};
            for(size_t j=0;j<4;++j) {
                auto* dst=out.data()+(base+2*j)*stride+lane;
                _mm_storel_epi64(reinterpret_cast<__m128i*>(dst),pairs[j]);
                _mm_storel_epi64(reinterpret_cast<__m128i*>(dst+stride),_mm_srli_si128(pairs[j],8));
            }
        }
        for(;lane<stride;++lane)for(size_t j=0;j<std::min(size_t(8),count-base);++j)
            out[(base+j)*stride+lane]=planes[lane*count+base+j];
    }
}

// §5.5. Each worker owns its entropy decoder and destination buffers.
struct Codecs {
    std::unique_ptr<ZSTD_DCtx, decltype(&ZSTD_freeDCtx)> z{ZSTD_createDCtx(), ZSTD_freeDCtx};
    void inflate(Bytes input, Output out) {
        require(bool(z) && ZSTD_decompressDCtx(z.get(), out.data(), out.size(), input.data(), input.size()) == out.size(),
                "Zstd decoded extent");
    }
};

// Use the installed lossless codec for JPEG XL and FFV1 state planes.
void external_plane(Bytes encoded, size_t h, size_t w, unsigned width,
                    const std::string& coder, Output destination);
template<class T> inline void undo_med(Output plane, size_t h, size_t w) {
    auto* p=reinterpret_cast<T*>(plane.data());
    for (size_t y=0;y<h;++y) {
        int left=0, diagonal=0;
        for (size_t x=0;x<w;++x) {
            size_t i=y*w+x;
            int above=y?p[i-w]:0;
            p[i]=T(p[i]+std::clamp(left+above-diagonal,std::min(left,above),std::max(left,above)));
            diagonal=above;
            left=p[i];
        }
    }
}

struct Plane {
    uint32_t h=0,w=0;
    unsigned width=0;
    Buffer bytes;
    uint32_t at(size_t i) const {
        if(width==1) {
            require(i<bytes.size(),"state byte index");
            return bytes[i];
        }
        require(i<bytes.size()/2,"state word index");
        uint16_t value;
        std::memcpy(&value,bytes.data()+2*i,2);
        return value;
    }
    uint32_t point(size_t i, bool rows=false) const {
        return at(rows ? i : (i%h)*w+i/h);
    }
};

struct State {
    std::vector<Plane> planes;
    Bytes table;
    Buffer repair;
    void decode(Codecs& codecs, Bytes input, const std::vector<std::string>& coders, size_t wire_size) {
        table=take(input,pop<uint32_t>(input));
        planes.resize(coders.size());
        for (size_t i=0;i<planes.size();++i) {
            auto& p=planes[i];
            p.width=pop<uint8_t>(input);p.h=pop<uint32_t>(input);p.w=pop<uint32_t>(input);
            auto blob=take(input,pop<uint32_t>(input));
            size_t n=product(product(p.h,p.w),p.width);
            require((p.width==1 || p.width==2) && p.h && p.w &&
                    n<=std::max(size_t(65536),product(wire_size,8)), "state plane geometry");
            p.bytes.resize(n);
            if (coders[i]=="jpegxl7" || coders[i]=="ffv1") {
                external_plane(blob, p.h, p.w, p.width, coders[i], p.bytes);
            } else {
                require(coders[i]=="zstd3" || coders[i]=="med","unknown state entropy coder");
                codecs.inflate(blob,p.bytes);
                if(coders[i]=="med") {
                    if(p.width==1) undo_med<uint8_t>(p.bytes,p.h,p.w);
                    else undo_med<uint16_t>(p.bytes,p.h,p.w);
                }
            }
        }
        require(input.empty(),"extra state plane data");
    }
    void correction(Codecs& codecs, Bytes compressed, size_t n) {
        repair.resize(compressed.empty()?0:n);
        if(!compressed.empty()) codecs.inflate(compressed,repair);
    }
};
} // namespace wire
