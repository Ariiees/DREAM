"""Check the registered W1–W4 message identities and W2 callback history."""
import argparse
import csv
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from dream.reader import Reader, workload_roles
from evaluation.common import ROOT, read, write
from evaluation.common.callbacks import Callbacks
from evaluation.common.recordings import CASES


def registered(case):
    # The selection contract is input to the experiment, independent of timing outputs.
    with (ROOT/"results/raw/q2/design/requests.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            if row["recording"] == case:
                yield row


def resolve_query(reader, q):
    return reader.resolve(q["family"], sid=q.get("sid"), begin=q.get("begin"), end=q.get("end"),
                          anchor=q.get("anchor"), camera=q.get("camera"), history=q.get("n", 5))


def membership(ordinals, digest_at):
    digest = sha256()
    for i in ordinals:
        digest.update(i.to_bytes(8, "little"))
        digest.update(digest_at(i))
    return digest.hexdigest()


def callback_rows(reader, sids, before=None):
    if len(sids) != 2:
        return ()
    sql = "SELECT i,sid,stamp FROM messages WHERE sid IN (?,?)"
    params = tuple(sids)
    if before is not None:
        sql += " AND ts<?"
        params += (before,)
    return reader.db.execute(sql + " ORDER BY i", params)


def qualify(case, path):
    counts = Counter()
    callbacks = None
    source = read(ROOT/"results/raw/q2/design/w2-callbacks.json").get(case)
    with Reader(path) as reader:
        hashes = dict(reader.db.execute("SELECT i,sha FROM messages"))
        for row in registered(case):
            q = json.loads(row["query"])
            selected, _ = resolve_query(reader, q)
            if len(selected) != int(row["messages"]) or membership(selected, hashes.__getitem__) != row["SHA256"]:
                raise ValueError(f"{case} {q['family']} {row['number']} differs from the registered answer")
            counts[q["family"]] += 1
            if q["family"] == "W2":
                sids = workload_roles(reader.meta).get("sync", [])
                with closing(Callbacks(sids, selected[0])) as sync:
                    for item in callback_rows(reader, sids):
                        sync.feed(*item)
                    callbacks = sync.result()
                if (not source or (int(row["number"]), q["begin"]) != (source["number"], source["begin"])
                        or any(callbacks[k] != source[k] for k in callbacks)):
                    raise ValueError(f"{case} W2 synchronized callback history differs")
    return {"recording":case, "requests":dict(counts), "W2_callbacks":callbacks}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recording", required=True, choices=CASES.values())
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    case = next(k for k, v in CASES.items() if v == args.recording)
    result = qualify(case, args.archive)
    write(args.output, result)
    print(case, result["requests"], result["W2_callbacks"])
