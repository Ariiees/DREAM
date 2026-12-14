"""§4.3. Find admissible integer chroma codes, Eq. (3)."""
from ctypes import CDLL, c_void_p, c_int
from functools import lru_cache
from pathlib import Path
from threading import Lock
import numpy as np
lib = CDLL(str(Path(__file__).resolve().parents[1] / 'native/libfixedcolor.so'))
lib.fixed_tables.argtypes = [c_void_p, c_void_p, c_int, c_int, c_int, c_void_p, c_void_p]
lib.fixed_tables.restype = None
lib.refine_codes.argtypes = [c_void_p, c_int, c_int, c_int] + [c_void_p] * 5
lib.refine_codes.restype = None
lock = Lock()

@lru_cache(2)
def tables(coeff, origin, k, rule, bias):
    c = np.asarray(coeff, 'i4')
    o = np.asarray(origin, 'i4')
    f = np.empty(1 << 24, 'u4')
    inv = np.empty_like(f)
    lib.fixed_tables(c.ctypes.data, o.ctypes.data, k, int(rule == 'half-even'), 0 if rule == 'floor' else 1 << k - 1 if rule == 'half-up' else bias, f.ctypes.data, inv.ctypes.data)
    return (f, inv)

def refine(p, rgb, arrays):
    with lock:
        (f, inv) = tables(tuple(map(tuple, p['coefficients'])), tuple(p['offset']), p['k'], p['rule'], p['bias'])
    planes = [np.ascontiguousarray(a) for a in arrays]
    lib.refine_codes(rgb.ctypes.data, *rgb.shape[:2], p['grid'][0], f.ctypes.data, inv.ctypes.data, *[a.ctypes.data for a in planes])
    return planes
