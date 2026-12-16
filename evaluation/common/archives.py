"""Build physical controls and compare every delivered message with the original."""
from contextlib import closing
from hashlib import sha256
from time import process_time
from dream.build import build
from dream.select import discover
from dream.message import identity
from dream.files import sha
from dream.reader import Reader
from baselines.best_per_topic import best
from baselines.best_per_topic import mixed_originals
from baselines.best_per_topic.prices import price_all
from baselines.mcap.writer import write_zstd3
from baselines.mcap.reader import verify_control
from evaluation.common import RAW,ROOT,read

def oracle(src):
    rows=[]
    order=sha256()
    for i,ref in enumerate(src.refs):
        m=src.message(ref)
        h=sha256(m.data).digest()
        order.update(identity(i,m)+h)
        rows.append((m.sid,m.ts,m.pub,m.seq,len(m.data),h,m.key,m.shard,m.channel))
    return rows,order.hexdigest()

def allocation(total,weights):
    """Largest remainder, with equal remainders assigned in stream order."""
    n=sum(weights)
    if not n:
        if total:
            raise ValueError("Positive charge with zero weight")
        return [0]*len(weights)
    parts=[divmod(total*w,n) for w in weights]
    result=[v for v,_ in parts]
    for i in sorted(range(len(parts)),key=lambda i:(-parts[i][1],i))[:total-sum(result)]:
        result[i]+=1
    return result

def allocation_by_topic(names,stored,total,counts):
    extra=allocation(total-sum(stored),counts)
    return dict(zip(names,[p+s for p,s in zip(stored,extra)],strict=True))

def programs(name,profile):
    path=RAW/"q1/programs"/f"{name}-{profile}.json"
    if not path.exists():
        path=RAW/"q3"/f"{name}-programs.json"
    return read(path) if path.exists() else None

def dream_build(src,name,path,profile,refit=False,shared=None):
    variant="max" if profile=="direct-max" else profile
    recipe=None if refit else programs(name,variant)
    # Some path-test receipts retain a fit with no measured direct-coder decision.
    recorded=recipe if recipe and "direct_formats" in recipe else None
    return build(src,path,variant,fitted=shared or recipe,fitting=profile!="direct-max",deployed=recorded)

def compare_files(path,name,profile):
    receipt=RAW/"correctness"/f"{name}-{profile}.json"
    if not receipt.exists():
        return None
    expected=read(receipt)
    expected=expected.get("files",expected)
    output={}
    for file in sorted(set(expected)|{f.name for f in path.iterdir() if f.is_file()}):
        target=path/file
        actual=dict(bytes=target.stat().st_size,sha256=sha(target)) if target.exists() else None
        output[file]=dict(actual=actual,reference=expected.get(file),match=actual==expected.get(file))
    return output

def build_all(src,name,folder,profiles,refit=False,whole_input=True,winning=None):
    truth,ordered=oracle(src)
    count=[0]*len(src.names)
    for row in truth:
        count[row[0]]+=1
    fit=discover(src) if refit and any(p in ("default","max") for p in profiles) else None
    results={}
    for arm in dict.fromkeys(profiles):
        start=process_time()
        path=folder/arm
        if arm in ("default","max","direct-max"):
            st=dream_build(src,name,path,arm,refit,fit)
            if ordered!=st["ordered_SHA"]:
                raise ValueError("DREAM ordered digest differs from source")
            out={k:st[k] for k in ("bytes","catalog_B","streams","refits","verify_cpu_s","complete_cpu_s","group_prices","threshold_crossings")}
            payload=[st["streams"].get(t,{}).get("payload_B",0) for t in src.names]
            out["topic_B"]=allocation_by_topic(src.names,payload,st["bytes"],count)
            if whole_input and arm!="direct-max":
                out["reference_files"]=compare_files(path,name,arm)
        elif arm=="Best":
            if winning is None:
                src.codec_prices=price_all(src,folder)
            else:
                # Re-encode and validate the winner, never use a recorded byte count as a price.
                from baselines.best_per_topic.prices import measure
                by_topic={sid:[] for sid in range(len(src.names))}
                for i,ref in enumerate(src.refs):
                    by_topic[ref.sid].append((i,ref))
                verified={}
                for sid,topic in enumerate(src.names):
                    mode=winning[topic]
                    trial=measure(src,sid,by_topic[sid],mode,folder)
                    if trial['status']!='verified':
                        raise ValueError((name,topic,mode,trial))
                    verified[str(sid)]={'complete':{mode:trial}}
                src.codec_prices=dict(topics=verified,selection_s=0,selection_cpu_s=0)
            st=best(src,path)
            validate_best(path,truth)
            payload=[st["streams"][t]["stored_B"] for t in src.names]
            out=dict(bytes=st["bytes"],streams=st["streams"],topic_B=allocation_by_topic(src.names,payload,st["bytes"],count),
                     candidates=st["topic_candidates"])
        else:
            path.mkdir()
            file=path/"control.mcap"
            tic=process_time()
            control = write_zstd3(src,file,arm)
            size = control["bytes"]
            encode_cpu=process_time()-tic
            checks = verify_control(file,src.names,[(*r[:5],r[5].hex()) for r in truth])
            payload = [control["native_B"].get(t, 0) for t in src.names]
            out=dict(bytes=size,encode_cpu_s=encode_cpu,chunks=checks["chunks"],multi_topic_chunks=0,
                     topic_B=allocation_by_topic(src.names,payload,size,count),
                     catalog_B=control["catalog_B"], framing_B=control["framing_B"],
                     files={p.name: dict(bytes=p.stat().st_size,sha256=sha(p)) for p in (file,path/"catalog.zst")})
            if whole_input and arm == "MCAP-Zstd3":
                reference = read(ROOT/"results/raw/q1/mcap-zstd3-files.json")
                case = "vehicle" if name == "vehicle" else src.drive
                if case in reference:
                    out["reference_files"] = {f: dict(actual=actual,reference=reference[case][f],
                                                   match=actual == reference[case][f])
                                              for f,actual in out["files"].items()}
        out.update(measured_cpu_s=process_time()-start,ordered_sha256=ordered,verified_messages=len(truth))
        results[arm]=out
    return results,truth

def validate_best(path,truth):
    """Reopen all selected representations, checking the recorded source ordinal once."""
    seen=set()
    for i,sid,row,wire in mixed_originals(path):
        if i in seen or (sid,row[0],row[1],row[5],len(wire),sha256(wire).digest(),*row[2:5])!=truth[i]:
            raise ValueError(f"Best-per-topic message differs at ordinal {i}")
        seen.add(i)
    if len(seen)!=len(truth):
        raise ValueError("Incomplete Best-per-topic coverage")
