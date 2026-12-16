"""§6.5. Re-estimate the selected operator's numeric parameters on its first frame."""
from copy import deepcopy
import numpy as np
from dream.families import projection,origin as origin_model,beams as lm
from dream.families import colour,coefficients,depth_lookup as depth,range_geometry as rg

def fit_projection(p,body):
    binding=p['ir']['layout']
    model=p['ir']['projection']
    raw=projection._ordered(projection._record_array(body,binding['stride']),binding)
    cols=projection.columns(raw,binding)
    calibrated,evidence=lm.fit(cols,1)
    phase=evidence['phase_deg']
    calibrated={k:calibrated[k] for k in ('period','quantum_m','azimuth_tick_deg','elevations_deg',
                    'azimuth_offsets_deg','time_stride','time_offsets_s','rings')}
    if 'origin' in model:
        # First yielded calibration uses the registered 0.01-degree frame.
        calibrated=next(origin_model.geometry(cols,calibrated))
        assert calibrated['azimuth_tick_deg']==model['azimuth_tick_deg']
        if 'range_offset_m' in model:
            calibrated=next(projection.radial_variants(cols,calibrated))
            assert calibrated['quantum_m']==model['quantum_m']
    elif model['azimuth_tick_deg']==0:
        calibrated.update(azimuth_offsets_deg=(np.asarray(calibrated['azimuth_offsets_deg'])-phase).tolist(),azimuth_tick_deg=0.)
    return calibrated,model


def fit_color(p,body):
    # Fix the latent convention of the selected limited-range 601 program. Estimate slopes
    # from observed unclipped pixels using the original estimator at its chosen precision.
    raw=depth.value_words(body,p['shape'])
    h,w=raw.shape[:2];n=min(8,h//2*2,w//2*2)
    tile=np.ascontiguousarray(np.concatenate([raw[y:y+n,x:x+n] for y in (0,(h-n)//4*2,h-n-(h-n)%2)
                           for x in (0,(w-n)//4*2,w-n-(w-n)%2)]))
    q=dict(p,shape=[*tile.shape,p['shape'][3]])
    rgb=colour.padded(q,tile)
    _,top,left,_,_=colour.chroma_grid.geometry(q)
    crop=np.s_[top:top+tile.shape[0],left:left+tile.shape[1]]
    seed,origin=next(v for i,v in enumerate(coefficients.seeds()) if i==1)
    a=colour.inferred(q,rgb,seed,origin)
    x=np.stack((a[0],*(colour.expand_grid(q,v) for v in a[1:])),axis=-1)[crop].reshape(-1,3).astype('f8')
    y=rgb[crop].reshape(-1,3)
    slopes=[];inter=[];scale=1<<p['k']
    for j in range(3):
        good=(y[:,j]>0)&(y[:,j]<255)
        design=np.column_stack((x[good]-origin,np.ones(good.sum())))
        beta=np.linalg.lstsq(np.vstack((design,np.eye(4))),np.r_[y[good,j],seed[j],0.],rcond=None)[0]
        slopes.append(beta[:3]);inter.append(beta[3])
    offset=np.clip(np.rint(origin-np.linalg.pinv(slopes)@inter),0,255).astype('i4')
    if np.array_equal(np.rint(seed*scale),p['coefficients']):
        # The fitter serializes either its integer regression or its rounded
        # latent-basis coefficients. Only the latter matches this recorded program.
        return dict(coefficients=np.rint(seed*scale).astype(int).tolist(),offset=offset.tolist()),p
    matrix=[]
    for j in range(3):
        good=(y[:,j]>0)&(y[:,j]<255)
        u,r=np.linalg.qr(np.vstack((x[good]-offset,np.eye(3))))
        matrix.append(coefficients.closest_integer(r,(u.T@np.r_[y[good,j],seed[j]])*scale).tolist())
    return dict(coefficients=matrix,offset=offset.tolist()),p



def refit(src,sid,wrapped,msg):
    wrapped=deepcopy(wrapped)
    p=wrapped['program']
    typed=src.adapt([msg])[0]
    body=msg.data[typed['offset']:typed['offset']+typed['length']]
    if p['family']=='projection':
        fitted,ref=fit_projection(p,body)
    elif p['family']=='range_geometry':
        a=rg._record_array(body,p['stride'])
        assert p['range_source'] is None and p['organization']=='time'
        model=rg.model(a,typed['layout'],p['axes'],p['ring'],p['clock'],None,False)
        if 'angular_rate' in p:model=rg.with_firing_phase(model,a)
        fitted={k:v for k,v in model.items() if k in ('range_scale','phase','elevation','theta','angular_rate','firing_step','range_offset')}
        ref=p
    elif p['variant']=='color':
        fitted,ref=fit_color(p,body)
    else:
        assert p['variant'] in ('split_lookup','lookup')
        shape=depth.spec_for(typed['layout'],len(body))
        words=depth.value_words(body,shape)
        codes=words if p['variant']=='lookup' else words>>p['low_bits']
        if len(np.unique(codes))>65536:raise ValueError('Dictionary capacity exceeded')
        fitted,ref=dict(shape=list(shape)),p
    ref.update(fitted)
    return wrapped
