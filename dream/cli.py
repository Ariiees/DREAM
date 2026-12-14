"""Build, read or verify a DREAM archive using v17's selected recording and clocks."""
import argparse
import json
from pathlib import Path
from data.fetch import manifest
from dream.inputs import recording
from dream.build import build
from dream.verify import verify
from dream.reader import Reader


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command",required=True)
    b = subs.add_parser("build")
    b.add_argument("dataset", choices=manifest())
    b.add_argument("input", type=Path)
    b.add_argument("archive", type=Path)
    b.add_argument("--profile", choices=["default","max"], default="default")
    b.add_argument("--per-topic",type=int, help="first N records per topic, for a smoke excerpt")
    b.add_argument("--paper-programs",action="store_true", help="materialize the recorded fit and coder decisions")
    b.add_argument("--no-fitting",action="store_true")
    r = subs.add_parser("read")
    r.add_argument("archive",type=Path)
    r.add_argument("family",choices=("W1","W2","W3","W4"))
    r.add_argument("--cores", type=int, default=4, help="number of decode workers")
    r.add_argument("--topic",type=int)
    r.add_argument("--begin",type=int)
    r.add_argument("--end",type=int)
    r.add_argument("--anchor",type=int)
    r.add_argument("--camera",type=int)
    r.add_argument("--history",type=int,default=5)
    r.add_argument("--output",type=Path,help="new folder for delivered messages in source order")
    v = subs.add_parser("verify")
    v.add_argument("archive",type=Path)
    v.add_argument("--dataset",choices=manifest())
    v.add_argument("--input",type=Path)
    v.add_argument("--per-topic",type=int)
    a = parser.parse_args()
    if a.command == "read":
        with Reader(a.archive, a.cores) as rd:
            if a.family == "W1" and (a.topic is None or a.begin is None or a.end is None):
                parser.error("W1 needs --topic, --begin and --end")
            if a.family == "W2" and a.begin is None:
                parser.error("W2 needs --begin")
            if a.family in ("W3","W4") and a.anchor is None:
                parser.error("W3 and W4 need --anchor")
            indices, missing = rd.resolve(a.family, sid=a.topic, begin=a.begin, end=a.end,
                                          anchor=a.anchor,history=a.history,camera=a.camera)
            if a.output:
                a.output.mkdir(parents=True,exist_ok=False)
            import hashlib
            digest = hashlib.sha256()
            for row,wire in rd.deliver_checked(indices,long_read=a.family=="W2"):
                i=row["i"]
                digest.update(row["sha"])
                if a.output:
                    (a.output / f"{i:012d}.bin").write_bytes(wire)
            result = dict(messages=len(indices),missing_support=missing,ordered_payload_sha256=digest.hexdigest())
    else:
        if a.command == "verify" and bool(a.dataset) != bool(a.input):
            parser.error("Supply --dataset and --input together for source verification")
        src = recording(a.dataset,a.input,per_topic=a.per_topic) if a.dataset else None
        try:
            if a.command == "build":
                deployed = None
                if a.paper_programs:
                    path = Path(__file__).resolve().parents[1] / "results/raw/q1/programs" / f"{a.dataset}-{a.profile}.json"
                    deployed = json.loads(path.read_text())
                result = build(src,a.archive,a.profile,fitting=not a.no_fitting,deployed=deployed)
            else:
                result = verify(src,a.archive)
        finally:
            if src is not None: src.close()
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
