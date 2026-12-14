"""Price image-shaped sensor state on the registered prefix and decode the chosen planes."""
from hashlib import sha256
import struct

import numpy as np
from dream.families import grid
from dream.families import packed
from dream.families import planes
from dream.families import projection
from dream.families import depth_lookup as image_state
from dream.families import range_geometry as radial
from dream.entropy import codec
import imagecodecs as ic

CODERS = ('zstd3', 'ffv1', 'med', 'jpegxl7')
HEADER = struct.Struct('<BIII')
U32 = struct.Struct('<I')
SUPPORTED = {'grid', 'packed', 'projection', 'range_geometry', 'image_state'}


def compress(a, coder):
    a = np.ascontiguousarray(a)
    if coder == 'jpegxl7':
        return ic.jpegxl_encode(a, lossless=True, effort=7, numthreads=1)
    if coder not in CODERS:
        raise ValueError(coder)
    if coder == 'ffv1' and min(a.shape) < 4:
        a = np.pad(a, [(0,max(0,4-n)) for n in a.shape], mode='edge')
    return planes.compress(a, coder, threads=1)


def decompress(blob, shape, width, coder):
    dtype = np.dtype('u1' if width == 1 else '<u2')
    if coder == 'jpegxl7':
        a = ic.jpegxl_decode(bytes(blob), numthreads=1)
        if a.size != np.prod(shape) or a.dtype != dtype:raise ValueError('Invalid JPEG XL state dimensions')
        return a.reshape(shape)
    if coder not in CODERS:raise ValueError(coder)
    extent = tuple(max(4,n) for n in shape) if coder == 'ffv1' else shape
    return planes.decompress(bytes(blob), extent, dtype, coder, threads=1)[:shape[0],:shape[1]]


def lidar_grid(p, v, per_return):
    """Preserve serialized order, exposing the fitted beam/firing axes when present."""
    if not per_return:return v.reshape(1,-1)
    if p.get('organization') == 'rows':return v.reshape(p['rows'],p['cols'])
    height = (p['ir']['projection']['period'] if p['family']=='projection' else
              p['rows'] if p['organization']=='columns' else len(p['elevation']))
    pad = (-len(v)) % height
    if pad:v = np.pad(v,(0,pad))
    return v.reshape(-1,height).T


def point_order(p, a, count):
    return (a.ravel() if p.get('organization')=='rows' else a.T.ravel())[:count]


def lanes(a):
    a=np.ascontiguousarray(a)
    if a.dtype.itemsize<=2:return [a.view('u1' if a.dtype.itemsize==1 else '<u2')]
    return list(a.view('<u2').reshape(*a.shape,-1).transpose(2,0,1))


def field(arrays, dtype):
    dt=np.dtype(dtype)
    count=max(1,dt.itemsize//2)
    values=[next(arrays) for _ in range(count)]
    if count==1:return np.ascontiguousarray(values[0]).view(dt)
    h,w=values[0].shape
    return np.stack(values,axis=-1).view(dt).reshape(h,w)


def extract(p, body, correction=True):
    family=p['family']
    if family=='image_state':
        parts,table,pred=image_state.decompose(p,body)
        raw=image_state.value_words(body,p['shape'])
        delta=np.ascontiguousarray(raw ^ np.asarray(pred,dtype=raw.dtype)).view('u1') if correction else None
        corr=codec.compress(delta) if correction and np.any(delta) else b''
        return parts,table,corr,len(body)-(int(np.count_nonzero(delta)) if correction else 0)
    if family=='packed':
        if 'model' not in p:return list(packed.separate(body,p['shape'])),b'',b'',len(body)
        h,w=p['shape'];rows=np.frombuffer(body,'u1').reshape(h,w*2)
        mosaic=packed.cm.mosaic(rows,p['model'])
        if not correction:return [mosaic],b'',b'',0
        delta=rows-packed.cm.predict(mosaic,p['model'])
        return [mosaic],b'',packed.cc.pack_corr(delta,3),len(body)-int(np.count_nonzero(delta))
    if family=='grid':
        op=grid.indexes(p);h,w,_=p['shape'];state=grid.latent(p,body)
        if 'lookup' in op:parts=[state.view(op['cast']['dtype']).reshape(h,w)]
        elif 'color' in op:
            seq=state.reshape(4,-1).T if op['permute']['order']=='planar' else state.reshape(-1,4)
            cells=seq.reshape(h,w//2,4);y=np.empty((h,w),'u1')
            y[:,::2],y[:,1::2]=cells[:,:,0],cells[:,:,2]
            parts=[y,cells[:,:,1],cells[:,:,3]]
        else:
            lat=op['lattice'];parts=[state.view(lat['dtype']).reshape((h+lat['sy']-1)//lat['sy'],-1)]
        if not correction:return parts,b'',b'',0
        corr,exact=grid.make_delta(np.frombuffer(body,'u1'),grid.generation(p,state,len(body)))
        return parts,b'',corr,exact
    if family=='projection':
        ir=p['ir'];bind=ir['layout'];m=ir['projection']
        a=projection._ordered(projection._record_array(body,bind['stride']),bind)
        state=projection.encoded_state(projection.columns(a,bind),m)
        q=state['range']
        if ir['beam_difference']:q=projection._difference(q,m['period'],False)
        values=[(q,True),(state['intensity'],True),(state['azimuth'],False),(state['time'],False)]
        extra=projection.extra_specs(bind)
        values.extend((projection._column(a,off,dt),True) for off,dt in extra)
        parts=[v for valueset,points in values for v in lanes(lidar_grid(p,valueset,points))]
        if not correction:return parts,b'',b'',0
        pred=projection.render(state,m,bind)
        for off,dt in extra:projection._column(pred,off,dt)[:]=projection._column(a,off,dt)
        corr=(projection.corrections.encode(a,pred)[0] if bind['stride']==26 else
              codec.compress(np.ascontiguousarray((a^pred).T)))
        return parts,b'',corr,int(np.count_nonzero(a==pred))
    if family=='range_geometry':
        a=projection._record_array(body,p['stride']);xyz,side=radial.lane_indices(p)
        q,az,beam,group=radial.geometry(p,a)
        parts=[*lanes(lidar_grid(p,q,True)),*lanes(lidar_grid(p,az,False))]
        parts.extend(lidar_grid(p,a[:,off],True) for off in side)
        if not correction:return parts,b'',b'',0
        pred=radial.predict(p,a.copy(),q,az,beam,group)
        delta=np.ascontiguousarray((a[:,xyz]^pred[:,xyz]).T);miss=int(np.count_nonzero(delta))
        return parts,b'',codec.compress(delta) if miss else b'',a.size-miss
    raise ValueError(family)


def restore(p, parts, table, corr, n):
    family=p['family'];a=iter(parts)
    if family=='projection':
        ir=p['ir'];b=ir['layout'];m=ir['projection'];count=n//b['stride']
        q=point_order(p,field(a,'<u2'),count)
        if ir['beam_difference']:q=projection._difference(q,m['period'],True)
        state=dict(range=q,intensity=point_order(p,field(a,'u1'),count),
                   azimuth=field(a,projection.beams._azimuth_dtype(m['azimuth_tick_deg'])).ravel(),
                   time=field(a,'<f8').ravel())
        pred=projection.render(state,m,b)
        for off,dt in projection.extra_specs(b):projection._column(pred,off,dt)[:]=point_order(p,field(a,dt),count)
        if corr:
            if b['stride']==26:pred=projection.corrections.apply(pred,corr)
            else:pred^=np.frombuffer(codec.decompress(corr),'u1').reshape(b['stride'],-1).T
        return projection._ordered(pred,b,inverse=True)
    if family=='range_geometry':
        count=n//p['stride'];out=np.zeros((count,p['stride']),'u1')
        q=point_order(p,field(a,p['qtype']),count)
        ticks=round(360/p['angle_tick']);az=field(a,'<u2' if ticks<65536 else '<u4').ravel()
        xyz,side=radial.lane_indices(p)
        for off in side:out[:,off]=point_order(p,next(a),count)
        if p['range_source']:projection._column(out,*p['range_source'])[:]=q
        beam,group=radial.address(p,out);radial.predict(p,out,q,az,beam,group)
        if corr:out[:,xyz]^=np.frombuffer(codec.decompress(corr),'u1').reshape(len(xyz),-1).T
        return out
    if family=='packed':
        if 'model' not in p:return packed.merge(*parts)
        pred=packed.cm.predict(parts[0],p['model'])
        if corr:pred=pred+packed.cc.unpack_corr(corr,pred.shape,3)
        return pred
    if family=='grid':
        op=grid.indexes(p)
        if 'color' in op:
            y,u,v=parts
            seq=np.stack((y[:,::2],u,y[:,1::2],v),axis=-1).reshape(-1,4)
            state=np.ascontiguousarray(seq.T if op['permute']['order']=='planar' else seq).ravel()
        else:state=np.ascontiguousarray(parts[0]).view('u1').ravel()
        pred=grid.generation(p,state,n)
    else:
        word=np.dtype(p['shape'][3]);dtype=np.dtype('u'+str(word.itemsize)).newbyteorder(word.byteorder)
        variant=p['variant']
        if variant=='lookup':pred=image_state.expand_table(table,dtype)[parts[0]]
        elif variant=='split_lookup':
            low=p['low_bits'];upper=image_state.expand_table(table,'<u2' if low==16 else '<u4')[parts[0]].astype('<u4')
            pred=(upper<<low)|parts[1]
        elif variant=='quantize':
            origin,step=struct.unpack('<QQ',table);pred=origin+step*parts[0].astype('uint64')
        elif variant=='lanes':pred=image_state.assemble_lanes(p,parts)
        else:
            from dream.families import colour as image_color
            pred=image_color.render(p,parts)
        pred=np.ascontiguousarray(pred,dtype=dtype).view('u1').ravel()
    return pred^np.frombuffer(codec.decompress(corr),'u1').reshape(pred.shape) if corr else pred


def canonical(a):
    if a.dtype.itemsize not in (1,2) or a.ndim!=2:raise ValueError('Expected an 8- or 16-bit state plane')
    return np.ascontiguousarray(a,dtype='u1' if a.dtype.itemsize==1 else '<u2')


def encode(p,body,ctx):
    parts,table,corr,exact=extract(p,body);blocks=[U32.pack(len(table)),table]
    for a,c in zip(parts,p['state_plane_coders'],strict=True):
        a=canonical(a);blob=compress(a,c)
        blocks.extend((HEADER.pack(a.itemsize,*a.shape,len(blob)),blob))
    return b''.join(blocks),corr,exact


def decode(p,state,corr,n,ctx):
    length,=U32.unpack_from(state);at=4+length;parts=[]
    for c in p['state_plane_coders']:
        width,h,w,size=HEADER.unpack_from(state,at);at+=HEADER.size
        if width not in (1,2) or h*w*width>max(n*8,65536) or at+size>len(state):raise ValueError('Invalid state plane extent')
        parts.append(decompress(state[at:at+size],(h,w),width,c));at+=size
    if at!=len(state):raise ValueError('Extra state bytes')
    return restore(p,parts,state[4:4+length],corr,n)


def select(p,records,cache,coders=CODERS):
    """Use the sum of actual bytes per plane on every eligible prefix message."""
    if p['family'] not in SUPPORTED or p.get('direct'):return p,None
    costs=None;frames=0
    for _,_,body,_,ctx in records:
        parts,_,_,_=extract(p,body,correction=False)
        if costs is None:costs=np.zeros((len(parts),len(coders)),dtype='i8')
        if len(parts)!=len(costs):raise ValueError('State plane count changed')
        for i,part in enumerate(parts):
            a=canonical(part);key=(a.dtype.str,a.shape,sha256(a).digest())
            if key not in cache:
                measured=[]
                for c in coders:
                    blob=compress(a,c)
                    if not np.array_equal(decompress(blob,a.shape,a.itemsize,c),a):raise RuntimeError(('Nonexact state coder',c))
                    measured.append(len(blob))
                cache[key]=measured
            costs[i]+=cache[key]
        frames+=1
    selected=[coders[i] for i in costs.argmin(axis=1)]
    program={k:v for k,v in p.items() if k not in ('coders','select_planes','select_packed')}
    program['state_plane_coders']=selected
    return program,dict(planes=[dict(zip(coders,map(int,row))) for row in costs],selected=selected,frames=frames)
