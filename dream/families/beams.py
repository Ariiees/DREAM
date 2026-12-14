"""§4.3. Beam geometry and floating-point evaluation order, Eq. (2)."""
import ctypes
from functools import lru_cache
from itertools import product
from dream.parameters import BUILD
import warnings
import numpy as np
import zstandard as zstd
POINT = np.dtype([('x', '<f4'), ('y', '<f4'), ('z', '<f4'), ('intensity', '<f4'), ('ring', '<u2'), ('time', '<f8')])
PERIODS = (8, 16, 32, 40, 64, 80, 128)

@lru_cache(maxsize=1)
def _kernel():
    lib = ctypes.CDLL(str(BUILD / 'lidar_model.so'))
    lib.predict_scan.argtypes = [ctypes.c_void_p] * 8 + [ctypes.c_size_t] * 3 + [ctypes.c_double, ctypes.c_void_p]
    lib.predict_operation.argtypes = [ctypes.c_void_p] * 8 + [ctypes.c_size_t] * 3 + [ctypes.c_double] * 2 + [ctypes.c_int] * 5 + [ctypes.c_void_p]
    lib.predict_operation.restype = None
    lib.predict_scan.restype = None
    return lib

def _points(raw):
    if isinstance(raw, dict):
        return raw
    if raw.dtype != np.uint8 or raw.ndim != 2 or raw.shape[1] != POINT.itemsize:
        raise ValueError('expected an N by 26 byte array')
    return np.ascontiguousarray(raw).view(POINT).reshape(-1)

def _geometry(p):
    (x, y, z) = (p[k].astype(np.float64) for k in ('x', 'y', 'z'))
    xy = np.hypot(x, y)
    r = np.hypot(xy, z)
    az = np.degrees(np.arctan2(y, x))
    az[(xy == 0) | ~np.isfinite(r)] = np.nan
    return (r, az, np.degrees(np.arctan2(z, xy)))

def _blocks(values, period, fill=np.nan):
    n = len(values)
    if n % period:
        values = np.pad(values, (0, period - n % period), constant_values=fill)
    return values.reshape(-1, period)

def _median(values, axis):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        return np.nanmedian(values, axis=axis)

def _wrap(deg):
    return (deg + 180) % 360 - 180

def _base_angles(az, offsets):
    corrected = _blocks(az, len(offsets)) - offsets
    valid = np.isfinite(corrected)
    centers = corrected[np.arange(len(corrected)), np.argmax(valid, axis=1)]
    base = centers + _median(_wrap(corrected - centers[:, None]), axis=1)
    return np.mod(np.nan_to_num(base, nan=0.0), 360.0)

def _mode(values):
    (v, counts) = np.unique(values, return_counts=True)
    return v[np.argmax(counts)]

def fit(raw, fit_arithmetic):
    p = _points(raw)
    (r, az, elev) = _geometry(p)
    valid = np.isfinite(r) & (r > 0)
    if not valid.any():
        raise ValueError('calibration scan has no finite nonzero points')
    elev[~valid] = np.nan
    period_scores = {}
    tables = {}
    for period in PERIODS:
        values = _blocks(elev, period)
        table = _median(values, 0)
        tables[period] = np.nan_to_num(table, nan=0.0)
        period_scores[period] = float(np.nanquantile(np.abs(values - table), 0.99))
    period = next((k for k in PERIODS if period_scores[k] <= min(period_scores.values()) + 1e-05))
    ranges = r[valid]
    quanta = (1, 2, 4, 5, 10, 20)
    errors = {mm: float(np.quantile(abs(ranges - np.rint(ranges / (mm * 0.001)) * (mm * 0.001)), 0.99)) for mm in quanta}
    tol = 2 * np.finfo(np.float32).eps * float(np.max(ranges))
    mm = max((k for k in quanta if errors[k] <= min(errors.values()) + tol))
    bearings = _blocks(az, period)
    anchor = np.argmax(np.sum(np.isfinite(bearings), axis=0))
    offsets = np.nan_to_num(_median(_wrap(bearings - bearings[:, anchor:anchor + 1]), 0), nan=0.0)
    base = _base_angles(az, offsets)
    phase = np.median((base[np.any(np.isfinite(bearings), axis=1)] + 0.005) % 0.01 - 0.005)
    offsets += phase
    rings = [int(_mode(p['ring'][j::period])) if j < len(p) else 0 for j in range(period)]
    times = p['time'].astype(np.float64, copy=False)
    breaks = np.flatnonzero(times[1:].view('<u8') != times[:-1].view('<u8')) + 1
    lengths = np.diff(np.r_[0, breaks, len(times)])
    stride = int(_mode(lengths))
    if stride == 1:
        stride = period
    t = _blocks(times, stride)
    toff = np.nan_to_num(_median(t - t[:, :1], 0), nan=0.0)
    intensity = p['intensity']
    integer_u8 = bool(np.all(np.isfinite(intensity) & (intensity >= 0) & (intensity <= 255) & (intensity == np.rint(intensity))))
    model = dict(version=1, period=period, quantum_m=mm * 0.001, azimuth_tick_deg=0.01, elevations_deg=tables[period].tolist(), azimuth_offsets_deg=offsets.tolist(), rings=rings, time_stride=stride, time_offsets_s=toff.tolist() if np.any(toff) else [], intensity_type='uint8' if integer_u8 else 'uint8 predictor with XOR', arithmetic='double combined degrees, cast output to float32')
    evidence = dict(period_p99_residual_deg=period_scores, quantum_p99_residual_m=errors, quantum_tolerance_m=tol, anchor_slot=int(anchor), phase_deg=float(phase), observed_time_run_lengths=np.unique(lengths).tolist(), observed_rings=np.unique(p['ring']).tolist(), observed_xyz_fields=list('xyz'))
    if fit_arithmetic:
        return _select_arithmetic(raw, az, model, evidence)
    return (model, evidence)

def _azimuth_dtype(grid):
    if grid == 0:
        return '<f8'
    return '<u2' if grid == 0.01 else '<u4'

def _azimuth_state(degrees, grid):
    if grid == 0:
        return np.ascontiguousarray(degrees, dtype='<f8')
    ticks = np.rint(degrees * (1 / grid)).astype(np.int64) % round(360 / grid)
    return ticks.astype(_azimuth_dtype(grid))

def _select_arithmetic(raw, az, basic, evidence):
    state = encode_state(raw, basic)
    base_offsets = np.asarray(basic['azimuth_offsets_deg']) - evidence['phase_deg']
    bases = _base_angles(az, base_offsets)
    observed = np.any(np.isfinite(_blocks(az, basic['period'])), axis=1)
    z3 = zstd.ZstdCompressor(level=3)
    xyz = np.ascontiguousarray(np.column_stack([_points(raw)[k] for k in 'xyz']), dtype='<f4').view('u1')
    scores = []
    (best, best_bytes) = (None, None)
    for grid in (0.01, 0.005, 0.001, 0.0):
        if grid == 0.01:
            offsets = basic['azimuth_offsets_deg']
        else:
            phase = np.median((bases[observed] + grid / 2) % grid - grid / 2) if grid else 0.0
            offsets = (base_offsets + phase).tolist()
        state['azimuth'] = _azimuth_state(_base_angles(az, np.asarray(offsets)), grid)
        az_bytes = len(z3.compress(state['azimuth']))
        for (dist, trig, prod, unit, add) in product(('f64', 'f32'), ('f64', 'f32'), ('f64', 'f32'), ('degrees', 'radians'), ('direct', 'addition')):
            op = dict(distance=dist, trig=trig, products=prod, angular_units=unit, angle_formula=add)
            original = grid == 0.01 and (dist, trig, prod, unit, add) == ('f64', 'f64', 'f64', 'degrees', 'direct')
            candidate = basic if original else dict(basic, version=2, arithmetic=op, azimuth_tick_deg=grid, azimuth_offsets_deg=offsets)
            pred = predict(state, candidate)
            planes = np.ascontiguousarray(np.bitwise_xor(xyz, pred[:, :12]).T)
            xyz_bytes = len(z3.compress(planes))
            total = az_bytes + xyz_bytes
            scores.append(dict(grid_deg=grid, arithmetic=op, basic=original, azimuth_bytes=az_bytes, xyz_xor_bytes=xyz_bytes, score_bytes=total))
            if best_bytes is None or total < best_bytes:
                (best, best_bytes) = (candidate, total)
    evidence.update(operation_candidates=scores, minimum_score_bytes=best_bytes, score_definition='Zstd3(12 XYZ XOR byte planes) + Zstd3(azimuth)')
    return (best, evidence)

def encode_state(raw, model):
    p = _points(raw)
    (r, az, _) = _geometry(p)
    offset = np.asarray(model['azimuth_offsets_deg'])
    if 'range_offset_m' in model:
        r = np.where(r > 0, r - np.resize(model['range_offset_m'], len(r)), 0.0)
    quantized = np.nan_to_num(np.rint(r / model['quantum_m']), nan=0.0, posinf=0.0)
    q = np.clip(quantized, 0, 65535).astype('<u2')
    intensity = np.nan_to_num(p['intensity'], nan=0.0, posinf=255.0, neginf=0.0)
    intensity = np.clip(np.rint(intensity), 0, 255).astype('u1')
    bases = _base_angles(az, offset)
    ticks = _azimuth_state(bases, model['azimuth_tick_deg'])
    return dict(range=q, intensity=intensity, azimuth=ticks, time=np.array(p['time'][::model['time_stride']], dtype='<f8'))

def predict(state, model, output=None, layout=None):
    rg = np.ascontiguousarray(state['range'], dtype='<u2')
    n = len(rg)
    period = int(model['period'])
    stride = int(model['time_stride'])
    inputs = [rg, np.ascontiguousarray(state['intensity'], dtype='u1'), np.ascontiguousarray(state['azimuth'], dtype=_azimuth_dtype(model['azimuth_tick_deg'])), np.ascontiguousarray(state['time'], dtype='<f8'), np.asarray(model['elevations_deg'], dtype='<f8'), np.asarray(model['azimuth_offsets_deg'], dtype='<f8'), np.asarray(model['rings'], dtype='<u2'), np.asarray(model['time_offsets_s'], dtype='<f8') if model['time_offsets_s'] else np.zeros(stride, dtype='<f8')]
    expected = [n, n, (n + period - 1) // period, (n + stride - 1) // stride, period, period, period, stride]
    if any((a.shape != (size,) for (a, size) in zip(inputs, expected))):
        raise ValueError('state dimensions disagree with beam/time model')
    out = np.empty((n, POINT.itemsize), dtype=np.uint8) if output is None else output
    args = [a.ctypes.data for a in inputs] + [n, period, stride, model['quantum_m']]
    if layout is not None:
        op = model['arithmetic']
        if isinstance(op, str):
            op = {}
        fun = _kernel().predict_layout
        fun.argtypes = _kernel().predict_operation.argtypes[:-1] + [ctypes.c_void_p, ctypes.c_void_p]
        fun.restype = None
        fun(*args, model['azimuth_tick_deg'], op.get('distance') == 'f32', op.get('trig') == 'f32', op.get('products') == 'f32', op.get('angular_units') == 'radians', op.get('angle_formula') == 'addition', ctypes.byref(layout), out.ctypes.data)
    elif model['version'] == 1:
        _kernel().predict_scan(*args, out.ctypes.data)
    else:
        op = model['arithmetic']
        _kernel().predict_operation(*args, model['azimuth_tick_deg'], op['distance'] == 'f32', op['trig'] == 'f32', op['products'] == 'f32', op['angular_units'] == 'radians', op['angle_formula'] == 'addition', out.ctypes.data)
    return out
