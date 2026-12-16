"""§4.5, Eq. 5. Count modeled output words before applying their XOR correction."""
from math import log2
import numpy as np
from dream import program as engine
from dream import state_planes as sp
from dream.families import projection
from dream.families.range_geometry import geometry,predict
from dream.families.depth_lookup import spec_for
from dream.message import DTYPE,numeric_layout

def image_array(info,body):
    desc=dict(numeric_layout(info),encoding=info['enc'],bigendian=bool(info.get('endian')))
    s=spec_for(desc,len(body))
    if s:
        h,w,c,dt=s
        return np.frombuffer(body,dt).reshape(h,w,c)
    return None

def predicted(p,body,ctx):
    fam=p['family'];deps=engine.dependencies(p)
    if deps:
        pred=engine.apply_decode(p,b'',b'',len(body),ctx)
        shared=sum(len(ctx[k])*8 for k in deps)
        return pred,shared,shared,None,shared,'shared source wire planes at recorded resolution'
    if fam=='projection':
        m=p['ir']['projection'];b=p['ir']['layout']
        ordered=projection._ordered(projection._record_array(body,b['stride']),b)
        s=projection.encoded_state(projection.columns(ordered,b),m)
        # Only xyz are modeled in these two axes. Intensity and time have separate consumers.
        bits=(s['range'].nbytes+s['azimuth'].nbytes)*8
        pred=projection._ordered(projection.render(s,m,b),b,inverse=True)
        return pred,bits,0,dict(quantum_m=m['quantum_m'],range=s['range'],
             intensity=s['intensity'],azimuth_B=s['azimuth'].nbytes,beams=m['period'],intensity_kind='fitted intensity code'),bits,'range '+s['range'].dtype.str+', per-firing azimuth '+s['azimuth'].dtype.str
    if fam=='range_geometry':
        raw=projection._record_array(body,p['stride']);q,az,beam,group=geometry(p,raw)
        pred=predict(p,raw.copy(),q,az,beam,group)
        bits=(q.nbytes+az.nbytes)*8
        # This program consumes explicit per-return beam addresses and possibly an input clock.
        for key in ('ring','clock'):
            if p.get(key) and (key!='clock' or p['organization']=='time' or p.get('angular_rate')):bits+=len(q)*np.dtype(p[key][1]).itemsize*8
        return pred,bits,0,dict(quantum_m=p['range_scale'],range=q,azimuth_B=az.nbytes,beams=len(p['elevation'])),bits,'range '+q.dtype.str+', azimuth '+az.dtype.str+', addressing fields'
    parts,table,_corr,_=sp.extract(p,body,False)
    pred=sp.restore(p,parts,table,b'',len(body))
    implemented=sum(a.nbytes*8 for a in parts);bits=implemented
    if fam=='image_state' and p['variant'] in ('lookup','split_lookup'):
        n=int(parts[0].max())+1
        bits+=parts[0].size*log2(n)-8*parts[0].nbytes
    if fam=='image_state' and p['variant']=='quantize':
        # The affine decoder accepts codes between zero and the largest emitted index.
        bits=parts[0].size*log2(int(parts[0].max())+1)
    return pred,bits,0,None,implemented,', '.join(a.dtype.str for a in parts)

def bit_counts(p,info,raw,pred):
    b=np.frombuffer(np.ascontiguousarray(pred) if isinstance(pred,np.ndarray) else pred,'u1')
    a=np.frombuffer(raw,'u1')
    if a.size!=b.size:raise ValueError('Fitted prediction extent')
    if 'fields' in info and p['family'] in ('projection','range_geometry','reproject'):
        spec=p['ir']['layout']['roles'] if p['family']=='projection' else {}
        axes=[spec[x] for x in 'xyz'] if spec else p.get('axes') or [(o,DTYPE[t]) for k,(o,t) in info['fields'].items() if k.lower() in ('x','y','z')]
        a=a.reshape(-1,info['step']);b=b.reshape(a.shape);hit=n=bits=0
        for off,dt in axes:
            dt='u'+str(np.dtype(dt).itemsize);x=projection._column(a,off,dt);y=projection._column(b,off,dt)
            hit+=int(np.count_nonzero(x==y));n+=x.size;bits+=x.nbytes*8
        return hit,n,bits
    shape=image_array(info,raw) if 'enc' in info else None
    dt='u'+str(shape.dtype.itemsize) if shape is not None else 'u1'
    x=a.view(dt);return int(np.count_nonzero(x==b.view(dt))),x.size,a.nbytes*8
