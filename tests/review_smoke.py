"""Full two-recording verification with a small set of functional read checks."""
import argparse
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from time import perf_counter

from evaluation.common import RAW, read, rows
from evaluation.common.archives import build_all
from evaluation.q2_reads.delivery import Oracle, read_unit
from evaluation.q2_reads.sources import inventory, source

PROFILES = {"default": "F_B", "max": "S_B", "MCAP-Zstd3": "MCAP_Zstd3_B"}


def check(name, data, work, units):
    inventory(name, data, work)
    path = work / name / "oracle.json"
    oracle = Oracle(name, path)
    src = source(name, data)
    if name == "tum-freiburg3-far":
        src.drive = "Freiburg3-far"  # Match the Q1 case name in evaluation.common.execute.
    try:
        topics = {r["topic"]: r for r in rows("q1/topics.csv") if r["recording"] == src.drive}
        reference = next(r for r in rows("q1/default.csv") if r["recording"] == src.drive)
        digest = read(path)["ordered_sha256"]
        if digest != reference["ordered_sha256"] or set(src.names) != set(topics):
            raise ValueError("Source selection differs")
        with TemporaryDirectory(dir=work) as root:
            root = Path(root)
            for profile, column in PROFILES.items():
                start = perf_counter()
                builds, _ = build_all(src, name, root, [profile])
                elapsed = perf_counter() - start
                built = builds[profile]
                if (built["ordered_sha256"] != digest or
                        built["verified_messages"] != len(oracle.rows)):
                    raise ValueError("Source digest or count differs")
                if profile == "MCAP-Zstd3":
                    expected = read(RAW / "q1/controls" / f"{name}-{profile}.json")
                    if built["files"] != expected["files"]:
                        raise ValueError("MCAP file or catalog hash differs")
                elif not all(v["match"] for v in built["reference_files"].values()):
                    raise ValueError("DREAM archive hash differs")
                charges = {t: int(row[column]) for t, row in topics.items()}
                if built["topic_B"] != charges or built["bytes"] != sum(charges.values()):
                    raise ValueError(("Size differs", charges, built["topic_B"]))
                arm = "DREAM" if profile != "MCAP-Zstd3" else profile
                paths = {"DREAM": root / "default", arm: root / profile}
                replay = dict(pattern="whole", key=name + "/whole", name=name)
                result = read_unit(paths, arm, replay, oracle, verify=True)
                print(name, profile, "whole", result["messages"], "messages",
                      result["tied_positions"], "tie positions", built["bytes"], "B",
                      round(elapsed, 3), "build+verify s", flush=True)
                for topic, row in topics.items():
                    if row["cohort"] == "de-rendered":
                        print(topic, profile, built["topic_B"][topic], "B", flush=True)
                if result["tied_positions"]:
                    raise ValueError("Source order differs in the full replay")
                for unit in units:
                    if unit["name"] != name or unit["pattern"] not in ("W1", "W3"):
                        continue
                    start = perf_counter()
                    delivered = read_unit(paths, arm, unit, oracle, verify=True)
                    if delivered["messages"] != unit["messages"] or delivered["tied_positions"]:
                        raise ValueError("Selective membership or order differs")
                    print(unit["key"], profile, delivered["messages"], "messages",
                          round(1000 * (perf_counter() - start), 2), "ms including SHA-256", flush=True)
    finally:
        src.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    args.work.mkdir(exist_ok=True, parents=True)
    run = Path(mkdtemp(dir=args.work, prefix="verification-"))
    print("Source inventories", run, flush=True)
    with gzip.open(RAW / "q2/design/units.json.gz") as stream:
        plan = json.load(stream)
    selected = []
    for pattern in ("W1", "W3"):
        requests = [u for u in plan if u["name"] == "narrowwide" and u["pattern"] == pattern]
        if len(requests) < 3:
            raise ValueError("Missing registered requests")
        selected.extend(requests[:3])
    for recording in ("tum-freiburg3-far", "narrowwide"):
        check(recording, args.data, run, selected)
