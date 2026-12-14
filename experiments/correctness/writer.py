"""Rebuild fixed choices and compare every topic, catalog and ordered source digest."""
import argparse
import os
import tempfile
from collections import Counter
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from data.fetch import fetch
from dream.build import build
from dream.files import sha
from dream.inputs import recording
from dream.message import packed
from experiments.archives import programs
from experiments.common import ROOT, read, write
from experiments.recordings import CASES


def reference(name, arm):
    ref = read(ROOT / "results/verification/writer-references.json")["cases"][f"{name}/{arm}"]
    return ref["stored_files"], ref["ordered_sha256"]


def file_comparison(path, expected):
    names = set(expected) | {p.name for p in path.iterdir() if p.is_file()}
    results = {}
    for name in sorted(names):
        file = path / name
        actual = {"bytes": file.stat().st_size, "sha256": sha(file)} if file.is_file() else None
        results[name] = {"published": expected.get(name), "rebuilt": actual,
                         "match": name in expected and actual == expected[name]}
    return results


def refit_summary(names, recipe, stats):
    active = {int(s): p for s, p in recipe["programs"].items()}
    refits, changes = Counter(), Counter()
    for event in stats["refits"]:
        sid, program = event["sid"], event["p"]
        refits[sid] += 1
        changes[sid] += packed(program) != packed(active[sid])
        active[sid] = program
    return {
        name: {
            "storage_mode": recipe["programs"][str(sid)]["mode"],
            "prefix_threshold": recipe["thresholds"][str(sid)],
            "crossing_seconds": stats["threshold_crossings"].get(str(sid), []),
            "refits": refits[sid], "program_changes": changes[sid],
            "messages": stats["streams"].get(name, {}).get("messages", 0),
        }
        for sid, name in enumerate(names) if str(sid) in recipe["programs"]
    }


def run_arm(source, name, arm, destination):
    expected, ordered = reference(name, arm)
    recipe = programs(name, arm)
    if not recipe or "direct_formats" not in recipe:
        raise ValueError(f"Missing recorded fixed choices for {name}/{arm}")
    # All 22 recorded refit schedules are empty. Fail on an unexpected attempt,
    # before any search can run inside a fixed-choice build.
    with patch("dream.layout.refit_program", side_effect=ValueError("Unexpected refit in fixed-choice build")):
        stats = build(source, destination, arm, deployed=recipe)
    files = file_comparison(destination, expected)
    topics = refit_summary(source.names, recipe, stats)
    passed = stats["ordered_SHA"] == ordered and all(f["match"] for f in files.values())
    return {"recording": name, "arm": arm, "status": "matched" if passed else "mismatched",
            "messages": stats["messages"], "ordered_sha256": stats["ordered_SHA"],
            "published_ordered_sha256": ordered, "files": files, "topics": topics,
            "choices_sha256": sha256(packed(recipe)).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recording", choices=[*CASES.values(), "vehicle"], action="append")
    parser.add_argument("--profiles", nargs="+", choices=["default", "max"], default=["default", "max"])
    parser.add_argument("--data", type=Path, default=Path("local/data"))
    parser.add_argument("--work", type=Path, default=Path("local/work"))
    parser.add_argument("--output", type=Path, required=True, help="directory for one JSON receipt per arm")
    parser.add_argument("--keep", action="store_true", help="retain the output archives in the work directory")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    for name in dict.fromkeys(args.recording or [*CASES.values(), "vehicle"]):
        folder = fetch(name, args.data, os.environ.get("VEHICLE_DATA_URL"))
        with closing(recording(name, folder)) as source:
            for arm in dict.fromkeys(args.profiles):
                dest = args.output / f"{name}-{arm}.json"
                if dest.exists():
                    raise FileExistsError(f"Choose a fresh receipt directory for {dest.name}")
                with tempfile.TemporaryDirectory(dir=args.work, prefix=f"{name}-{arm}-") as tmp:
                    archive = Path(tmp) / "archive" if not args.keep else args.work / name / arm
                    try:
                        outcome = run_arm(source, name, arm, archive)
                    except Exception as err:
                        write(dest, {"recording": name, "arm": arm, "status": "not checkable",
                                     "error": f"{type(err).__name__}: {err}"})
                        raise
                    write(dest, outcome)
                    matched = sum(v["match"] for v in outcome["files"].values())
                    print(name, arm, outcome["status"], f"{matched}/{len(outcome['files'])} files", flush=True)
                    if outcome["status"] != "matched":
                        raise SystemExit(1)


if __name__ == "__main__":
    main()
