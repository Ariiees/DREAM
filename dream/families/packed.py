"""§4.3. Packed chroma planes."""
import struct
import numpy as np
from dream.families import pixel_planes as cc
from dream.families import mosaic as cm
from dream.families import planes as planes
from dream.parameters import CODERS

def separate(body, shape):
    (h, w) = shape
    a = np.frombuffer(body, 'u1').reshape(h, w // 2, 4)
    y = np.empty((h, w), 'u1')
    (y[:, ::2], y[:, 1::2]) = (a[:, :, 1], a[:, :, 3])
    return (y, a[:, :, 0], a[:, :, 2])

def merge(y, u, v):
    a = np.empty((*u.shape, 4), 'u1')
    (a[:, :, 0], a[:, :, 1], a[:, :, 2], a[:, :, 3]) = (u, y[:, ::2], v, y[:, 1::2])
    return a.tobytes()

def candidates(layout, samples):
    if layout.get('packing') != 'uyvy' or layout['width'] % 2:
        return []
    (h, w) = (layout['height'], layout['width'])
    if len(samples[0]) != h * w * 2:
        return []
    base = dict(family='packed', shape=[h, w], ir=[], ops=['permute'])
    models = [dict(base, coders=[coder] * 3, desc='packed planes ' + coder) for coder in CODERS]
    models.append(dict(base, select_packed=True, desc='packed planes by charged size'))
    (model, _) = cm.fit(np.frombuffer(samples[0], 'u1').reshape(h, -1))
    models.append(dict(base, model=model, ops=['lattice', 'color', 'cast'], desc='mosaic, demosaic and affine color'))
    return models

def encode_parts(p, body, threads=1):
    """Return separately addressable measurement planes and the certified correction input."""
    (h, w) = p['shape']
    if 'model' in p:
        rows = np.frombuffer(body, 'u1').reshape(h, w * 2)
        mosaic = cm.mosaic(rows, p['model'])
        delta = rows - cm.predict(mosaic, p['model'])
        return ([cc.encode_plane(mosaic, 'ffv1')], cc.pack_corr(delta), delta.size - int(np.count_nonzero(delta)))
    blobs = [planes.compress(a, c, threads=threads) for (a, c) in zip(separate(body, p['shape']), p['coders'], strict=True)]
    return (blobs, b'', len(body))

def decode_parts(p, blobs, corr, threads=1):
    (h, w) = p['shape']
    if 'model' in p:
        mosaic = cc.decode_plane(blobs[0], (h, w), 'ffv1')
        return (cm.predict(mosaic, p['model']) + cc.unpack_corr(corr, (h, w * 2))).tobytes()
    values = [planes.decompress(blob, (h, w if i == 0 else w // 2), 'u1', coder, threads=threads) for (i, (blob, coder)) in enumerate(zip(blobs, p['coders'], strict=True))]
    return merge(*values)

def encode(p, body, ctx):
    (blobs, corr, exact) = encode_parts(p, body)
    if 'model' in p:
        return (blobs[0], corr, exact)
    return (struct.pack('<III', *(len(b) for b in blobs)) + b''.join(blobs), corr, exact)

def decode(p, state, corr, n, ctx):
    if 'model' in p:
        return decode_parts(p, [state], corr)
    sizes = struct.unpack_from('<III', state)
    pos = 12
    blobs = []
    for length in sizes:
        blobs.append(state[pos:pos + length])
        pos += length
    if pos != len(state):
        raise ValueError('invalid packed plane extent')
    return decode_parts(p, blobs, corr)

def select_coders(programs, rows, load):
    for p in programs:
        if not p.pop('select_packed', False):
            continue
        costs = np.zeros((3, len(CODERS)), dtype=np.int64)
        for row in rows:
            for (i, a) in enumerate(separate(load(row)[1], p['shape'])):
                for (j, coder) in enumerate(CODERS):
                    costs[i, j] += len(planes.compress(a, coder))
        p['coders'] = [CODERS[j] for j in costs.argmin(axis=1)]
