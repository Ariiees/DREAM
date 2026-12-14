"""§5. Store whole scans, image records and one-second chunks for small topics."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from collections import Counter, defaultdict, deque
from time import perf_counter, process_time
from hashlib import sha256
import zstandard as zs
from dream.message import packed, identity, NS, sensor_clock, info_for, schema
from dream.guards import direct_wins, needs_refit
from dream.catalog import Store
from dream import program as engine, record as archive
from dream.select import refit as refit_program
from dream.parameters import CORES
from dream.native import whole_scan
from dream.files import sha

@lru_cache(64)
def native_model(serialized):
    return whole_scan.bind(serialized)

def encode_large(msg, program, info, ctx):
    mode = program['mode']
    if mode == 'projection':
        reference = archive.certified(msg, program, info, 1, ctx)
        whole = dict(mode='renderer', program=program['program'])
        (selected, digest, stats) = archive.certified(msg, whole, info, 1, ctx)
        if selected[0] == 'renderer':
            (mode, pre, post, parts, fast, cost) = selected
            model = None if "state_plane_coders" in program["program"] else native_model(packed(program))
            if model is not None:
                try:
                    exact = sha256(whole_scan.render(model, *parts[0], pre, post, len(msg.data))).digest() == digest
                except ValueError:
                    exact = False
                if exact:
                    selected = ('scan', pre, post, parts, fast, cost)
        return ((selected, digest, stats), reference[0][-1])
    chosen = archive.certified(msg, program, info, 1, ctx)
    return (chosen, chosen[0][-1])

def materialize(src, path, prep):
    start = perf_counter()
    cpu = process_time()
    store = Store(path, src)
    programs = {int(k): p for (k, p) in prep['programs'].items()}
    pids = {s: store.program(s, p) for (s, p) in programs.items()}
    limits = {int(k): n for (k, n) in prep['thresholds'].items()}
    needed = {d for p in programs.values() if p['mode'] == 'renderer' for d in engine.dependencies(p['program'])}
    prior = {}
    above = {}
    refit = set()
    events = []
    crossings = defaultdict(list)
    budget_events = []
    observations = defaultdict(Counter)
    recent = defaultdict(Counter)
    small = defaultdict(list)
    queue = deque()
    order = sha256()
    count = 0
    last = None
    comparable = defaultdict(list)
    direct_programs = {}
    direct_stats = defaultdict(Counter)
    prices = defaultdict(Counter)
    charged_headers = set()
    direct = {int(s): v for (s, v) in prep.get('direct_formats', {}).items() if v}

    def save(job, mode, pre, post, dig, rec, inner, charge, correction, first=True):
        (i, m, pid, program, info, stamp, deps, ctx, _) = job
        store.message(i, m, stamp, pid, rec, inner, deps if mode == 'renderer' else [], dig)
        envelope = len(pre) + len(post) if first else 0
        literal = charge if mode in ('zstd', 'codec') else 0
        observations[m.sid].update(payload_B=charge, raw_B=len(m.data), correction_B=correction, envelope_B=envelope, state_B=charge - envelope - correction if not literal else 0, literal_B=literal, record_fallbacks=int(mode == 'zstd' and program['mode'] != 'zstd'), messages=1)

    def persist(job, record, dig):
        (mode, pre, post, parts, _, corr) = record
        (rec, size) = store.record(job[1].sid, mode, pre, post, parts)
        save(job, mode, pre, post, dig, rec, 0, size, corr)

    def drain():
        while queue:
            job = queue.popleft()
            m = job[1]
            info = job[4]
            ((record, dig, _), trigger) = job[-1].result()
            if m.sid in direct:
                comparable[m.sid].append((job, record, dig))
            else:
                persist(job, record, dig)
            recent[m.sid].update(raw=len(m.data), corr=trigger)

    def flush():
        drain()
        from dream.direct import encode_group
        for (sid, jobs) in comparable.items():
            projected = sum((len(r[1]) + len(r[2]) + sum((len(x) for g in r[3] for x in g)) for (_, r, _) in jobs))
            try:
                alternatives = encode_group(direct[sid], jobs)
            except archive.certify.INPUT_ERRORS:
                for job, record, dig in jobs:
                    persist(job, record, dig)
                continue
            headers = {h for _, h, _ in alternatives if (sid, h) not in direct_programs}
            direct_B = sum(len(b) for _, _, b in alternatives) + sum(map(len, headers))
            all_headers = {h for _, h, _ in alternatives if (sid,h) not in charged_headers}
            prices[sid].update(priced_groups=1, guarded_B=projected,
                               direct_B=sum(len(b) for _, _, b in alternatives)+sum(map(len,all_headers)))
            charged_headers.update((sid,h) for h in all_headers)
            if direct_wins(projected, sum(len(b) for _, _, b in alternatives), headers):
                prices[sid]['direct_groups'] += 1
                for (indices, h, b) in alternatives:
                    from base64 import b64encode
                    program = dict(mode='codec', header=b64encode(h).decode('ascii'))
                    if (sid, h) not in direct_programs:
                        direct_programs[sid,h] = store.program(sid, program)
                    parts = [[b]]
                    (rec, size) = store.record(sid, 'codec', b'', b'', parts)
                    for (inner, pos) in enumerate(indices):
                        (job, _, dig) = jobs[pos]
                        job = (*job[:2], direct_programs[sid,h], program, *job[4:])
                        save(job, 'codec', b'', b'', dig, rec, inner, size if not inner else 0, 0, not inner)
                direct_stats[sid].update(messages=len(jobs), groups=len(alternatives), bytes=direct_B)
            else:
                prices[sid]['fitted_groups'] += int(any(rec[0] != 'zstd' for _,rec,_ in jobs))
                for (job, record, dig) in jobs:
                    persist(job, record, dig)
        comparable.clear()
        for (sid, group) in small.items():
            data = b''.join((m.data for (i, m, s, d) in group))
            blob = zs.compress(data, 3)
            (rec, charge) = store.record(sid, 'chunk', b'', b'', [[blob]])
            at = 0
            for (i, m, stamp, dig) in group:
                n = len(m.data)
                store.message(i, m, stamp, pids[sid], rec, at, [], dig)
                at += n
            observations[sid].update(raw_B=at, payload_B=charge, literal_B=charge, messages=len(group))
        small.clear()
        for (sid, c) in recent.items():
            over = needs_refit(c['corr'], c['raw'], limits[sid])
            if over and (not above.get(sid)):
                refit.add(sid)
                crossings[sid].append(last)
            above[sid] = over
        recent.clear()
    try:
        with ThreadPoolExecutor(CORES) as pool:
            for (i, ref) in enumerate(src.refs):
                sec = (ref.ts - src.meta['start']) // NS
                if sec != last:
                    flush()
                    last = sec
                m = src.message(ref)
                info = info_for(src, m)
                s = m.sid
                stamp = sensor_clock(src, m)
                dig = sha256(m.data).digest()
                order.update(identity(i, m) + dig)
                count += 1
                # The stored wrapper determines eligibility, independent of sensor or topic.
                if s in refit and programs[s]['mode'] == 'projection':
                    drain()
                    audit = {}
                    p = refit_program(src, m, audit)
                    if 'budget_hit' in audit[s]:
                        budget_events.append(dict(i=i, sid=s, **audit[s]['budget_hit']))
                    programs[s] = p
                    pids[s] = store.program(s, p)
                    refit.remove(s)
                    events.append(dict(i=i, sid=s, p=p))
                p = programs[s]
                depids = engine.dependencies(p['program']) if p['mode'] == 'renderer' else ()
                deps = [prior[k][0] for k in depids if k in prior]
                ctx = {k: prior[k][1] for k in depids if k in prior}
                if s in needed:
                    (off, n) = (info['off'], info['n']) if info else (0, len(m.data))
                    prior[s] = ([s, i, off, n], m.data[off:off + n])
                if src.kinds[s] == 'Other' and schema(src, s) != 'CompressedImage':
                    small[s].append((i, m, stamp, dig))
                    continue
                future = pool.submit(encode_large, m, p, info, ctx)
                queue.append((i, m, pids[s], p, info, stamp, deps, ctx, future))
                if len(queue) >= 8:
                    drain()
            flush()
    finally:
        store.close()
    data = sum(store.logical.values())
    catalog = (path / 'catalog.sqlite').stat().st_size
    if sum((o['payload_B'] for o in observations.values())) != data:
        raise ValueError('payload accounting')
    return dict(threshold_crossings={str(s):v for s,v in crossings.items()}, group_prices={src.names[s]:dict(v) for s,v in prices.items()}, bytes=data + catalog, data_B=data, catalog_B=catalog, messages=count, ordered_SHA=order.hexdigest(), streams={src.names[s]: dict(o) for (s, o) in observations.items()}, refits=events, budget_hits=budget_events, wall_s=perf_counter() - start, cpu_s=process_time() - cpu, direct_candidates={src.names[s]: dict(mode=mode, **direct_stats[s]) for (s, mode) in direct.items()}, retained=True, payload_SHA={str(s): h.hexdigest() for (s, h) in store.hashes.items()}, catalog_SHA=sha(path / 'catalog.sqlite'))
