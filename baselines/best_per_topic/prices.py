"""§4.4 and §6.2. Price complete reopened representations and validate every source identity."""
from collections import defaultdict
from contextlib import nullcontext
from time import perf_counter, process_time
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from struct import error as struct_error
import json, zstandard as zs
from baselines.best_per_topic.codecs import sensor as sensors
from baselines.best_per_topic import candidates, NATIVE, topic_encode, topic_originals
from dream.message import info_for
from dream.files import sha

def measure(src, sid, refs, mode, root, *, retain=None):
    start = perf_counter()
    cpu = process_time()
    if retain is not None:
        retain.mkdir(parents=True, exist_ok=False)
    with (TemporaryDirectory(dir=root) if retain is None else nullcontext(retain)) as directory:
        tmp = Path(directory)
        filename = str(sid) + ('.mcap' if mode in NATIVE else '.bin')
        try:
            with (tmp / filename).open('xb') as f:
                (idx, price) = topic_encode(src, sid, refs, mode, file=f)
            indexfile = tmp / (str(sid) + '.index.zst')
            indexfile.write_bytes(idx)
            index = json.loads(zs.decompress(indexfile.read_bytes()))
            rows = topic_originals(tmp, sid, src.names[sid], index)
            checks = 0
            decode_cpu = 0.0
            aggregate = sha256()
            for (i, ref) in refs:
                t = process_time()
                (row, wire) = next(rows)
                decode_cpu += process_time() - t
                msg = src.message(ref)
                expected = sha256(msg.data).digest()
                if row != [i, msg.ts, msg.pub, msg.key, msg.shard, msg.channel, msg.seq] or sha256(wire).digest() != expected:
                    raise ValueError(('Original wire or identity differs', i))
                aggregate.update(expected)
                checks += 1
            if next(rows, None) is not None:
                raise ValueError('Extra decoded message')
            if price['bytes'] != sum((f.stat().st_size for f in tmp.iterdir())):
                raise RuntimeError('Stored stream accounting')
            price.update(status='verified', certified=checks, ordered_sha256=aggregate.hexdigest(), decode_cpu_s=decode_cpu, encode_MB_s=price['raw_B'] / max(price['encode_cpu_s'], 1e-12) / 1000000.0, decode_MB_s=price['raw_B'] / max(decode_cpu, 1e-12) / 1000000.0)
        except (ValueError, TypeError, KeyError, RuntimeError, OverflowError, struct_error, StopIteration) as exc:
            if 'read-only' in str(exc):
                raise RuntimeError('Invalid buffer handoff to sensor codec') from exc
            price = dict(status='failed', reason=repr(exc), requested_messages=len(refs))
        if price['status'] == 'verified':
            expected = {filename: (price['data_B'], price['data_sha']),
                        indexfile.name: (price['index_B'], price['index_sha'])}
            actual = {f.name: (f.stat().st_size, sha(f)) for f in tmp.iterdir()}
            if actual != expected:
                raise ValueError(('Reopened candidate files differ from the encoder', mode, sid))
    price.update(cost_s=perf_counter() - start, cost_cpu_s=process_time() - cpu)
    return price

def price_all(src, staging):
    """Price every applicable encoder on each complete selected topic."""
    groups = defaultdict(list)
    for i, ref in enumerate(src.refs):
        groups[ref.sid].append((i, ref))
    topics = {}
    for sid, name in enumerate(src.names):
        refs = groups[sid]
        layout = info_for(src, src.message(refs[0][1])) if refs else None
        declared = sensors.options(layout) if layout else ()
        modes = dict.fromkeys((*candidates(src.kinds[sid]), *declared))
        complete = {m: measure(src, sid, refs, m, staging) for m in modes}
        if not any(r['status'] == 'verified' for r in complete.values()):
            raise ValueError(f"No exact representation for {name}")
        topics[str(sid)] = dict(declared=list(declared), complete=complete)
    prices = [r for topic in topics.values() for r in topic['complete'].values()]
    return dict(topics=topics, selection_s=sum(r['cost_s'] for r in prices),
                selection_cpu_s=sum(r['cost_cpu_s'] for r in prices))
