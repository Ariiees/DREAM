"""§6.2. Eligible typed-array formats and certified residuals."""
from baselines.best_per_topic.codecs import png, jpeg_xl, jpeg_ls, fpzip_lossless, rvl as rvl_adapter, laz, draco
from functools import lru_cache
import ctypes
import struct
import numpy as np
import zstandard as zs
from dream.parameters import BUILD
IMAGE = {'mono8': ('u1', 1), '8uc1': ('u1', 1), 'mono16': ('u2', 1), '16uc1': ('u2', 1), '8uc3': ('u1', 3), '8uc4': ('u1', 4), '32fc1': ('f4', 1), 'depth16': ('u2', 1)}
for (prefix, lanes) in [('rgb', 3), ('bgr', 3), ('rgba', 4), ('bgra', 4)]:
    for bits in (8, 16):
        IMAGE[prefix + str(bits)] = ('u' + str(bits // 8), lanes)
for enc in ('yuv422', 'uyvy', 'yuyv', 'yuv422_yuy2'):
    IMAGE[enc] = ('u1', 2)
TYPES = {1: 'i1', 2: 'u1', 3: 'i2', 4: 'u2', 5: 'i4', 6: 'u4', 7: 'f4', 8: 'f8'}
SETTINGS = {'PNG': ('default', 'max'), 'JPEG-XL': ('default', 'max'), 'JPEG-LS': ('lossless',), 'H264-RGB': ('default', 'max'), 'RVL': ('lossless',), 'fpzip': ('lossless',), 'LAZ-xyz': ('lossless',), 'LAZ-extra': ('lossless',), 'Draco': ('default', 'max')}
VIDEO = 'H264-RGB'

def base(mode):
    return mode.split('/', 1)[0]

def options(info):
    if not info:
        return ()
    if 'fields' in info:
        families = ['LAZ-xyz', 'LAZ-extra', 'Draco', 'fpzip']
    else:
        enc = info['enc'].lower()
        if enc == '32fc1':
            families = ['fpzip']
        elif enc in ('16uc1', 'depth16'):
            families = ['PNG', 'RVL']
        elif enc in IMAGE or enc.startswith('bayer_'):
            families = ['PNG', 'JPEG-XL', 'JPEG-LS', VIDEO]
            if enc == 'mono16':
                families.append('RVL')
        else:
            return ()
    return tuple((f'{f}/{p}' for f in families for p in SETTINGS[f]))

def section(*parts):
    return b''.join((struct.pack('<I', len(p)) + p for p in parts))

def split(blob):
    at = 0
    v = []
    while at < len(blob):
        (n,) = struct.unpack_from('<I', blob, at)
        at += 4
        if at + n > len(blob):
            raise ValueError('Truncated codec section')
        v.append(bytes(blob[at:at + n]))
        at += n
    return v

def image_layout(d):
    enc = d['enc'].lower()
    (dtype, lanes) = IMAGE.get(enc, ('u2' if enc.endswith('16') else 'u1', 1))
    return (np.dtype(('>' if d.get('endian') else '<') + dtype), lanes)

def image_parts(wire, d):
    (off, n, w, h, step) = (d[k] for k in ('off', 'n', 'w', 'h', 'step'))
    (dt, ch) = image_layout(d)
    row = w * ch * dt.itemsize
    if row > step or n != step * h or off + n > len(wire):
        raise ValueError('Invalid image extent')
    rows = np.frombuffer(wire, 'u1', n, off).reshape(h, step)
    pixels = np.ascontiguousarray(rows[:, :row]).view(dt).reshape(h, w, ch)
    if ch == 2:
        pixels = pixels.reshape(h, w * 2)
    if ch == 1:
        pixels = pixels[:, :, 0]
    env = wire[:off] + rows[:, row:].tobytes() + wire[off + n:]
    return (pixels.astype(dt.newbyteorder('='), copy=False), env)

def image_wire(values, env, d):
    off = d['off']
    (h, w, step) = (d[k] for k in ('h', 'w', 'step'))
    (dt, ch) = image_layout(d)
    row = w * dt.itemsize * ch
    pads = (step - row) * h
    body = np.empty((h, step), 'u1')
    vals = np.ascontiguousarray(values.astype(dt, copy=False))
    body[:, :row] = vals.view('u1').reshape(h, row)
    body[:, row:] = np.frombuffer(env, 'u1', pads, off).reshape(h, step - row)
    return env[:off] + body.tobytes() + env[off + pads:]

@lru_cache(1)
def rvl():
    lib = ctypes.CDLL(str(BUILD / 'librvl.so'))
    for (func, ret) in [(lib.rvl_pack, ctypes.c_size_t), (lib.rvl_unpack, ctypes.c_int)]:
        func.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        func.restype = ret
    return lib

def image_encode(mode, wire, d):
    (data, env) = image_parts(wire, d)
    kind = base(mode)
    maximal = mode.endswith('/max')
    if kind == 'PNG':
        b = png.image_encode(data, maximal)
    elif kind == 'JPEG-XL':
        b = jpeg_xl.image_encode(data, maximal)
    elif kind == 'JPEG-LS':
        b = jpeg_ls.image_encode(data)
    elif kind == 'fpzip':
        b = fpzip_lossless.image_encode(data)
    elif kind == 'RVL':
        b = rvl_adapter.image_encode(data)
    else:
        raise ValueError(kind)
    return section(env, b)

def image_decode(mode, blob, d):
    (env, b) = split(blob)
    kind = base(mode)
    if kind == 'PNG':
        a = png.image_decode(b)
    elif kind == 'JPEG-XL':
        a = jpeg_xl.image_decode(b)
    elif kind == 'JPEG-LS':
        a = jpeg_ls.image_decode(b)
    elif kind == 'fpzip':
        a = fpzip_lossless.image_decode(b)
    elif kind == 'RVL':
        a = rvl_adapter.image_decode(b, d)
    else:
        raise ValueError(kind)
    return image_wire(a, env, d)

def cloud_rows(wire, d):
    (off, n, w, h, step) = (d[k] for k in ('off', 'n', 'w', 'h', 'step'))
    row = d.get('row', w * step)
    if n != h * row or row < w * step:
        raise ValueError('Invalid cloud row extent')
    body = np.frombuffer(wire, 'u1', n, off).reshape(h, row)
    env = wire[:off] + body[:, w * step:].tobytes() + wire[off + n:]
    return (np.ascontiguousarray(body[:, :w * step]).reshape(w * h, step), env)

def column(table, d, name):
    (at, k) = d['fields'][name]
    dt = np.dtype(('>' if d.get('endian') else '<') + TYPES[k])
    return np.ndarray((len(table),), dt, table, at, (d['step'],))

def floats(d):
    return [name for (name, (at, k)) in sorted(d['fields'].items(), key=lambda pair: (pair[1][0], pair[0])) if k in (7, 8)]

def cloud_codec(mode, table, d):
    kind = base(mode)
    (n, step) = table.shape
    if not n:
        raise ValueError('Empty point array')
    if kind.startswith('LAZ'):
        return laz.cloud_codec(table, d, n, step, kind)
    if kind == 'Draco':
        return draco.cloud_codec(mode, table, d)
    if kind == 'fpzip':
        return fpzip_lossless.cloud_codec(table, d)
    raise ValueError(kind)

def cloud_prediction(mode, b, d):
    kind = base(mode)
    n = d['h'] * d['w']
    out = np.zeros((n, d['step']), 'u1')
    if kind.startswith('LAZ'):
        out = laz.cloud_prediction(b, d, n, out, kind)
    elif kind == 'Draco':
        out = draco.cloud_prediction(b, d, n, out)
    elif kind == 'fpzip':
        out = fpzip_lossless.cloud_prediction(b, d, n, out)
    return out

def encode(mode, wire, d):
    if 'fields' not in d:
        return image_encode(mode, wire, d)
    (rows, env) = cloud_rows(wire, d)
    b = cloud_codec(mode, rows, d)
    pred = cloud_prediction(mode, b, d)
    repair = (rows ^ pred).T.copy()
    return section(env, b, zs.compress(repair, 3) if repair.any() else b'')

def decode(mode, blob, d):
    if 'fields' not in d:
        return image_decode(mode, blob, d)
    (env, b, repair) = split(blob)
    pred = cloud_prediction(mode, b, d)
    if repair:
        pred ^= np.frombuffer(zs.decompress(repair), 'u1').reshape(pred.shape[::-1]).T
    (off, w, h, step) = (d[k] for k in ('off', 'w', 'h', 'step'))
    row = d.get('row', w * step)
    body = np.empty((h, row), 'u1')
    body[:, :w * step] = pred.reshape(h, -1)
    pad = (row - w * step) * h
    body[:, w * step:] = np.frombuffer(env, 'u1', pad, off).reshape(h, row - w * step)
    return env[:off] + body.tobytes() + env[off + pad:]
from baselines.best_per_topic.codecs.h264_rgb import encode_gop, decode_gop
