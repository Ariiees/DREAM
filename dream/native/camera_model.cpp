// Integer bilinear/Malvar-He-Cutler reconstruction, with RGB in units of 1/16.
#include <algorithm>
#include <cstdint>

struct RGB16 {
    int r, g, b;
};

template<bool MHC, bool RedRow, bool RedColumn>
static inline RGB16 pixel(const uint8_t* p, int stride) {
    const int c = *p, horizontal_near = p[-1] + p[1], vertical_near = p[-stride] + p[stride];
    const int diag = p[-stride-1] + p[-stride+1] + p[stride-1] + p[stride+1];
    int green, opposite, horizontal, vertical;
    if constexpr (MHC) {
        const int horizontal_far = p[-2] + p[2], vertical_far = p[-2*stride] + p[2*stride];
        green = 8*c + 4*(horizontal_near+vertical_near) - 2*(horizontal_far+vertical_far);
        opposite = 12*c + 4*diag - 3*(horizontal_far+vertical_far);
        horizontal = 10*c + 8*horizontal_near - 2*(horizontal_far+diag) + vertical_far;
        vertical = 10*c + 8*vertical_near - 2*(vertical_far+diag) + horizontal_far;
    } else {
        green = 4*(horizontal_near+vertical_near);
        opposite = 4*diag;
        horizontal = 8*horizontal_near;
        vertical = 8*vertical_near;
    }
    if constexpr (RedRow && RedColumn) return {16*c, green, opposite};
    if constexpr (!RedRow && !RedColumn) return {opposite, green, 16*c};
    if constexpr (RedRow) return {horizontal,16*c,vertical};
    return {vertical,16*c,horizontal};
}

// Q12 color coefficients multiply RGB16, giving Q16 video code values.
// White/black/neutral offsets are already included in the 4th column.
static inline int64_t project(const int32_t* a, RGB16 p) {
    return int64_t(a[0])*p.r + int64_t(a[1])*p.g + int64_t(a[2])*p.b + int64_t(a[3])*16;
}

static inline uint8_t quantize(int64_t v, int divisor) {
    return uint8_t(std::clamp<int64_t>((v + divisor/2)/divisor, 0, 255));
}

template<bool Features, bool MHC, bool RedRow, bool EvenRed>
static void row(const uint8_t* p, int stride, int w, const int32_t* a,
                uint8_t* yuv, int16_t* rgb) {
    for (int x=0; x<w; x+=2) {
        const RGB16 l = pixel<MHC,RedRow,EvenRed>(p+x,stride);
        const RGB16 r = pixel<MHC,RedRow,!EvenRed>(p+x+1,stride);
        if constexpr (Features) {
            int16_t* out = rgb + 3*x;
            out[0]=l.r; out[1]=l.g; out[2]=l.b;
            out[3]=r.r; out[4]=r.g; out[5]=r.b;
        } else {
            const RGB16 sum = {l.r+r.r, l.g+r.g, l.b+r.b};
            uint8_t* out = yuv + 2*x;
            out[0] = quantize(project(a+4,sum) + int64_t(a[7])*16,131072);
            out[1] = quantize(project(a,l),65536);
            out[2] = quantize(project(a+8,sum) + int64_t(a[11])*16,131072);
            out[3] = quantize(project(a,r),65536);
        }
    }
}

template<bool Features, bool MHC, bool EvenRed>
static void run(const uint8_t* padded,int h,int w,int red_y,
                const int32_t* a,uint8_t* yuv,int16_t* rgb) {
    const int stride = w+4;
    for (int y=0; y<h; ++y) {
        const uint8_t* p = padded+(y+2)*stride+2;
        if (y%2 == red_y)
            row<Features,MHC,true,EvenRed>(p,stride,w,a,yuv,rgb);
        else
            row<Features,MHC,false,EvenRed>(p,stride,w,a,yuv,rgb);
        if constexpr (Features) rgb += 3*w;
        else yuv += 2*w;
    }
}

template<bool Features>
static void dispatch(const uint8_t* p,int h,int w,int red_y,int red_x,int mhc,
                     const int32_t* a,uint8_t* out,int16_t* rgb) {
    if (mhc) {
        if (red_x == 0) run<Features,true,true>(p,h,w,red_y,a,out,rgb);
        else run<Features,true,false>(p,h,w,red_y,a,out,rgb);
    } else {
        if (red_x == 0) run<Features,false,true>(p,h,w,red_y,a,out,rgb);
        else run<Features,false,false>(p,h,w,red_y,a,out,rgb);
    }
}

extern "C" void camera_features(const uint8_t* p,int h,int w,int ry,int rx,int mhc,int16_t* rgb) {
    dispatch<true>(p,h,w,ry,rx,mhc,nullptr,nullptr,rgb);
}

extern "C" void camera_predict(const uint8_t* p,int h,int w,int ry,int rx,int mhc,
                               const int32_t* a,uint8_t* out) {
    dispatch<false>(p,h,w,ry,rx,mhc,a,out,nullptr);
}
