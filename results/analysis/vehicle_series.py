"""Canonical digest of both plotted scan-level series, independent of CSV formatting."""
import csv
import gzip
import hashlib
import json
from itertools import groupby

def trace_digest(path):
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"rt",newline="") as f:
        rows=list(csv.DictReader(f))
    if [int(r["scan"]) for r in rows]!=list(range(len(rows))):
        raise ValueError("Missing or reordered scan")
    panel_a=[[float(r["elapsed_s"]),int(r["original_B"]),int(r["Zstd3_alone_B"]),int(r["F_record_B"])] for r in rows]
    share=[]
    for s,rs in groupby(rows,key=lambda r:int(r["recorder_second"])):
        scans=list(rs)
        fraction=sum(int(r["fitted"]) for r in scans)/len(scans)
        if any(float(r["fitted_share"])!=fraction for r in scans):
            raise ValueError(f"Fitted share differs in second {s}")
        share.append([s,fraction])
    events=[float(r["elapsed_s"]) for r in rows if int(r["refit"])]
    def digest(v):
        return hashlib.sha256(json.dumps(v,separators=(",",":")).encode()).hexdigest()
    return dict(scans=len(rows),seconds=len(share),events=len(events),panel_a_sha256=digest(panel_a),panel_b_sha256=digest([share,events]))
