"""Build physical controls and compare every delivered message with the original."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
from time import process_time
from dream.build import build
from dream.select import discover
from dream.message import identity
from dream.files import sha
from dream.reader import Reader
from baselines.best_per_topic import best
from baselines.best_reader import BestReader
from baselines.prices import price_all
from baselines.mcap_writer import write as write_mcap, write_zstd3
from baselines.mcap_reader_parallel import IndexedMCAP
from experiments.common import RAW,ROOT,read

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

def build_all(src,name,folder,profiles,refit=False,whole_input=True):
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
            src.codec_prices=price_all(src,folder)
            st=best(src,path)
            validate_best(BestReader(path),range(len(truth)),truth)
            payload=[st["streams"][t]["stored_B"] for t in src.names]
            out=dict(bytes=st["bytes"],streams=st["streams"],topic_B=allocation_by_topic(src.names,payload,st["bytes"],count),
                     candidates=st["topic_candidates"])
        else:
            path.mkdir()
            file=path/"control.mcap"
            tic=process_time()
            control = write_zstd3(src,file) if arm == "MCAP-Zstd3" else None
            size = control["bytes"] if control is not None else write_mcap(src,file,arm)
            encode_cpu=process_time()-tic
            with closing(IndexedMCAP(file)) as rd:
                for stock in (True,False):
                    for _ in mcap_wires(rd,range(len(truth)),truth,1,stock):
                        pass
                payload=[0]*len(src.names)
                mixed=0
                if control is not None:
                    payload = [control["native_B"].get(t, 0) for t in src.names]
                else:
                    for _,length,ids in rd.chunks:
                        weights=Counter()
                        for i in ids:
                            weights[truth[i][0]]+=truth[i][4]+31
                        mixed+=len(weights)>1
                        for sid,charge in zip(weights,allocation(length,list(weights.values()))):
                            payload[sid]+=charge
                out=dict(bytes=size,encode_cpu_s=encode_cpu,chunks=len(rd.chunks),multi_topic_chunks=mixed,
                         topic_B=allocation_by_topic(src.names,payload,size,count))
                if control is not None:
                    out.update(catalog_B=control["catalog_B"], framing_B=control["framing_B"],
                               files={p.name: dict(bytes=p.stat().st_size,sha256=sha(p)) for p in (file,path/"catalog.zst")})
                    if whole_input:
                        reference = read(ROOT/"results/reference/mcap-zstd3-files.json")
                        case = "vehicle" if name == "vehicle" else src.drive
                        if case in reference:
                            out["reference_files"] = {f: dict(actual=actual,reference=reference[case][f],
                                                             match=actual == reference[case][f])
                                                      for f,actual in out["files"].items()}

        out.update(measured_cpu_s=process_time()-start,ordered_sha256=ordered,verified_messages=len(truth))
        results[arm]=out
    return results,truth

def mcap_wires(reader,indices,truth,workers,stock,observe=None):
    records=reader.records(indices,workers,stock)
    if observe is not None:
        records=observe(records)
    for expected,(i,m) in zip(indices,records,strict=True):
        sid,ts,pub,seq,n,h,*_=truth[i]
        if i!=expected or (m.channel_id,m.log_time,m.publish_time,m.sequence,len(m.data))!=(sid+1,ts,pub,seq,n) or sha256(m.data).digest()!=h:
            raise ValueError(f"MCAP message differs at ordinal {i}")
        yield i,m.data

def best_wires(reader,indices,truth,observe=None):
    records=reader.deliver(indices)
    if observe is not None:
        records=observe(records)
    for expected,(i,sid,row,wire) in zip(indices,records,strict=True):
        value=truth[i]
        if i!=expected or (sid,row[1],row[2],row[6],len(wire),sha256(wire).digest(),*row[3:6])!=value:
            raise ValueError(f"Best-per-topic message differs at ordinal {i}")
        yield i,wire

def validate_best(reader,indices,truth):
    for _ in best_wires(reader,indices,truth):
        pass
