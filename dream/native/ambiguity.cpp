// Count integer preimages for observed RGB triplets and nearest-chroma blocks.
#include <algorithm>
#include <array>
#include <cstdint>
#include <vector>

struct Hit { uint16_t uv; uint8_t multiplicity; };
static int rounded(int x, int k, int bias, bool half_even) {
    int scale=1<<k;
    if (!half_even) return std::clamp((x+bias)>>k,0,255);
    int n=x>>k, rem=x&(scale-1);
    return std::clamp(n+(rem>scale/2 || (rem==scale/2 && (n&1))),0,255);
}
static uint32_t rgb(const int32_t* m,const int32_t* o,int k,int bias,bool even,bool reverse,int y,int u,int v) {
    uint32_t color=0;
    for(int i=0;i<3;++i){
        int x=m[3*i]*(y-o[0])+m[3*i+1]*(u-o[1])+m[3*i+2]*(v-o[2]);
        color|=uint32_t(rounded(x,k,bias,even))<<(8*(reverse?2-i:i));
    }
    return color;
}
extern "C" uint32_t color(const int32_t* m,const int32_t* o,int k,int bias,int even,int rev,int y,int u,int v){
    return rgb(m,o,k,bias,even,rev,y,u,v);
}
static uint8_t shared(const std::vector<Hit>* const* lists,unsigned n){
    const std::vector<Hit>* first=lists[0];
    for(unsigned i=1;i<n;i++) if(lists[i]->size()<first->size()) first=lists[i];
    unsigned count=0;
    for(Hit hit:*first){
        unsigned combinations=1;
        for(unsigned i=0;i<n;i++){
            auto& list=*lists[i];
            auto it=std::lower_bound(list.begin(),list.end(),hit.uv,[](Hit h,uint16_t key){return h.uv<key;});
            if(it==list.end() || it->uv!=hit.uv){combinations=0;break;}
            combinations*=it->multiplicity;
        }
        count+=combinations;
        if(count>=2)return 2;
    }
    return count;
}
extern "C" void counts(const uint32_t* observed,size_t blocks,const int32_t* m,const int32_t* o,
    int k,int bias,int even,int rev,int vertical,uint8_t* pixel,uint8_t* pair,uint8_t* quad){
    std::vector<int32_t> ids(1u<<24,-1);
    std::vector<std::vector<Hit>> bins;
    for(size_t i=0;i<4*blocks;i++){
        int32_t& id=ids[observed[i]];
        if(id<0){id=bins.size();bins.emplace_back();}
    }
    for(int u=0;u<256;u++) for(int v=0;v<256;v++) for(int y=0;y<256;y++){
        int id=ids[rgb(m,o,k,bias,even,rev,y,u,v)];
        if(id<0)continue;
        auto& list=bins[id];uint16_t uv=(u<<8)|v;
        if(list.empty() || list.back().uv!=uv)list.push_back({uv,1});
        else list.back().multiplicity=2;
    }
    for(size_t i=0;i<blocks;i++){
        const std::vector<Hit>* lists[4];
        for(unsigned j=0;j<4;j++){
            const auto& list=bins[ids[observed[4*i+j]]];lists[j]=&list;
            pixel[4*i+j]=list.empty()?0:list.size()==1?list[0].multiplicity:2;
        }
        for(unsigned j=0;j<2;j++)pair[i*2+j]=shared(lists+2*j,2);
        quad[i]=vertical==2?shared(lists,4):std::min(2,int(pair[i*2])*pair[i*2+1]);
    }
}
