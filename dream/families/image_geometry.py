"""§4.3. Calibrated reprojection of a companion image."""
import ctypes as ct
from functools import lru_cache
import json
import os
from pathlib import Path
import cv2
import numpy as np
from dream.entropy import codec
OPENCV_WARP = Path(__file__).resolve().parents[1] / 'native' / 'warp.so'
BUILDS = (cv2.__version__, '2.4.13.7')
INTERPOLATION = (cv2.INTER_NEAREST, cv2.INTER_LINEAR, cv2.INTER_CUBIC, cv2.INTER_LANCZOS4)
TYPES = {'|u1': 0, '<u2': 2, '<f4': 5}
cv2.setNumThreads(1)

@lru_cache(maxsize=1)
def cv24():
    lib = ct.CDLL(str(OPENCV_WARP), mode=os.RTLD_LOCAL | getattr(os, 'RTLD_DEEPBIND', 0))
    ptr = ct.c_void_p
    integer = ct.c_int
    lib.warp_maps.argtypes = [integer, integer, ptr, ptr, integer, ptr, ptr, ptr, ptr]
    lib.transform.argtypes = [ptr, integer, integer, integer, integer, integer, integer, integer, integer, ptr, ptr, ptr, integer]
    lib.cv_build.restype = ct.c_char_p
    if not lib.cv_build().decode().startswith('2.4.13'):
        raise ValueError('Unexpected OpenCV library')
    return lib

def image_layout(l):
    fields = l.get('fields', [])
    if l['height'] < 2 or l['width'] < 2 or len(fields) not in (1, 3, 4) or l.get('point_record'):
        return None
    dtype = np.dtype(fields[0][1])
    if dtype.str not in TYPES or list(map(tuple, fields)) != [(i * dtype.itemsize, fields[0][1]) for i in range(len(fields))]:
        return None
    if l['stride'] != dtype.itemsize * len(fields) or (l.get('bigendian') and dtype.itemsize > 1):
        return None
    return [l['height'], l['width'], len(fields), dtype.str]

def packed(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False)

def as_grid(body, spec):
    (h, w, ch, dtype) = spec
    return np.frombuffer(body, dtype).reshape((h, w, ch) if ch > 1 else (h, w))

@lru_cache(maxsize=12)
def maps(build, cjson, h, w):
    c = json.loads(cjson)
    (k, d, r, p) = [np.ascontiguousarray(c[key], dtype='f8') for key in ('k', 'd', 'r', 'p')]
    k = k.reshape(3, 3)
    r = r.reshape(3, 3)
    p = np.ascontiguousarray(p.reshape(3, 4)[:, :3])
    if build == cv2.__version__:
        return cv2.initUndistortRectifyMap(k, d, r, p, (w, h), cv2.CV_16SC2)
    xy = np.empty((h, w, 2), '<i2')
    f = np.empty((h, w), '<u2')
    status = cv24().warp_maps(w, h, k.ctypes.data, d.ctypes.data, len(d), r.ctypes.data, p.ctypes.data, xy.ctypes.data, f.ctypes.data)
    if status:
        raise ValueError('OpenCV map creation failed')
    return (xy, f)

def render(p, ctx):
    src = as_grid(ctx[p['source']], p['from'])
    (h, w, channels, dtype) = p['to']
    (build, op, interp) = (p['opencv'], p['variant'], p['interp'])
    code = p.get('color_code', -1)
    after = p.get('color_after', False)
    try:
        (xy, frac) = maps(build, packed(p['camera']), h, w) if op == 'rectify' else (None, None)
        if build == cv2.__version__:
            if code >= 0 and (not after):
                src = cv2.cvtColor(src, code)
            out = cv2.resize(src, (w, h), interpolation=interp) if xy is None else cv2.remap(src, xy, frac, interp, borderMode=cv2.BORDER_CONSTANT)
            return (cv2.cvtColor(out, code) if code >= 0 and after else out).view('u1').ravel()
        if build != '2.4.13.7':
            raise ValueError('Unregistered OpenCV build')
        (sh, sw, sc, sd) = p['from']
        out = np.empty((h, w, channels), dtype)
        status = cv24().transform(src.ctypes.data, sw, sh, TYPES[sd] + 8 * (sc - 1), w, h, code, int(after), interp, xy.ctypes.data if xy is not None else None, frac.ctypes.data if frac is not None else None, out.ctypes.data, TYPES[dtype] + 8 * (channels - 1))
        if status:
            raise ValueError('OpenCV transform failed')
        return out.view('u1').ravel()
    except cv2.error as e:
        raise ValueError('OpenCV rejected the fitted transform') from e

def calibration_values(a, b, mix):
    unique = {}
    for l in (a, b):
        values = l.get('calibrations', []) or ([l['calibration']] if 'calibration' in l else [])
        for v in values:
            if len(v.get('k', ())) != 9 or len(v.get('r', ())) != 9 or len(v.get('p', ())) != 12 or (not v['k'][0]) or (not v['p'][0]) or (len(v.get('d', ())) not in (0, 4, 5, 8, 12, 14)) or (v.get('distortion_model', '') not in ('', 'plumb_bob', 'rational_polynomial')):
                continue
            c = {k: v[k] for k in ('k', 'd', 'r', 'p')}
            if all((np.isfinite(x).all() for x in c.values())):
                unique[packed(c)] = c
    if mix:
        originals = list(unique.values())
        for source in originals:
            for output in originals:
                if source['k'] == output['k'] and source['d'] == output['d']:
                    c = dict(source, p=output['p'])
                    unique[packed(c)] = c
    return list(unique.values())

def choices(src_id, a, b, builds=BUILDS, mix=False):
    (fr, to) = (image_layout(a), image_layout(b))
    if not fr or not to or fr[3] != to[3]:
        return
    if fr[2] == to[2]:
        colors = [(-1, False)]
    elif (fr[2], to[2]) in ((3, 1), (4, 1)):
        color = (cv2.COLOR_RGB2GRAY if fr[2] == 3 else cv2.COLOR_RGBA2GRAY) if a.get('encoding', '').startswith('rgb') else cv2.COLOR_BGR2GRAY if fr[2] == 3 else cv2.COLOR_BGRA2GRAY
        colors = [(color, False), (color, True)]
    else:
        return
    calibrations = calibration_values(a, b, mix)
    transforms = [('rectify', c) for c in calibrations]
    if fr[:2] != to[:2]:
        transforms.append(('resize', None))
    for (op, c) in transforms:
        for build in builds:
            for interp in INTERPOLATION + ((cv2.INTER_AREA,) if op == 'resize' else ()):
                for (code, after) in colors:
                    ops = ['copy'] + (['color'] if code >= 0 else []) + (['reproject'] if op == 'rectify' else ['lattice'])
                    p = dict(family='image_geometry', variant=op, source=src_id, ops=ops, opencv=build, interp=interp, desc=f'{op} source {src_id}, OpenCV {build}, interpolation {interp}')
                    p['from'] = fr
                    p['to'] = to
                    if c is not None:
                        p['camera'] = c
                    if code >= 0:
                        p.update(color_code=code, color_after=after)
                    yield p

def candidates(sid, layouts, pairs):
    if not image_layout(layouts[sid]):
        return []
    best = {}
    for (src_id, (body, target)) in pairs.items():
        for p in choices(src_id, layouts[src_id], layouts[sid], mix=True):
            try:
                (_, corr, _) = encode(p, target, {src_id: body})
                cost = len(packed(p).encode()) + len(corr)
            except (ValueError, OverflowError):
                continue
            key = (src_id, p['variant'], p['opencv'])
            if key not in best or cost < best[key][0]:
                best[key] = (cost, p)
    return [p for (_, p) in best.values()]

def encode(p, body, ctx):
    raw = np.frombuffer(body, 'u1')
    delta = raw ^ render(p, ctx)
    miss = np.count_nonzero(delta)
    return (b'', codec.compress(delta) if miss else b'', int(len(raw) - miss))

def decode(p, state, corr, n, ctx):
    raw = render(p, ctx)
    if state or len(raw) != n:
        raise ValueError('Image geometry extent differs')
    if corr:
        raw = raw ^ np.frombuffer(codec.decompress(corr), 'u1')
    return raw
