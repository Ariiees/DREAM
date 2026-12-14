"""Compare each delivered original and its recorder-second with source truth."""
import argparse
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from time import perf_counter, process_time

from dream.inputs import recording
from dream.message import NS, frame_id, identity, sensor_clock
from dream.reader import Reader
from experiments.common import read, write
from experiments.correctness.writer import file_comparison, reference
from experiments.recordings import CASES

KEYS = ("sid", "ts", "pub", "src", "shard", "channel", "seq", "n", "stamp", "frame")


def source_truth(src):
    rows, chunks, ordered = [], defaultdict(sha256), sha256()
    for i, ref in enumerate(src.refs):
        m = src.message(ref)
        digest = sha256(m.data).digest()
        ident = identity(i, m)
        keys = (m.sid, m.ts, m.pub, m.key, m.shard, m.channel, m.seq, len(m.data),
                sensor_clock(src, m), frame_id(src, m))
        rows.append((keys, ident, digest))
        chunks[(m.ts-src.meta["start"])//NS].update(ident+digest)
        ordered.update(ident+digest)
    return rows, {sec: h.digest() for sec, h in chunks.items()}, ordered.hexdigest()


def physical_bytes():
    for line in Path("/proc/self/io").read_text().splitlines():
        if line.startswith("read_bytes:"):
            return int(line.split()[1])
    raise RuntimeError("Missing process read counter")


def check(name, archive, folder, cores):
    expected_files, expected_order = reference(name, "default")
    files = file_comparison(archive, expected_files)
    for file, comparison in files.items():
        if not comparison["match"]:
            raise ValueError(f"{name}/{file} differs from the published default archive")
    with closing(recording(name, folder)) as src:
        truth, intervals, source_order = source_truth(src)
        begin, duration = src.meta["start"], (src.meta["end"]-src.meta["start"])/NS
    if source_order != expected_order:
        raise ValueError(f"{name} source ordered digest differs from the published input")
    ordered, chunks = sha256(), defaultdict(sha256)
    first, total, count = None, 0, 0
    disk, cpu, start = physical_bytes(), process_time(), perf_counter()
    with Reader(archive, cores) as reader:
        if reader.db.execute("select count(*) from messages").fetchone()[0] != len(truth):
            raise ValueError(f"{name} catalog and source counts differ")
        for row, wire in reader.deliver_checked(range(len(truth)), long_read=True):
            if first is None:
                first = perf_counter()-start
            keys, ident, digest = truth[count]
            if row["i"] != count or tuple(row[k] for k in KEYS) != keys or row["sha"] != digest:
                raise ValueError(f"{name} original identity or digest differs at ordinal {count}")
            packet = ident+row["sha"]
            chunks[(row["ts"]-begin)//NS].update(packet)
            ordered.update(packet)
            count += 1
            total += len(wire)
        requested = reader.bytes
    wall = perf_counter()-start
    if count != len(truth) or ordered.hexdigest() != source_order or {s:h.digest() for s,h in chunks.items()} != intervals:
        raise ValueError(f"{name} source order, count or recorder-second digest differs")
    result = dict(messages=count, returned_wire_B=total, ordered_sha256=ordered.hexdigest(),
                  source_intervals=len(chunks), first_s=first, wall_s=wall, cpu_s=process_time()-cpu,
                  read_B=requested, physical_read_B=physical_bytes()-disk, rate=duration/wall)
    sizes = {file:item["rebuilt"] for file,item in files.items()}
    return dict(ordered=result, bytes=sum(f["bytes"] for f in sizes.values()), files=sizes)


def collect(reader_directory, writer_directory, destination):
    # Verify every recording before writing the combined results.
    checks, files = {}, {}
    for name in [*CASES.values(), "vehicle"]:
        public = name != "vehicle"
        item = read(reader_directory/f"{name}.json")
        expected_files, order = reference(name, "default")
        r = item["ordered"]
        if item["files"] != expected_files or r["ordered_sha256"] != order:
            raise ValueError(f"{name} default digest differs")
        checks[name] = {k:r[k] for k in ("messages","returned_wire_B","source_intervals","ordered_sha256")}
        if public:
            files[f"{name}-default.json"] = item
        for arm in ("default", "max"):
            writer = read(writer_directory/f"{name}-{arm}.json")
            expected, _ = reference(name, arm)
            rebuilt = {f:v["rebuilt"] for f,v in writer["files"].items()}
            if (writer["status"] != "matched" or rebuilt != expected or writer["ordered_sha256"] != order
                    or writer["messages"] != r["messages"]):
                raise ValueError(f"{name}/{arm} writer and source evidence differ")
            if public and arm == "max":
                files[f"{name}-max.json"] = rebuilt
                files[f"{name}-write.json"] = dict(messages=writer["messages"], arm="archive")
    if sum(checks[n]["messages"] for n in CASES.values()) != 282316 or checks["vehicle"]["messages"] != 149942:
        raise ValueError("Public or vehicle message count differs")
    destination.mkdir(parents=True, exist_ok=False)
    for file, value in files.items():
        write(destination/"correctness"/file, value)
    write(destination/"reader-equivalence.json", checks)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    check_args = sub.add_parser("check")
    check_args.add_argument("--recording", required=True, choices=[*CASES.values(),"vehicle"])
    check_args.add_argument("--archive", type=Path, required=True)
    check_args.add_argument("--data", type=Path, default=Path("local/data"))
    check_args.add_argument("--cores", type=int, default=4)
    check_args.add_argument("--output", type=Path, required=True)
    collect_args = sub.add_parser("collect")
    collect_args.add_argument("--read-receipts", type=Path, required=True)
    collect_args.add_argument("--writer-receipts", type=Path, required=True)
    collect_args.add_argument("--destination", type=Path, required=True)
    args = p.parse_args()
    if args.action == "collect":
        collect(args.read_receipts, args.writer_receipts, args.destination)
        return
    target = args.output/f"{args.recording}.json"
    if target.exists():
        raise FileExistsError(f"Choose a fresh receipt path for {target}")
    item = check(args.recording, args.archive, args.data/args.recording, args.cores)
    write(target, item)
    print(args.recording, item["ordered"]["messages"], item["ordered"]["ordered_sha256"])


if __name__ == "__main__":
    main()
