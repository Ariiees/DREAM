"""§4.3. Lattice, table and direct image candidates."""
import ctypes
from dream.parameters import BUILD
from dream.families import planes as planes
from functools import lru_cache
import numpy as np
from dream.entropy import codec as C
from dream.entropy import codec as D

def program(nodes, description, shape):
    return dict(family='grid', ir=nodes, ops=list(dict.fromkeys((x['op'] for x in nodes))), desc=description, shape=shape)

def make_delta(data, pred):
    delta = np.bitwise_xor(data, pred)
    errors = np.count_nonzero(delta)
    return (C.compress(delta) if errors else b'', int(data.size - errors))

def candidates(layout, samples):
    fields = [(o, np.dtype(dt)) for (o, dt) in layout['fields']]
    (w, h, k) = (layout['width'], layout['height'], layout['stride'])
    if w * h * k != len(samples[0]) or h < 2:
        return []
    shape = [h, w, k]
    answers = []
    if fields == [(i, np.dtype('u1')) for i in range(3)] and k == 3 and (w % 2 == 0):
        return [dict(program([dict(op='cast', dtype='|u1')], 'direct FFV1 image', shape), direct=True, coders=['ffv1'])]
    if len(fields) == 1 and fields[0][0] == 0 and (fields[0][1].kind == 'u') and (k == fields[0][1].itemsize) and (k <= 2):
        dtype = fields[0][1].str
        initial = np.frombuffer(samples[0], dtype)
        values = np.unique(initial)
        if 1 < len(values) <= 16384:
            nodes = [dict(op='lookup', values=values.tolist(), dtype=dtype), dict(op='cast', dtype='u1' if len(values) <= 256 else '<u2')]
            answers.append(program(nodes, 'integer sensor values = lookup[stored level index]', shape))
        for (sx, sy) in ((2, 1), (1, 2), (2, 2)):
            nodes = [dict(op='lattice', sx=sx, sy=sy, dtype=dtype)]
            answers.append(program(nodes, f'grid[{sy}*row,{sx}*col] broadcast to local cells', shape))
    if k in (1, 2, 3) and len(fields) in (1, 3):
        answers.append(dict(program([dict(op='cast', dtype=fields[0][1].str)], 'direct FFV1 image', shape), direct=True, coders=['ffv1']))
    for candidate in list(answers):
        nodes = indexes(candidate)
        if 'lattice' in nodes and 'sx' in nodes['lattice']:
            answers.append(dict(candidate, select_planes=True, desc=candidate['desc'] + ' with per-plane coder selection'))
    return answers

def indexes(program):
    return {x['op']: x for x in program['ir']}

def generation(program, state, n):
    op = indexes(program)
    (h, w, k) = program['shape']
    if n != h * w * k:
        raise ValueError('grid extent differs from fitted domain')
    if 'lookup' in op:
        vals = op['lookup']
        table = np.asarray(vals['values'], dtype=vals['dtype'])
        return table[state.view(op['cast']['dtype'])].view('u1')
    lat = op['lattice']
    (x, y) = (lat['sx'], lat['sy'])
    cells = state.view(lat['dtype']).reshape((h + y - 1) // y, (w + x - 1) // x)
    return np.ascontiguousarray(np.repeat(np.repeat(cells, y, axis=0), x, axis=1)[:h, :w]).view('u1').ravel()

def latent(program, body):
    op = indexes(program)
    raw = np.frombuffer(body, 'u1')
    if program.get('direct'):
        return raw
    if 'lookup' in op:
        spec = op['lookup']
        v = np.asarray(spec['values'], dtype=spec['dtype'])
        state = np.minimum(np.searchsorted(v, raw.view(v.dtype)), len(v) - 1).astype(op['cast']['dtype']).view('u1')
    else:
        (h, w, _) = program['shape']
        lat = op['lattice']
        state = raw.view(lat['dtype']).reshape(h, w)[::lat['sy'], ::lat['sx']].copy().view('u1').ravel()
    return state

def encode(program, body, ctx):
    state = latent(program, body)
    raw = np.frombuffer(body, 'u1')
    if program.get('direct'):
        return (planes.pack(program, state), b'', len(body))
    (corr, exact) = make_delta(raw, generation(program, state, len(body)))
    if 'coders' in program:
        return (planes.pack(program, state), corr, exact)
    return (C.compress(state), corr, exact)

def decode(program, state, corr, n, ctx):
    latent = planes.unpack(program, state) if 'coders' in program else np.frombuffer(D.decompress(state), 'u1')
    if program.get('direct'):
        return latent
    out = generation(program, latent, n)
    return np.bitwise_xor(out, np.frombuffer(D.decompress(corr), 'u1')) if corr else out

def select_coders(programs, rows, original):
    opts = [p for p in programs if p.get('select_planes')]
    for p in opts:
        costs = np.zeros((len(planes.shapes(p)), len(planes.CODERS)), dtype=np.int64)
        for row in rows:
            state = latent(p, original(row)[1])
            for (i, a) in enumerate(planes.separate(p, state)):
                for (j, coder) in enumerate(planes.CODERS):
                    costs[i, j] += len(planes.compress(a, coder))
        p.pop('select_planes')
        p['coders'] = [planes.CODERS[j] for j in np.argmin(costs, axis=1)]
        p['desc'] += ' (' + ', '.join(p['coders']) + ')'
