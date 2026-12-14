#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <limits>

using Word = uint32_t;
constexpr Word absent = std::numeric_limits<Word>::max();
static int byte(int a) { return std::clamp(a,0,255); }

extern "C" void fixed_tables(const int *c, const int *o, int k, int rule,
                             int bias, Word *forward, Word *inverse) {
    const int scale=1<<k;
    std::fill(inverse,inverse+(1<<24),absent);
    for(int u=0;u<256;++u) for(int v=0;v<256;++v){
        int base[3];
        for(int j=0;j<3;++j) base[j]=-o[0]*c[3*j]+(u-o[1])*c[3*j+1]+(v-o[2])*c[3*j+2];
        for(int y=0;y<256;++y){
            Word rgb=0;
            for(int j=0;j<3;++j){
                int t=base[j]+y*c[3*j], v0=(t+bias)>>k;
                if(rule==1){
                    int lo=t>>k, rem=t&(scale-1);
                    v0=lo+(rem>scale/2 || (rem==scale/2 && (lo&1)));
                }
                rgb=(rgb<<8)|byte(v0);
            }
            Word index=(u<<16)|(v<<8)|y;
            forward[index]=rgb;
            // Prefer the less extreme chroma representative at saturated boundaries.
            Word old=inverse[rgb];
            auto dist=[&](int a,int b){return (a-o[1])*(a-o[1])+(b-o[2])*(b-o[2]);};
            if(old==absent || dist(u,v)<dist(old>>16,(old>>8)&255)) inverse[rgb]=index;
        }
    }
}

extern "C" void refine_codes(const uint8_t *rgb,int h,int w,int sy,const Word *table,
                             const Word *inverse,uint8_t *Y,uint8_t *U,uint8_t *V){
    for(int row=0;row<h;row+=sy)for(int col=0;col<w;col+=2){
        int cell=(row/sy)*(w/2)+col/2, size=sy*2;
        int pos[4], colors[4], initial[4],exact_y[4],best_y[4],best_uv=0,best_hits=-1,best_error=0;
        int candidates[14],count=0;
        auto add=[&](int uv){if(std::find(candidates,candidates+count,uv)==candidates+count)candidates[count++]=uv;};
        int u=U[cell],v=V[cell];
        for(int j=0;j<size;++j){
            int i=(row+j/2)*w+col+j%2;pos[j]=i;initial[j]=Y[i];
            int color=(rgb[3*i]<<16)|(rgb[3*i+1]<<8)|rgb[3*i+2];colors[j]=color;
            Word code=inverse[color];exact_y[j]=code==absent?Y[i]:int(code&255);
            if(code!=absent)add(code>>8);
        }
        add((u<<8)|v);
        for(int du=-1;du<=1;++du)for(int dv=-1;dv<=1;++dv)add((byte(u+du)<<8)|byte(v+dv));
        for(int n=0;n<count;++n){
            int uv=candidates[n],sum=0,hits=0,ys[4];
            for(int j=0;j<size;++j){
                int error=INT32_MAX,pick=initial[j];
                auto test=[&](int y){
                    y=byte(y);Word trial=table[(uv<<8)|y],target=colors[j];
                    int r=int(trial>>16)-int(target>>16),g=int((trial>>8)&255)-int((target>>8)&255),b=int(trial&255)-int(target&255);
                    int score=r*r+g*g+b*b;if(score<error){error=score;pick=y;}
                };
                test(exact_y[j]);if(error)test(initial[j]);
                for(int d=1;error && d<=3;++d){test(initial[j]-d);test(initial[j]+d);}
                hits+=error==0;sum+=error;ys[j]=pick;
            }
            if(hits>best_hits || (hits==best_hits && sum<best_error)){
                best_uv=uv;best_error=sum;best_hits=hits;std::copy(ys,ys+size,best_y);
            }
            if(hits==size)break;
        }
        U[cell]=best_uv>>8;V[cell]=best_uv&255;
        for(int j=0;j<size;++j)Y[pos[j]]=best_y[j];
    }
}
