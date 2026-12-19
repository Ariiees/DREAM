"""§6.3. Reopen every stored scan, verify its active program and emit Figure 8's timeline."""
import csv
import gzip
import json
from collections import Counter
from hashlib import sha256
from statistics import median
import zstandard as zs
from dream.message import packed,NS
from dream.reader import Reader
from evaluation.common.archives import build_all,programs
from evaluation.common import execute,rows

def options(p):
    p.add_argument("--from-receipts",action="store_true",help="check the released totals and scan series without the drive")
    p.add_argument("--scans",type=int,nargs="+",help="measure these zero-based LiDAR scan ordinals only")

def measure(src,name,folder,args,dest):
    if "default" not in args.profiles:
        raise ValueError("Q4 requires the default archive")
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
    reference={int(r["scan"]):r for r in rows("q4/scans.csv.gz")}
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
        r["scans_in_second"]=total[r["recorder_second"]]
        r["fitted_in_second"]=fitted[r["recorder_second"]]
        r["program_changed"]=int(bool(r["scan"]) and r["program_sha256"]!=reference[r["scan"]-1]["program_sha256"])
        if not r.pop("reference_match"):
            raise ValueError(("Scan differs",r["scan"]))
    out=dest/"scans.csv.gz"
    with gzip.open(out,"wt",newline="") as fp:
        writer=csv.DictWriter(fp,fieldnames=list(reference[0]))
        writer.writeheader()
        writer.writerows(scans)
    ctrl=outputs.get("MCAP-Zstd3")
    return dict(scans=len(scans),source_drive_messages=src.bag.count,scan_only=bool(args.scans),timeline=out.name,
        scan_medians={k:median(r[k] for r in scans) for k in ("original_B","F_record_B","Zstd3_alone_B","correction_B")},
        reference_scan_matches=len(scans),active_programs=len({r["program_sha256"] for r in scans}),
        refits=len(refits),ordered_sha256=result["ordered_sha256"],bytes={k:v["bytes"] for k,v in outputs.items()},
        storage_ratio=result["bytes"]/ctrl["bytes"] if ctrl else None,
        lidar_ratio=result["topic_B"][src.names[sid]]/ctrl["topic_B"][src.names[sid]] if ctrl else None)

def reduce_receipts(dest,args):
    from evaluation.common import RAW,read,write
    if args.refit or args.scans or args.per_topic or args.keep:
        raise ValueError("The published tables cover the complete drive")
    root=RAW/"q4"
    for line in (root/"checksums.sha256").read_text().splitlines():
        expected,path=line.split("  ",1)
        if sha256((root/path).read_bytes()).hexdigest()!=expected:
            raise ValueError(f"Vehicle evidence differs for {path}")
    detail=list(rows("q4/drive.csv"))
    total=detail.pop()
    for key in ("messages","original_B","F_B","S_B","Best_B","MCAP_B","exact_messages"):
        if sum(int(r[key]) for r in detail)!=int(total[key]):
            raise ValueError(key)
    scans=list(rows("q4/scans.csv.gz"))
    lidar=next(r for r in detail if r["F_fitted_scans"])
    if ([int(r["scan"]) for r in scans]!=list(range(int(lidar["messages"]))) or
        sum(int(r["original_B"]) for r in scans)!=int(lidar["original_B"]) or
        sum(int(r["refit"]) for r in scans)!=int(lidar["F_refits"]) or
        sum(int(r["fitted"]) for r in scans)!=int(lidar["F_fitted_scans"]) or
        int(total["exact_messages"])!=int(total["messages"])):
        raise ValueError("Drive trace differs")
    from .aggregates import decisions, summary, timeline
    from evaluation.common import ROOT
    seconds = timeline(scans)
    report = summary(scans, seconds, detail)
    report.update(scans=len(scans), refits=int(lidar["F_refits"]), messages=int(total["messages"]),
                  duration_s=float(total["duration_s"]), ordered_sha256=total["ordered_sha256"])
    for name, records in (("fig8-correction.csv", seconds), ("table7.csv", list(decisions(detail)))):
        with (ROOT / "results/derived" / name).open(newline="") as f:
            published = list(csv.DictReader(f))
        if name == "table7.csv":
            published = published[2:]  # The first two rows are the independent Hesai and Livox recordings.
        if published != [{k: str(v) for k, v in r.items()} for r in records]:
            raise ValueError("Drive rows differ in " + name)
        with (dest / name).open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    prov=read(dest/"provenance.json")
    prov["input_sha256"]={f:sha256((root/f).read_bytes()).hexdigest() for f in ("drive.csv","scans.csv.gz")}
    write(dest/"provenance.json",prov)
    write(dest/"summary.json",report)
    print("Published receipts verified",report)


if __name__=="__main__":
    execute(__file__,measure,options,reduce_receipts=reduce_receipts)
