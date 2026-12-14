"""§4.3. Plane and colour correction coding."""
import ctypes
from fractions import Fraction
from functools import lru_cache
import struct
from dream.parameters import BUILD
import numpy as np
import zstandard as zstd
from dream.entropy import av
_FFV1_HEADER = struct.Struct('<4sIIBH')
_PACKED_FORMAT = {1: 'gray', 3: 'yuv422p'}

def _u8_2d(array, packed=False):
    if array.dtype != np.uint8 or array.ndim != 2 or min(array.shape) <= 0:
        raise ValueError('expected a non-empty 2D uint8 array')
    if packed and array.shape[1] % 4:
        raise ValueError('each UYVY pair requires four bytes')

def _ffv1_encode(planes):
    (h, w) = planes[0].shape
    ctx = av.CodecContext.create('ffv1', 'w')
    (ctx.width, ctx.height) = (w, h)
    ctx.pix_fmt = _PACKED_FORMAT[len(planes)]
    ctx.time_base = Fraction(1, 30)
    ctx.thread_count = 1
    ctx.gop_size = 1
    ctx.options = {'level': '3', 'slices': '4', 'slicecrc': '1'}
    ctx.open()
    if ctx.options:
        raise ValueError(f'unused FFV1 options {ctx.options}')
    frame = av.VideoFrame(w, h, ctx.pix_fmt)
    for (dst, src) in zip(frame.planes, planes):
        np.frombuffer(dst, np.uint8).reshape(-1, dst.line_size)[:h, :src.shape[1]] = src
    frame.pts = 0
    packets = ctx.encode(frame) + ctx.encode(None)
    if len(packets) != 1:
        raise ValueError('expected one FFV1 packet')
    extra = ctx.extradata or b''
    head = _FFV1_HEADER.pack(b'CFV1', w, h, len(planes), len(extra))
    return b''.join((head, extra, bytes(packets[0])))

def _ffv1_decode(blob, h, w, plane_count):
    (magic, frame_w, frame_h, count, extra_len) = _FFV1_HEADER.unpack_from(blob)
    if (magic, frame_w, frame_h, count) != (b'CFV1', w, h, plane_count):
        raise ValueError('FFV1 dimensions or image type mismatch')
    split = _FFV1_HEADER.size + extra_len
    ctx = av.CodecContext.create('ffv1', 'r')
    (ctx.width, ctx.height) = (w, h)
    ctx.pix_fmt = _PACKED_FORMAT[count]
    ctx.extradata = blob[_FFV1_HEADER.size:split]
    ctx.thread_count = 1
    ctx.thread_type = 'SLICE'
    ctx.open()
    frames = ctx.decode(av.Packet(memoryview(blob)[split:]))
    if len(frames) != 1:
        raise ValueError('expected one FFV1 frame')
    return tuple((np.frombuffer(p, np.uint8).reshape(-1, p.line_size)[:h, :p.width] for p in frames[0].planes))

@lru_cache(maxsize=1)
def _med_library():
    lib = ctypes.CDLL(str(BUILD / 'camera_med.so'))
    for fun in (lib.med_encode, lib.med_decode):
        fun.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t)
        fun.restype = None
    return lib

def _decompress(blob, shape):
    (h, w) = map(int, shape)
    if min(h, w) <= 0 or zstd.frame_content_size(blob) != h * w:
        raise ValueError('Zstd frame size disagrees with image dimensions')
    return np.frombuffer(zstd.ZstdDecompressor().decompress(blob), np.uint8).reshape(h, w)

def encode_plane(mosaic, codec):
    _u8_2d(mosaic)
    if codec == 'ffv1':
        return _ffv1_encode((mosaic,))
    raise ValueError(f'unknown mosaic codec {codec}')

def decode_plane(blob, shape, codec):
    if codec == 'ffv1':
        return _ffv1_decode(blob, *shape, 1)[0].copy()
    raise ValueError(f'unknown mosaic codec {codec}')

def pack_corr(delta):
    _u8_2d(delta, packed=True)
    planes = [delta[:, 1::2], delta[:, ::4], delta[:, 2::4]]
    packed = np.empty(delta.size, dtype=np.uint8)
    offset = 0
    for (i, plane) in enumerate(planes):
        view = packed[offset:offset + plane.size].reshape(plane.shape)
        view[:] = plane
        if i:
            np.subtract(plane[:, 1:], plane[:, :-1], out=view[:, 1:])
        offset += plane.size
    return zstd.ZstdCompressor(level=3).compress(packed)

def unpack_corr(blob, shape):
    (h, row_bytes) = shape
    if row_bytes % 4:
        raise ValueError('invalid packed UYVY row length')
    data = _decompress(blob, shape)
    flat = data.reshape(-1)
    luma = h * row_bytes // 2
    chroma = luma // 2
    packed = np.empty(shape, dtype=np.uint8)
    packed[:, 1::2] = flat[:luma].reshape(h, -1)
    for (start, dst) in ((luma, packed[:, ::4]), (luma + chroma, packed[:, 2::4])):
        plane = flat[start:start + chroma].reshape(h, -1)
        np.cumsum(plane, dtype=np.uint8, axis=1, out=dst)
    return packed
