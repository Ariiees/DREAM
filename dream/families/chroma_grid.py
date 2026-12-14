"""§4.3. Chroma grid geometry and interpolation, Eq. (3)."""
import numpy as np

def geometry(p):
    (h, w, _, _) = p['shape']
    (sy, dy, dx) = p['grid']
    (top, left) = (-dy % sy, -dx % 2)
    return (sy, top, left, (h + top + sy - 1) // sy * sy, (w + left + 1) // 2 * 2)

def dimensions(p):
    (sy, _, _, h, w) = geometry(p)
    shapes = [(h, w), (h // sy, w // 2), (h // sy, w // 2)]
    if p['shape'][2] == 4 and p['alpha'] is None:
        shapes.append(tuple(p['shape'][:2]))
    return shapes

def expand(values, axis, site):
    if site == 'point':
        return np.repeat(values, 2, axis)
    a = np.moveaxis(values, axis, 0).astype('u2')
    before = np.concatenate((a[:1], a[:-1]))
    after = np.concatenate((a[1:], a[-1:]))
    out = np.empty((2 * len(a), *a.shape[1:]), dtype='u1')
    if site == 'center':
        out[::2] = (3 * a + before + 2) // 4
        out[1::2] = (3 * a + after + 2) // 4
    else:
        out[::2] = a
        out[1::2] = (a + after + 1) // 2
    return np.moveaxis(out, 0, axis)
