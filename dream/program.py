"""§4.3. Execute the fitted program on anonymous typed arrays."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import struct
from time import perf_counter
import numpy as np
from dream.families import packed as packed_chroma
from dream.families import image_geometry
from dream.families import range_geometry
from dream.families import demosaic
from dream.families import grid
from dream.families import projection as lidar
from dream.families import shared_fields as shared
from dream.families import reprojection
OPS = {'lattice', 'quantize', 'lookup', 'time', 'trig', 'cast', 'permute', 'constant', 'copy', 'color', 'reproject'}
MODULES = {'packed': packed_chroma, 'image_pair': demosaic, 'grid': grid, 'projection': lidar, 'shared': shared, 'reproject': reprojection}
from dream.entropy import codec as Z
from dream.entropy import codec as DZ
FALLBACK = dict(family='zstd', ops=[], ir=[], desc='Zstd3(body)')

def packed(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

def transpose_program(layout):
    return dict(family='permutation', ops=['permute'], ir=[dict(op='permute', stride=layout['stride'])], desc=f"permute within records of {layout['stride']} bytes into byte planes")

def available(p, ctx):
    if p['family'] == 'image_geometry':
        return p['source'] in ctx
    if p['family'] == 'image_pair':
        return p['ir']['src'] in ctx
    if p['family'] == 'reproject':
        return p['source'] in ctx
    return True

def apply_encode(p, body, ctx):
    if "state_plane_coders" in p:
        from dream.state_planes import encode
        return encode(p, body, ctx)
    if p['family'] == 'permutation':
        k = p['ir'][0]['stride']
        state = np.frombuffer(body, 'u1').reshape(-1, k).T.copy()
        return (Z.compress(state), b'', len(body))
    return MODULES[p['family']].encode(p, body, ctx)

def apply_decode(p, state, corr, n, ctx):
    if "state_plane_coders" in p:
        from dream.state_planes import decode
        return decode(p, state, corr, n, ctx)
    if p['family'] == 'permutation':
        k = p['ir'][0]['stride']
        return np.frombuffer(DZ.decompress(state), 'u1').reshape(k, -1).T.copy()
    return MODULES[p['family']].decode(p, state, corr, n, ctx)

def context(recent, sid):
    return {k: v for (k, v) in recent.items() if k != sid}

def dependencies(program):
    if program['family'] == 'image_geometry':
        return (program['source'],)
    if program['family'] == 'image_pair':
        return (program['ir']['src'],)
    if program['family'] == 'reproject':
        return (program['source'],)
    if program['family'] == 'shared':
        return tuple(sorted({op['stream'] for op in program['ir'] if 'stream' in op}))
    return ()
from dream.families import depth_lookup as depth
MODULES.update(image_state=depth, image_geometry=image_geometry, range_geometry=range_geometry)

def storage_program(p):
    family = p['family']
    if "state_plane_coders" in p:
        return dict(mode="projection" if family=="projection" else "renderer",program=p)
    if family == 'zstd':
        return dict(mode='zstd')
    if family == 'projection':
        return dict(mode=family, program=p)
    if family == 'packed':
        if 'model' in p:
            return dict(mode='mosaic', shape=p['shape'], model=p['model'])
        if p['coders'] == ['ffv1'] * 3:
            return dict(mode='ffv1', shape=p['shape'])
        if p['coders'] == ['zstd3'] * 3:
            return dict(mode='image-zstd', shape=p['shape'])
    return dict(mode='renderer', program=p)
