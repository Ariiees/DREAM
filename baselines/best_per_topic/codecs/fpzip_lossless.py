"""§6.2. Exact fpzip_lossless representation."""
import numpy as np
import fpzip

def image_encode(data):
    b = fpzip.compress(np.require(data, requirements=['C', 'W']), precision=0)
    return b

def image_decode(b):
    a = fpzip.decompress(b)
    return a

def cloud_codec(table, d):
    from baselines.best_per_topic.codecs.sensor import column, floats, section
    names = floats(d)
    if not names:
        raise ValueError('No floating-point fields')
    return section(*(fpzip.compress(np.require(column(table, d, k), dtype=column(table, d, k).dtype.newbyteorder('='), requirements=['C', 'W']), precision=0) for k in names))

def cloud_prediction(b, d, n, out):
    from baselines.best_per_topic.codecs.sensor import column, floats, split
    for (k, blob) in zip(floats(d), split(b), strict=True):
        column(out, d, k)[:] = fpzip.decompress(blob).reshape(n)
    return out
