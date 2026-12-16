"""§2. Recompute the NarrowWide elevation and range-grid observations from the ROS bag."""
import json
import numpy as np
from dream.message import info_for


def elevations(src):
    bins=np.zeros(321,dtype=np.int64)
    worst=0.;scans=0
    sid=src.names.index("/velodyne_points")
    refs=[r for r in src.refs if r.sid==sid][::100][:10]
    for ref in refs:
        msg=src.message(ref);d=info_for(src,msg)
        data=memoryview(msg.data)[d["off"]:d["off"]+d["n"]]
        xyz=[np.ndarray((d["w"]*d["h"],),dtype="<f4",buffer=data,offset=d["fields"][k][0],strides=(d["step"],)).astype("f8") for k in "xyz"]
        x,y,z=xyz;distance=np.sqrt(x*x+y*y+z*z)
        valid=np.isfinite(distance)&(distance>1)
        angle=np.degrees(np.arcsin(z[valid]/distance[valid]))
        index=np.rint(angle*10).astype(int)+160
        if np.any((index<0)|(index>=321)):
            raise ValueError("Point lies outside the published bins")
        bins+=np.bincount(index,minlength=321)
        q=distance[valid]/.002
        worst=max(worst,float(np.abs(q-np.rint(q)).max()))
        scans+=1
    nonzero=np.flatnonzero(bins)
    return dict(scans=scans,points_range_gt_1m=int(bins.sum()),bin_width_deg=.1,nonzero_bins=len(nonzero),bins_total=len(bins),
                elev_bin_centres_deg=((nonzero-160)/10).tolist(),elev_counts=bins[nonzero].tolist(),
                range_quantum_m=.002,range_residual_abs_max_quanta=round(worst,4))



from evaluation.common import execute,RAW,read,rows
from evaluation.findings.ambiguity import measure as ambiguity
from evaluation.findings.packet_replay import evaluate as packets

def chroma(src):
    result={}
    for r in rows("q1/findings/rendering.csv"):
        if r["recording"]!="Pramuka" or not r["chroma_sample_ordinals"]:
            continue
        sid=src.names.index(r["topic"])
        refs=[ref for ref in src.refs if ref.sid==sid]
        counts=np.zeros((2,2),dtype="i8")
        ordinals=json.loads(r["chroma_sample_ordinals"])
        for i in ordinals:
            msg=src.message(refs[i])
            info=info_for(src,msg)
            raw=np.frombuffer(msg.data,"u1",count=info["n"],offset=info["off"]).reshape(info["h"],info["step"])
            rgb=raw[:,:3*info["w"]].reshape(info["h"],info["w"],3)
            if info["enc"].lower()=="bgr8":
                rgb=rgb[:,:,::-1]
            red,green,blue=np.moveaxis(rgb.astype("f8"),-1,0)
            kr,kb=.299,.114
            y=red*kr+green*(1-kr-kb)+blue*kb
            u=np.clip(np.floor((blue-y)*(1./(2-2*kb))+128.5),0,255).astype("u2")
            v=np.clip(np.floor((red-y)*(1./(2-2*kr))+128.5),0,255).astype("u2")
            uv=u*256+v
            for phase in (0,1):
                n=(uv.shape[1]-phase)//2
                equal=uv[:,phase:phase+2*n:2]==uv[:,phase+1:phase+2*n:2]
                counts[phase]+=[equal.sum(),equal.size]
        expected=json.loads(r["chroma_equal_and_eligible_counts"])[0][0][:2]
        result[r["topic"]]=dict(ordinals=ordinals,counts=counts.tolist(),match=counts.tolist()==expected)
    return result

def measure(src,name,folder,args,dest):
    if args.per_topic is not None:
        raise ValueError("The findings use fixed scan or frame selections. Select a recording to shorten the run.")
    if name=="narrowwide":
        result=elevations(src)
        reference=read(RAW/"q1/findings/elevations.json")
        return dict(measured=result,match={k:v==reference[k] for k,v in result.items()})
    if name=="pramuka":
        return dict(chroma=chroma(src))
    if name=="openloris-office":
        return ambiguity(src,read(RAW/"q1/findings/ambiguity-conversions.json"))
    return dict(packet_replay=packets(args.data/name,dest))

if __name__=="__main__":
    execute(__file__,measure)
