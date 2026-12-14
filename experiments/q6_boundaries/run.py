"""§6.7. Evaluate Eq. 10 on charged bytes and compare matched replay rates."""
from collections import defaultdict
from pathlib import Path
from statistics import geometric_mean
from experiments.common import cli,new_run,finish,read,rows,write
from experiments.recordings import CASES

ARMS={"default":"F_B","max":"S_B","Best":"Best_B","MCAP-Zstd3":"MCAP_Zstd3_B"}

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
    specs=[("default","MCAP-Zstd3"),("max","Best")]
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
        result[a]=dict(**mix(groups,a,b),recordings=by_case,ranges=ranges,saved_B=total,
                       fitted_saved_B=fit.get(b,0)-fit.get(a,0))
    return dict(bytes=groups,compared=result)

def rate_summary(trials):
    matched=defaultdict(dict)
    for device,cores,case,topic,arm,rate,duration in trials:
        key=device,cores,case,topic
        if arm in matched[key]:
            raise ValueError(f"Duplicate arm for {key}. Supply one run per device and core count.")
        matched[key][arm]=rate,duration
    ratios=defaultdict(list)
    whole=defaultdict(lambda:defaultdict(list))
    for (dev,cores,case,topic),arms in matched.items():
        group=("NVMe" if dev.startswith("NVMe") else dev)+f"/{cores}-core"
        if topic:
            if all(k in arms for k in ("default","MCAP-Zstd3","MCAP-Zstd3-stock")):
                control=max(arms[k][0] for k in ("MCAP-Zstd3","MCAP-Zstd3-stock"))
                ratios[group].append(dict(case=case,topic=topic,ratio=arms["default"][0]/control,rate=arms["default"][0]))
        else:
            for arm,(rate,dur) in arms.items():
                whole[group][arm].append((rate,dur))
    return dict(topic={k:dict(rows=rs,geomean=geometric_mean(r["ratio"] for r in rs),
                              minimum_dream_rate=min(r["rate"] for r in rs)) for k,rs in ratios.items()},
        whole={k:{arm:sum(d for _,d in rs)/sum(d/r for r,d in rs) for arm,rs in arms.items()} for k,arms in whole.items()})

def run_data(folder,want):
    meta=read(folder/"run.json")
    if meta.get("question")!=want or not meta.get("complete"):
        raise ValueError(f"{folder} must be a completed {want} run")
    return meta,[(p.stem,read(p)) for p in sorted(folder.glob("*.json")) if p.stem not in ("summary","run")]

def main():
    def options(p):
        p.add_argument("--q1-run",type=Path)
        p.add_argument("--q2-run",type=Path,action="append")
    cfg,args=cli(__file__,options)
    if args.per_topic is not None or args.keep:
        raise ValueError("Q6 inherits the input selection from Q1/Q2")
    dest=new_run(cfg,args)
    names=set(args.recording or cfg["recordings"])
    sizes=[]
    rates=[]
    source="local runs" if args.q1_run or args.q2_run else "published receipts"
    if source=="published receipts":
        for r in rows("q1/topics.csv"):
            name=CASES[r["recording"]]
            if name in names:
                sizes.append((name,r["topic"],r["cohort"],{a:int(r[c]) for a,c in ARMS.items()}))
        for r in rows("q2/topic-replay.csv"):
            if CASES[r["recording"]] in names and r["condition"]=="cold":
                rates.append((r["device"],int(r["cores"]),r["recording"],r["topic"],"default" if r["arm"]=="DREAM" else r["arm"],
                              float(r["recorded_s_per_wall_s_median"]),float(r["recorded_s"])))
        for r in rows("q2/whole-replay.csv"):
            if CASES[r["recording"]] in names and r["condition"]=="cold" and r["k"]=="4":
                rates.append((r["device"],4,r["recording"],"","default" if r["arm"]=="DREAM" else r["arm"],
                              float(r["rate_x_realtime"]),float(r["duration_s"])))
    else:
        scopes={}
        if args.q1_run:
            _,runs=run_data(args.q1_run,"q1")
            for name,r in runs:
                if name in names:
                    scopes[name]=(r["per_topic"],r["messages"],next(iter(r["arms"].values()))["ordered_sha256"])
                    for topic,cohort in r["cohorts"].items():
                        sizes.append((name,topic,cohort,{a:v["topic_B"][topic] for a,v in r["arms"].items()}))
        for folder in args.q2_run or []:
            _,runs=run_data(folder,"q2")
            for name,r in runs:
                if name not in names:
                    continue
                scope=(r["per_topic"],r["messages"],r["ordered_sha256"])
                if scopes.setdefault(name,scope)!=scope:
                    raise ValueError(f"Q1/Q2 selection or source identity differs for {name}")
                for v in r["summary"]:
                    if v["condition"]=="cold" and v["family"] in ("topic","whole"):
                        rates.append((r["device"],v["cores"],r["case"],v["topic"],v["arm"],v["replay_rate"],r["duration_s"]))
    result=dict(source=source,sizes=size_summary(sizes) if sizes else None,replay=rate_summary(rates))
    write(dest/"summary.json",result)
    finish(dest)
    print(source,{k:round(v["ratio"],4) for k,v in (result["sizes"] or {}).get("compared",{}).items()})

if __name__=="__main__":
    main()
