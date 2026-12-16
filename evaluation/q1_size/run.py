"""§6.2. Charge all archive files, including framing, repairs and catalog shares."""
from collections import defaultdict
from evaluation.common import execute,rows
from evaluation.common.archives import build_all

from pathlib import Path
import csv
from concurrent.futures import ProcessPoolExecutor
from evaluation.common import RAW,read,write
from dream.inputs import recording


def options(p):
    p.add_argument("--archive-root",type=Path,help="retain the rebuilt reader files under this directory")
    p.add_argument("--search",action="store_true",help="price every Best candidate")
    p.add_argument("--jobs",type=int,default=1,help="independent encoder processes")


def one_arm(args,name,case,path,arm,winners):
    src=recording(name,args.data/name,per_topic=args.per_topic)
    src.drive=case
    try:
        arms,_=build_all(src,name,path,[arm],args.refit,args.per_topic is None,winners)
        print(name,arm,arms[arm]["bytes"],"bytes verified",flush=True)
        return arms[arm]
    finally:
        src.close()


def measure(src,name,path,args,dest):
    reference={r["topic"]:r for r in rows("q1/topics.csv") if r["recording"]==src.drive}
    winners=None if args.search or args.per_topic else {k:r["winner"] for k,r in reference.items()}
    if args.jobs>1:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            batch={arm:pool.submit(one_arm,args,name,src.drive,path,arm,winners) for arm in args.profiles}
            arms={arm:f.result() for arm,f in batch.items()}
    else:
        arms,_=build_all(src,name,path,args.profiles,args.refit,args.per_topic is None,winners)
    comparisons={}
    if not args.per_topic:
        cols={"default":"F_B","max":"S_B","Best":"Best_B","MCAP-Zstd3":"MCAP_Zstd3_B",
              "MCAP-Zstd19":"MCAP_Zstd19_B","MCAP-LZ4":"MCAP_LZ4_B"}
        sha=next(r["ordered_sha256"] for r in rows("q1/default.csv") if r["recording"]==src.drive)
        if set(reference)!=set(src.names):
            raise ValueError("Topic set differs")
        for arm,a in arms.items():
            if a["ordered_sha256"]!=sha or a["verified_messages"]!=len(src.refs):
                raise ValueError(f"Ordered source identity differs for {arm}")
            if arm in ("default","max") and not all(v["match"] for v in a["reference_files"].values()):
                raise ValueError(f"Archive file differs for {arm}")
            if arm.startswith("MCAP-"):
                expected=read(RAW/"q1/controls"/f"{name}-{arm}.json")
                if a["files"]!=expected["files"]:
                    raise ValueError(f"Control or sidecar differs for {arm}")
            if arm not in cols:
                continue
            comparisons[arm]={t:dict(measured=v,reference=int(reference[t][cols[arm]]),
                                      match=v==int(reference[t][cols[arm]])) for t,v in a["topic_B"].items()}
            delta={t:d for t,d in comparisons[arm].items() if not d["match"]}
            if delta or sum(d["reference"] for d in comparisons[arm].values())!=a["bytes"]:
                raise ValueError((name,arm,delta))
        print(name,len(src.refs),"verified messages",sha,"all charges and file identities match",flush=True)
    observed={topic:dict(messages=0,bytes=0) for topic in src.names}
    for ref in src.refs:
        topic=src.names[ref.sid]
        observed[topic]["messages"]+=1
        observed[topic]["bytes"]+=len(src.message(ref).data)
    return dict(arms=arms,observed=observed,cohorts={t:r["cohort"] for t,r in reference.items()},table4=comparisons)


def pooled(outputs):
    totals=defaultdict(lambda:defaultdict(int))
    without=defaultdict(int)
    for name,r in outputs.items():
        for arm,v in r["arms"].items():
            for t,n in v["topic_B"].items():
                group=r["cohorts"].get(t,"unclassified")
                totals[group][arm]+=n
                if name!="rellis" and group=="de-rendered":
                    without[arm]+=n
    def ratios(d):
        return {a+"/"+b:d[a]/d[b] for a,b in (("default","MCAP-Zstd3"),("max","Best"),("direct-max","Best")) if d.get(b) and a in d}
    return dict(bytes=totals,ratios={g:ratios(v) for g,v in totals.items()},without_rellis=ratios(without))

if __name__=="__main__":
    execute(__file__,measure,add=options,aggregate=pooled)
