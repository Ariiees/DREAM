"""§4.3. Encode coordinate XOR planes and restore their original words."""
import ctypes
from functools import lru_cache
from dream.parameters import BUILD
import numpy as np
import zstandard as zstd
FIELDS = ('x', 'y', 'z', 'intensity', 'ring', 'time')

@lru_cache(maxsize=1)
def _kernel():
    dll = ctypes.CDLL(str(BUILD / 'lidar_correction.so'))
    (ptr, size) = (ctypes.c_void_p, ctypes.c_size_t)
    dll.encode_planes.argtypes = [ptr, ptr, size, ptr, ptr]
    dll.apply_planes.argtypes = [ptr, ptr, size]
    dll.encode_planes.restype = dll.apply_planes.restype = None
    return dll

def _validate(points):
    if points.dtype != np.uint8 or points.ndim != 2 or points.shape[1] != 26 or (not points.flags.c_contiguous):
        raise ValueError('expected contiguous uint8 points with shape (N,26)')

def encode(raw, predicted):
    """Encode global byte planes of raw XOR prediction and count exact fields."""
    _validate(raw)
    _validate(predicted)
    if raw.shape != predicted.shape:
        raise ValueError('source and predicted point counts differ')
    n = len(raw)
    planes = np.empty((26, n), np.uint8)
    counts = np.empty(6, np.uint64)
    _kernel().encode_planes(raw.ctypes.data, predicted.ctypes.data, n, planes.ctypes.data, counts.ctypes.data)
    return (zstd.ZstdCompressor(level=3).compress(planes), dict(zip(FIELDS, map(int, counts))))

def apply(pred, compressed):
    """Apply a scan correction in place where the generator supplied writable storage."""
    _validate(pred)
    if zstd.frame_content_size(compressed) != pred.nbytes:
        raise ValueError('correction size differs from point count')
    planes = np.frombuffer(zstd.ZstdDecompressor().decompress(compressed), np.uint8)
    out = pred if pred.flags.writeable else pred.copy()
    _kernel().apply_planes(out.ctypes.data, planes.ctypes.data, len(out))
    return out
