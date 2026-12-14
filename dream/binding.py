"""§4.2. Bind coordinate, range, beam and firing roles from field values."""
from dream.families import beams
import numpy as np
from itertools import combinations
TYPES = {np.dtype(t): i + 1 for (i, t) in enumerate(('u1', '<u2', '<u4', '<f4', '<f8'))}

def _record_array(body, stride):
    return np.frombuffer(body, np.uint8).reshape(-1, stride)

def _column(a, offset, dtype):
    return np.ndarray(shape=(len(a),), dtype=dtype, buffer=a, offset=offset, strides=(a.shape[1],))

def _find_operands(layout, body, ring_first=False):
    stride = int(layout['stride'])
    if not stride or len(body) % stride:
        return None
    a = _record_array(body, stride)
    if len(a) < 2 * min(beams.PERIODS):
        return None
    fields = [(int(k), np.dtype(t)) for (k, t) in layout['fields']]
    if any((k < 0 or k + t.itemsize > stride for (k, t) in fields)):
        return None
    if len(fields) < 3 or any((t not in TYPES for (_, t) in fields)):
        return None
    all_cols = [(k, _column(a, k, t)) for (k, t) in fields]

    def narrow_domain(v):
        finite = v[np.isfinite(v)]
        if len(finite) < 2:
            return False
        span = np.ptp(finite.astype('f8'))
        return span > 0 and np.min(abs(finite)) > 1000000.0 * span
    axes = []
    for (k, v) in all_cols:
        sample = v[:8192]
        valid = sample[np.isfinite(sample)]
        if len(valid) > 8 and np.ptp(valid.astype('f8')) and np.any(valid != np.rint(valid)):
            if not narrow_domain(valid) and np.any(np.diff(valid) > 0) and np.any(np.diff(valid) < 0):
                axes.append((k, v))
    integer_axes = len(axes) < 3
    if integer_axes:
        axes = [(k, v) for (k, v) in all_cols if len(np.unique(v[:8192])) > 8]
    if len(axes) < 3:
        return None
    (width, height) = (int(layout.get('width', 0)), int(layout.get('height', 0)))
    traversals = ['record']
    if width * height == len(a) and width > 1 and (height > 1):
        traversals.append('transpose')
    winner = None
    for triplet in combinations(axes, 3):
        for vertical in (2, 1, 0):
            ordered = [val for (j, val) in enumerate(triplet) if j != vertical] + [triplet[vertical]]
            for traversal in traversals:
                cols = [v.reshape(height, width).T.ravel() if traversal == 'transpose' else v for (_, v) in ordered]
                (x, y, z) = [v[:8192].astype(np.float64) for v in cols]
                horizontal = np.hypot(x, y)
                valid = np.isfinite(horizontal) & np.isfinite(z) & ((horizontal > 0) | (z != 0))
                if np.count_nonzero(valid) < 16:
                    continue
                angles = np.where(valid, np.arctan2(z, horizontal), np.nan)
                for period in beams.PERIODS:
                    n = len(angles) // period
                    if n < 2:
                        continue
                    grid = angles[:n * period].reshape(n, period)
                    center = beams._median(grid, 0)
                    err = float(np.nanquantile(np.abs(grid - center), 0.9))
                    if np.isfinite(err) and (winner is None or err + 1e-09 < winner[0]):
                        winner = (err, [k for (k, _) in ordered], traversal)
    if winner is None or (integer_axes and winner[0] > 0.5):
        return None
    (xyz, traversal) = winner[1:]
    typ = dict(fields)
    cols = dict(all_cols)
    extra = [k for (k, _) in fields if k not in xyz]

    def take(role, choices, key):
        if choices:
            off = max(choices, key=key)
            extra.remove(off)
            roles[role] = off

    def sample(k):
        return cols[k][:8192].astype(np.float64)
    roles = dict(zip('xyz', xyz))
    length = np.hypot(np.hypot(sample(xyz[0]), sample(xyz[1])), sample(xyz[2]))

    def radial(k):
        v = sample(k)
        valid = np.isfinite(length) & (length > 0) & (v > 0)
        if not valid.any():
            return (0, 1)
        scale = float(np.median(v[valid] / length[valid]))
        scale = min((1, 100, 1000), key=lambda x: abs(x - scale))
        return (np.mean(np.abs(v[valid] - length[valid] * scale) <= max(0.51, scale * 0.0001)), scale)
    fits = {k: radial(k) for k in extra}
    take('range', [k for k in extra if fits[k][0] > 0.99 and np.ptp(sample(k)) > 0], lambda k: fits[k][0])

    def clocklike(k):
        dif = np.diff(sample(k))
        nz = dif[dif != 0]
        return narrow_domain(sample(k)) or (len(nz) > 2 and (np.mean(nz > 0) > 0.97 or np.mean(nz < 0) > 0.97))
    if not ring_first:
        take('time', [k for k in extra if clocklike(k)], lambda k: (np.ptp(sample(k)) > 0, -k))

    def periodic(k):
        v = sample(k)
        return max((np.mean(v[n:] == v[:-n]) for n in beams.PERIODS))
    integers = [k for k in extra if np.all(np.isfinite(sample(k)) & (sample(k) == np.rint(sample(k)))) and sample(k).min() >= 0]
    take('ring', [k for k in integers if sample(k).max() < 256 and periodic(k) > 0.98], lambda k: (np.ptp(sample(k)) > 0, periodic(k), -k))
    if ring_first:
        take('time', [k for k in extra if clocklike(k)], lambda k: (np.ptp(sample(k)) > 0, -k))
    take('intensity', [k for k in extra if np.all(np.isfinite(sample(k)))], lambda k: (np.ptp(sample(k)) > 0, typ[k].kind == 'f', -k))
    spec = {name: [int(k), typ[k].str] for (name, k) in roles.items()}
    alias = {}
    unbound = []
    for k in extra:
        same = next((n for (n, off) in roles.items() if np.array_equal(cols[k], cols[off])), None)
        if same:
            alias[str(k)] = [typ[k].str, same]
        else:
            unbound.append([k, typ[k].str])
    used = {i for (k, t) in fields for i in range(k, k + t.itemsize)}
    pad = [i for i in range(stride) if i not in used]
    return dict(stride=stride, roles=spec, aliases=alias, unbound=unbound, pad=pad, pad_values=[int(a[0, i]) for i in pad], traversal=traversal, width=width if traversal == 'transpose' else 0, range_scale=fits[roles['range']][1] if 'range' in roles else 1)
