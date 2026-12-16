"""Analyze the complete device and audit folders of one reviewer run."""
import argparse
import json
from pathlib import Path
import tempfile
from read_analysis import analyze, load


def combine(paths,dest,key):
    dest.mkdir()
    result={key:[]}
    for path in paths:
        summary=load(path/"complete.json")
        if summary.get("dry"):raise ValueError("No observations in a dry run")
        for row in summary[key]:
            entry=row["folder" if key=="used" else "path"]
            link=dest/entry
            link.parent.mkdir(parents=True,exist_ok=True)
            link.symlink_to((path/entry).resolve(),target_is_directory=True)
            result[key].append(row)
    if key=="used":result["dry"]=False
    (dest/"complete.json").write_text(json.dumps(result))


def main(root):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        here=Path(tmp)
        combine([root/device/"timed" for device in ("HDD","NVMe")],here/"timed","used")
        combine([root/mode/"audits" for mode in ("sha","trace")],here/"audits","runs")
        analyze(here/"timed",here/"audits",root/"derived")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    main(p.parse_args().folder)
