"""§6.7. Evaluate Eq. 10 on charged bytes and compare matched replay rates."""
from collections import defaultdict
from statistics import geometric_mean
from pathlib import Path
from dream.files import sha
from evaluation.common import ROOT,cli,start_run,finish,read,rows,write
from evaluation.common.recordings import CASES

ARMS={"default":"F_B","max":"S_B","Best":"Best_B","MCAP-Zstd3":"MCAP_Zstd3_B",
      "MCAP-Zstd19":"MCAP_Zstd19_B","MCAP-LZ4":"MCAP_LZ4_B"}
CONTROLS=("MCAP-Zstd3","MCAP-Zstd19","MCAP-LZ4")

def mix(groups,arm,baseline):
    """Eq. 10. Weight each ratio by its share of all baseline bytes."""
    total=sum(v[baseline] for v in groups.values())
    parts={k:dict(weight=v[baseline]/total,ratio=v[arm]/v[baseline]) for k,v in groups.items() if v[baseline]}
    ratio=sum(v["weight"]*v["ratio"] for v in parts.values())
    if abs(ratio-sum(v[arm] for v in groups.values())/total)>1e-12:
        raise ValueError("Partition failed to conserve archive bytes")
    return dict(classes=parts,ratio=ratio)

def size_summary(topics):
    per=defaultdict(lambda:defaultdict(lambda:defaultdict(int)))
    groups=defaultdict(lambda:defaultdict(int))
    for name,topic,cohort,amounts in topics:
        for arm,n in amounts.items():
            groups[cohort][arm]+=n
            per[name][cohort][arm]+=n
    if not groups:
        raise ValueError("No matching Q1 rows")
    specs=[("default",control) for control in CONTROLS]+[("max","Best")]
    result={}
    for a,b in specs:
        if not all(a in v and b in v for v in groups.values()):
            continue
        fit=groups.get("de-rendered",{})
        total=sum(v[b]-v[a] for v in groups.values())
        by_case={n:mix(v,a,b)["ratio"] for n,v in per.items()}
        ranges={}
        for has_fit,label in ((True,"with_fitted"),(False,"complement_only")):
            rs=[by_case[n] for n,v in per.items() if ("de-rendered" in v)==has_fit]
            if rs:
                ranges[label]=[min(rs),max(rs)]
        label=a if b in ("MCAP-Zstd3","Best") else f"{a}/{b}"
        result[label]=dict(**mix(groups,a,b),baseline=b,recordings=by_case,ranges=ranges,saved_B=total,
                       fitted_saved_B=fit.get(b,0)-fit.get(a,0))
    return dict(bytes=groups,compared=result)

def rate_summary(trials):
    matched=defaultdict(dict)
    for device,cores,case,topic,arm,rate,duration in trials:
        key=device,cores,case,topic
        if arm in matched[key]:
            raise ValueError(f"Duplicate arm for {key}. Supply one run per device and core count.")
        matched[key][arm]=rate,duration
    whole=defaultdict(lambda:defaultdict(list))
    for (dev,cores,case,topic),arms in matched.items():
        group=("NVMe" if dev.startswith("NVMe") else dev)+f"/{cores}-core"
        if not topic:
            for arm,(rate,dur) in arms.items():
                whole[group][arm].append((rate,dur))
    return dict(whole={k:{arm:sum(d for _,d in rs)/sum(d/r for r,d in rs)
                  for arm,rs in arms.items()} for k,arms in whole.items()})

def paired_replays(sizes,replay_file):
    """Pair each official MCAP reader with DREAM on exactly the Q1 selection."""
    charges=defaultdict(int)
    for name,topic,cohort,amounts in sizes:
        for arm in ("default",*CONTROLS):
            charges[name,"",arm]+=amounts[arm]
            if cohort=="de-rendered":
                charges[name,topic,arm]=amounts[arm]
    selected={case for case,_,_ in charges}
    records={}
    rates=[]
    for r in rows(replay_file):
        name,topic,dev=r["name"],r["topic"],r["device"]
        if name not in selected:
            continue
        arm="default" if r["arm"]=="DREAM" else r["arm"]
        key=(dev,name,topic,arm)
        if key in records or charges.get(key[1:])!=int(r["stored_B"]):
            raise ValueError(f"Duplicate or inconsistent replay {key}")
        rate=float(r["recorded_s"])/float(r["wall_s"])
        records[key]=rate
        rates.append((dev,4,name,topic,arm,rate,float(r["recorded_s"])))
    if set(records)!={(d,*k) for d in ("HDD","NVMe") for k in charges}:
        raise ValueError("Incomplete four-reader coverage for Q6")
    result=rate_summary(rates)
    by_control={}
    for control in CONTROLS:
        groups=defaultdict(list)
        for (dev,name,topic,arm),rate in records.items():
            if arm!=control:
                continue
            k=(dev+"/4-core","topic" if topic else "whole")
            dream=records[dev,name,topic,"default"]
            groups[k].append(dict(case=name,topic=topic,ratio=dream/rate,rate=dream))
        by_control[control]={
            pattern:{dev:dict(rows=rs,geomean=geometric_mean(r["ratio"] for r in rs),
                              minimum_dream_rate=min(r["rate"] for r in rs))
                     for (dev,kind),rs in groups.items() if kind==pattern}
            for pattern in ("topic","whole")}
    result["topic"]=by_control["MCAP-Zstd3"]["topic"]
    result["paired"]=by_control
    return result

def main():
    def options(p):
        p.add_argument("--topics",type=Path,default=ROOT/"results/raw/q1/topics.csv")
        p.add_argument("--replays",type=Path,default=ROOT/"results/derived/replay.csv")
        p.add_argument("--device",choices=("HDD","NVMe"))
    cfg,args=cli(__file__,options)
    dest=start_run(cfg,args)
    names=set(args.recording or cfg["recordings"])
    sizes=[(CASES[r["recording"]],r["topic"],r["cohort"],{a:int(r[c]) for a,c in ARMS.items()})
           for r in rows(args.topics.resolve()) if CASES[r["recording"]] in names]
    prov=read(dest/"provenance.json")
    prov["input_sha256"]={p.name:sha(p) for p in (args.topics,args.replays)}
    write(dest/"provenance.json",prov)
    replay=paired_replays(sizes,args.replays.resolve())
    if args.device:
        for g in [replay["whole"],replay["topic"],*(d for r in replay["paired"].values() for d in r.values())]:
            for key in list(g):
                if not key.startswith(args.device+"/"):
                    del g[key]
    result=dict(sizes=size_summary(sizes),replay=replay)
    write(dest/"summary.json",result)
    finish(dest)
    print({k:round(v["ratio"],4) for k,v in result["sizes"]["compared"].items()})

if __name__=="__main__":
    main()
