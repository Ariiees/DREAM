"""§6.2. Exact laz representation."""
import numpy as np
from io import BytesIO
from datetime import date
import laspy

def cloud_codec(table, d, n, step, kind):
    from baselines.best_per_topic.codecs.sensor import column
    header = laspy.LasHeader(version='1.4', point_format=6)
    header.creation_date = date(1970, 1, 1)
    header.generating_software = 'laspy'
    header.system_identifier = 'ROS'
    if kind == 'LAZ-extra':
        for start in range(0, step, 3):
            k = min(3, step - start)
            header.add_extra_dim(laspy.ExtraBytesParams(name='wire' + str(start), type='u1' if k == 1 else str(k) + 'u1'))
    las = laspy.LasData(header)
    if kind == 'LAZ-xyz':
        xyz = np.column_stack([column(table, d, k) for k in ('x', 'y', 'z')]).astype('f8')
        xyz[~np.isfinite(xyz)] = 0
        (lo, hi) = (xyz.min(axis=0), xyz.max(axis=0))
        scale = (hi - lo) / (2 ** 32 - 1)
        scale[scale == 0] = 1
        offset = np.where(hi == lo, lo, lo + 2 ** 31 * scale)
        las.header.scales = scale
        las.header.offsets = offset
        q = np.rint((xyz - offset) / scale).clip(-2 ** 31, 2 ** 31 - 1).astype('<i4')
        (las.X, las.Y, las.Z) = q.T
        if 'intensity' in d['fields']:
            las.intensity = np.nan_to_num(column(table, d, 'intensity'), nan=0, posinf=65535, neginf=0).clip(0, 65535).astype('u2')
    else:
        las.X = np.zeros(n, 'i4')
        for start in range(0, step, 3):
            vals = table[:, start:start + 3]
            las['wire' + str(start)] = vals[:, 0] if vals.shape[1] == 1 else vals
    f = BytesIO()
    las.write(f, do_compress=True, laz_backend=laspy.LazBackend.Lazrs)
    return f.getvalue()

def cloud_prediction(b, d, n, out, kind):
    from baselines.best_per_topic.codecs.sensor import column
    las = laspy.read(BytesIO(b), laz_backend=laspy.LazBackend.Lazrs)
    if len(las.points) != n:
        raise ValueError('LAZ point count')
    if kind == 'LAZ-extra':
        for start in range(0, d['step'], 3):
            out[:, start:start + 3] = np.asarray(las['wire' + str(start)]).reshape(n, -1)
    else:
        for (idx, k) in enumerate(('x', 'y', 'z')):
            column(out, d, k)[:] = np.asarray(las[k.upper()]).astype('f8') * las.header.scales[idx] + las.header.offsets[idx]
        if 'intensity' in d['fields']:
            column(out, d, 'intensity')[:] = las.intensity
    return out
