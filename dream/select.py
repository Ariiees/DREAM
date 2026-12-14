"""§4.5, Eq. 7. Price the program, state and repairs on each two-second prefix."""
from collections import defaultdict
from contextlib import contextmanager
from hashlib import sha256
from time import perf_counter, process_time
import signal
import numpy as np
from dream.fit import candidates
from dream import certify
from dream import program as engine
from dream.families import coefficients
from dream.families import colour
from dream.families import depth_lookup as depth
from dream.program import storage_program

class BudgetExpired(Exception):
    """The current candidate has not completed its full-prefix price."""

@contextmanager
def cpu_budget(seconds):

    def expire(signum, frame):
        raise BudgetExpired()
    if signal.getitimer(signal.ITIMER_PROF) != (0.0, 0.0):
        raise RuntimeError('Discovery CPU timer already armed')
    previous = signal.signal(signal.SIGPROF, expire)
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, previous)

def chroma_spans(shape, body, encoding):
    raw = depth.value_words(body, shape)
    (h, w) = shape[:2]
    size = min(8, h // 2 * 2, w // 2 * 2)
    if size == 0:
        return []
    tiles = np.concatenate([raw[y:y + size, x:x + size, :3] for y in (0, (h - size) // 4 * 2, h - size - (h - size) % 2) for x in (0, (w - size) // 4 * 2, w - size - (w - size) % 2)])
    directions = [encoding.startswith('bgr')] if encoding.startswith(('rgb', 'bgr')) else [False, True]
    spans = []
    for reverse in directions:
        rgb = tiles[:, :, ::-1] if reverse else tiles
        for (matrix, offset) in coefficients.seeds():
            matrices = [(matrix, offset)]
            if offset[0]:
                alternate = matrix.copy()
                alternate[:, 0] = 1
                matrices.append((alternate, np.array([0, 128, 128])))
            for (basis, origin) in matrices:
                uv = (rgb @ np.linalg.inv(basis).T + origin)[:, :, 1:]
                codes = np.clip(np.rint(uv), 0, 255).astype('u1')
                spans.append(np.ptp(codes.reshape(-1, 2), axis=0).tolist())
    return spans

def builtin_families(layout, samples, contexts, layouts, pairs, sid, audit):
    first = samples[0]
    if layout['stride'] > 1 and layout['width'] * layout['height'] * layout['stride'] == len(first):
        yield ('transpose', lambda : [engine.transpose_program(layout)])
    yield ('packed', lambda : engine.packed_chroma.candidates(layout, samples))
    yield ('projection', lambda : engine.lidar.candidates(layout, samples))
    yield ('grid', lambda : engine.grid.candidates(layout, samples))
    yield ('shared', lambda : engine.shared.candidates(layout, samples, contexts))
    yield ('reproject', lambda : engine.reprojection.candidates(layout, samples, contexts, layouts))
    yield ('image pair', lambda : engine.demosaic.candidates(layout, contexts, layouts))
    yield ('image geometry', lambda : engine.image_geometry.candidates(sid, layouts, pairs))
    yield ('range geometry', lambda : engine.range_geometry.candidates(layout, first))

    def structural():
        return depth.candidates(layout, first)
    yield ('image state', structural)
    shape = depth.spec_for(layout, len(first))
    if shape and shape[2] in (3, 4) and (np.dtype(shape[3]).itemsize == 1):

        def color():
            encoding = layout.get('encoding', '')
            spans = chroma_spans(shape, first, encoding)
            audit['initial_chroma_spans'] = spans
            audit['skipped_color'] = bool(spans) and all((u == v == 0 for (u, v) in spans))
            return [] if audit['skipped_color'] else coefficients.discover(shape, first, encoding)
        yield ('fixed point color', color)

def prefix_context(rows, load):
    (layouts, streams, recent, optical) = ({}, {}, {}, {})
    (records, samples, contexts) = (defaultdict(list) for _ in range(3))
    pairs = defaultdict(dict)
    for row in rows:
        sid = row['stream']
        layout = layouts.setdefault(sid, row['layout'])
        streams.setdefault(sid, dict(topic=row['topic'], type=row['type']))
        (pre, body, post) = load(row)
        ctx = engine.context(recent, sid)
        if len(samples[sid]) < (32 if len(body) <= 4096 else 1):
            samples[sid].append(body)
            contexts[sid].append(ctx)
        for (dep, prior) in optical.items():
            if dep != sid and dep not in pairs[sid]:
                pairs[sid][dep] = (prior, body)
        if engine.image_geometry.image_layout(layout):
            optical[sid] = body
        records[sid].append((row, pre, body, post, ctx))
        recent[sid] = body
    return (layouts, streams, records, samples, contexts, pairs)

def literal_prices(records):
    prices = []
    for (row, pre, body, post, ctx) in records:
        blob = engine.Z.compress(body)
        digest = sha256(row['data']).digest()
        if sha256(pre + engine.DZ.decompress(blob) + post).digest() != digest:
            raise ValueError('Literal prefix certificate differs')
        prices.append((len(blob), digest))
    return prices

def certified_price(program, records, literals):
    total = len(engine.packed(program))
    certified = True
    for ((_, pre, body, post, ctx), (literal, expected)) in zip(records, literals, strict=True):
        cost = literal
        if engine.available(program, ctx):
            try:
                (state, corr, _) = engine.apply_encode(program, body, ctx)
                candidate = len(state) + len(corr)
                if candidate <= literal:
                    cost = candidate
                    decoded = engine.apply_decode(program, state, corr, len(body), ctx)
                    digest = sha256(pre)
                    digest.update(memoryview(decoded).cast('B'))
                    digest.update(post)
                    if digest.digest() != expected:
                        certified = False
            except certify.INPUT_ERRORS:
                if cost != literal:
                    certified = False
        total += cost
    return (total, certified)

def select(rows, load, budget, report):
    (layouts, streams, records, samples, contexts, pairs) = prefix_context(rows, load)
    (choices, prices, winners, fits, scoring) = ({}, {}, {}, {}, {})
    for (sid, layout) in layouts.items():
        start = perf_counter()
        cpu = process_time()
        audit = report.setdefault(sid, {})
        cohort = records[sid]
        original_rows = [entry[0] for entry in cohort]
        literals = literal_prices(cohort)
        options = [engine.FALLBACK]
        costs = [len(engine.packed(engine.FALLBACK)) + sum((n for (n, _) in literals))]
        price_s = 0.0
        certified = [True]
        plane_cache, seen = {}, set()
        family = 'certified literal'
        try:
            remaining = budget - (process_time() - cpu)
            if remaining <= 0:
                raise BudgetExpired()
            with cpu_budget(remaining):
                for (family, make) in candidates(layout, samples[sid], contexts[sid], layouts, pairs[sid], sid, audit):
                    for candidate in make():
                        if family in ('transpose', 'packed', 'projection', 'grid', 'shared', 'reproject', 'image pair') and (not engine.range_geometry.admissible(candidate, layout, samples[sid][0])):
                            continue
                        if not set(candidate['ops']).issubset(engine.OPS):
                            raise ValueError(candidate['ops'])
                        from dream import state_planes
                        if candidate['family'] in state_planes.SUPPORTED and not candidate.get('direct'):
                            signature = engine.packed({k:v for k,v in candidate.items() if k not in ('desc','coders','select_planes','select_packed')})
                            if signature in seen:
                                continue
                            seen.add(signature)
                            try:
                                candidate, _ = state_planes.select(candidate, cohort, plane_cache)
                            except certify.INPUT_ERRORS:
                                continue
                        else:
                            engine.grid.select_coders([candidate], original_rows, load)
                            engine.packed_chroma.select_coders([candidate], original_rows, load)
                        before = perf_counter()
                        (n, exact) = certified_price(candidate, cohort, literals)
                        price_s += perf_counter() - before
                        audit.setdefault('_completed', []).append((candidate, n, exact))
        except BudgetExpired:
            audit['budget_hit'] = dict(family=family, budget_cpu_s=budget, used_cpu_s=process_time() - cpu)
        for (p, n, exact) in audit.pop('_completed', []):
            certified.append(exact)
            options.append(p)
            costs.append(n)
        ranked = sorted((i for i in range(len(costs)) if certified[i]), key=costs.__getitem__)
        if 'budget_hit' in audit:
            ranked = [i for i in ranked if certified[i]]
            options = [options[i] for i in ranked]
            costs = [costs[i] for i in ranked]
            ranked = list(range(len(options)))
        best = ranked[0]
        winner = storage_program(options[best])
        runner = next((i for i in ranked[1:] if storage_program(options[i]) != winner), None)
        audit.update(cpu_s=process_time() - cpu, winner_B=costs[best], winner=winner, fully_priced=len(costs))
        if runner is not None:
            audit.update(runner_B=costs[runner], runner=storage_program(options[runner]), close=(costs[runner] - costs[best]) * 10 < costs[best])
        (choices[sid], prices[sid], winners[sid]) = (options, costs, options[best])
        (fits[sid], scoring[sid]) = (perf_counter() - start - price_s, price_s)
    return (streams, choices, prices, winners, fits, scoring)
from dream.parameters import SAMPLE_SECONDS, REFIT_FLOOR, REFIT_MULTIPLIER, CPU_SECONDS
from dream.message import NS
from dream.program import storage_program

def sample(source):
    first = {}
    groups = defaultdict(list)
    for r in source.refs:
        start = first.setdefault(r.sid, r.ts)
        if r.ts < start + SAMPLE_SECONDS * NS:
            groups[r.sid].append(source.message(r))
    return groups

def split(row):
    data = row['data']
    (off, n) = (row['offset'], row['length'])
    return (data[:off], data[off:off + n], data[off + n:])

def discover(source, audit=None):
    from dream.record import encode
    from dream.message import info_for
    groups = sample(source)
    messages = sorted((m for group in groups.values() for m in group), key=lambda m: (m.ts, m.shard, m.key))
    rows = source.adapt(messages)
    (_, _, _, chosen, _, _) = select(rows, split, CPU_SECONDS, {} if audit is None else audit)
    programs = {sid: storage_program(p) for (sid, p) in chosen.items()}
    thresholds = {}
    for (sid, messages) in groups.items():
        raw = corrections = 0
        if programs[sid]['mode'] == 'projection':
            for m in messages:
                try:
                    corrections += encode(m, programs[sid], info_for(source, m))[-1]
                except certify.INPUT_ERRORS:
                    pass
                raw += len(m.data)
        thresholds[sid] = max(REFIT_FLOOR, REFIT_MULTIPLIER * corrections / max(raw, 1))
    return dict(programs=programs, thresholds=thresholds)

def refit(source, message, audit):
    (_, _, _, chosen, _, _) = select(source.adapt([message]), split, CPU_SECONDS, audit)
    return storage_program(chosen[message.sid])


def expansion_fidelity(output_bits, state_bits, exact_words, modeled_words):
    """Eq. 5. The expansion cue does not constrain the program selection."""
    return output_bits / state_bits, exact_words / modeled_words

def saves(program_bytes, fitted_records, direct_bytes):
    """Eq. 6. Charge the shared program once over the same span."""
    return program_bytes + sum(fitted_records) < direct_bytes
