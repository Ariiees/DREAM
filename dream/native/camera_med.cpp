#include <algorithm>
#include <cstddef>
#include <cstdint>

// The LOCO-I median edge detector clips (left + up - diagonal) to
// [min(left, up), max(left, up)]. All three border neighbours are zero
// where missing, so both edges use their sole available predecessor.
template<bool decode>
static void transform(const uint8_t *input, uint8_t *output,
                      std::size_t height, std::size_t width) {
    const uint8_t *reconstructed = decode ? output : input;
    for (std::size_t y = 0; y < height; ++y) {
        const std::size_t offset = y * width;
        int left = 0;
        int diagonal = 0;
        for (std::size_t x = 0; x < width; ++x) {
            const std::size_t i = offset + x;
            const int up = y ? reconstructed[i - width] : 0;
            const int predicted = std::clamp(left + up - diagonal,
                                             std::min(left, up), std::max(left, up));
            output[i] = decode ? input[i] + predicted : input[i] - predicted;
            left = reconstructed[i];
            diagonal = up;
        }
    }
}

extern "C" void med_encode(const uint8_t *input, uint8_t *out, std::size_t h, std::size_t w) {
    transform<false>(input, out, h, w);
}

extern "C" void med_decode(const uint8_t *input, uint8_t *out, std::size_t h, std::size_t w) {
    transform<true>(input, out, h, w);
}

// Use the identical predictor with modulo-65536 residuals for 16-bit depth.
template<bool decode>
static void transform16(const uint16_t* input,uint16_t* output,size_t h,size_t w) {
    const uint16_t* src=decode?output:input;
    for(size_t y=0;y<h;++y)for(size_t x=0;x<w;++x){
        const size_t i=y*w+x;
        const int left=x?src[i-1]:0, up=y?src[i-w]:0, diagonal=x&&y?src[i-w-1]:0;
        const int pred=std::clamp(left+up-diagonal,std::min(left,up),std::max(left,up));
        output[i]=decode?input[i]+pred:input[i]-pred;
    }
}
extern "C" void med_encode16(const uint16_t* a,uint16_t* b,size_t h,size_t w){transform16<false>(a,b,h,w);}
extern "C" void med_decode16(const uint16_t* a,uint16_t* b,size_t h,size_t w){transform16<true>(a,b,h,w);}
