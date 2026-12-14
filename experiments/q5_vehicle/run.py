"""§6.6. Reopen every stored scan, verify its active program and emit Figure 8's timeline."""
import csv
import gzip
import json
from collections import Counter
from hashlib import sha256
from statistics import median
import zstandard as zs
from dream.message import packed,NS
from dream.reader import Reader
from experiments.archives import build_all,programs
from experiments.common import execute,rows

def options(p):
    p.add_argument("--scans",type=int,nargs="+",help="measure these zero-based LiDAR scan ordinals only")

def measure(src,name,folder,args,dest):
    if "default" not in args.profiles:
        raise ValueError("Q5 requires the default archive")
    sid=src.names.index("/lidar_points")
    timeline=[(i,r) for i,r in enumerate(src.refs) if r.sid==sid]
    scan_index={(r.shard,r.key):(k,i) for k,(i,r) in enumerate(timeline)}
    if args.scans:
        if args.per_topic is not None or not all(0<=k<len(timeline) for k in args.scans):
            raise ValueError("Select valid scan ordinals from the full drive")
        src.refs=[timeline[k][1] for k in sorted(set(args.scans))]
    outputs,_=build_all(src,name,folder,args.profiles,args.refit,whole_input=False)
    result=outputs["default"]
    refits={v["i"]:v["p"] for v in result["refits"] if v["sid"]==sid}
    active=programs(name,"default")["programs"][str(sid)] if not args.refit else None
    reference={int(r["scan"]):r for r in rows("q5/scans.csv.gz")}
    scans=[]
    with Reader(folder/"default") as rd:
        if active is None:
            active=json.loads(rd.db.execute("select program from programs where sid=? order by id limit 1",(sid,)).fetchone()[0])
        query="""select m.i,m.ts,m.sha,m.src,m.shard,m.n,p.program,r.mode,r.off,r.bytes,r.sizes
                 from messages m join programs p on p.id=m.pid join records r on r.id=m.rec
                 where m.sid=? order by m.i"""
        for m in rd.db.execute(query,(sid,)):
            i=m["i"]
            if i in refits:
                active=refits[i]
            scan,ordinal=scan_index[m["shard"],m["src"]]
            wire=rd.original(i)
            h=sha256(wire).hexdigest()
            if wire!=src.message(src.refs[i]).data:
                raise ValueError(f"Stored scan {scan} differs from recording")
            sizes=json.loads(m["sizes"])
            fitted=m["mode"] in ("scan","projection","renderer")
            corr=sum(g[-1] for g in sizes if g) if fitted else 0
            recorded=reference[scan]
            fields=dict(original_B=len(wire),F_record_B=m["bytes"],Zstd3_alone_B=len(zs.compress(wire,3)),
                        correction_B=corr,wire_sha256=h,stored_program_sha256=sha256(m["program"]).hexdigest())
            program_sha=sha256(packed(active)).hexdigest()
            if fitted and fields["stored_program_sha256"]!=program_sha:
                raise ValueError(f"Catalog program differs from the active fit at scan {scan}")
            scans.append(dict(scan=scan,ordinal=ordinal,recorder_ns=m["ts"],elapsed_s=(m["ts"]-src.meta["start"])/NS,
                        recorder_second=(m["ts"]-src.meta["start"])//NS,fitted=int(fitted),refit=int(i in refits),
                        mode=m["mode"],program_sha256=program_sha,record_offset_B=m["off"],
                        reference_match=all(str(val)==recorded[k] for k,val in fields.items()),**fields))
    total=Counter(r["recorder_second"] for r in scans)
    fitted=Counter(r["recorder_second"] for r in scans if r["fitted"])
    for r in scans:
        r["fitted_share"]=fitted[r["recorder_second"]]/total[r["recorder_second"]]
    out=dest/"scans.csv.gz"
    with gzip.open(out,"wt",newline="") as fp:
        writer=csv.DictWriter(fp,fieldnames=list(scans[0]))
        writer.writeheader()
        writer.writerows(scans)
    ctrl=outputs.get("MCAP-Zstd3")
    return dict(scans=len(scans),source_drive_messages=src.bag.count,scan_only=bool(args.scans),timeline=out.name,
        scan_medians={k:median(r[k] for r in scans) for k in ("original_B","F_record_B","Zstd3_alone_B","correction_B")},
        reference_scan_matches=sum(r["reference_match"] for r in scans),active_programs=len({r["program_sha256"] for r in scans}),
        refits=len(refits),ordered_sha256=result["ordered_sha256"],bytes={k:v["bytes"] for k,v in outputs.items()},
        storage_ratio=result["bytes"]/ctrl["bytes"] if ctrl else None,
        lidar_ratio=result["topic_B"][src.names[sid]]/ctrl["topic_B"][src.names[sid]] if ctrl else None)

if __name__=="__main__":
    execute(__file__,measure,options)
