"""§6.3. Time matched reads after per-file cache eviction, then repeat immediately."""
import gzip
import json
import os
from collections import Counter,defaultdict
from contextlib import closing,contextmanager,ExitStack
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter,process_time
from dream.reader import Reader,workload_roles
from baselines.best_reader import BestReader
from baselines.mcap_reader_parallel import IndexedMCAP
from environment.residency import cache
from experiments.archives import best_wires,build_all,mcap_wires,oracle
from experiments.common import ROOT,execute,read,rows
from experiments.correctness.anchors import callback_rows, registered, resolve_query
from experiments.q2_reads.callbacks import Callbacks
from experiments.q2_reads.control_query import ControlQuery

@contextmanager
def affinity(n):
    available=os.sched_getaffinity(0)
    if not 1<=n<=len(available):
        raise ValueError(f"{n} cores requested from affinity {sorted(available)}")
    # Prefer distinct physical cores within the caller's allowed CPU set.
    ids={}
    for cpu in sorted(available):
        root=Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
        key=tuple((root/k).read_text().strip() for k in ("physical_package_id","core_id")) if root.exists() else (cpu,)
        ids.setdefault(key,cpu)
    if len(ids)<n:
        raise ValueError("Requested distinct physical cores exceed the supplied affinity")
    chosen=list(ids.values())[:n]
    try:
        os.sched_setaffinity(0,chosen)
        yield chosen
    finally:
        os.sched_setaffinity(0,available)

def options(p):
    p.add_argument("--device",choices=["HDD","NVMe-host","NVMe-storage","local"],default="local")
    p.add_argument("--cores",type=int,choices=[1,4],default=4)
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--limit",type=int,help="maximum number of recorded anchors per family")
    p.add_argument("--archives",type=Path,help="reuse the arms from one --keep build for this recording")

def matched_queries(src,args):
    seen=Counter()
    if args.per_topic is None:
        # Every placement and core count has the same registered inputs and answers.
        for r in registered(src.drive):
            family = r["request"]
            if args.limit is not None and seen[family]>=args.limit:
                continue
            seen[family]+=1
            yield int(r["number"]),json.loads(r["query"]),int(r["messages"]),r["SHA256"],"recorded"
        return
    roles=workload_roles(src.meta)
    candidates=roles.get("clouds") or [i for i,k in enumerate(src.kinds) if k in ("Camera","LiDAR")] or [0]
    sid=candidates[0]
    anchor=next(i for i in reversed(range(len(src.refs))) if src.refs[i].sid==sid)
    begin=src.meta["start"]
    camera=next((c for c in roles.get("cameras",[]) if c!=sid),None)
    for n,family in enumerate(("W1","W2","W3","W4")):
        query_begin=src.refs[anchor].ts if family in ("W3","W4") else begin
        yield n,dict(family=family,sid=sid,begin=query_begin,end=src.meta["end"]+1,anchor=anchor,camera=camera,n=3),None,None,"excerpt"

def targets(src,path,args):
    callbacks = read(ROOT/"results/reference/w2-callbacks.json").get(src.drive)
    for number,q,ref_count,ref_sha,origin in matched_queries(src,args):
        with Reader(path/"default") as rd:
            ids,missing=resolve_query(rd,q)
        if ref_count is not None and len(ids)!=ref_count:
            raise ValueError(f"Recorded target count differs for request {number}")
        yield dict(family=q["family"],number=number,query=q,origin=origin,missing=missing,
                   reference_messages=ref_count, reference_sha256=ref_sha,
                   reference_callbacks=({k:callbacks[k] for k in ("pairs","sha256")}
                                        if origin=="recorded" and q["family"]=="W2" and callbacks else None)),ids
    yield dict(family="first",number=0),[0]
    yield dict(family="whole",number=0),range(len(src.refs))
    fit={r["topic"] for r in rows("q1/topics.csv") if r["recording"]==src.drive and r["cohort"]=="de-rendered"}
    for sid,topic in enumerate(src.names):
        if topic in fit:
            yield dict(family="topic",topic=topic,number=sid),[i for i,r in enumerate(src.refs) if r.sid==sid]

def io_counts():
    with open("/proc/self/io", "rb", buffering=0) as counters:
        data = counters.read(1024)
    fields = dict(line.split(b": ", 1) for line in data.splitlines())
    return int(fields[b"rchar"]), int(fields[b"read_bytes"]), len(data)

def timed(path, arm, indices, truth, cores, stock, spec, source=None):
    start = perf_counter()
    cpu = process_time()
    logical_before, physical_before, snapshot_bytes = io_counts()
    first = None
    delivery_time = None
    ordered = sha256()
    membership = sha256()
    family = spec["family"]
    q = spec.get("query")
    callbacks = None

    def first_arrival(stream):
        nonlocal delivery_time
        stream = iter(stream)
        for item in stream:
            delivery_time = perf_counter() - start
            yield item
            break
        yield from stream

    def accept(i):
        nonlocal first
        digest = truth[i][5]
        ordered.update(digest)
        if q:
            membership.update(i.to_bytes(8, "little"))
            membership.update(digest)
        if first is None:
            first = perf_counter() - start

    with ExitStack() as resources:
        if family == "W2":
            sids = workload_roles(source.meta).get("sync", [])
            callbacks = resources.enter_context(closing(Callbacks(sids, indices[0] if indices else 2**32)))
        if arm in ("default", "max"):
            rd = resources.enter_context(Reader(path, cores))
            selected = resolve_query(rd, q)[0] if q else indices
            if callbacks and callbacks.handle:
                for item in callback_rows(rd, sids, before=q["begin"]):
                    callbacks.feed(*item)
            topic = spec["number"] if family == "topic" else None
            delivery = rd.deliver_checked(selected, long_read=family in ("W2", "whole", "topic"), topic=topic)
            if family == "first":
                delivery = first_arrival(delivery)
            for expected, (row, wire) in zip(indices, delivery, strict=True):
                i = row["i"]
                identity = tuple(row[k] for k in ("sid","ts","pub","seq","n","sha","src","shard","channel"))
                if expected != i or identity != truth[i]:
                    raise ValueError(f"DREAM identity differs at {i}")
                if callbacks:
                    callbacks.feed(i, row["sid"], row["stamp"])
                accept(i)
        else:
            rd = (BestReader(path) if arm == "Best" else
                  resources.enter_context(closing(IndexedMCAP(path/"control.mcap"))))
            if q:
                delivery = ControlQuery(rd, source, cores, stock).query(q, callbacks)
                for expected, (i, m) in zip(indices, delivery, strict=True):
                    identity = (m.sid, m.ts, m.pub, m.seq, len(m.data), sha256(m.data).digest(),
                                m.key, m.shard, m.channel)
                    if i != expected or identity != truth[i]:
                        raise ValueError(f"{arm} registered message differs at {i}")
                    accept(i)
            else:
                observe = first_arrival if family == "first" else None
                stream = (best_wires(rd, indices, truth, observe) if arm == "Best" else
                          mcap_wires(rd, indices, truth, cores, stock, observe))
                for i, wire in stream:
                    accept(i)
        pairs = callbacks.result() if callbacks else None
    result = dict(first_s=first, last_s=perf_counter()-start, cpu_s=process_time()-cpu,
                  delivered_sha256=ordered.hexdigest())
    logical_after, physical_after, _ = io_counts()
    # The kernel includes the first counter snapshot in rchar on the next read.
    result.update(read_B=logical_after-logical_before-snapshot_bytes, physical_read_B=physical_after-physical_before)
    if delivery_time is not None:
        result["first_delivery_s"] = delivery_time
    if q:
        result["request_sha256"] = membership.hexdigest()
        if spec.get("reference_sha256") and result["request_sha256"] != spec["reference_sha256"]:
            raise ValueError(f"{arm} {family} differs from the registered ordinal and wire digest")
    if pairs is not None:
        result["callbacks"] = pairs
        expected = spec.get("reference_callbacks")
        if expected is not None and pairs != expected:
            raise ValueError(f"{arm} W2 callbacks differ from the recorded pairs")
    return result

def measure(src,name,work,args,dest):
    if args.repeats<1 or (args.limit is not None and args.limit<1):
        raise ValueError("Repeats and query limits must be positive")
    if "default" not in args.profiles or "direct-max" in args.profiles:
        raise ValueError("Q2 uses the default catalog to resolve targets and reads the regular archive arms")
    path=args.archives or work
    if args.archives:
        if len(args.recording or [])!=1:
            raise ValueError("--archives applies to one specified recording")
        truth,ordered=oracle(src)
    else:
        built,truth=build_all(src,name,path,args.profiles,args.refit,args.per_topic is None)
        ordered=built["default"]["ordered_sha256"]
    groups=defaultdict(list)
    outfile=dest/(name+"-trials.jsonl.gz")
    with gzip.open(outfile,"wt") as log:
        for spec,indices in targets(src,path,args):
            expected=sha256(b"".join(truth[i][5] for i in indices)).hexdigest()
            wire_bytes=sum(truth[i][4] for i in indices)
            for arm in args.profiles:
                for stock in ((False,True) if arm.startswith("MCAP") else (False,)):
                    label=arm+("-stock" if stock else "")
                    def trial(condition,cores,cpus,resident,rep,cache_started=None):
                        preparation = 0.0 if cache_started is None else perf_counter()-cache_started
                        r=timed(path/arm,arm,indices,truth,cores,stock,spec,src)
                        if r["delivered_sha256"]!=expected:
                            raise ValueError("Matched query delivered a different ordered digest")
                        record=dict(**spec,**r,arm=label,device=args.device,condition=condition,
                                    cache_prepare_s=preparation, cache_pages=None if resident is None else resident["pages"],
                                    resident_pages=None if resident is None else resident["resident"],
                                    cores=cores,cpu_ids=cpus,repeat=rep,messages=len(indices),returned_wire_B=wire_bytes)
                        log.write(json.dumps(record,separators=(",",":"))+"\n")
                        groups[(spec["family"],spec.get("topic",""),label,condition,cores)].append(r)
                    with affinity(args.cores) as cpus:
                        for rep in range(args.repeats):
                            cache_started=perf_counter()
                            state=cache(path/arm,"cold")
                            if state["resident"] != 0:
                                raise OSError(f"{label}: cold trial has {state['resident']} resident pages")
                            trial("cold",args.cores,cpus,state,rep,cache_started)
                            trial("immediate-repeat",args.cores,cpus,None,rep)
                    if spec["family"] in ("topic","whole"):
                        with affinity(1) as cpus:
                            cache_started=perf_counter()
                            state=cache(path/arm,"warm")
                            if state["resident"] != state["pages"]:
                                raise OSError(f"{label}: incomplete preloaded trial")
                            trial("preloaded",1,cpus,state,0,cache_started)
    duration=(src.meta["end"]-src.meta["start"])/1e9
    summary=[]
    for (family,topic,arm,condition,cores),rs in groups.items():
        seconds=median(r["last_s"] for r in rs)
        summary.append(dict(family=family,topic=topic,arm=arm,condition=condition,cores=cores,
            trials=len(rs),last_s_median=seconds,cpu_s_median=median(r["cpu_s"] for r in rs),
            replay_rate=duration/seconds if family in ("topic","whole") else None))
    fastest={}
    for row in summary:
        if row["arm"].startswith("MCAP"):
            key=(row["family"],row["topic"],row["arm"].removesuffix("-stock"),row["condition"],row["cores"])
            if key not in fastest or row["last_s_median"]<fastest[key]["last_s_median"]:
                fastest[key]=row
    return dict(ordered_sha256=ordered,device=args.device,trials=outfile.name,summary=summary,faster_mcap=list(fastest.values()))

if __name__=="__main__":
    execute(__file__,measure,options)
