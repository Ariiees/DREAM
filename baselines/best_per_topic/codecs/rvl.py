"""§6.2. Exact rvl representation."""
import numpy as np

def image_encode(data):
    from baselines.best_per_topic.codecs.sensor import rvl
    data = np.ascontiguousarray(data, dtype='u2')
    dst = np.empty(data.size * 8 + 16, 'u1')
    size = rvl().rvl_pack(data.ctypes.data, data.size, dst.ctypes.data, dst.size)
    if size > dst.size:
        raise ValueError('RVL output overflow')
    b = dst[:size].tobytes()
    return b

def image_decode(b, d):
    from baselines.best_per_topic.codecs.sensor import rvl
    a = np.empty((d['h'], d['w']), 'u2')
    if rvl().rvl_unpack(b, len(b), a.ctypes.data, a.size):
        raise ValueError('RVL stream extent')
    return a
