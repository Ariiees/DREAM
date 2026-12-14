// Wilson, Fast Lossless Depth Image Compression (2017). Words use LE storage.
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
extern "C" size_t rvl_pack(const uint16_t* a,size_t n,uint8_t* dst,size_t capacity){
    size_t words=0, used=0; uint32_t word=0;
    auto put=[&](uint32_t x){
        do {uint32_t v=x&7; x>>=3; word=(word<<4)|v|(x?8:0);
            if(++used==8){if((words+1)*4<=capacity)std::memcpy(dst+4*words,&word,4); ++words;used=word=0;}
        }while(x);
    };
    uint16_t prev=0;
    for(size_t pos=0;pos<n;){
        size_t end=pos;
        while(end<n && !a[end])++end;
        put(end-pos); pos=end;
        while(end<n && a[end])++end;
        put(end-pos);
        for(;pos<end;++pos){int d=int(a[pos])-prev;put(d<0? -2*d-1:2*d);prev=a[pos];}
    }
    if(used){word<<=4*(8-used);if((words+1)*4<=capacity)std::memcpy(dst+4*words,&word,4);++words;}
    return words*4;
}
extern "C" int rvl_unpack(const uint8_t* src,size_t len,uint16_t* dst,size_t n){
    size_t at=0,used=0;uint32_t word=0;
    auto get=[&](uint32_t& value){
        value=0;
        for(unsigned shift=0;shift<=27;shift+=3){
            if(!used){if(at+4>len)return false;std::memcpy(&word,src+at,4);at+=4;used=8;}
            unsigned v=word>>28;word<<=4;--used;value|=(v&7)<<shift;if(!(v&8))return true;
        }return false;
    };
    size_t p=0;int previous=0;
    while(p<n){uint32_t zero,nonzero;
        if(!get(zero)||zero>n-p)return 1;
        std::fill_n(dst+p,zero,0);p+=zero;
        if(!get(nonzero)||nonzero>n-p||!(zero||nonzero))return 1;
        while(nonzero--){uint32_t v;if(!get(v))return 1;
            previous+=(v&1)?-int(v/2)-1:int(v/2);if(previous<0||previous>65535)return 1;dst[p++]=previous;}
    }return at!=len||word!=0;
}
