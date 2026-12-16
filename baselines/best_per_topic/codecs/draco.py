"""§6.2. Exact draco representation."""
import numpy as np
import DracoPy

def cloud_codec(mode, table, d):
    from baselines.best_per_topic.codecs.sensor import column
    xyz = np.ascontiguousarray(np.column_stack([column(table, d, k) for k in ('x', 'y', 'z')]), dtype='f4')
    b = DracoPy.encode(xyz, quantization_bits=0, compression_level=10 if mode.endswith('/max') else 1, preserve_order=True)
    if b[:5] != b'DRACO' or b[8] != 0:
        raise ValueError('Draco did not emit a sequential stream')
    return b

def cloud_prediction(b, d, n, out):
    from baselines.best_per_topic.codecs.sensor import column
    xyz = DracoPy.decode(b).points
    if xyz.shape != (n, 3):
        raise ValueError('Draco point count/order')
    for (i, k) in enumerate(('x', 'y', 'z')):
        column(out, d, k)[:] = xyz[:, i]
    return out
