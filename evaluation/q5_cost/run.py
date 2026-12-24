"""§6.4. One-core CPU for a fixed-choice build on the first ten seconds of each fitted topic."""
from base64 import b64decode
from collections import Counter
from contextlib import ExitStack
from copy import copy
from hashlib import sha256
from pathlib import Path
import json
from time import process_time
from unittest.mock import patch
import zstandard as zs
from baselines import best_per_topic as formats
from baselines.best_per_topic.prices import measure as price
from dream import record,state_planes
from dream.catalog import Store
from dream.files import sha
from dream.message import NS,info_for,packed,sensor_clock
from dream.reader import Reader
from evaluation.common.archives import dream_build,programs
from evaluation.common import execute,rows
from evaluation.correctness.writer import reference
from evaluation.common.host import affinity
from evaluation.q5_cost.estimate import refit

def timed(fn,key,times):
    def call(*a,**kw):
        start=process_time()
        try:
            return fn(*a,**kw)
        finally:
            times[key]+=process_time()-start
    return call

def build_interval(src,sid,recipe,folder,refs,name,codec,seconds,master=None):
    view=copy(src)
    view.refs=refs
    # Resolve the group decisions once, outside the fixed-choice build timer.
    if master is None:
        master=folder/"decisions"
        dream_build(view,name,master,"default")
        ordinals=range(len(refs))
    else:
        expected,_=reference(name,"default")
        for file in ("catalog.sqlite",f"{sid}.bin"):
            if sha(master/file)!=expected[file]["sha256"]:
                raise ValueError(f"Master file does not match the published SHA-256: {file}")
        ids={ref:i for i,ref in enumerate(src.refs) if ref.sid==sid}
        ordinals=[ids[ref] for ref in refs]
    chosen=recipe["programs"][str(sid)]
    first=src.message(refs[0])
    tick=process_time()
    estimated=refit(src,sid,chosen,first)
    fit_cpu=process_time()-tick
    param_hash=sha256(packed(estimated)).hexdigest()
    expected_hash=sha256(packed(chosen)).hexdigest()
    if param_hash!=expected_hash:
        raise ValueError(f"First-frame fit disagrees with the deployed program for {name}/{sid}: {param_hash} vs {expected_hash}")
    times=Counter()
    total=0
    target=folder/"fixed-choice"
    truths=[]
    with Reader(master) as master_reader,ExitStack() as scope:
        extract=state_planes.extract
        def extract_meter(*a,**kw):
            with patch.object(state_planes.codec,"compress",timed(state_planes.codec.compress,"table_xor",times)):
                return timed(extract,"extract_inclusive",times)(*a,**kw)
        scope.enter_context(patch.object(state_planes,"extract",extract_meter))
        scope.enter_context(patch.object(state_planes,"compress",timed(state_planes.compress,"plane",times)))
        tick=process_time()
        store=Store(target,view)
        ids={}
        total+=process_time()-tick
        try:
            for i,(ref,ordinal) in enumerate(zip(refs,ordinals,strict=True)):
                m=src.message(ref)
                truth=sha256(m.data).digest()
                row=master_reader.get(ordinal)
                if (row["sid"],row["ts"],row["sha"])!=(sid,m.ts,truth):
                    raise ValueError(f"Source differs from the fixed-choice master at ordinal {ordinal}")
                rr=master_reader.db.execute("select * from records where id=?",(row["rec"],)).fetchone()
                wrapped=master_reader.programs[row["pid"]]
                tick=process_time()
                if row["pid"] not in ids:
                    ids[row["pid"]]=store.program(sid,wrapped)
                mode=rr["mode"]
                info=info_for(src,m)
                if mode=="codec":
                    coder,_,_=json.loads(zs.decompress(b64decode(wrapped["header"])))
                    layout=formats.packet_layout(coder,info)
                    blob=timed(formats.encode_packet,"direct_codec",times)(coder,m.data,layout)
                    pre=post=b""
                    parts=[[blob]]
                else:
                    selection=dict(mode="renderer",program=wrapped["program"]) if mode in ("renderer","scan") else wrapped
                    if mode=="zstd":
                        selection=dict(mode="zstd")
                    _,pre,post,parts,*_=record.encode(m,selection,info,1,{})
                rid,_=store.record(sid,mode,pre,post,parts)
                store.message(ordinal,m,sensor_clock(src,m),ids[row["pid"]],rid,0,[],truth)
                total+=process_time()-tick
                if b"".join([pre,post,*(b for g in parts for b in g)])!=master_reader.extent(rr):
                    raise ValueError(f"Timed build differs from verified output at {i}")
                truths.append(truth)
        finally:
            tick=process_time()
            store.close()
            total+=process_time()-tick
    tick=process_time()
    with Reader(target) as rd:
        for (i,wire),expected in zip(rd.deliver(ordinals),truths,strict=True):
            if sha256(wire).digest()!=expected:
                raise ValueError(f"Verification differs at {i}")
    verify=process_time()-tick
    pairs=list(enumerate(refs))
    controls={k:price(src,sid,pairs,v,folder) for k,v in (("Best",codec),("MCAP-Zstd3","MCAP-Zstd3"))}
    ordered=sha256(b"".join(truths)).hexdigest()
    if any(v["status"]!="verified" or v["ordered_sha256"]!=ordered for v in controls.values()):
        raise ValueError(f"Control failed to restore this topic: {controls}")
    transform=times["extract_inclusive"]-times["table_xor"]
    coder=times["table_xor"]+times["plane"]+times["direct_codec"]
    components=dict(fit=fit_cpu,extract=transform,coder=coder,assembly=total-transform-coder,verify=verify)
    return dict(messages=len(refs),recorded_s=seconds,ordered_sha256=ordered,estimated_sha256=param_hash,
        deployed_sha256=expected_hash,refit_matches=param_hash==expected_hash,components_cpu_s=components,
        dream_cpu_per_s=sum(components.values())/seconds,Best_codec=codec,
        wire_B=sum(len(src.message(ref).data) for ref in refs),
        best_encode=controls["Best"]["encode_cpu_s"]/seconds,
        best_verify=controls["Best"]["decode_cpu_s"]/seconds,
        best_cpu_per_s=(controls["Best"]["encode_cpu_s"]+controls["Best"]["decode_cpu_s"])/seconds,
        mcap_encode_cpu_per_s=controls["MCAP-Zstd3"]["encode_cpu_s"]/seconds)

def measure(src,name,folder,args,dest):
    if args.master is not None and (len(args.recording or []) != 1 or args.per_topic is not None):
        raise ValueError("--master requires one full recording selection")
    data={}
    with affinity(1) as cpus:
        recipe=programs(name,"default")
        for row in rows("q5/topics.csv"):
            if row["recording"]!=src.drive or (args.topic and row["topic"] not in args.topic):
                continue
            sid=src.names.index(row["topic"])
            refs=[r for r in src.refs if r.sid==sid]
            begin=refs[0].ts
            seconds=10 if args.per_topic is None else min(10,max((refs[-1].ts-begin)/NS,1e-9))
            selected=[r for r in refs if r.ts<begin+10*NS]
            path=folder/str(sid)
            path.mkdir()
            data[row["topic"]]=build_interval(src,sid,recipe,path,selected,name,row["Best_codec"],seconds,args.master)
    if args.topic and not data:
        raise ValueError(f"No requested build topic was found in {src.drive}")
    return dict(cpus=cpus,topics=data)

def summary(outputs):
    from results.analysis.measurements import costs

    series,facts={},{}
    costs({},series,facts)
    return dict(measured_topics=sum(len(v["topics"]) for v in outputs.values()),
                published_price_scenario=facts["q5"],published_payback_months=series["payback"])

if __name__=="__main__":
    def options(parser):
        parser.add_argument("--master",type=Path,help="use a verified complete default archive for fixed record choices")
        parser.add_argument("--topic",action="append",help="limit the build to a named de-rendered topic")
    execute(__file__,measure,options,summary)
