"""Measure warm CPU time or cold HDD throughput for one Q2 topic."""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from statistics import median
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from dream.files import sha
from environment.residency import cache_files, file_pages
from experiments.common import rows, write
from experiments.correctness.writer import reference
from experiments.q2_reads.run import affinity, timed
from experiments.recordings import CASES


def residency(files):
    state = {}
    for p in files:
        with p.open("rb") as f:
            state[p.name] = file_pages(f.fileno())
    return dict(files=state, pages=sum(n for n,_ in state.values()), resident=sum(r for _,r in state.values()))


def load_request(case, topic, archive):
    row = next(r for r in rows("q2/topic-replay.csv")
               if (r["recording"],r["topic"],r["device"],r["arm"]) == (case,topic,"HDD","DREAM"))
    expected, _ = reference(CASES[case], "default")
    catalog = archive/"catalog.sqlite"
    if sha(catalog) != expected["catalog.sqlite"]["sha256"]:
        raise ValueError("The catalog differs from the default archive")
    import json
    import zstandard as zs
    with closing(sqlite3.connect(catalog.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
        meta = json.loads(zs.decompress(db.execute("select data from meta").fetchone()[0]))
        sid = meta["topics"].index(topic)
        truth = {i:tuple(v) for i,*v in db.execute(
            "select i,sid,ts,pub,seq,n,sha,src,shard,channel from messages where sid=? order by i", (sid,))}
    ordered = sha256(b"".join(v[5] for v in truth.values())).hexdigest()
    data_file = archive/f"{sid}.bin"
    if (len(truth) != int(row["messages"]) or sum(x[4] for x in truth.values()) != int(row["returned_wire_B"])
            or ordered != row["ordered_sha256"] or sha(data_file) != expected[data_file.name]["sha256"]):
        raise ValueError("Full-topic source order, hash, count or stored bytes differ")
    return sid, truth, row


def run(check, case, topic, archive, control=None):
    sid, truth, reference_row = load_request(case, topic, archive)
    spec = dict(family="topic", number=sid)
    targets = list(truth)
    duration = float(reference_row["recorded_s"])
    wire_bytes = int(reference_row["returned_wire_B"])
    result = dict(check=check, recording=case, topic=topic, recorded_s=duration, returned_wire_B=wire_bytes,
                  messages=len(targets), ordered_sha256=reference_row["ordered_sha256"], trials={})
    if check == "H":
        if control is None or control.stat().st_dev != archive.stat().st_dev:
            raise ValueError("The HDD check requires DREAM and MCAP on the same HDD")
        if (case,topic) != ("CitrusFarm","/zed2i/zed_node/confidence/confidence_map"):
            raise ValueError("The HDD check uses the full CitrusFarm confidence topic")
    count = 1 if check=="P" else 4
    for arm in (("default",) if check=="P" else ("default","MCAP-Zstd3-stock")):
        dream = arm=="default"
        path = archive if dream else control
        files = [path/"catalog.sqlite",path/f"{sid}.bin"] if dream else sorted(p for p in path.iterdir() if p.is_file())
        samples = []
        for _ in range(5 if check == "P" else 1):
            with affinity(count) as cpus:
                before = cache_files(files, "warm" if check == "P" else "cold")
                if before["resident"] != (before["pages"] if check == "P" else 0):
                    raise OSError(f"{case}/{arm}: incomplete cache preparation")
                # The published preloaded replay opens its reader in a fresh child on CPU 0.
                with ProcessPoolExecutor(1, mp_context=get_context("fork")) as worker:
                    trial = worker.submit(timed, path, arm, targets, truth, count, not dream, spec).result()
                after = residency(files)
            if trial["delivered_sha256"] != result["ordered_sha256"]:
                raise ValueError("Delivered topic digest differs from the source")
            if check == "P" and (trial["physical_read_B"] or after["resident"] != after["pages"]):
                raise OSError("The warm replay did not remain fully resident")
            samples.append(dict(**trial, cpu_ids=cpus, page_cache_before=before, page_cache_after=after,
                physical_MB_s=trial["physical_read_B"]/1e6/trial["last_s"], returned_MB_s=wire_bytes/1e6/trial["last_s"],
                cpu_s_per_recorded_s=trial["cpu_s"]/duration, device=os.stat(path).st_dev))
        result["trials"][arm] = samples
    if check == "P":
        published = next(float(r["F_total_cpu_s_per_recorded_s"]) for r in rows("q2/cpu.csv")
                         if (r["recording"], r["topic"]) == (case, topic))
        values = [trial["cpu_s_per_recorded_s"] for trial in result["trials"]["default"]]
        middle = median(values)
        spread = max(values) - min(values)
        allowance = max(0.05 * published, spread)
        result.update(published_cpu_s_per_recorded_s=published, median_cpu_s_per_recorded_s=middle,
                      min_cpu_s_per_recorded_s=min(values), max_cpu_s_per_recorded_s=max(values),
                      spread_cpu_s_per_recorded_s=spread, allowance_cpu_s_per_recorded_s=allowance,
                      ratio=middle/published, status="matched" if middle <= published + allowance else "slower")
    return result


def main(measure=run):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("check",choices=["P","H"])
    p.add_argument("--recording",choices=CASES.values(),required=True)
    p.add_argument("--topic",required=True)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--control",type=Path)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    case=next(c for c,n in CASES.items() if n==args.recording)
    result=measure(args.check,case,args.topic,args.archive,args.control)
    write(args.output,result)
    if result.get("status")=="slower":
        raise SystemExit(f"{case} {args.topic} exceeds the one-core CPU tolerance")
    print(case,args.topic,args.output)


if __name__=="__main__":
    main()
