"""§4.3. Pinhole depth reprojection."""
from itertools import permutations
import numpy as np
import zstandard as zstd

def _intrinsics(layout):
    param = layout.get('intrinsics')
    if isinstance(param, dict):
        param = param.get('k')
    if param is None or len(param) != 9:
        return None
    k = np.asarray(param, dtype=np.float64).reshape(3, 3)
    if not np.isfinite(k).all() or k[0, 0] <= 0 or k[1, 1] <= 0 or (k[2, 2] != 1):
        return None
    return [float(k[0, 0]), float(k[1, 1]), float(k[0, 2]), float(k[1, 2])]

def _fields(layout, kind, size):
    return [(int(off), np.dtype(typ)) for (off, typ) in layout['fields'] if np.dtype(typ).kind == kind and np.dtype(typ).itemsize == size]

def _field(buffer, off, typ, stride, n):
    return np.ndarray((n,), dtype=typ, buffer=buffer, offset=off, strides=(stride,))

def candidates(layout, samples, contexts, layouts):
    """Bind a calibrated source from earlier messages, returning an empty set if absent."""
    (h, w, k) = (layout['height'], layout['width'], layout['stride'])
    target_fields = _fields(layout, 'f', 4)
    if min(h, w) < 2 or len(target_fields) < 3 or (not samples):
        return []
    answers = []
    for (sid, source) in layouts.items():
        calibration = _intrinsics(source)
        depth = _fields(source, 'u', 2)
        if not calibration or len(depth) != 1 or source['height'] != h or (source['width'] != w):
            continue
        index = next((i for (i, ctx) in enumerate(contexts) if sid in ctx), None)
        if index is None or len(samples[index]) != h * w * k:
            continue
        (off, dtype) = depth[0]
        src = contexts[index][sid]
        if len(src) != h * w * source['stride']:
            continue
        z0 = _field(src, off, dtype, source['stride'], h * w)[::max(1, h * w // 8192)]
        for zfield in target_fields:
            (iz, tz) = zfield
            z1 = _field(samples[index], iz, tz, k, h * w)[::max(1, h * w // 8192)]
            good = (z0 > 0) & np.isfinite(z1) & (z1 > 0)
            if not good.any():
                continue
            ratio = float(np.median(z1[good].astype(np.float64) / z0[good]))
            scale = min((0.001, 0.002, 0.004, 0.005, 0.01, 0.02), key=lambda q: abs(q - ratio))
            for (a, b) in permutations([f for f in target_fields if f != zfield], 2):
                types = [t.str for (_, t) in (a, b, zfield)]
                offsets = [o for (o, _) in (a, b, zfield)]
                for precision in ('<f4', '<f8'):
                    ir = [dict(op='copy', src=int(sid), field=off, dtype=dtype.str, stride=source['stride']), dict(op='lattice', dims=[h, w]), dict(op='quantize', scale=scale), dict(op='reproject', model='pinhole_backproject', intrinsics=calibration), dict(op='cast', intermediate=precision, offsets=offsets, dtypes=types, stride=k)]
                    desc = f'read prior stream {sid} column {off}; z = {scale:g} × depth; project z*(u-cx)/fx, z*(v-cy)/fy, z into offsets {offsets}; {precision} intermediates'
                    answers.append(dict(family='reproject', ops=[n['op'] for n in ir], ir=ir, desc=desc, source=int(sid)))
    return answers

def _render(program, n, ctx):
    (copy, grid, scale, proj, cast) = program['ir']
    if [x['op'] for x in program['ir']] != ['copy', 'lattice', 'quantize', 'reproject', 'cast'] or proj['model'] != 'pinhole_backproject':
        raise ValueError('invalid reprojection expression')
    (h, w) = grid['dims']
    k = cast['stride']
    if n != h * w * k:
        raise ValueError('target dimensions do not match the archived grid')
    source = ctx[copy['src']]
    if len(source) != h * w * copy['stride']:
        raise ValueError('unavailable source grid extent')
    z = _field(source, copy['field'], copy['dtype'], copy['stride'], h * w)
    prec = np.dtype(cast['intermediate'])
    z = z.astype(prec).reshape(h, w) * prec.type(scale['scale'])
    (fx, fy, cx, cy) = map(prec.type, proj['intrinsics'])
    u = np.arange(w, dtype=prec) - cx
    v = np.arange(h, dtype=prec) - cy
    out = np.zeros((h * w, k), np.uint8)
    for (col, off, dtype) in zip((z * u / fx, z * v[:, None] / fy, z), cast['offsets'], cast['dtypes']):
        _field(out, off, dtype, k, h * w)[:] = col.ravel()
    return out

def encode(program, body, ctx):
    pred = _render(program, len(body), ctx)
    delta = np.frombuffer(body, np.uint8).reshape(pred.shape) ^ pred
    misses = int(np.count_nonzero(delta))
    correction = zstd.ZstdCompressor(level=3).compress(np.ascontiguousarray(delta.T)) if misses else b''
    return (b'', correction, len(body) - misses)

def decode(program, state, correction, n, ctx):
    if state:
        raise ValueError('reprojection carries its state in the prior grid')
    out = _render(program, n, ctx)
    if correction:
        xor = np.frombuffer(zstd.ZstdDecompressor().decompress(correction), np.uint8)
        out ^= xor.reshape(out.shape[1], out.shape[0]).T
    return out
