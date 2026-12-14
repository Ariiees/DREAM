"""§4.3. Entropy coding of measurement planes."""
import struct
from fractions import Fraction
import numpy as np
from dream.entropy import av
from dream.families.pixel_planes import _med_library
import ctypes
from dream.entropy import codec as Z
from dream.entropy import codec as D
from dream.parameters import CODERS

def med(src, decode):
    src = np.ascontiguousarray(src)
    out = np.empty_like(src)
    name = 'med_decode' if decode else 'med_encode'
    if src.dtype.itemsize == 2:
        name += '16'
    fn = getattr(_med_library(), name)
    fn.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_size_t] * 2
    fn(src.ctypes.data, out.ctypes.data, *src.shape)
    return out

def compress(a, coder, threads=1):
    a = np.ascontiguousarray(a)
    if coder == 'med':
        return Z.compress(med(a, False))
    if coder == 'zstd3':
        return Z.compress(a)
    (height, width) = a.shape[:2]
    fmt = 'bgr0' if a.ndim == 3 else 'gray16le' if a.dtype.itemsize == 2 else 'gray'
    ctx = av.CodecContext.create('ffv1', 'w')
    ctx.width = width
    ctx.height = height
    ctx.pix_fmt = fmt
    ctx.thread_count = threads
    if threads > 1:
        ctx.thread_type = 'SLICE'
    ctx.time_base = Fraction(1, 30)
    ctx.gop_size = 1
    ctx.options = {'level': '3', 'slices': '4', 'slicecrc': '1'}
    ctx.open()
    frame = av.VideoFrame.from_ndarray(a, format='rgb24' if a.ndim == 3 else fmt)
    if a.ndim == 3:
        frame = frame.reformat(format='bgr0')
    (pkt,) = ctx.encode(frame) + ctx.encode(None)
    extra = ctx.extradata or b''
    return struct.pack('<H', len(extra)) + extra + bytes(pkt)

def decompress(blob, shape, dtype, coder, threads=1):
    if coder != 'ffv1':
        a = np.frombuffer(D.decompress(blob), dtype).reshape(shape)
        return med(a, True) if coder == 'med' else a
    nx = struct.unpack_from('<H', blob)[0]
    ctx = av.CodecContext.create('ffv1', 'r')
    (ctx.height, ctx.width) = shape[:2]
    ctx.pix_fmt = 'bgr0' if len(shape) == 3 else 'gray16le' if np.dtype(dtype).itemsize == 2 else 'gray'
    ctx.extradata = blob[2:2 + nx]
    ctx.thread_count = threads
    ctx.thread_type = 'SLICE'
    ctx.open()
    (frame,) = ctx.decode(av.Packet(blob[2 + nx:]))
    fmt = 'rgb24' if len(shape) == 3 else 'gray16le' if np.dtype(dtype).itemsize == 2 else 'gray'
    return frame.to_ndarray(format=fmt).reshape(shape)

def separate(p, state):
    (h, w, k) = p['shape']
    if p.get('direct'):
        return [state.view('u2' if k == 2 else 'u1').reshape((h, w, 3) if k == 3 else (h, w))]
    nodes = {n['op']: n for n in p['ir']}
    if 'color' in nodes:
        a = state.reshape(4, h, w // 2)
        y = np.empty((h, w), 'u1')
        y[:, ::2] = a[0]
        y[:, 1::2] = a[2]
        return [y, a[1], a[3]]
    grid = nodes['lattice']
    return [state.view(grid['dtype']).reshape((h + grid['sy'] - 1) // grid['sy'], -1)]

def shapes(p):
    (h, w, k) = p['shape']
    if p.get('direct'):
        return [((h, w, 3) if k == 3 else (h, w), 'u2' if k == 2 else 'u1')]
    nodes = {n['op']: n for n in p['ir']}
    if 'color' in nodes:
        return [((h, x), 'u1') for x in (w, w // 2, w // 2)]
    l = nodes['lattice']
    return [(((h + l['sy'] - 1) // l['sy'], (w + l['sx'] - 1) // l['sx']), l['dtype'])]

def pack(p, state):
    blobs = [compress(v, c) for (v, c) in zip(separate(p, state), p['coders'])]
    return struct.pack('<' + 'I' * len(blobs), *(len(v) for v in blobs)) + b''.join(blobs)

def unpack(p, blob):
    types = shapes(p)
    pos = len(types) * 4
    sizes = struct.unpack_from('<' + 'I' * len(types), blob)
    values = []
    for ((shape, dtype), size, c) in zip(types, sizes, p['coders']):
        values.append(decompress(blob[pos:pos + size], shape, dtype, c))
        pos += size
    if pos != len(blob):
        raise ValueError('invalid state length')
    if len(values) == 1:
        return np.ascontiguousarray(values[0]).view('u1').ravel()
    (y, u, v) = values
    return np.stack([y[:, ::2], u, y[:, 1::2], v]).ravel()
