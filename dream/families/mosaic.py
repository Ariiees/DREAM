"""§4.3. Mosaic reconstruction."""
import ctypes
from functools import lru_cache
from itertools import product
from dream.parameters import BUILD
import numpy as np
import zstandard as zstd
PATTERNS = {'RGGB': (0, 0), 'BGGR': (1, 1), 'GRBG': (0, 1), 'GBRG': (1, 0)}
STANDARDS = {'BT.601': (0.299, 0.114), 'BT.709': (0.2126, 0.0722)}

@lru_cache(maxsize=1)
def _kernel():
    dll = ctypes.CDLL(str(BUILD / 'camera_model.so'))
    ptr = ctypes.c_void_p
    arguments = [ptr] + [ctypes.c_int] * 5
    dll.camera_features.argtypes = arguments + [ptr]
    dll.camera_predict.argtypes = arguments + [ptr, ptr]
    dll.camera_features.restype = dll.camera_predict.restype = None
    return dll

def _rgb(yuv, model):
    """Expand pair-shared chroma to floating-point RGB, before clipping."""
    if yuv.ndim != 2 or yuv.dtype != np.uint8 or yuv.shape[1] % 4:
        raise ValueError('expected uint8 packed UYVY with an even pixel width')
    (kr, kb) = STANDARDS[model['standard']]
    kg = 1 - kr - kb
    limited = model['range'] == 'limited'
    y = yuv[:, 1::2].astype(np.float32)
    y -= 16 if limited else 0
    y *= 255 / (219 if limited else 255)
    uv = yuv[:, ::2].astype(np.float32) - 128
    uv *= 255 / (224 if limited else 255)
    (cb, cr) = (uv[:, ::2], uv[:, 1::2])
    y = y.reshape(*cb.shape, 2)
    rgb = np.empty((*y.shape, 3), np.float32)
    rgb[..., 0] = y + ((2 - 2 * kr) * cr)[..., None]
    rgb[..., 1] = y - ((2 - 2 * kb) * kb / kg * cb + (2 - 2 * kr) * kr / kg * cr)[..., None]
    rgb[..., 2] = y + ((2 - 2 * kb) * cb)[..., None]
    return rgb.reshape(y.shape[0], -1, 3)

def _sample(rgb, pattern):
    (h, w) = rgb.shape[:2]
    (red_y, red_x) = PATTERNS[pattern]
    result = np.empty((h, w), np.uint8)
    for (y, x) in product(range(2), repeat=2):
        channel = 0 if (y, x) == (red_y, red_x) else 2 if (y, x) == (1 - red_y, 1 - red_x) else 1
        result[y::2, x::2] = np.clip(np.rint(rgb[y::2, x::2, channel]), 0, 255)
    return result

def mosaic(yuv, model):
    """Infer one unsigned byte per pixel at the chosen CFA phase."""
    return _sample(_rgb(yuv, model), model['pattern'])

def _geometry(m, model):
    (h, w) = m.shape
    if m.dtype != np.uint8 or h < 1 or w < 2 or w % 2:
        raise ValueError('expected a uint8 Bayer plane with an even pixel width')
    padded = np.ascontiguousarray(np.pad(m, 2, mode='reflect'))
    args = (padded.ctypes.data, h, w, *PATTERNS[model['pattern']], model['demosaic'] == 'MHC')
    return (padded, args)

def _features(m, model):
    (padded, args) = _geometry(m, model)
    rgb16 = np.empty((*m.shape, 3), np.int16)
    _kernel().camera_features(*args, rgb16.ctypes.data)
    return rgb16

def _store_color(model, rgb_matrix, offsets):
    (kr, kb) = STANDARDS[model['standard']]
    kg = 1 - kr - kb
    luma = np.array((kr, kg, kb))
    color = np.array([luma, (np.array((0, 0, 1)) - luma) / (2 - 2 * kb), (np.array((1, 0, 0)) - luma) / (2 - 2 * kr)])
    limited = model['range'] == 'limited'
    if limited:
        color *= np.array((219 / 255, 224 / 255, 224 / 255))[:, None]
    mat = color @ rgb_matrix
    bias = color @ offsets + np.array((16 if limited else 0, 128, 128))
    q = np.rint(np.column_stack([mat, bias]) * 4096)
    if not np.all(np.isfinite(q)) or np.max(np.abs(q)) > np.iinfo(np.int32).max:
        raise ValueError('color transform outside representable Q12 range')
    model.update(matrix=rgb_matrix.tolist(), offsets=offsets.tolist(), yuv_q12=q.astype(np.int32).tolist())

def predict(m, model):
    """Reconstruct even/odd Y and centered pair-averaged U/V in original packing."""
    (padded, args) = _geometry(m, model)
    coeff = np.ascontiguousarray(model['yuv_q12'], dtype=np.int32)
    if coeff.shape != (3, 4):
        raise ValueError('expected 3x4 YUV matrix')
    out = np.empty((m.shape[0], 2 * m.shape[1]), np.uint8)
    _kernel().camera_predict(*args, coeff.ctypes.data, out.ctypes.data)
    return out

def _patches(yuv):
    (h, stride) = yuv.shape
    w = stride // 2
    (nr, nc) = (min(8, h // 8), min(8, w // 8))
    if nr < 1 or nc < 1 or nr * nc < 2:
        raise ValueError('fitting needs at least two disjoint 8x8 calibration patches')
    (ph, pw) = (min(48, h // nr // 2 * 2), min(48, w // nc // 2 * 2))
    (train, score) = ([], [])
    for (i, j) in product(range(nr), range(nc)):
        y = ((2 * i + 1) * h // (2 * nr) - ph // 2) // 2 * 2
        x = ((2 * j + 1) * w // (2 * nc) - pw // 2) // 2 * 2
        (score if (i + j) % 2 else train).append(yuv[y:y + ph, 2 * x:2 * (x + pw)])
    return (train, score)

def fit(yuv):
    """Return the selected JSON-serializable model and the scores of all 32 candidates."""
    (train, validation) = _patches(yuv)
    compressor = zstd.ZstdCompressor(level=3)
    scores = []
    (best, best_size) = (None, None)
    for (standard, value_range) in product(STANDARDS, ('full', 'limited')):
        base = dict(version=1, standard=standard, range=value_range)
        rgb_train = [_rgb(p, base) for p in train]
        rgb_validation = [_rgb(p, base) for p in validation]
        target = np.concatenate([p[2:-2, 2:-2].reshape(-1, 3) for p in rgb_train])
        for pattern in PATTERNS:
            train_m = [_sample(p, pattern) for p in rgb_train]
            score_m = [_sample(p, pattern) for p in rgb_validation]
            for demosaic in ('bilinear', 'MHC'):
                model = dict(base, pattern=pattern, demosaic=demosaic)
                rgb16 = np.concatenate([_features(m, model)[2:-2, 2:-2].reshape(-1, 3) for m in train_m])
                design = np.empty((len(rgb16), 4), dtype=np.float64)
                design[:, :3] = rgb16 / 16.0
                design[:, 3] = 1
                (weights, _, _, _) = np.linalg.lstsq(design, target, rcond=None)
                _store_color(model, weights[:3].T, weights[3])
                residuals = [(p[2:-2, 4:-4] - predict(m, model)[2:-2, 4:-4]).tobytes() for (p, m) in zip(validation, score_m)]
                size = len(compressor.compress(b''.join(residuals)))
                scores.append(dict(pattern=pattern, demosaic=demosaic, standard=standard, range=value_range, correction_bytes=size))
                if best_size is None or size < best_size:
                    (best, best_size) = (model, size)
    return (best, scores)
