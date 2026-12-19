"""Read the actual LaTeX counters, including aliases, from the final pass."""
import argparse
import json
import re
from pathlib import Path

from snapshot import INDEX, PAPER, digest, verify

PIN = PAPER / "numbering.json"


def counters(aux):
    pairs = re.findall(r"^\\newlabel\{((?:fig|tab|eq|alg|sec):[^}]+)\}\{\{([\d.]+)\}",
                       aux.read_text(), re.M)
    if not pairs or len(dict(pairs)) != len(pairs):
        raise ValueError("Missing or duplicate labels")
    return {"source": "latexmk main.tex → main.aux", "manifest_sha256": digest(INDEX),
            "labels": dict(pairs)}


def pinned():
    result = json.loads(PIN.read_text())
    if result["manifest_sha256"] != digest(INDEX):
        raise ValueError("Compile the snapshot and refresh numbering.json")
    return result["labels"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aux", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    verify()
    current = counters(args.aux)
    if args.write:
        PIN.write_text(json.dumps(current, indent=2) + "\n")
    if pinned() != current["labels"]:
        raise ValueError("Typeset labels differ from paper/numbering.json")
    print(len(pinned()), "label numbers verified against main.aux")
