"""§4.3. Repeated and carried fields."""
import base64
import struct
from collections import Counter, defaultdict
from functools import lru_cache
import numpy as np
import zstandard as zstd
from dream.entropy import codec as COMPRESS
from dream.entropy import codec as DECOMPRESS
SCALARS = {4: struct.Struct('<f'), 8: struct.Struct('<d')}

def _matrix(records):
    return np.vstack([np.frombuffer(record, dtype=np.uint8) for record in records])

def _mode(target):
    counts = np.zeros((target.shape[1], 256), dtype=np.int32)
    offsets = np.arange(target.shape[1])
    for row in target:
        counts[offsets, row] += 1
    modes = counts.argmax(axis=1).astype(np.uint8)
    modes[counts.max(axis=1) * 2 <= len(target)] = 0
    return modes

def _agreement(target, source):
    counts = np.zeros((target.shape[1], source.shape[1]), dtype=np.uint8)
    for (target_row, source_row) in zip(target, source):
        counts += target_row[:, None] == source_row[None, :]
    return counts

def _ranges(offsets):
    """Return [offset, length] runs from increasing offsets."""
    runs = []
    for pos in offsets:
        if runs and runs[-1][0] + runs[-1][1] == pos:
            runs[-1][1] += 1
        else:
            runs.append([int(pos), 1])
    return runs

def _copy_spans(target, source, template, sid):
    (n, width) = target.shape
    counts = _agreement(target, source)
    baseline = (target == template).sum(axis=0)
    good = (counts * 1.0 >= n * 0.7) & (counts >= baseline[:, None] + 3)
    offsets = defaultdict(list)
    for (t, s) in zip(*np.where(good)):
        matched = target[:, t] == source[:, s]
        if len(np.unique(target[matched, t])) >= 3:
            offsets[int(s - t)].append(int(t))
    spans = []
    for (delta, targets) in offsets.items():
        groups = []
        for t in targets:
            if groups and t - groups[-1][-1] <= 8:
                gap = np.arange(groups[-1][-1] + 1, t)
                if (counts[gap, gap + delta] * 1.0 >= n * 0.7).all():
                    groups[-1].append(t)
                    continue
            groups.append([t])
        for group in groups:
            (start, stop) = (group[0], group[-1] + 1)
            lane = np.arange(start, stop)
            gain = int((counts[lane, lane + delta] - baseline[lane]).sum())
            if gain > 0:
                op = dict(op='copy', dst=start, src=start + delta, stream=int(sid), n=stop - start, variable=_ranges([t - start for t in group]))
                spans.append((gain, op))
    return spans

def _words(matrix, size):
    windows = np.lib.stride_tricks.sliding_window_view(matrix, size, axis=1)
    return windows.copy().view(f'<u{size}').reshape(len(matrix), -1)

def _candidate_pairs(target, source):
    pairs = set()
    for i in range(0, len(target) - 1, 2):
        index = defaultdict(list)
        for s in np.flatnonzero(source[i] != source[i + 1]):
            index[int(source[i, s]), int(source[i + 1, s])].append(int(s))
        for t in np.flatnonzero(target[i] != target[i + 1]):
            key = (int(target[i, t]), int(target[i + 1, t]))
            for s in index.get(key, ()):
                pairs.add((int(t), s))
    return sorted(pairs)

def _cast_spans(target, source, template, sid):
    spans = []
    for (srcsize, dstsize) in ((4, 8), (8, 4)):
        if target.shape[1] < dstsize or source.shape[1] < srcsize:
            continue
        target_words = _words(target, dstsize)
        source_floats = _words(source, srcsize).view(f'<f{srcsize}')
        with np.errstate(all='ignore'):
            projection = source_floats.astype(f'<f{dstsize}').view(f'<u{dstsize}')
        for (t, s) in _candidate_pairs(target_words, projection):
            agree = target_words[:, t] == projection[:, s]
            if np.count_nonzero(agree) < len(target) * 0.7:
                continue
            observed = target_words[agree, t]
            if len(np.unique(observed)) < 3 or not np.isfinite(source_floats[agree, s]).all():
                continue
            rendered = projection[:, s].copy().view('u1').reshape(-1, dstsize)
            expected = target[:, t:t + dstsize]
            gains = (rendered == expected).sum(axis=0) - (template[t:t + dstsize] == expected).sum(axis=0)
            changing = [j for j in range(dstsize) if gains[j] >= 3 and len(np.unique(expected[agree, j])) >= 3]
            if changing and gains.sum() > 0:
                op = dict(op='cast', dst=t, src=s, stream=int(sid), n=dstsize, srcsize=srcsize, variable=_ranges(changing))
                spans.append((int(gains.sum()), op))
    return spans

def _time_spans(target, source, template, sid):
    spans = []
    for size in (4, 8):
        if min(target.shape[1], source.shape[1]) < size:
            continue
        a = _words(target, size)[:, ::4]
        b = _words(source, size)[:, ::4]
        pairs = set()
        for (dt, ds) in zip(np.diff(a, axis=0), np.diff(b, axis=0)):
            offsets = defaultdict(list)
            for si in np.flatnonzero(ds):
                offsets[int(ds[si])].append(int(si))
            for ti in np.flatnonzero(dt):
                for si in offsets.get(int(dt[ti]), ()):
                    pairs.add((int(ti), si))
        for (ti, si) in sorted(pairs):
            (offsets, counts) = np.unique(a[:, ti] - b[:, si], return_counts=True)
            k = int(counts.argmax())
            delta = int(offsets[k])
            if delta == 0 or counts[k] < len(target) * 0.7:
                continue
            projection = b[:, si] + offsets[k]
            agree = a[:, ti] == projection
            if len(np.unique(a[agree, ti])) < 3:
                continue
            (t, s) = (ti * 4, si * 4)
            rendered = projection.copy().view('u1').reshape(-1, size)
            expected = target[:, t:t + size]
            gains = (rendered == expected).sum(axis=0) - (template[t:t + size] == expected).sum(axis=0)
            changing = [j for j in range(size) if gains[j] >= 3 and len(np.unique(expected[agree, j])) >= 3]
            if changing and gains.sum() > 0:
                op = dict(op='time', dst=t, src=s, stream=int(sid), n=size, delta=delta, variable=_ranges(changing))
                spans.append((int(gains.sum()), op))
    return spans

def _compose(literal, spans):
    ir = [literal]
    occupied = set()
    ranked = sorted(spans, key=lambda item: (-item[0], item[1]['op'] != 'copy', item[1]['dst'], item[1]['stream'], item[1]['src']))
    for (gain, op) in ranked:
        region = range(op['dst'], op['dst'] + op['n'])
        if not occupied.isdisjoint(region):
            continue
        ir.append(op)
        occupied.update(region)
    ir[1:] = sorted(ir[1:], key=lambda op: op['dst'])
    return dict(family='shared', desc='constant and learned cross-record fields' if ir[1:] else 'constant byte columns', ops=sorted({op['op'] for op in ir}), ir=ir, source_variable_bytes=sum((length for op in ir[1:] for (_, length) in op['variable'])))

def candidates(layout, samples, contexts):
    if layout.get('stride') != 1 or layout.get('height') != 1 or layout.get('fields') or (not samples):
        return []
    samples = samples[:32]
    (size, n) = Counter(map(len, samples)).most_common(1)[0]
    if size == 0 or size > 4096 or n < 4:
        return []
    selected = [i for (i, body) in enumerate(samples) if len(body) == size]
    target = _matrix([samples[i] for i in selected])
    fitted = _mode(target)
    literal = dict(op='constant', data=base64.b85encode(COMPRESS.compress(fitted.tobytes())).decode())
    proposals = [_compose(literal, [])]
    source_spans = {}
    selected_contexts = [contexts[i] for i in selected]
    for sid in sorted({sid for ctx in selected_contexts for sid in ctx}):
        sizes = Counter((len(ctx[sid]) for ctx in selected_contexts if sid in ctx and 0 < len(ctx[sid]) <= 4096))
        if not sizes:
            continue
        (source_size, count) = sizes.most_common(1)[0]
        if count < 4:
            continue
        available = [i for (i, ctx) in enumerate(selected_contexts) if sid in ctx and len(ctx[sid]) == source_size]
        source = _matrix([selected_contexts[i][sid] for i in available])
        actual = target[available]
        spans = _copy_spans(actual, source, fitted, sid) + _cast_spans(actual, source, fitted, sid) + _time_spans(actual, source, fitted, sid)
        if spans:
            source_spans[sid] = spans
            proposals.append(_compose(literal, spans))
    if len(source_spans) > 1:
        proposals.append(_compose(literal, [span for spans in source_spans.values() for span in spans]))
    return proposals

@lru_cache(maxsize=128)
def _literal(encoded):
    return DECOMPRESS.decompress(base64.b85decode(encoded))

def _derived(op, ctx):
    source = ctx.get(op['stream'])
    width = op.get('srcsize', op['n'])
    if source is None or op['src'] + width > len(source):
        return b''
    piece = source[op['src']:op['src'] + width]
    if op['op'] == 'copy':
        return piece
    if op['op'] == 'cast':
        (value,) = SCALARS[width].unpack(piece)
        try:
            return SCALARS[op['n']].pack(value)
        except OverflowError:
            return SCALARS[op['n']].pack(float('-inf') if value < 0 else float('inf'))
    if op['op'] == 'time':
        mask = (1 << 8 * width) - 1
        return (int.from_bytes(piece, 'little') + op['delta'] & mask).to_bytes(width, 'little')
    raise ValueError('unknown scalar operator')

def _prediction(program, n, ctx):
    ir = program['ir']
    if ir[0]['op'] != 'constant':
        raise ValueError('missing constant node')
    data = bytearray(_literal(ir[0]['data'])[:n])
    data.extend(bytes(n - len(data)))
    for op in ir[1:]:
        if op['dst'] + op['n'] <= n:
            piece = _derived(op, ctx)
            if piece:
                data[op['dst']:op['dst'] + op['n']] = piece
    return data

def encode(program, body, ctx):
    prediction = _prediction(program, len(body), ctx)
    residual = np.bitwise_xor(np.frombuffer(body, np.uint8), np.frombuffer(prediction, np.uint8))
    mismatch = int(np.count_nonzero(residual))
    return (b'', COMPRESS.compress(residual) if mismatch else b'', len(body) - mismatch)

def decode(program, state, corr, n, ctx):
    if state:
        raise ValueError('unexpected independent state for shared-field program')
    prediction = _prediction(program, n, ctx)
    if corr:
        delta = DECOMPRESS.decompress(corr, max_output_size=n)
        if len(delta) != n:
            raise ValueError('correction has inconsistent length')
        np.bitwise_xor(np.frombuffer(delta, np.uint8), np.frombuffer(prediction, np.uint8), out=np.frombuffer(prediction, np.uint8))
    return bytes(prediction)
