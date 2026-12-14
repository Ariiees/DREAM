"""§4.3. Correction pricing by firing group for the refit trigger."""
from dream.parameters import SECTORS, SECTOR_DEGREES
from math import lcm
from time import thread_time
import numpy as np
import zstandard as zs
from dream.families import projection as pr
from dream.families import beams as lm

def millimeters(col):
    r = np.hypot(np.hypot(col['x'].astype('f8'), col['y']), col['z'])
    return np.clip(np.nan_to_num(np.rint(r * 1000)), 0, 65535).astype('<u2')

def axis_ids(col):
    deg = np.mod(np.degrees(np.arctan2(col['y'].astype('f8'), col['x'].astype('f8'))), 360.0)
    return np.nan_to_num(deg // SECTOR_DEGREES).astype('u1') % SECTORS

def firing_labels(col, state, m):
    labels = axis_ids(col)
    angle = state['azimuth'].astype('f8') * (m['azimuth_tick_deg'] or 1.0)
    no_xy = (col['x'] == 0) & (col['y'] == 0)
    labels[no_xy] = np.repeat((angle % 360 // SECTOR_DEGREES).astype('u1'), m['period'])[no_xy]
    return labels

def encode(program, body):
    ir = program['ir']
    m = ir['projection']
    bind = ir['layout']
    raw = pr._ordered(pr._record_array(body, bind['stride']), bind)
    col = pr.columns(raw, bind)
    state = pr.encoded_state(col, m)
    pred = pr.render(state, m, bind)
    extra = [pr._column(raw, off, dt) for (off, dt) in bind['unbound']]
    for ((off, dt), v) in zip(bind['unbound'], extra):
        pr._column(pred, off, dt)[:] = v
    corr = np.bitwise_xor(raw, pred)
    per = m['period']
    stride = m['time_stride']
    group = lcm(per, stride)
    if len(raw) % group:
        raise ValueError('incomplete aligned acquisition groups')
    labels = firing_labels(col, state, m)
    q = state['range']
    fast = np.array_equal(millimeters(col), np.clip(np.rint(q.astype('f8') * m['quantum_m'] * 1000), 0, 65535)) and np.array_equal(state['intensity'], np.clip(np.nan_to_num(np.rint(col['intensity'])), 0, 255))
    out = []
    cost = 0
    comp = zs.ZstdCompressor(level=3).compress
    for index in range(SECTORS):
        membership = (labels == index).reshape(-1, group)
        groups = np.flatnonzero(membership.any(axis=1)).astype('<u4')
        if not groups.size:
            out.append([])
            continue
        mask = membership[groups].ravel()
        take = (groups[:, None] * group + np.arange(group, dtype='u4')).ravel()
        qt = q[take].copy()
        qt[~mask] = 0
        amp = state['intensity'][take].copy()
        amp[~mask] = 0
        rows = take[mask]
        if ir['beam_difference']:
            qt = pr._difference(qt, per, False)
        lists = [groups, np.packbits(mask), qt, amp, state['azimuth'][take[::per] // per], state['time'][take[::stride] // stride]]
        lists.extend((v[rows] for v in extra))
        blobs = [comp(np.ascontiguousarray(a)) for a in lists]
        blobs.append(comp(np.ascontiguousarray(corr[rows].T)))
        cost += len(blobs[-1])
        out.append(blobs)
    return (out, fast, cost)
