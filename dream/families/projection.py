"""§4.3. Field binding and finite-precision spinning projection, Eq. (3)."""
from dream.binding import _record_array, _column, _find_operands
import copy
from itertools import combinations
import struct
import numpy as np
import zstandard as zstd
from dream.families import corrections
from dream.families import beams
from dream.families import origin
import ctypes
from itertools import product
TYPES = {np.dtype(t): i + 1 for (i, t) in enumerate(('u1', '<u2', '<u4', '<f4', '<f8'))}
ROLES = ('x', 'y', 'z', 'intensity', 'ring', 'time', 'range')
STREAMS = ('range', 'amplitude', 'angle', 'clock')
from dream.entropy import codec as Z
from dream.entropy import codec as D

class Descriptor(ctypes.Structure):
    _fields_ = [('width', ctypes.c_int), ('offsets', ctypes.c_int * 7), ('types', ctypes.c_int * 7), ('translation', ctypes.c_void_p), ('range_scale', ctypes.c_double), ('table_tick', ctypes.c_double), ('origin', ctypes.c_void_p), ('range_offset', ctypes.c_void_p)]

class Columns(dict):

    def __len__(self):
        return len(self['x'])

def _ordered(a, program, inverse=False):
    if program['traversal'] == 'record':
        return a
    w = program['width']
    if len(a) % w:
        raise ValueError('point lattice shape no longer matches its program')
    h = len(a) // w
    return np.ascontiguousarray(a.reshape((w, h, -1) if inverse else (h, w, -1)).transpose(1, 0, 2).reshape(len(a), -1))

def _difference(a, period, inverse):
    out = a.copy()
    if inverse:
        full = len(a) // period * period
        if full:
            rows = out[:full].reshape(-1, period)
            np.add.accumulate(rows, axis=0, dtype=a.dtype, out=rows)
            out[full:] += out[full - period:len(a) - period]
    else:
        np.subtract(a[period:], a[:-period], out=out[period:])
    return out

def columns(arr, bind):
    result = Columns()
    for key in ROLES[:6]:
        spec = bind['roles'].get(key)
        result[key] = _column(arr, *spec) if spec else np.zeros(len(arr), 'f8')
    return result

def render(state, model, bind):
    n = len(state['range'])
    out = np.zeros((n, bind['stride']), np.uint8)
    if bind['pad']:
        out[:, bind['pad']] = np.array(bind['pad_values'], np.uint8)[:, None].T
    spec = bind['roles']
    offsets = [spec[k][0] if k in spec else -1 for k in ROLES]
    types = [TYPES[np.dtype(spec[k][1])] if k in spec else 0 for k in ROLES]
    shift = np.asarray(model.get('translation', []), dtype='<f8')
    origin = np.asarray(model.get('origin', []), dtype='<f8')
    radial = np.asarray(model.get('range_offset_m', []), dtype='<f8')
    desc = Descriptor(bind['stride'], (ctypes.c_int * 7)(*offsets), (ctypes.c_int * 7)(*types), shift.ctypes.data if shift.size else None, bind['range_scale'], model.get('table_tick', 0), origin.ctypes.data if origin.size else None, radial.ctypes.data if radial.size else None)
    beams.predict(state, model, out, desc)
    for (off, (dtype, src)) in bind['aliases'].items():
        _column(out, int(off), dtype)[:] = _column(out, *spec[src])
    return out

def cart_resid(raw, pred, bind):
    lanes = [i for role in 'xyz' for (off, t) in [bind['roles'][role]] for i in range(off, off + np.dtype(t).itemsize)]
    return np.ascontiguousarray(raw[:, lanes].T ^ pred[:, lanes].T)

def translated(raw, pred, bind, model):
    shifts = []
    for k in 'xyz':
        spec = bind['roles'][k]
        d = _column(raw, *spec).astype('f8') - _column(pred, *spec)
        d[~np.isfinite(d)] = np.nan
        shifts.append(np.nan_to_num(beams._median(beams._blocks(d, model['period']), 0)))
    return dict(model, translation=np.array(shifts).T.tolist())

def encoded_state(cols, model):
    return origin.encode_state(cols, model) if 'origin' in model else beams.encode_state(cols, model)

def radial_variants(cols, model):
    """Only the phase modulo a quantum is identifiable from Cartesian returns."""
    if 'origin' in model:
        distances = origin.distances(cols, model)[0]
    else:
        distances = beams._geometry(cols)[0]
    rows = beams._blocks(distances, model['period'])
    rows = np.where(np.isfinite(rows) & (rows > 0), rows, np.nan)
    for quantum in sorted({model['quantum_m'], 0.002, 0.004}):
        phases = np.exp(2j * np.pi / quantum * rows)
        total = np.nansum(phases, axis=0)
        counts = np.sum(np.isfinite(rows), axis=0)
        stable = (counts >= 8) & (abs(total) > 0.98 * counts)
        offsets = np.where(stable, np.angle(total) * quantum / (2 * np.pi), 0.0)
        tolerance = np.finfo('f4').eps * np.nanmax(rows, axis=0) * 2
        offsets = np.where(abs(offsets) > tolerance, offsets, 0.0)
        if offsets.any():
            yield dict(model, quantum_m=quantum, range_offset_m=offsets.tolist())

def _projection_candidates(layout, samples):
    bind = _find_operands(layout, samples[0])
    if bind is None:
        return []
    raw = _ordered(_record_array(samples[0], bind['stride']), bind)
    cols = columns(raw, bind)
    basic = beams.fit(cols, False)[0]
    wide = beams.fit(cols, True)[0]
    best = None

    def score(m):
        nonlocal best
        state = beams.encode_state(cols, m)
        pred = render(state, m, bind)
        for translated_model in (m, translated(raw, pred, bind, m)):
            if translated_model is not m:
                pred = render(state, translated_model, bind)
            size = len(Z.compress(cart_resid(raw, pred, bind))) + len(Z.compress(state['azimuth']))
            if 'translation' in translated_model:
                size += len(str(translated_model['translation']))
            if best is None or size < best[0]:
                best = (size, translated_model)
    for m in [basic, wide]:
        score(m)
    for (tick, prod_type, formula) in product((0.01, 0.005, 0.001), ('f32', 'f64'), ('addition', 'direct')):
        ar = dict(distance='f32', trig='f32', products=prod_type, angular_units='degrees', angle_formula=formula)
        score(dict(basic, arithmetic=ar, version=2, azimuth_tick_deg=tick, table_tick=tick))
    models = []
    for m in (basic, wide, best[1]):
        if m not in models:
            models.append(m)
    winner = None
    for fit in origin.geometry(cols, basic):
        state = encoded_state(cols, fit)
        for (trig, products_fn, formula) in product(('f64', 'f32', 'table'), ('f32', 'f64'), ('direct', 'addition')):
            if trig == 'table' and (not fit['azimuth_tick_deg']):
                continue
            ar = dict(distance='f32', trig='f32' if trig == 'table' else trig, products=products_fn, angular_units='degrees', angle_formula=formula)
            m = dict(fit, version=2, arithmetic=ar, table_tick=fit['azimuth_tick_deg'] if trig == 'table' else 0)
            pred = render(state, m, bind)
            size = len(Z.compress(cart_resid(raw, pred, bind))) + len(Z.compress(state['azimuth'])) + len(str(m['origin']))
            if winner is None or size < winner[0]:
                winner = (size, m)
    if winner:
        models.append(winner[1])
    models += [variant for model in models for variant in radial_variants(cols, model)]
    result = []
    for (model, delta) in product(models, (False, True)):
        ops = ['lattice', 'quantize', 'lookup', 'trig', 'cast', 'permute']
        if 'time' in bind['roles']:
            ops.append('time')
        if bind['aliases']:
            ops.append('copy')
        if bind['pad']:
            ops.append('constant')
        desc = f"{model['period']} slots, {model['quantum_m'] * 1000:g} mm, {model['azimuth_tick_deg']} degree grid, {model['arithmetic']}, LUT {model.get('table_tick', 0)}, translation {'translation' in model}, range delta {delta}, rotating origin {model.get('origin', None)}"
        result.append(dict(family='projection', ops=ops, ir=dict(layout=bind, projection=model, beam_difference=delta), desc=desc))
    return result

def extra_specs(bind):
    return bind['unbound']

def encode(program, body, ctx):
    ir = program['ir']
    m = ir['projection']
    b = ir['layout']
    raw = _ordered(_record_array(body, b['stride']), b)
    state = encoded_state(columns(raw, b), m)
    pred = render(state, m, b)
    q = state['range']
    if ir['beam_difference']:
        q = _difference(q, m['period'], False)
    blocks = [Z.compress(np.ascontiguousarray(v)) for v in (q, state['intensity'], state['azimuth'], state['time'])]
    for (off, dt) in extra_specs(b):
        s = _column(raw, off, dt)
        blocks.append(Z.compress(np.ascontiguousarray(s)))
        _column(pred, off, dt)[:] = s
    header = struct.pack('<' + 'I' * len(blocks), *(len(v) for v in blocks))
    if b['stride'] == 26:
        corr = corrections.encode(raw, pred)[0]
    else:
        corr = Z.compress(np.ascontiguousarray((raw ^ pred).T))
    return (header + b''.join(blocks), corr, int(np.count_nonzero(raw == pred)))

def parts(program, state):
    bind = program['ir']['layout']
    names = list(STREAMS) + [f'column_{off}' for (off, _) in extra_specs(bind)]
    sizes = struct.unpack_from('<' + 'I' * len(names), state)
    return (names, sizes)

def decode(program, state, correction, n, ctx):
    ir = program['ir']
    b = ir['layout']
    m = ir['projection']
    (names, sizes) = parts(program, state)
    pos = len(sizes) * 4
    dtypes = ['<u2', 'u1', beams._azimuth_dtype(m['azimuth_tick_deg']), '<f8'] + [dt for (_, dt) in extra_specs(b)]
    arrays = []
    for (size, dtype) in zip(sizes, dtypes):
        arrays.append(np.frombuffer(D.decompress(memoryview(state)[pos:pos + size]), dtype))
        pos += size
    if pos != len(state) or len(arrays[0]) * b['stride'] != n:
        raise ValueError('invalid state')
    if ir['beam_difference']:
        arrays[0] = _difference(arrays[0], m['period'], True)
    pred = render(dict(zip(('range', 'intensity', 'azimuth', 'time'), arrays)), m, b)
    for ((off, dt), vals) in zip(extra_specs(b), arrays[4:]):
        _column(pred, off, dt)[:] = vals
    if b['stride'] == 26:
        pred = corrections.apply(pred, correction)
    else:
        pred ^= np.frombuffer(D.decompress(correction), 'u1').reshape(b['stride'], -1).T
    return _ordered(pred, b, inverse=True)

def candidates(spec, samples):
    opts = _projection_candidates(spec, samples)
    body = samples[0]
    if not opts:
        return []
    old = opts[0]['ir']['layout']
    new = _find_operands(spec, body, ring_first=True)
    if old != new:
        a = _ordered(_record_array(body, new['stride']), new)
        fixed = beams.fit(columns(a, new), False)[0]
        for p in opts.copy():
            q = copy.deepcopy(p)
            q['ir']['layout'] = new
            m = q['ir']['projection']
            for key in ('rings', 'time_stride', 'time_offsets_s'):
                m[key] = fixed[key]
            q['desc'] += '; periodic column bound before clock'
            opts.append(q)
    return opts
