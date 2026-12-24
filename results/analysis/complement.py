"""Price a plain Zstd3 control at DREAM record boundaries for each complement topic."""
import argparse
from base64 import b64decode
from collections import Counter
import csv
import json
import os
from pathlib import Path
import zstandard as zs

from dream.files import sha
from dream.reader import Reader
from dream.state_planes import HEADER, U32, compress, decompress
from evaluation.common.archives import allocation
from results.analysis.measurements import CASES
from evaluation.common import RAW, ROOT, write


def med_saving(coders, state):
    """Remove only the MED predictor from the stored state, keeping the plane and Zstd level."""
    at = U32.size + U32.unpack_from(state)[0]
    gain = 0
    for coder in coders:
        width, h, w, n = HEADER.unpack_from(state, at)
        at += HEADER.size
        blob = state[at:at+n]
        if len(blob) != n:
            raise ValueError("Truncated stored plane")
        if coder == "med":
            plane = decompress(blob, (h,w), width, coder)
            gain += len(compress(plane, "zstd3")) - n
        at += n
    if at != len(state):
        raise ValueError("Unexpected bytes after the state planes")
    return gain


def price_topic(reader, sid):
    ids = [r[0] for r in reader.db.execute("select i from messages where sid=? order by i",(sid,))]
    modes, gains, coder_names = Counter(), Counter(), {}
    payload = plain = med = 0
    chunk_id, chunk_size, chunk = None, 0, bytearray()
    for row, wire in reader.deliver_checked(ids, long_read=True, topic=sid):
        mode, stored = row["mode"], row["stored_bytes"]
        if chunk_id is not None and row["rec"] != chunk_id:
            if len(zs.compress(chunk,3)) != chunk_size:
                raise ValueError("Plain Zstd3 differs from a stored small-stream chunk")
            chunk.clear()
            chunk_id = None
        if mode == "chunk":
            if chunk_id is None:
                chunk_id, chunk_size = row["rec"], stored
                payload += stored
                plain += stored
                modes["Zstd3 chunks"] += 1
            chunk.extend(wire)
            continue

        literal = len(zs.compress(wire,3))
        plain += literal
        payload += stored
        if mode == "zstd":
            if literal != stored:
                raise ValueError("Plain Zstd3 differs from a stored literal")
            label = "literal Zstd3"
        elif mode == "codec":
            pid = row["pid"]
            if pid not in coder_names:
                header = b64decode(reader.programs[pid]["header"])
                coder_names[pid] = json.loads(zs.decompress(header))[0]
            label = coder_names[pid]
        elif mode == "renderer":
            p = reader.programs[row["pid"]]["program"]
            label = "fitted " + p["family"] + ("/"+p["variant"] if "variant" in p else "")
            coders = p.get("state_plane_coders", [])
            if "med" in coders:
                n, _ = json.loads(row["sizes"])[0]
                state = os.pread(reader.fds[sid], n, row["file_off"]+row["pre"]+row["post"])
                med += med_saving(coders, state)
        else:
            raise ValueError(f"Unaccounted complement record mode {mode}")
        modes[label] += 1
        gains[label] += literal-stored
    if chunk_id is not None and len(zs.compress(chunk,3)) != chunk_size:
        raise ValueError("Final Zstd3 chunk differs")
    if sum(gains.values()) != plain-payload:
        raise ValueError("Record contributions do not sum to the payload difference")
    return dict(plain_B=plain, payload_B=payload, messages=len(ids), records=dict(modes),
                coder_savings_B=dict(gains), med_saving_within_fitted_B=med)


def inspect(archive, case):
    with (RAW/"q1/topics.csv").open() as f:
        topics = {r["topic"]:r for r in csv.DictReader(f) if r["recording"] == case}
    if not topics:
        raise ValueError(f"No published topics for {case}")
    order = sorted(topics, key=lambda name: int(topics[name]["sid"]))
    weights = [int(topics[name]["messages"]) for name in order]
    control = json.loads((ROOT/"results/raw/q1/mcap-zstd3-files.json").read_bytes())[case]
    cat = dict(zip(order, allocation(control["catalog.zst"]["bytes"], weights), strict=True))
    slug = CASES[case]
    expected = json.loads((RAW/"correctness"/f"{slug}-default.json").read_bytes())["files"]
    if sha(archive/"catalog.sqlite") != expected["catalog.sqlite"]["sha256"]:
        raise ValueError("DREAM catalog digest differs")
    output = {}
    with Reader(archive, 2) as rd:
        for name, r in topics.items():
            if r["cohort"] != "complement":
                continue
            v = price_topic(rd, int(r["sid"]))
            m, d, fcat = int(r["MCAP_Zstd3_B"]), int(r["F_B"]), int(r["F_shared_B"])
            if (v["messages"] != int(r["messages"]) or v["payload_B"] != int(r["F_payload_B"])
                    or v["payload_B"]+fcat != d):
                raise ValueError(f"Published per-topic charge differs for {case} {name}")
            layout = m-cat[name]-v["plain_B"]
            catalogs = cat[name]-fcat
            coding = v["plain_B"]-v["payload_B"]
            if layout+catalogs+coding != m-d:
                raise ValueError("Byte reconciliation failed")
            output[name] = dict(**v, MCAP_B=m, DREAM_B=d, MCAP_catalog_B=cat[name], DREAM_catalog_B=fcat,
                                layout_saving_B=layout, catalog_saving_B=catalogs, coding_saving_B=coding)
    return output


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True,help="complete default archive for this recording")
    p.add_argument("--case",choices=CASES,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    write(args.output,inspect(args.archive,args.case))
