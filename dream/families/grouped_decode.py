"""§4.3. Reconstruction for correction-trigger certification."""
from ctypes import c_void_p, c_size_t, c_int, byref
from functools import lru_cache
from math import lcm
from time import thread_time
import numpy as np
from dream.entropy import codec
from dream.families import projection as pr
from dream.families import corrections
from dream.families import beams as lm

@lru_cache(maxsize=1)
def kernels():
    lib = corrections._kernel()
    lib.unpack_sector.argtypes = [c_void_p] + [c_size_t] * 5 + [c_void_p] * 4 + [c_size_t] + [c_void_p] * 6 + [c_int, c_void_p]
    lib.unpack_sector.restype = c_int
    lib.correct_sector.argtypes = [c_void_p, c_void_p, c_size_t, c_size_t, c_void_p]
    lib.correct_sector.restype = None
    return lib

def decompress(part, dtype, count):
    item = np.dtype(dtype)
    size = item.itemsize * count
    import zstandard
    if zstandard.frame_content_size(part) != size:
        raise ValueError('invalid compressed sector extent')
    return np.frombuffer(codec.decompress(part), dtype)

def reconstruct(program, sections, n, profile=None, partial=False):
    ir = program['ir']
    m = ir['projection']
    b = ir['layout']
    (period, step) = (m['period'], m['time_stride'])
    group = lcm(period, step)
    if n % group or n > np.iinfo(np.uint32).max:
        raise ValueError('invalid aligned scan extent')
    angle_dtype = lm._azimuth_dtype(m['azimuth_tick_deg'])
    state = dict(range=np.zeros(n, '<u2'), intensity=np.zeros(n, 'u1'), azimuth=np.zeros(n // period, angle_dtype), time=np.zeros(n // step, '<f8'))
    output = [x.ctypes.data for x in state.values()]
    lib = kernels()
    patches = []
    count = 0

    def now():
        return thread_time() if profile is not None else 0.0

    def charge(stage, t):
        if profile is not None:
            profile[stage] += thread_time() - t
    for parts in sections:
        if not parts:
            continue
        if len(parts) != 7 + len(b['unbound']):
            raise ValueError('invalid sector field count')
        t = now()
        import zstandard
        size = zstandard.frame_content_size(parts[0])
        if size < 0 or size % 4 or size // 4 > n // group:
            raise ValueError('invalid group extent')
        groups = decompress(parts[0], '<u4', size // 4)
        length = len(groups) * group
        mask = decompress(parts[1], 'u1', (length + 7) // 8)
        q = decompress(parts[2], '<u2', length)
        amp = decompress(parts[3], 'u1', length)
        az = decompress(parts[4], angle_dtype, length // period)
        clock = decompress(parts[5], '<f8', length // step)
        charge('state_zstd', t)
        t = now()
        idx = np.empty(length, '<u4')
        kept = c_size_t()
        result = lib.unpack_sector(groups.ctypes.data, len(groups), group, period, step, n, mask.ctypes.data, q.ctypes.data, amp.ctypes.data, az.ctypes.data, az.itemsize, clock.ctypes.data, *output, idx.ctypes.data, int(ir['beam_difference']), byref(kept))
        if result:
            raise ValueError('invalid group ordinal')
        idx = idx[:kept.value]
        count += len(idx)
        charge('range_difference', t)
        patches.append((idx, parts))
    if not partial and count != n:
        raise ValueError('incomplete sector coverage')
    t = now()
    out = pr.render(state, m, b)
    charge('projection', t)
    t = now()
    for (idx, parts) in patches:
        for (j, (off, dt)) in enumerate(b['unbound'], 6):
            data = decompress(parts[j], dt, len(idx))
            out[idx, off:off + data.itemsize] = data.view('u1').reshape(len(idx), data.itemsize)
        corr = decompress(parts[-1], 'u1', len(idx) * b['stride'])
        lib.correct_sector(out.ctypes.data, idx.ctypes.data, len(idx), b['stride'], corr.ctypes.data)
    charge('correction', t)
    return (out, np.concatenate([i for (i, _) in patches]) if partial and patches else None)
