"""§4.3, Eq. (4). Invert subsampled chroma and render integer RGB words."""
from functools import lru_cache
import numpy as np
from scipy.linalg import solve_banded
from dream.families import chroma_grid

def forward(yuv, coefficients, offset, k, rule, bias):
    total = (yuv - np.asarray(offset, dtype='i4')) @ np.asarray(coefficients, dtype='i4').T
    return quantized(total, k, rule, bias)

def quantized(total, k, rule, bias):
    scale = 1 << k
    if rule == 'half-even':
        lower = total >> k
        rem = total & scale - 1
        result = lower + ((rem > scale // 2) | (rem == scale // 2) & (lower & 1 != 0))
    else:
        add = 0 if rule == 'floor' else scale // 2 if rule == 'half-up' else bias
        result = total + add >> k
    return np.clip(result, 0, 255).astype('u1')

def expand_grid(p, a):
    a = chroma_grid.expand(a, 1, p['horizontal'])
    return chroma_grid.expand(a, 0, p['vertical']) if p['grid'][0] == 2 else a

def render(p, arrays):
    (_, top, left, _, _) = chroma_grid.geometry(p)
    (y, u, v) = arrays[:3]
    features = np.stack((y, expand_grid(p, u), expand_grid(p, v)), axis=-1)
    rgb = forward(features, p['coefficients'], p['offset'], p['k'], p['rule'], p['bias'])
    (h, w, n, _) = p['shape']
    rgb = rgb[top:top + h, left:left + w]
    if p['reverse']:
        rgb = rgb[:, :, ::-1]
    if n == 3:
        return rgb
    alpha = np.full((h, w), p['alpha'], 'u1') if p['alpha'] is not None else arrays[3]
    return np.dstack((rgb, alpha))

def padded(p, words):
    (_, top, left, hh, ww) = chroma_grid.geometry(p)
    (h, w) = words.shape[:2]
    rgb = words[:, :, :3][:, :, ::-1] if p['reverse'] else words[:, :, :3]
    return np.ascontiguousarray(np.pad(rgb, ((top, hh - h - top), (left, ww - w - left), (0, 0)), mode='edge'))

@lru_cache(maxsize=128)
def weights(n, site):
    t = np.arange(2 * n)
    pos = t / 2 if site == 'cosited' else (t - 0.5) / 2
    pos = np.clip(pos, 0, n - 1)
    i = pos.astype('i4')
    j = np.minimum(i + 1, n - 1)
    b = pos - i
    a = 1 - b
    diagonal = np.bincount(i, weights=a * a, minlength=n) + np.bincount(j, weights=b * b, minlength=n)
    off = np.bincount(i, weights=a * b, minlength=n)[:-1]
    band = np.zeros((3, n))
    band[1] = diagonal
    band[0, 1:] = off
    band[2, :-1] = off
    return (i, j, a, b, band)

def reduce_axis(x, axis, site):
    x = np.moveaxis(x, axis, 0)
    n = len(x) // 2
    if site == 'point':
        return np.moveaxis((x[::2] + x[1::2]) * 0.5, 0, axis)
    (i, j, a, b, band) = weights(n, site)
    shape = x.shape[1:]
    flat = x.reshape(2 * n, -1)
    rhs = np.zeros((n, flat.shape[1]))
    np.add.at(rhs, i, a[:, None] * flat)
    np.add.at(rhs, j, b[:, None] * flat)
    val = solve_banded((1, 1), band, rhs, check_finite=False)
    return np.moveaxis(val.reshape(n, *shape), 0, axis)

def inferred(p, rgb, matrix, offset):
    approx = rgb @ np.linalg.inv(matrix).T + offset
    chroma = reduce_axis(approx[:, :, 1:], 1, p['horizontal'])
    if p['grid'][0] == 2:
        chroma = reduce_axis(chroma, 0, p['vertical'])
    (u, v) = np.clip(np.rint(chroma), 0, 255).astype('u1').transpose(2, 0, 1)
    uv = np.stack((expand_grid(p, u), expand_grid(p, v)), axis=-1)
    ycol = matrix[:, 0]
    y = (rgb - (uv - offset[1:]) @ matrix[:, 1:].T) @ ycol / (ycol @ ycol) + offset[0]
    return [np.clip(np.rint(y), 0, 255).astype('u1'), u, v]

def invert(p, words):
    mat = np.array(p['coefficients']) / (1 << p['k'])
    rgb = padded(p, words)
    arrays = inferred(p, rgb, mat, np.array(p['offset']))
    if p.get('exact_inverse') and p['horizontal'] == p['vertical'] == 'point':
        from dream.families.inverse import refine
        arrays = refine(p, rgb, arrays)
    if words.shape[2] == 4 and p['alpha'] is None:
        arrays.append(words[:, :, 3])
    return arrays
from dream.families.chroma_grid import dimensions

def split_color(p, words):
    arrays = invert(p, words)
    return (arrays, b'', render(p, arrays))
