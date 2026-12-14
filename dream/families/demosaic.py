"""§4.3. Recorded mosaic and calibrated companion image."""
import cv2
import numpy as np
import zstandard as zs
cv2.setNumThreads(1)
from dream.entropy import codec as Z
from dream.entropy import codec as D

def candidates(target, contexts, layouts):
    (h, w) = (target['height'], target['width'])
    if min(h, w) < 4 or not contexts:
        return []
    out = []
    for (sid, source) in layouts.items():
        if sid not in contexts[0] or (source['height'], source['width']) != (h, w):
            continue
        if len(contexts[0][sid]) != h * w * source['stride']:
            continue
        if source['fields'] == [[0, 'u1']] and target['fields'] == [[0, 'u1'], [1, 'u1'], [2, 'u1']]:
            for phase in ('RGGB', 'BGGR', 'GBRG', 'GRBG'):
                for method in ('', '_EA', '_VNG'):
                    short = {'RGGB': 'BG', 'BGGR': 'RG', 'GBRG': 'GR', 'GRBG': 'GB'}[phase]
                    code = getattr(cv2, 'COLOR_Bayer' + short + '2RGB' + method)
                    out.append(dict(family='image_pair', ops=['copy', 'color'], ir=dict(src=sid, shape=[h, w], code=code), desc=f"prior mosaic {sid}, {phase} demosaic {method or 'bilinear'}"))
        calibration = source.get('calibration')
        if calibration and source['fields'] == target['fields'] and (source['stride'] in (1, 3)):
            out.append(dict(family='image_pair', ops=['copy', 'reproject'], ir=dict(src=sid, shape=[h, w], channels=source['stride'], calibration=calibration), desc='rectify source using recorded K/D/R/P'))
    return out

def render(p, ctx):
    ir = p['ir']
    (h, w) = ir['shape']
    a = np.frombuffer(ctx[ir['src']], np.uint8)
    if 'code' in ir:
        return cv2.cvtColor(a.reshape(h, w), ir['code']).ravel()
    c = ir['calibration']
    (k, d, r, proj) = (np.asarray(c[key], dtype='f8') for key in ('k', 'd', 'r', 'p'))
    (x, y) = cv2.initUndistortRectifyMap(k.reshape(3, 3), d, r.reshape(3, 3), proj.reshape(3, 4)[:, :3], (w, h), cv2.CV_16SC2)
    return cv2.remap(a.reshape(h, w, ir['channels']), x, y, cv2.INTER_LINEAR).ravel()

def encode(p, body, ctx):
    a = np.frombuffer(body, np.uint8)
    delta = a ^ render(p, ctx)
    miss = np.count_nonzero(delta)
    return (b'', Z.compress(delta) if miss else b'', int(len(a) - miss))

def decode(p, state, corr, n, ctx):
    pred = render(p, ctx)
    return pred ^ np.frombuffer(D.decompress(corr), np.uint8) if corr else pred
