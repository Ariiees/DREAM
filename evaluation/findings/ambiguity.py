"""§2, Finding 4. Enumerate admissible YUV preimages under the measured conversions."""
from pathlib import Path
from ctypes import CDLL,c_void_p,c_size_t,c_int32,c_uint32
from functools import reduce
from math import gcd
from hashlib import sha256
import numpy as np
from dream.message import info_for

lib=CDLL(str(Path(__file__).resolve().parents[2]/'dream/native/ambiguity.so'))
lib.counts.argtypes=[c_void_p,c_size_t,c_void_p,c_void_p,*([c_int32]*5),c_void_p,c_void_p,c_void_p]
lib.counts.restype=None
lib.color.argtypes=[c_void_p,c_void_p,*([c_int32]*7)];lib.color.restype=c_uint32
def args(p):
    m=np.ascontiguousarray(p['coefficients'],'i4');o=np.ascontiguousarray(p['offset'],'i4')
    k=p['k'];rule=p['rule'];bias=0 if rule in ('floor','half-even') else 1<<(k-1) if rule=='half-up' else p['bias']
    return m,o,[k,bias,int(rule=='half-even'),int(p['reverse'])]
def matrix_key(p):
    m,o,sc=args(p);k,b,e,r=sc;v=np.c_[m,(-m@o+b)]
    if r:v=v[::-1]
    scale=1<<k;g=reduce(gcd,map(int,v.ravel()),scale)
    return tuple((v//g).ravel())+(scale//g,e)
def infer(p,blocks):
    if p['horizontal']!=p['vertical'] or p['horizontal']!='point' or p['grid'][1:]!=[0,0]:raise ValueError('Unsupported cross-block interpolation')
    m,o,a=args(p);n=len(blocks)
    out=[np.empty(s*n,'u1') for s in (4,2,1)]
    lib.counts(blocks.ctypes.data,n,m.ctypes.data,o.ctypes.data,*a,p['grid'][0],*[v.ctypes.data for v in out])
    return out
def samples(src,sid,shape):
    refs=[r for r in src.refs if r.sid==sid];ords=np.unique(np.rint(np.linspace(0,len(refs)-1,min(len(refs),8))).astype(int))
    tiles=[];manifest=[]
    h,w,n,_=shape
    for i in ords:
        msg=src.message(refs[i]);info=info_for(src,msg);off=info['off']
        a=np.frombuffer(msg.data,'u1',count=info['n'],offset=off).reshape(h,info['step'])[:,:w*n].reshape(h,w,n)
        manifest.append(dict(ordinal=int(i),wire_sha256=sha256(msg.data).hexdigest()))
        for top in np.linspace(0,h-40,3).astype(int)//2*2:
            for left in np.linspace(0,w-40,3).astype(int)//2*2:
                roi=a[top+4:top+36,left+4:left+36,:3].astype('u4')
                words=roi[:,:,0]+(roi[:,:,1]<<8)+(roi[:,:,2]<<16)
                tiles.append(words.reshape(16,2,16,2).transpose(0,2,1,3).reshape(-1,4))
    return np.ascontiguousarray(np.concatenate(tiles)),manifest

def measure(src,receipt):
    sid=src.names.index(receipt["topic"])
    candidates=receipt["conversions"]
    blocks,frames=samples(src,sid,candidates[0]["shape"])
    if frames!=receipt["frames"]:
        raise ValueError("Sampled frame identities differ from the published census")
    totals=[np.zeros(s*len(blocks),"u1") for s in (4,2,1)]
    seen=[set(),set(),set()]
    for p in candidates:
        outputs=infer(p,blocks)
        m=matrix_key(p)
        for j,v in enumerate(outputs):
            key=m+(p["grid"][0],) if j==2 else m
            if key not in seen[j]:
                seen[j].add(key)
                totals[j]=np.minimum(2,totals[j]+v)
    counts={}
    for unit,arr in zip(("pixel","2x1","2x2"),totals):
        c=np.bincount(arr,minlength=3)
        counts[unit]=dict(n=len(arr),zero=int(c[0]),one=int(c[1]),multiple=int(c[2]),unresolved=0,share=float(c[2]/len(arr)))
    return dict(frames=frames,counts=counts,match=counts==receipt["counts"])
