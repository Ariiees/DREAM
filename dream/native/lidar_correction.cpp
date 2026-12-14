// One scan consists of packed 26-byte XYZI/ring/time records.
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#ifdef __SSE2__
#include <emmintrin.h>
#endif

namespace {
constexpr size_t width = 26;
constexpr size_t block = 128;
constexpr std::array<size_t, 7> field_offsets = {0, 4, 8, 12, 16, 18, 26};

#ifdef __SSE2__
// Each input register holds one plane for eight points. Interleave adjacent
// planes, then pairs, then quads to form two eight-byte records per register.
void xor_eight_planes(uint8_t* out, const uint8_t* planes, size_t n) {
    __m128i p[8], pair[4];
    for (size_t k=0; k<8; ++k)
        p[k] = _mm_loadl_epi64(reinterpret_cast<const __m128i*>(planes + k*n));
    for (size_t k=0; k<4; ++k)
        pair[k] = _mm_unpacklo_epi8(p[2*k],p[2*k+1]);
    __m128i a = _mm_unpacklo_epi16(pair[0],pair[1]);
    __m128i b = _mm_unpackhi_epi16(pair[0],pair[1]);
    __m128i c = _mm_unpacklo_epi16(pair[2],pair[3]);
    __m128i d = _mm_unpackhi_epi16(pair[2],pair[3]);
    const __m128i rows[4] = {_mm_unpacklo_epi32(a,c), _mm_unpackhi_epi32(a,c),
                              _mm_unpacklo_epi32(b,d), _mm_unpackhi_epi32(b,d)};
    for (size_t k=0; k<4; ++k) {
        auto* even = reinterpret_cast<__m128i*>(out + 2*k*width);
        auto* odd = reinterpret_cast<__m128i*>(out + (2*k+1)*width);
        _mm_storel_epi64(even,_mm_xor_si128(_mm_loadl_epi64(even),rows[k]));
        _mm_storel_epi64(odd,_mm_xor_si128(_mm_loadl_epi64(odd),_mm_srli_si128(rows[k],8)));
    }
}
#endif
}

extern "C" void encode_planes(const uint8_t* raw, const uint8_t* pred, size_t n,
                              uint8_t* planes, uint64_t* counts) {
    std::array<uint8_t, width*block> tile;
    std::array<uint64_t, 6> exact{};
    for (size_t start = 0; start < n; start += block) {
        const size_t length = std::min(n-start, block);
        const auto* a = raw + width*start;
        const auto* b = pred + width*start;
        for (size_t i=0; i<width*length; ++i)
            tile[i] = a[i]^b[i];
        for (size_t i=0; i<length; ++i)
            for (size_t f=0; f<exact.size(); ++f) {
                const size_t offset = width*i+field_offsets[f];
                exact[f] += std::memcmp(a+offset,b+offset,field_offsets[f+1]-field_offsets[f])==0;
            }
        for (size_t k=0; k<width; ++k)
            for (size_t i=0; i<length; ++i)
                planes[k*n+start+i] = tile[i*width+k];
    }
    std::copy(exact.begin(),exact.end(),counts);
}

extern "C" void apply_planes(uint8_t* out, const uint8_t* planes, size_t n) {
    size_t i=0;
#ifdef __SSE2__
    for (; i+8<=n; i+=8) {
        for (size_t k=0; k<24; k+=8)
            xor_eight_planes(out+width*i+k,planes+k*n+i,n);
        for (size_t j=i; j<i+8; ++j) {
            out[j*width+24] ^= planes[24*n+j];
            out[j*width+25] ^= planes[25*n+j];
        }
    }
#endif
    for (; i<n; ++i)
        for (size_t k=0; k<width; ++k)
            out[i*width+k] ^= planes[k*n+i];
}

// Restore one sector's state into acquisition order. All external sizes are
// checked in the binding before entry. Group ordinals are checked before use.
#include <vector>
extern "C" int unpack_sector(const uint32_t* groups, size_t ng, size_t group,
        size_t period, size_t stride, size_t n, const uint8_t* mask,
        const uint16_t* ranges, const uint8_t* amplitude, const uint8_t* angles,
        size_t angle_width, const uint8_t* clocks, uint16_t* q, uint8_t* a,
        uint8_t* az, uint8_t* t, uint32_t* idx, int difference, size_t* kept) {
    const size_t length=ng*group;
    thread_local std::vector<uint16_t> values;
    if (difference) {
        values.assign(ranges,ranges+length);
        for (size_t i=period; i<length; i+=period) {
            for (size_t j=0; j<period; ++j) values[i+j]+=values[i+j-period];
        }
        ranges=values.data();
    }
    size_t pos=0;
    for (size_t g=0; g<ng; ++g) {
        if (groups[g]>=n/group || (g && groups[g]<=groups[g-1])) return -1;
        size_t src=g*group,dst=static_cast<size_t>(groups[g])*group;
        std::memcpy(az+dst/period*angle_width,angles+src/period*angle_width,group/period*angle_width);
        std::memcpy(t+dst/stride*sizeof(double),clocks+src/stride*sizeof(double),group/stride*sizeof(double));
        for (size_t j=0; j<group;) {
            size_t k=src+j;
            if (k%8==0 && j+8<=group) {
                const uint8_t byte=mask[k/8];
                if (byte==255) {
                    std::memcpy(q+dst+j,ranges+k,8*sizeof(uint16_t));
                    std::memcpy(a+dst+j,amplitude+k,8);
                    for (size_t m=0;m<8;++m) idx[pos+m]=dst+j+m;
                    pos+=8;j+=8;continue;
                }
                if (byte==0) {j+=8;continue;}
            }
            if (mask[k/8] & (128>>(k%8))) {
                q[dst+j]=ranges[k];a[dst+j]=amplitude[k];idx[pos++]=dst+j;
            }
            ++j;
        }
    }
    *kept=pos;
    return 0;
}

extern "C" void correct_sector(uint8_t* out, const uint32_t* idx, size_t n,
                                size_t stride, const uint8_t* planes) {
    size_t i=0;
    while (i<n) {
#ifdef __SSE2__
        if (stride==width && i+8<=n && idx[i+7]-idx[i]==7) {
            auto* dst=out+static_cast<size_t>(idx[i])*width;
            for(size_t k=0;k<24;k+=8) xor_eight_planes(dst+k,planes+k*n+i,n);
            for(size_t j=0;j<8;++j) {
                dst[j*width+24]^=planes[24*n+i+j];dst[j*width+25]^=planes[25*n+i+j];
            }
            i+=8;continue;
        }
#endif
        auto* dst=out+static_cast<size_t>(idx[i])*stride;
        for (size_t k=0;k<stride;++k) dst[k]^=planes[k*n+i];
        ++i;
    }
}
