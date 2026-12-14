"""§§3.1, 4.4 and 4.7, Eq. 1. Encode, restore and certify an original message."""
import zstandard as zs
import numpy as np
from dream.parameters import CORES
from dream import program as engine
from dream import certify
from dream.families import firing_groups as sectors
from dream.families import packed as packed_image

def image_ir(program):
    if program['mode'] == 'mosaic':
        return program
    return dict(shape=program['shape'], coders=['ffv1' if program['mode'] == 'ffv1' else 'zstd3'] * 3)

def encode(msg, program, layout, codec_threads=CORES, ctx=None):
    data = msg.data
    if layout is None:
        return ('zstd', b'', b'', [[zs.compress(data, 3)]], False, 0)
    (off, n) = (layout['off'], layout['n'])
    pre = data[:off]
    post = data[off + n:]
    body = memoryview(data)[off:off + n]
    mode = program['mode']
    if mode == 'renderer':
        ir = program['program']
        if not engine.available(ir, ctx or {}):
            raise ValueError('missing prior measurement')
        (state, corr, _) = engine.apply_encode(ir, body, ctx or {})
        sections = [[state, corr]]
        fast = False
        cost = len(corr)
    elif mode == 'projection':
        (sections, fast, cost) = sectors.encode(program['program'], body)
    elif mode in ('ffv1', 'image-zstd', 'mosaic'):
        (blobs, corr, _) = packed_image.encode_parts(image_ir(program), body, codec_threads)
        sections = [[blob] for blob in blobs]
        if mode == 'mosaic':
            sections.append([corr])
        fast = False
        cost = len(corr)
    else:
        return ('zstd', b'', b'', [[zs.compress(data, 3)]], False, 0)
    return (mode, pre, post, sections, fast, cost)

def rebuild(mode, pre, post, sections, program, n, codec_threads=CORES, ctx=None):
    if mode == 'zstd':
        return zs.decompress(sections[0][0])
    if mode == 'renderer':
        (state, corr) = sections[0]
        out = engine.apply_decode(program['program'], state, corr, n - len(pre) - len(post), ctx or {})
        body = memoryview(out).cast('B')
    elif mode in ('ffv1', 'image-zstd', 'mosaic'):
        blobs = [parts[0] for parts in sections]
        corr = blobs.pop() if mode == 'mosaic' else b''
        body = packed_image.decode_parts(image_ir(program), blobs, corr, codec_threads)
    elif mode == 'projection':
        from dream.families.grouped_decode import reconstruct
        bind = program['program']['ir']['layout']
        (out, _) = reconstruct(program['program'], sections, (n - len(pre) - len(post)) // bind['stride'])
        body = memoryview(sectors.pr._ordered(out, bind, inverse=True)).cast('B')
    else:
        raise ValueError('Unknown record mode')
    return b''.join((pre, body, post))

def stored_size(encoded):
    (_, pre, post, sections, _, _) = encoded
    return len(pre) + len(post) + sum((len(part) for section in sections for part in section))

def certified(msg, program, layout, codec_threads=CORES, ctx=None):

    def literal():
        return encode(msg, {}, None, codec_threads)

    def candidate():
        return encode(msg, program, layout, codec_threads, ctx)

    def decode(record):
        return rebuild(*record[:4], program, len(msg.data), codec_threads, ctx)
    active = candidate if layout is not None and program['mode'] != 'zstd' else None
    return certify.choose(msg.data, literal, active, stored_size, decode)
