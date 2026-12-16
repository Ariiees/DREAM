"""§6.4. Measure admission costs and count pre-correction words on the source arrays."""
from collections import Counter
from hashlib import sha256
from dream import program
from dream.certify import INPUT_ERRORS
from dream.message import info_for,packed
from dream.select import discover
from evaluation.common.archives import dream_build,programs
from evaluation.common import RAW,execute,read,rows
from evaluation.q3_sensors.prediction import predicted,bit_counts

def census(src,sid,p):
    if not p or p.get("direct") or p["family"] in ("permutation","zstd") or (p["family"]=="packed" and "model" not in p):
        return dict(computation="direct",X=1,Y=None)
    deps=set(program.dependencies(p))
    context={}
    counts=Counter()
    failures=Counter()
    digest=sha256()
    for ref in src.refs:
        if ref.sid!=sid and ref.sid not in deps:
            continue
        msg=src.message(ref)
        info=info_for(src,msg)
        body=msg.data[info["off"]:info["off"]+info["n"]] if info else msg.data
        if ref.sid in deps:
            context[ref.sid]=body
        if ref.sid!=sid:
            continue
        digest.update(sha256(msg.data).digest())
        counts["messages"]+=1
        try:
            pred,state,*_=predicted(p,body,context)
            hits,n,bits=bit_counts(p,info,body,pred)
        except INPUT_ERRORS as exc:
            failures[type(exc).__name__]+=1
            continue
        counts.update(predicted_messages=1,exact_words=hits,modeled_words=n,output_bits=bits,state_bits=state)
    params=8*len(packed(p)) if p["family"] in ("projection","range_geometry") else 0
    den=counts["state_bits"]+params
    return dict(computation=p["family"],X=counts["output_bits"]/den if den and counts["modeled_words"] else None,
                Y=counts["exact_words"]/counts["modeled_words"] if counts["modeled_words"] else None,
                program_bits=params,counts=dict(counts),failed_predictions=dict(failures),wire_sha256=digest.hexdigest())

def measure(src,name,folder,args,dest):
    if args.profiles!=["max"]:
        raise ValueError("Q3 compares the Max fitted and direct group prices")
    recipe=discover(src) if args.refit else programs(name,"max")
    if recipe is None:
        raise ValueError(f"No reference decision for {name}. Use --refit for discovery.")
    built=dream_build(src,name,folder/"max","max",args.refit,recipe)
    selected={int(k):v for k,v in recipe["programs"].items()}
    topics={}
    for r in rows("q3/axes.csv"):
        if r["recording"]!=src.drive:
            continue
        sid=src.names.index(r["topic"])
        p=selected.get(sid,{}).get("program")
        v=census(src,sid,p)
        prices=built["group_prices"].get(r["topic"],{})
        if v["computation"]=="direct" and not prices.get("priced_groups"):
            decision="direct"
        elif prices.get("priced_groups"):
            decision="fitted" if prices["guarded_B"]<prices["direct_B"] else "direct"
        else:
            decision="unpriced"
        reference={k:r[k] for k in ("X_lower","X_upper","production_Y","fitted_B","direct_B","internal_outcome","p1_score")}
        topics[r["topic"]]=dict(**v,prices=prices,decision=decision,reference=reference)
    return dict(topics=topics,archive_B=built["bytes"],ordered_sha256=built["ordered_SHA"],refits=built["refits"])

def assessment(outputs):
    scores=Counter()
    for r in rows("q3/axes.csv"):
        if r["p1_score"]=="excluded":
            scores["excluded"]+=1
            continue
        lo,hi=float(r["X_lower"]),float(r["X_upper"]) if r["X_upper"] else None
        cue="fitted" if lo>1 else "direct" if hi is not None and hi<=1 else None
        if cue is None:
            raise ValueError(f"Unresolved published interval for {r['topic']}")
        result="hit" if r["internal_outcome"]==cue else "miss"
        if result!=r["p1_score"]:
            raise ValueError(f"Retrospective outcome differs for {r['topic']}")
        scores[result]+=1
    scores.update(read(RAW/"q3/other-counts.json"))
    return dict(recorded_retrospective=dict(scores),assessed=sum(scores.values()),decidable=scores["hit"]+scores["miss"],
                measured={k:{t:v["decision"] for t,v in r["topics"].items()} for k,r in outputs.items()})

if __name__=="__main__":
    execute(__file__,measure,aggregate=assessment)
