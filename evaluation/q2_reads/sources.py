"""Inventory the complete selection and keep the source oracle independent of the archives."""
import json
from time import process_time
from hashlib import sha256

from data.fetch import manifest, verify
from dream.inputs import recording
from dream.message import identity


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        json.dump(value, stream, allow_nan=False, indent=2)
        stream.write('\n')


def source(name, root):
    return recording(name, root / name)


def inventory(name, root, work):
    spec = manifest()[name]
    for file, n, h in zip(spec['files'], spec['file_bytes'], spec['sha256'], strict=True):
        verify(root / name / file, n, h)
    start = process_time()
    src = source(name, root)
    try:
        rows, digest = [], sha256()
        for i, r in enumerate(src.refs):
            m = src.message(r)
            h = sha256(m.data)
            digest.update(identity(i, m) + h.digest())
            rows.append([m.sid, m.ts, m.pub, m.seq, len(m.data), h.hexdigest(),
                         m.key, m.shard, m.channel])
        save(work / name / 'oracle.json', dict(topics=src.names, kinds=src.kinds, rows=rows,
             ordered_sha256=digest.hexdigest(), inventory_cpu_s=process_time()-start,
             first_ns=src.meta['start'], last_ns=src.meta['end'], files=spec['sha256']))
        print(name, len(rows), digest.hexdigest())
    finally:
        src.close()
