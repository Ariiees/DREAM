"""Run the committed orders or verify their outputs without starting a clock."""
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
import gzip
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile

from data.fetch import fetch
from dream.files import sha
from evaluation.common import RAW, cli, finish, read, start_run, write
from evaluation.common.archives import build_all
from . import block
from .audit import reduce_trace
from .delivery import READERS, Oracle, read_unit
from .sources import inventory, source

EVIDENCE = RAW / "q2"
PATTERNS = ("W1", "W2", "W3", "W4", "first")


def options(parser):
    parser.add_argument("--device", choices=("HDD", "NVMe"))
    parser.add_argument("--archives", type=Path, help="device root with <id>/<reader> inputs")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", action="store_true", help="build missing inputs without timing")
    mode.add_argument("--verify", action="store_true", help="untimed correctness (default)")
    mode.add_argument("--measure", action="store_true", help="run only on a dedicated prepared device")
    mode.add_argument("--trace", action="store_true", help="untimed syscall pass")
    mode.add_argument("--dry", action="store_true", help="validate schedule and source coverage")


def prepare_inputs(args, plan, root, name):
    fetch(name, args.data)
    inventory(name, args.data, plan/"source")
    oracle = read(plan/"source"/name/"oracle.json")
    reference = read(RAW/"correctness/gates"/(name+"-default.json"))
    if oracle["ordered_sha256"] != reference["ordered_sha256"]:
        raise ValueError(f"Source selection differs for {name}")
    dest = root/name
    if not dest.exists():
        if not args.prepare and (args.measure or args.trace or args.archives):
            raise ValueError("Build and verify the archive roots with --prepare first")
        src = source(name, args.data)
        try:
            dest.mkdir(parents=True)
            build_all(src, name, dest, ["default", *READERS[1:]])
            (dest/"default").rename(dest/"DREAM")
        finally:
            src.close()
    placement = read(EVIDENCE/"placement/sn810-placement.json")["files"]
    count = 0
    for item in placement:
        if item["file"].split("/")[0] != name:
            continue
        path = root/item["file"]
        if path.stat().st_size != item["size"] or sha(path) != item["sha256"]:
            raise ValueError(f"Input identity differs for {item['file']}")
        count += 1
    if not count:
        raise ValueError(f"No placement for {name}")
    print(name, len(oracle["rows"]), "source messages and", count, "archive files match", flush=True)


def design(names, plan):
    def unpack(stem):
        return json.loads(gzip.decompress((EVIDENCE/"design"/(stem+".json.gz")).read_bytes()))
    units = [u for u in unpack("units") if u["name"] in names]
    keys = {u["key"] for u in units}
    order = {k:[row for row in v if row[0] in keys] for k,v in unpack("schedule").items()}
    if not keys or any(len(order[k]) != 4*len(keys) for k in ("HDD","NVMe")):
        raise ValueError("Incomplete design")
    write(plan/"units.json", units)
    write(plan/"schedule.json", order)
    return units, order


def verify(names, root, plan, units, out, trace):
    runs = []
    for name in names:
        truth = Oracle(name,plan/"source"/name/"oracle.json")
        paths = {arm:root/name/arm for arm in READERS}
        for arm in READERS:
            tag = "trace" if trace else "sha"
            sub = Path(tag)/name/arm
            d = out/"audits"/sub
            d.mkdir(parents=True)
            if trace:
                cmd = ["strace","-f","-qq","-y","-s","4096","-e","trace=openat,read,pread64,lseek",
                       "-o",str(d/"syscalls"),sys.executable,"-m","evaluation.q2_reads.audit",
                       str(d),"--name",name,"--arm",arm,"--plan",str(plan),"--archive",str(root),"--trace"]
                subprocess.run(cmd,check=True)
                reduce_trace(d,root)
                rows = read(d/"deliveries.json")
            else:
                deliveries = [read_unit(paths,arm,u,truth,verify=True) for u in units if u["name"]==name]
                rows = [r for r in deliveries if r["pattern"] in PATTERNS]
                write(d/"deliveries.json",rows)
                write(d/"replays.json",[r for r in deliveries if r["pattern"] not in PATTERNS])
                print(name,arm,[(r["pattern"],r["messages"]) for r in deliveries
                                if r["pattern"] in ("first","topic","whole")],"SHA-256 exact")
            if rows != read(EVIDENCE/"audits/sha"/name/arm/"deliveries.json"):
                raise ValueError(f"Digest, order or callback discrepancy for {name} {arm}")
            entry = {"path":sub.as_posix(),"trace":trace,"deliveries.json":sha(d/"deliveries.json")}
            if trace:
                entry["summary.json"]=sha(d/"summary.json")
            runs.append(entry)
    write(out/"audits/complete.json",dict(runs=runs))


def measure(plan, root, out, args, schedule):
    from evaluation.common.host import snapshot
    labels = (["pilot","HDD","HDD-agreement"] if args.device=="HDD" else
              ["NVMe","NVMe-agreement","memory"])
    if not args.dry and (root.stat().st_dev == out.stat().st_dev or version("mcap")!="1.3.1"):
        raise ValueError("Use separate output storage and mcap 1.3.1")
    used, attempts = [], []
    while labels:
        label = labels.pop(0)
        if not schedule[label]:
            continue
        size = 192 if args.device=="HDD" else 0
        folder = f"{len(attempts):02}-{label}"
        target = out/"timed"/folder
        target.mkdir(parents=True)
        before = snapshot(root)
        if not args.dry and before["written_sectors"] is None:
            raise ValueError("Use a mounted block device with readable sysfs counters")
        write(target/"conditions.json",before)
        block.execute(plan,root,target,label,size,dry=args.dry)
        after = snapshot(root)
        write(target/"exit.json",{"after":after})
        done = read(target/"done.json")
        raw = (target/"trials.jsonl").read_bytes()
        rows = [json.loads(line) for line in raw.splitlines()]
        if len(rows)!=len(schedule[label]) or done["sha256"]!=sha256(raw).hexdigest():
            raise ValueError("Incomplete block")
        (target/"trials.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
        flagged = before["boot"]!=after["boot"] or before["governor"]!=after["governor"]
        if not args.dry and args.device=="NVMe":
            flagged |= after["written_sectors"] != before["written_sectors"]
        entry = dict(done,folder=folder,label=label,size=size,flagged=flagged)
        if label=="pilot" and not args.dry:
            groups=defaultdict(dict)
            for r in rows:
                groups[r["arm"],r["key"]][r["repeat"]]=r["t_last"]
            ratios={arm:median(v[2]/v[1] for (a,_),v in groups.items() if arm==a)
                    for arm in {a for a,_ in groups}}
            entry["ratios"]=ratios
            if any(not .85<=v<=1.15 for v in ratios.values()):
                raise ValueError(f"Purge pilot failed {ratios}")
        attempts.append(entry)
        if flagged:
            if sum(x["label"]==label for x in attempts)>1:
                raise ValueError("Repeated host interference, inspect receipts")
            labels.append(label)
        else:
            used.append(entry)
        write(out/"timed/complete.json",dict(dry=args.dry,attempts=attempts,used=used))


def main():
    cfg,args = cli(__file__,options)
    if args.keep or args.per_topic:
        raise ValueError("Use complete source recordings and --archives for placement")
    if (args.measure or args.dry) and not args.device:
        raise ValueError("Choose HDD or NVMe")
    if (args.measure or args.trace or args.prepare) and not args.archives:
        raise ValueError("Choose a dedicated --archives root")
    names = list(dict.fromkeys(args.recording or cfg["recordings"]))
    out = start_run(cfg,args)
    with tempfile.TemporaryDirectory(dir=args.work) as folder:
        plan = Path(folder)/"plan"
        root = args.archives or Path(folder)/"archives"
        units,schedule = design(names,plan)
        for name in names:
            prepare_inputs(args,plan,root,name)
        if args.measure or args.dry:
            measure(plan,root,out,args,schedule)
        elif not args.prepare:
            verify(names,root,plan,units,out,args.trace)
    finish(out)


if __name__=="__main__":
    main()
