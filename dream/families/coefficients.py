"""§4.3. Fit integer colour coefficients, Eq. (3)."""
from itertools import product
import json
import numpy as np
from dream.entropy import codec
from dream.families import chroma_grid
from dream.families.depth_lookup import make, value_words, with_coders
from dream.families.colour import expand_grid, forward, inferred, padded

def seeds():
    for (kr, kb) in ((0.299, 0.114), (0.2126, 0.0722)):
        kg = 1 - kr - kb
        for (oy, gain, span) in ((0, 1.0, 1.0), (16, 255 / 219, 255 / 224)):
            mat = np.array([[gain, 0, (2 - 2 * kr) * span], [gain, -kb * (2 - 2 * kb) / kg * span, -kr * (2 - 2 * kr) / kg * span], [gain, (2 - 2 * kb) * span, 0]])
            yield (mat, np.array([oy, 128, 128]))

def closest_integer(r, target):
    """Sphere enumeration for a 3x3 upper-triangular least-squares system."""
    continuous = np.linalg.solve(r, target)
    best = np.rint(continuous).astype('i8')
    work = best.copy()
    radius = float(np.sum((r @ best - target) ** 2))

    def visit(j, remaining):
        nonlocal best, radius
        if j < 0:
            if remaining < radius:
                radius = remaining
                best = work.copy()
            return
        center = (target[j] - r[j, j + 1:] @ work[j + 1:]) / r[j, j]
        bound = np.sqrt(max(0.0, radius - remaining)) / abs(r[j, j])
        for v in range(int(np.ceil(center - bound - 1e-09)), int(np.floor(center + bound + 1e-09)) + 1):
            cost = remaining + (r[j, j] * (v - center)) ** 2
            if cost <= radius + 1e-09:
                work[j] = v
                visit(j - 1, cost)
    visit(2, 0.0)
    return best

def geometry_options():
    for sy in (1, 2):
        for (dy, dx) in product(range(sy), range(2)):
            for xs in ('point', 'center', 'cosited'):
                for ys in ('point', 'center', 'cosited') if sy == 2 else ('point',):
                    yield ([sy, dy, dx], xs, ys)

def fits(features, original, seed, initial):
    x = features.reshape(-1, 3).astype('f8')
    y = original.reshape(-1, 3)
    center = x - initial
    slopes = []
    intercepts = []
    for lane in range(3):
        ok = (y[:, lane] > 0) & (y[:, lane] < 255)
        design = np.column_stack((center[ok], np.ones(ok.sum())))
        prior = np.r_[seed[lane], 0.0]
        beta = np.linalg.lstsq(np.vstack((design, np.eye(4))), np.r_[y[ok, lane], prior], rcond=None)[0]
        slopes.append(beta[:3])
        intercepts.append(beta[3])
    offset = np.clip(np.rint(initial - np.linalg.pinv(slopes) @ intercepts), 0, 255).astype('i4')
    for o in (initial, offset) if not np.array_equal(offset, initial) else (initial,):
        systems = []
        for lane in range(3):
            ok = (y[:, lane] > 0) & (y[:, lane] < 255)
            (q, r) = np.linalg.qr(np.vstack((x[ok] - o, np.eye(3))))
            systems.append((r, q.T @ np.r_[y[ok, lane], seed[lane]], q.T @ np.r_[np.ones(ok.sum()), np.zeros(3)]))
        for k in range(6, 17):
            scale = 1 << k
            for rule in ('half-up', 'floor', 'half-even', 'add-then-shift'):
                bias = scale // 2 if rule in ('half-even', 'half-up') else 0
                if rule == 'add-then-shift':
                    raw = (x - o) @ np.rint(seed * scale).T
                    mask = (y > 0) & (y < 255)
                    if np.any(mask):
                        bias = int(np.clip(np.rint(np.median((y * float(scale) - raw)[mask]) + scale / 2), 0, scale - 1))
                shift = 0.5 - bias / scale
                m = np.array([closest_integer(r, t * scale + s * scale * shift) for (r, t, s) in systems])
                for coef in (m, np.rint(seed * scale).astype('i8')):
                    if np.max(np.abs(coef)) > 16 * scale or abs(np.linalg.det(coef / scale)) < 0.01:
                        continue
                    yield (coef.astype('i4'), o, k, rule, bias)

def sample_tiles(raw, size, divisors):
    (h, w) = raw.shape[:2]
    return np.ascontiguousarray(np.concatenate([raw[y:y + size, x:x + size] for (dy, dx) in divisors for (y, x) in [((h - size) * dy // 8 * 2, (w - size) * dx // 8 * 2)]]))

def checked_cost(p, raw, full_pixels):
    from dream.families.colour import invert, render
    program = dict(p, shape=[*raw.shape, p['shape'][3]])
    parts = invert(program, raw)
    pred = render(program, parts)
    correction = raw ^ pred
    charge = sum((len(codec.compress(np.ascontiguousarray(a))) for a in parts))
    if correction.any():
        charge += len(codec.compress(correction))
    return charge * full_pixels / raw.shape[0] / raw.shape[1] + len(json.dumps(p, separators=(',', ':')))

def discover(shape, body, encoding):
    raw = value_words(body, shape)
    (h, w, n, _) = shape
    size = min(8, h // 2 * 2, w // 2 * 2)
    tile = np.ascontiguousarray(np.concatenate([raw[y:y + size, x:x + size] for y in (0, (h - size) // 4 * 2, h - size - (h - size) % 2) for x in (0, (w - size) // 4 * 2, w - size - (w - size) % 2)], axis=0))
    alpha = int(raw[0, 0, 3]) if n == 4 and np.all(raw[:, :, 3] == raw[0, 0, 3]) else None
    directions = [encoding.startswith('bgr')] if encoding.startswith(('rgb', 'bgr')) else [False, True]
    winners = {}
    shortlist = {}
    for (flip, (grid, xs, ys)) in product(directions, geometry_options()):
        desc = 'subsampled chroma and fitted integer colour conversion'
        base = make([*tile.shape, shape[3]], 'color', ['lattice', 'permute', 'color', 'quantize', 'cast'], desc, grid=grid, horizontal=xs, vertical=ys, reverse=flip, alpha=alpha)
        rgb = padded(base, tile)
        (sy, top, left, _, _) = chroma_grid.geometry(base)
        crop = np.s_[top:top + tile.shape[0], left:left + tile.shape[1]]
        starts = list(seeds())
        if xs == ys == 'point':
            pairs = rgb[:, 1::2].astype('i2') - rgb[:, ::2]
            valid = np.any(pairs != 0, axis=-1)
            aligned = valid & (np.ptp(pairs, axis=-1) == 0)
            if np.count_nonzero(aligned) >= max(4, np.count_nonzero(valid) // 4):
                for (seed, o) in list(starts):
                    if o[0]:
                        alt = seed.copy()
                        alt[:, 0] = 1
                        starts.append((alt, np.array([0, 128, 128])))
        for (basis, (mat, origin)) in enumerate(starts):
            arrays = inferred(base, rgb, mat, origin)
            uv = [expand_grid(base, a) for a in arrays[1:]]
            feat = np.stack((arrays[0], *uv), -1)[crop]
            observed = rgb[crop]
            nstate = sum((len(codec.compress(np.ascontiguousarray(a))) for a in arrays))
            scored = set()
            for (m, o, k, rule, bias) in fits(feat, observed, mat, origin):
                ident = (m.tobytes(), o.tobytes(), k, rule, bias)
                if ident in scored:
                    continue
                scored.add(ident)
                rgbhat = forward(feat, m, o, k, rule, bias)
                error = observed ^ rgbhat
                p = dict(base, shape=shape, coefficients=m.tolist(), offset=o.tolist(), k=k, rule=rule, bias=bias, exact_inverse=True)
                cost = nstate + (len(codec.compress(error)) if error.any() else 0) + len(json.dumps(p, separators=(',', ':')))
                tie = (cost, int((error != 0).sum()), k)
                if sy not in winners or tie < winners[sy][0]:
                    winners[sy] = (tie, p)
                key = (sy, basis, xs == ys == 'point')
                overhead = len(json.dumps(p, separators=(',', ':')))
                extrap = ((cost - overhead) * h * w / (tile.shape[0] * tile.shape[1]) + overhead, tie[1])
                if key not in shortlist or extrap < shortlist[key][0]:
                    shortlist[key] = (extrap, p)
    vsize = min(24, h // 2 * 2, w // 2 * 2)
    validation = sample_tiles(raw, vsize, [(0, 1), (1, 3), (2, 0), (2, 2), (3, 1), (3, 4), (4, 3)])
    finalists = [p for (_, p) in winners.values()] + [p for (_, p) in shortlist.values()]
    winners = {}
    for p in finalists:
        sy = p['grid'][0]
        cost = checked_cost(p, validation, h * w)
        if sy not in winners or cost < winners[sy][0]:
            winners[sy] = (cost, p)
    return [with_coders(p, body) for (_, p) in winners.values()]
