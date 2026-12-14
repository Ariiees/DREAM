"""§4.3. Depth rank tables and spatial repetition."""
import re
import struct
import numpy as np
from dream.families import planes as planes
from dream.entropy import codec
from dream.parameters import CODERS
U32 = struct.Struct('<I')

def spec_for(layout, size):
    (h, w, stride) = (layout[k] for k in ('height', 'width', 'stride'))
    if min(h, w) < 8 or h * w * stride != size or layout.get('point_record'):
        return None
    fields = layout['fields']
    enc = layout.get('encoding', '').lower()
    typed = re.fullmatch('(8|16|32|64)([usf])c([1-4])', enc)
    if typed:
        (width, kind, channels) = typed.groups()
        dtype = np.dtype({'u': 'u', 's': 'i', 'f': 'f'}[kind] + str(int(width) // 8))
        count = int(channels)
    elif fields:
        dtype = np.dtype(fields[0][1])
        count = len(fields)
        if [(a, np.dtype(b)) for (a, b) in fields] != [(i * dtype.itemsize, dtype) for i in range(count)]:
            return None
    else:
        return None
    if count not in (1, 2, 3, 4) or count * dtype.itemsize != stride:
        return None
    return [h, w, count, dtype.newbyteorder('>' if layout.get('bigendian') else '<').str]

def value_words(body, shape):
    (h, w, ch, dtype) = shape
    word = np.dtype(dtype)
    return np.frombuffer(body, dtype=np.dtype('u' + str(word.itemsize)).newbyteorder(word.byteorder)).reshape(h, w, ch)

def dictionary(array):
    if array.dtype.itemsize <= 2:
        used = np.bincount(array.ravel().astype(np.int32), minlength=1 << 8 * array.dtype.itemsize)
        table = np.flatnonzero(used).astype(array.dtype)
        dtype = 'u1' if len(table) <= 256 else '<u2'
        ranks = np.empty(len(used), dtype)
        ranks[table] = np.arange(len(table), dtype=dtype)
        return (table, ranks[array])
    (table, ids) = np.unique(array, return_inverse=True)
    if len(table) > 65536:
        raise ValueError('dictionary exceeds the 16-bit index domain')
    dtype = 'u1' if len(table) <= 256 else '<u2'
    return (table, ids.astype(dtype).reshape(array.shape))

def compact_table(table):
    raw = table.tobytes()
    compressed = codec.compress(raw)
    return b'Z' + compressed if len(compressed) < len(raw) else b'R' + raw

def expand_table(blob, dtype):
    if blob[:1] not in (b'R', b'Z'):
        raise ValueError('Invalid table encoding')
    return np.frombuffer(codec.decompress(blob[1:]) if blob[:1] == b'Z' else blob[1:], dtype)

def decompose(p, body):
    shape = p['shape']
    words = value_words(body, shape)
    kind = p['variant']
    if kind == 'lookup':
        (table, idx) = dictionary(words[:, :, 0])
        return ([idx], compact_table(table), words)
    if kind == 'split_lookup':
        low = p['low_bits']
        whole = words[:, :, 0].astype('<u4')
        coarse = (whole >> low).astype('<u2' if low == 16 else '<u4')
        (table, idx) = dictionary(coarse)
        remainder = (whole & (1 << low) - 1).astype('<u2' if low == 16 else 'u1')
        return ([idx, remainder], compact_table(table), words)
    if kind == 'quantize':
        a = words[:, :, 0].astype('int64')
        origin = int(a.min())
        stride = int(np.gcd.reduce((a - origin).ravel())) or 1
        index = (a - origin) // stride
        if index.max() > 65535:
            raise ValueError('quantized index exceeds the 16-bit domain')
        dtype = 'u1' if index.max() < 256 else '<u2'
        return ([index.astype(dtype)], struct.pack('<QQ', origin, stride), words)
    if kind == 'lanes':
        lanes = [words[:, :, k] for k in p['stored_lanes']]
        return (lanes, b'', assemble_lanes(p, lanes))
    from dream.families.colour import split_color
    return split_color(p, words)

def assemble_lanes(p, lanes):
    out = np.empty(p['shape'][:3], dtype=lanes[0].dtype)
    for (i, (op, value)) in enumerate(p['lanes']):
        out[:, :, i] = lanes[value] if op == 'copy' else value
    return out

def unpacked_planes(p, state):
    count = len(p['coders'])
    pos = 4 * (count + 1)
    lengths = struct.unpack_from('<' + 'I' * (count + 1), state)
    table = state[pos:pos + lengths[0]]
    pos += len(table)
    result = []
    for length in lengths[1:]:
        if pos + length > len(state) or length == 0:
            raise ValueError('Invalid image plane extent')
        result.append(state[pos:pos + length])
        pos += length
    if pos != len(state):
        raise ValueError('Invalid image state extent')
    return (table, result)

def pack_parts(parts, table, coders):
    blobs = []
    for (a, c) in zip(parts, coders, strict=True):
        if a.dtype.itemsize not in (1, 2):
            raise ValueError('unsupported plane word width')
        item = a.dtype.itemsize
        a = np.ascontiguousarray(a, dtype='u1' if item == 1 else '<u2')
        blobs.append(bytes([item]) + planes.compress(a, c, 1))
    sections = [table, *blobs]
    return struct.pack('<' + 'I' * len(sections), *(len(s) for s in sections)) + b''.join(sections)

def encode(p, body, ctx):
    (parts, table, pred) = decompose(p, body)
    raw = value_words(body, p['shape'])
    delta = np.ascontiguousarray(np.bitwise_xor(raw, np.asarray(pred, dtype=raw.dtype)), dtype=raw.dtype).view('u1')
    errors = int(np.count_nonzero(delta))
    return (pack_parts(parts, table, p['coders']), codec.compress(delta) if errors else b'', len(body) - errors)

def plane_shapes(p):
    if p['variant'] != 'color':
        return [tuple(p['shape'][:2])] * len(p['coders'])
    from dream.families.colour import dimensions
    return dimensions(p)

def prediction(p, state):
    (table, blobs) = unpacked_planes(p, state)
    shape = p['shape']
    rawtype = np.dtype(shape[3])
    dtype = np.dtype('u' + str(rawtype.itemsize)).newbyteorder(rawtype.byteorder)
    arrays = []
    for (blob, dims, coder) in zip(blobs, plane_shapes(p), p['coders'], strict=True):
        word = blob[0]
        if word not in (1, 2):
            raise ValueError('invalid image plane word')
        arrays.append(planes.decompress(blob[1:], dims, 'u1' if word == 1 else '<u2', coder, 1))
    if p['variant'] == 'lookup':
        out = expand_table(table, dtype)[arrays[0]]
    elif p['variant'] == 'split_lookup':
        low = p['low_bits']
        coarse = expand_table(table, '<u2' if low == 16 else '<u4')[arrays[0]].astype('<u4')
        out = coarse << low | arrays[1]
    elif p['variant'] == 'quantize':
        (origin, step) = struct.unpack('<QQ', table)
        out = origin + step * arrays[0].astype('uint64')
    elif p['variant'] == 'lanes':
        out = assemble_lanes(p, arrays)
    else:
        from dream.families.colour import render
        out = render(p, arrays)
    return np.ascontiguousarray(out, dtype=dtype).view('u1').ravel()

def decode(p, state, corr, n, ctx):
    out = prediction(p, state)
    if out.size != n:
        raise ValueError('image state output length differs')
    return out ^ np.frombuffer(codec.decompress(corr), 'u1').reshape(out.shape) if corr else out

def make(shape, variant, ops, desc, **fields):
    return dict(family='image_state', shape=shape, variant=variant, ops=ops, ir=[dict(op=op) for op in ops], desc=desc, **fields)

def with_coders(p, sample):
    (parts, _, _) = decompose(p, sample)
    p['coders'] = [min(CODERS, key=lambda c: len(planes.compress(np.ascontiguousarray(a, dtype='u1' if a.dtype.itemsize == 1 else '<u2'), c, 1))) for a in parts]
    return p

def candidates(layout, body):
    shape = spec_for(layout, len(body))
    if not shape:
        return []
    (h, w, n, dtype) = shape
    grid = value_words(body, shape)
    programs = []
    if n == 1:
        if len(np.unique(grid)) <= 65536:
            programs.append(with_coders(make(shape, 'lookup', ['lookup', 'cast'], 'per-image bit-pattern table and rank plane'), body))
        if np.dtype(dtype).itemsize == 4:
            for low in (8, 16):
                p = make(shape, 'split_lookup', ['quantize', 'lookup', 'cast'], 'per-image upper-word rank and exact low-bit plane', low_bits=low)
                try:
                    programs.append(with_coders(p, body))
                except ValueError:
                    pass
        if np.dtype(dtype).kind in 'iu' and np.dtype(dtype).itemsize <= 2:
            programs.append(with_coders(make(shape, 'quantize', ['quantize', 'cast'], 'per-image integer origin, step and index plane'), body))
    if n > 1 and np.dtype(dtype).itemsize <= 2:
        stored = []
        mapping = []
        for k in range(n):
            lane = grid[:, :, k]
            if np.all(lane == lane[0, 0]):
                mapping.append(['constant', int(lane[0, 0])])
                continue
            j = next((i for (i, orig) in enumerate(stored) if np.array_equal(lane, grid[:, :, orig])), None)
            if j is None:
                j = len(stored)
                stored.append(k)
            mapping.append(['copy', j])
        if len(stored) < n:
            if not stored:
                stored.append(0)
                mapping[0] = ['copy', 0]
            ops = ['copy'] + (['constant'] if any((k == 'constant' for (k, _) in mapping)) else [])
            programs.append(with_coders(make(shape, 'lanes', ops, 'copy repeated lanes and fill fitted constant lanes', stored_lanes=stored, lanes=mapping), body))
    return programs
