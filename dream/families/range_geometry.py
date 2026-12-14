"""§4.3. Range quantization and firing phase, Eq. (2)."""
from functools import lru_cache
from itertools import combinations
import json
import struct
import numpy as np
from dream.entropy import codec
from dream.families.projection import _record_array, _column

def cloud_layout(l):
    fields = l['fields']
    return l['stride'] >= 12 and sum((np.dtype(t).kind == 'f' for (_, t) in fields)) >= 3 and all((0 <= off and off + np.dtype(t).itemsize <= l['stride'] for (off, t) in fields))

def scan_clock(v):
    x = v.astype('f8', copy=False)
    x = x[np.isfinite(x)]
    if len(x) < 32 or np.ptp(x) == 0:
        return False
    delta = np.diff(x)
    nz = delta[delta != 0]
    if len(nz) < 16:
        return False
    if max(np.mean(nz > 0), np.mean(nz < 0)) > 0.97:
        return True
    stride = max(1, len(x) // 64)
    lag = x[stride:] - x[:-stride]
    return max(np.mean(lag >= 0), np.mean(lag <= 0)) > 0.995 and abs(np.median(x[-stride:]) - np.median(x[:stride])) > 0.8 * np.ptp(x)

def admissible(p, l, body):
    if p['family'] != 'projection' or not cloud_layout(l):
        return True
    raw = _record_array(body, l['stride'])
    roles = p['ir']['layout']['roles']
    return not any((scan_clock(_column(raw, *roles[k])) for k in 'xyz'))

def radial_fit(v, r):
    valid = np.isfinite(r) & (r > 0) & (v > 0)
    if valid.sum() < 64:
        return None
    x = v[valid].astype('f8')
    y = r[valid]
    (lo, hi) = np.quantile(x, [0.1, 0.9])
    if hi <= lo:
        return None
    low = x <= lo
    high = x >= hi
    denom = np.median(x[high]) - np.median(x[low])
    scale = (np.median(y[high]) - np.median(y[low])) / denom
    if not np.isfinite(scale) or scale <= 0:
        return None
    offset = float(np.median(y - x * scale))
    error = np.abs(y - (scale * x + offset))
    if np.quantile(error, 0.95) > max(4 * scale, 0.003 * (np.quantile(y, 0.9) - np.quantile(y, 0.1)), 0.003):
        return None
    return (float(scale), offset)

def rings(v, organized):
    if v.dtype.kind not in 'ui' or v.min() < 0 or v.max() > 255:
        return False
    (u, c) = np.unique(v, return_counts=True)
    if not 2 <= len(u) <= 256 or np.median(c) < 4:
        return False
    if not organized:
        if np.count_nonzero(np.diff(v)) < 2 * len(u):
            return False
    return int(u[-1] - u[0]) <= 2 * len(u)

def address(p, raw):
    beams = _column(raw, *p['ring']).astype(np.intp)
    if beams.max(initial=0) >= len(p['elevation']):
        raise ValueError('Unseen beam')
    if p['organization'] == 'time':
        t = _column(raw, *p['clock']).astype('f8')
        if not np.isfinite(t).all():
            raise ValueError('Nonfinite firing clock')
        bins = np.rint((t - t.min()) / p['firing_step'] - np.asarray(p['phase'])[beams]).astype('i8')
        (_, group) = np.unique(bins, return_inverse=True)
    else:
        if len(raw) != p['rows'] * p['cols']:
            raise ValueError('Grid dimensions changed')
        pos = np.arange(len(raw))
        group = pos % p['cols'] if p['organization'] == 'rows' else pos // p['rows']
    return (beams, group)

def period(t, b):
    intervals = []
    for k in np.unique(b):
        vals = t[b == k].astype('f8')
        steps = np.diff(vals)
        pos = steps[steps > 0]
        if len(pos) > 8:
            intervals.append(np.median(pos))
    value = float(np.median(intervals)) if intervals else 0.0
    return value if value > 0 and np.isfinite(value) else None

def groups_angle(az, group, valid):
    count = int(group.max()) + 1
    return np.arctan2(np.bincount(group[valid], weights=np.sin(az[valid]), minlength=count), np.bincount(group[valid], weights=np.cos(az[valid]), minlength=count))

def wrap(angle):
    return np.arctan2(np.sin(angle), np.cos(angle))

def clock_phase(p, raw, group):
    if 'angular_rate' not in p:
        return 0.0
    t = _column(raw, *p['clock']).astype('f8')
    centers = np.bincount(group, weights=t) / np.bincount(group)
    return p['angular_rate'] * (t - centers[group])

def with_firing_phase(p, a):
    (beam, group) = address(p, a)
    t = _column(a, *p['clock']).astype('f8')
    (x, y, z) = (_column(a, *k).astype('f8') for k in p['axes'])
    az = np.arctan2(y, x)
    valid = np.isfinite(x) & np.isfinite(y) & np.isfinite(z) & ((x != 0) | (y != 0))
    centers = np.bincount(group, weights=t) / np.bincount(group)
    base = groups_angle(az - np.asarray(p['theta'])[beam], group, valid)
    populated = np.bincount(group, weights=valid, minlength=len(centers)) > 0
    times = centers[populated]
    angles = np.unwrap(base[populated])
    gap = max(1, len(times) // 32)
    if len(times) <= gap:
        return None
    dt = times[gap:] - times[:-gap]
    ok = dt > 0
    if not ok.any():
        return None
    rate = float(np.median((angles[gap:] - angles[:-gap])[ok] / dt[ok]))
    q = dict(p, angular_rate=rate, desc=p['desc'] + ', fitted within-firing angular rate')
    shifted = az - clock_phase(q, a, group)
    base = groups_angle(shifted - np.asarray(p['theta'])[beam], group, valid)
    q['theta'] = medians(wrap(shifted - base[group]), beam, len(p['theta']), valid).tolist()
    return q

def medians(values, beam, n, valid):
    return np.asarray([np.median(values[(beam == i) & valid]) if np.any((beam == i) & valid) else 0.0 for i in range(n)])

def model(a, layout, axes, ring, time, radial, use_grid):
    (x, y, z) = (_column(a, *i).astype('f8') for i in axes)
    r = np.hypot(np.hypot(x, y), z)
    valid = np.isfinite(r) & (r > 0)
    if valid.sum() < 64:
        return None
    b = _column(a, *ring).astype(np.intp)
    nbeams = int(b.max()) + 1
    p = dict(family='range_geometry', ops=['lattice', 'quantize', 'lookup', 'trig', 'cast', 'permute'], axes=axes, ring=ring, stride=layout['stride'], elevation=[0.0] * nbeams, theta=[0.0] * nbeams, angle_tick=0.01, range_source=None, range_offset=0.0)
    if use_grid:
        p.update(rows=layout['height'], cols=layout['width'], organization='rows' if len(np.unique(b[:layout['width']])) == 1 else 'columns')
    else:
        t = _column(a, *time).astype('f8')
        dt = period(t, b)
        if not dt:
            return None
        p.update(clock=time, organization='time', firing_step=dt, phase=[0.0] * nbeams)
        p['ops'].append('time')
    if radial:
        (role, (scale, offset)) = radial
        p.update(range_source=role, range_scale=scale, range_offset=offset, qtype=role[1])
    else:
        choices = (0.001, 0.002, 0.004)
        dist = r[valid]
        q = min(choices, key=lambda step: np.median(np.abs(dist / step - np.rint(dist / step))))
        p.update(range_scale=q, qtype='<u2' if np.nanmax(dist) / q < 65535 else '<u4')
    (beam, group) = address(p, a)
    if len(np.unique(group)) >= len(a) * 0.8 or len(np.unique(group)) < 2:
        return None
    az = np.arctan2(y, x)
    el = np.arctan2(z, np.hypot(x, y))
    p['elevation'] = medians(el, beam, nbeams, valid).tolist()
    base = groups_angle(az, group, valid)
    p['theta'] = medians(wrap(az - base[group]), beam, nbeams, valid).tolist()
    measured = 'recorded radial column ' + str(p['range_source'][0]) if radial else 'quantized Cartesian radius'
    p['desc'] = f"{measured}; beam column {ring[0]}, {p['organization']} firing groups; axes " + ','.join((str(spec[0]) for spec in axes))
    return p

def lane_indices(p):
    xyz = [i for (off, t) in p['axes'] for i in range(off, off + np.dtype(t).itemsize)]
    owned = set(xyz)
    if p['range_source']:
        (off, t) = p['range_source']
        owned.update(range(off, off + np.dtype(t).itemsize))
    return (xyz, [i for i in range(p['stride']) if i not in owned])

def geometry(p, a):
    (beam, group) = address(p, a)
    (x, y, z) = (_column(a, *k).astype('f8') for k in p['axes'])
    r = np.hypot(np.hypot(x, y), z)
    valid = np.isfinite(r) & (r > 0)
    if p['range_source']:
        q = np.ascontiguousarray(_column(a, *p['range_source']))
    else:
        scaled = np.rint(np.where(valid, r, 0) / p['range_scale'])
        if scaled.max(initial=0) > np.iinfo(p['qtype']).max:
            raise ValueError('Range outside fitted domain')
        q = scaled.astype(p['qtype'])
    theta = np.asarray(p['theta'])[beam]
    az = groups_angle(np.arctan2(y, x) - theta - clock_phase(p, a, group), group, valid)
    count = int(round(360 / p['angle_tick']))
    codes = (np.rint(np.degrees(az) / p['angle_tick']).astype('i8') % count).astype('<u2' if count < 65536 else '<u4')
    return (q, codes, beam, group)

def predict(p, out, q, codes, beams, groups):
    el = np.asarray(p['elevation'])[beams]
    az = np.radians(codes.astype('f8') * p['angle_tick'])[groups] + np.asarray(p['theta'])[beams] + clock_phase(p, out, groups)
    distance = np.where(q != 0, q.astype('f8') * p['range_scale'] + p['range_offset'], 0.0)
    horiz = distance * np.cos(el)
    for (axis, value) in zip(p['axes'], (horiz * np.cos(az), horiz * np.sin(az), distance * np.sin(el))):
        _column(out, *axis)[:] = value
    return out

def prediction(p, body):
    a = _record_array(body, p['stride'])
    (q, codes, beam, group) = geometry(p, a)
    return predict(p, a.copy(), q, codes, beam, group)

def encode(p, body, ctx):
    a = _record_array(body, p['stride'])
    (xyz, side) = lane_indices(p)
    (q, codes, beam, group) = geometry(p, a)
    predicted = predict(p, a.copy(), q, codes, beam, group)
    delta = np.ascontiguousarray((a[:, xyz] ^ predicted[:, xyz]).T)
    blocks = [codec.compress(np.ascontiguousarray(q)), codec.compress(codes), codec.compress(np.ascontiguousarray(a[:, side].T))]
    header = struct.pack('<III', *(len(v) for v in blocks))
    misses = np.count_nonzero(delta)
    return (header + b''.join(blocks), codec.compress(delta) if misses else b'', int(a.size - misses))

def decode(p, state, corr, n, ctx):
    sizes = struct.unpack_from('<III', state)
    pos = 12
    blocks = []
    for size in sizes:
        blocks.append(codec.decompress(memoryview(state)[pos:pos + size]))
        pos += size
    if pos != len(state) or n % p['stride']:
        raise ValueError('Invalid state framing')
    q = np.frombuffer(blocks[0], p['qtype'])
    a = np.zeros((n // p['stride'], p['stride']), 'u1')
    (xyz, side) = lane_indices(p)
    a[:, side] = np.frombuffer(blocks[2], 'u1').reshape(len(side), len(a)).T
    if p['range_source']:
        _column(a, *p['range_source'])[:] = q
    codes = np.frombuffer(blocks[1], '<u2' if int(round(360 / p['angle_tick'])) < 65536 else '<u4')
    (beams, groups) = address(p, a)
    predict(p, a, q, codes, beams, groups)
    if corr:
        a[:, xyz] ^= np.frombuffer(codec.decompress(corr), 'u1').reshape(len(xyz), len(a)).T
    return a

def candidates(layout, body):
    if not cloud_layout(layout) or len(body) % layout['stride']:
        return []
    a = _record_array(body, layout['stride'])
    if len(a) < 256:
        return []
    f = layout['fields']
    col = {i: _column(a, i, t) for (i, t) in f}
    spatial = [(i, t) for (i, t) in f if np.dtype(t).kind == 'f' and (not scan_clock(col[i])) and np.any(np.isfinite(col[i]) & (col[i] != np.rint(col[i])))]
    organized = layout['height'] > 1 and layout['height'] * layout['width'] == len(a)
    beam = [(i, t) for (i, t) in f if rings(col[i], organized)]
    clocks = [(i, t) for (i, t) in f if scan_clock(col[i]) and len(np.unique(col[i])) > 32]
    if not beam or (not organized and (not clocks)):
        return []
    best = {}
    for triplet in combinations(spatial, 3):
        radius = np.sqrt(sum((col[i].astype('f8') ** 2 for (i, _) in triplet)))
        radial = [((i, t), fit) for (i, t) in f if np.dtype(t).kind in 'ui' and col[i].max() > 255 and ((fit := radial_fit(col[i], radius)) is not None)]
        if organized and (not radial):
            continue
        for vertical in (2, 1, 0):
            axes = [v for (j, v) in enumerate(triplet) if j != vertical] + [triplet[vertical]]
            for b in beam:
                for t in [None] if organized else clocks:
                    if t == b:
                        continue
                    for rad in radial if organized else [None, *radial]:
                        p = model(a, layout, axes, b, t, rad, organized)
                        if not p:
                            continue
                        variants = [p]
                        if not organized:
                            phased = with_firing_phase(p, a)
                            if phased is not None:
                                variants.append(phased)
                        for v in variants:
                            (state, corr, _) = encode(v, body, {})
                            cost = len(json.dumps(v, sort_keys=True, separators=(',', ':')).encode()) + len(state) + len(corr)
                            group = (v['organization'], bool(rad), 'angular_rate' in v)
                            if group not in best or cost < best[group][0]:
                                best[group] = (cost, v)
    return [p for (_, p) in best.values()]
