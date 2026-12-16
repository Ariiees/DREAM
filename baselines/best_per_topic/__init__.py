"""§6.2. Measure complete indexed topics and materialize each smallest exact choice."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from time import perf_counter, process_time
from types import SimpleNamespace
import json
import os
import struct
import numpy as np
import zstandard as zs
from dream.message import info_for, packed, NS
from baselines.best_per_topic.codecs import sensor as sensors
from mcap.reader import make_reader
from mcap.writer import Writer, CompressionType
from baselines.mcap import native as mcap_native
from dream.families import planes as plane_codec
from baselines.best_per_topic.codecs import ffv1, transpose, zstd
NATIVE = ('MCAP-Zstd3', 'MCAP-Zstd19')
Z19 = 'per-message Zstd19'
FFV1 = 'FFV1'
TRANSPOSE = 'transpose+Zstd3'
FORMATS = (*NATIVE, FFV1, TRANSPOSE, Z19)

def candidates(kind):
    return (*NATIVE, *((FFV1,) if kind == 'Camera' else (TRANSPOSE,) if kind == 'LiDAR' else ()), Z19)

def image_planes(info):
    (h, w, step) = (info['h'], info['w'], info['step'])
    enc = info['enc'].lower()
    if enc in ('mono16', '16uc1', 'depth16') and step == 2 * w:
        return [((h, w), np.dtype('<u2'))]
    if enc in ('rgb8', 'bgr8', 'rgba8', 'bgra8') and step in (3 * w, 4 * w):
        return [((h, w, 3), np.dtype('u1'))] + ([((h, w), np.dtype('u1'))] if step == 4 * w else [])
    return [((h, step), np.dtype('u1'))]

def encode_packet(mode, wire, info):
    if sensors.base(mode) in sensors.SETTINGS:
        return sensors.encode(mode, wire, info)
    if mode == Z19:
        return zstd.encode(wire)
    if mode == TRANSPOSE:
        return zstd.encode(transpose.transpose(wire, info), 3)
    (off, n) = (info['off'], info['n'])
    (h, w) = (info['h'], info['w'])
    env = wire[:off] + wire[off + n:]
    if info['enc'].lower() in ('uyvy', 'yuv422'):
        ctx = ffv1.encoder(w, h)
        frame = ffv1.video_frame(ffv1.planes(wire, dict(info, enc='yuv422')), ctx.pix_fmt)
        frame.pts = 0
        frames = ctx.encode(frame)
        if len(frames) != 1 or ctx.encode(None):
            raise ValueError('FFV1 delayed output')
        out = BytesIO()
        for part in (ctx.extradata or b'', env, bytes(frames[0])):
            ffv1.write_part(out, part)
        return out.getvalue()
    planes = image_planes(info)
    body = memoryview(wire)[off:off + n]
    if len(planes) == 2:
        image = np.frombuffer(body, 'u1').reshape(h, w, 4)
        arrays = (image[:, :, :3], image[:, :, 3])
    else:
        (shape, dtype) = planes[0]
        arrays = (np.frombuffer(body, dtype).reshape(shape),)
    parts = [plane_codec.compress(a, 'ffv1', 1) for a in arrays]
    return struct.pack('<I', len(env)) + env + b''.join((struct.pack('<I', len(part)) + part for part in parts))

def decode_packet(mode, blob, info):
    if sensors.base(mode) in sensors.SETTINGS:
        return sensors.decode(mode, blob, info)
    if mode == Z19:
        return zstd.decode(blob)
    if mode == TRANSPOSE:
        return transpose.transpose(zstd.decode(blob), info, True)
    if info['enc'].lower() in ('uyvy', 'yuv422'):
        buf = BytesIO(blob)
        return ffv1.decoded_video(buf, info)
    buf = BytesIO(blob)

    def part():
        (n,) = struct.unpack('<I', buf.read(4))
        v = buf.read(n)
        if len(v) != n:
            raise EOFError('FFV1 record extent')
        return v
    env = part()
    arrays = [plane_codec.decompress(part(), shape, dt, 'ffv1', 1) for (shape, dt) in image_planes(info)]
    if buf.read():
        raise ValueError('FFV1 trailing extent')
    pixels = arrays[0] if len(arrays) == 1 else np.dstack(arrays)
    off = info['off']
    return env[:off] + pixels.tobytes() + env[off:]

def packet_layout(mode, original):
    if mode == Z19:
        return None
    if sensors.base(mode) in sensors.SETTINGS:
        return {k: original[k] for k in ('off', 'n', 'w', 'h', 'step', 'enc', 'row', 'fields', 'endian') if k in original}
    if mode == FFV1:
        return {k: original[k] for k in ('off', 'n', 'w', 'h', 'step', 'enc')}
    return dict(off=original['off'], n=original['n'], step=original['step'], fields={})

class Sink:
    """Write a physical candidate while accounting for its length and digest."""

    def __init__(self, file):
        self.file = file
        self.n = 0
        self.digest = sha256()

    def tell(self):
        return self.n

    def write(self, b):
        self.file.write(b)
        self.digest.update(b)
        self.n += len(b)
        return len(b)

def topic_encode(src, sid, refs, mode, file):
    name = src.names[sid]
    sink = Sink(file)
    rows = []
    layouts = []
    layout_ids = {}
    sizes = []
    profiles = []
    pending = []
    raw = 0
    if mode in NATIVE:
        writer = Writer(sink, chunk_size=4 << 20, compression=CompressionType.ZSTD)
        writer.start(profile=getattr(src, 'profile', 'ros2'))
        topic = SimpleNamespace(meta=src.meta, names=[name], kinds=[src.kinds[sid]], encoding=getattr(src, 'encoding', 'cdr'))
        mcap_native.register_channels(writer, topic)
    last = None
    encode_cpu = 0.0
    gop = []
    gop_lengths = []
    point_slots = 0
    video = sensors.base(mode) == sensors.VIDEO

    def emit_gop():
        nonlocal encode_cpu
        if not gop:
            return
        t = process_time()
        blob = sensors.encode_gop(mode, gop)
        encode_cpu += process_time() - t
        sink.write(blob)
        sizes.append(len(blob))
        gop_lengths.append(len(gop))
        gop.clear()
    from contextlib import nullcontext
    codec = mcap_native.compressor_level(3 if mode == NATIVE[0] else 19) if mode in NATIVE else nullcontext()
    with codec:
        for (i, ref) in refs:
            msg = src.message(ref)
            wire = msg.data
            raw += len(wire)
            rows.append([i, msg.ts, msg.pub, msg.key, msg.shard, msg.channel, msg.seq])
            if mode in NATIVE:
                tick = process_time()
                sec = (msg.ts - src.meta['start']) // NS
                if last is not None and sec != last:
                    writer._Writer__finalize_chunk()
                last = sec
                writer.add_message(1, msg.ts, wire, msg.pub, msg.seq)
                encode_cpu += process_time() - tick
            else:
                info = None
                if mode != Z19:
                    info = packet_layout(mode, info_for(src, msg))
                    if 'fields' in info and 'w' in info:
                        point_slots += info['w'] * info['h']
                    key = packed(info)
                    if key not in layout_ids:
                        layout_ids[key] = len(layouts)
                        layouts.append(info)
                    profiles.append(layout_ids[key])
                if video:
                    sec = (msg.ts - src.meta['start']) // NS
                    if last != sec:
                        emit_gop()
                    last = sec
                    gop.append((wire, info))
                    continue
                tick = process_time()
                blob = encode_packet(mode, wire, info)
                encode_cpu += process_time() - tick
                sink.write(blob)
                sizes.append(len(blob))
        if mode in NATIVE:
            tick = process_time()
            writer.finish()
            encode_cpu += process_time() - tick
        if video:
            emit_gop()
    meta = dict(sid=sid, mode=mode, rows=rows)
    if mode not in NATIVE:
        meta['sizes'] = sizes
    if video:
        meta['gop_lengths'] = gop_lengths
    if layouts:
        meta.update(layouts=layouts, profiles=profiles)
    idx = zs.compress(packed(meta), 3)
    return (idx, dict(bytes=sink.n + len(idx), data_B=sink.n, index_B=len(idx), raw_B=raw, encode_cpu_s=encode_cpu, point_slots=point_slots, data_sha=sink.digest.hexdigest(), index_sha=sha256(idx).hexdigest(), messages=len(rows), certified=0))

def best(src, path):
    begin = perf_counter()
    begin_cpu = process_time()
    path.mkdir(parents=True, exist_ok=False)
    groups = defaultdict(list)
    for (i, ref) in enumerate(src.refs):
        groups[ref.sid].append((i, ref))
    times = Counter()
    topic_prices = {}
    streams = {}
    files = {}
    used = 0
    for (sid, name) in enumerate(src.names):
        refs = groups[sid]
        book = src.codec_prices
        prices = book['topics'][str(sid)]['complete']
        winner = min((k for (k, v) in prices.items() if v['status'] == 'verified'), key=lambda k: prices[k]['bytes'])
        t = perf_counter()
        cpu = process_time()
        filename = str(sid) + ('.mcap' if winner in NATIVE else '.bin')
        with (path / filename).open('xb') as output:
            (idx, actual) = topic_encode(src, sid, refs, winner, file=output)
            output.flush()
            os.fsync(output.fileno())
        index_name = str(sid) + '.index.zst'
        with (path / index_name).open('xb') as output:
            output.write(idx)
            output.flush()
            os.fsync(output.fileno())
        expected = prices[winner]
        if any((actual[k] != expected[k] for k in ('bytes', 'data_sha', 'index_sha', 'messages'))):
            raise ValueError('Materialized winner differs')
        files[filename] = actual['data_sha']
        files[index_name] = actual['index_sha']
        used += actual['bytes']
        streams[name] = dict(stored_B=actual['bytes'], raw_B=actual['raw_B'], messages=len(refs), winner=winner, N=len(prices))
        topic_prices[name] = prices
        times.update(encode_s=perf_counter() - t, encode_cpu_s=process_time() - cpu)
    t = perf_counter()
    cpu = process_time()
    shared = zs.compress(packed(src.meta), 3)
    with (path / 'catalog.zst').open('xb') as output:
        output.write(shared)
        output.flush()
        os.fsync(output.fileno())
    files['catalog.zst'] = sha256(shared).hexdigest()
    times.update(encode_s=perf_counter() - t, encode_cpu_s=process_time() - cpu)
    times['selection_s'] = src.codec_prices['selection_s']
    times['selection_cpu_s'] = src.codec_prices['selection_cpu_s']
    return dict(bytes=used + len(shared), catalog_B=len(shared), payload_B=used, count=len(src.refs), topic_candidates=topic_prices, streams=streams, files=files, retained=True, wall_s=times['selection_s'] + times['encode_s'], cpu_s=times['selection_cpu_s'] + times['encode_cpu_s'], **times)

def topic_originals(path, sid, name, index):
    mode = index['mode']
    if sid != index['sid']:
        raise ValueError('Mixed topic identity')
    if mode in NATIVE:
        with (path / (str(sid) + '.mcap')).open('rb') as f:
            messages = make_reader(f, validate_crcs=True).iter_messages(log_time_order=False)
            for (row, (_, channel, msg)) in zip(index['rows'], messages, strict=True):
                if channel.topic != name or [msg.log_time, msg.publish_time, msg.sequence] != [row[1], row[2], row[6]]:
                    raise ValueError('Native topic envelope')
                yield (row, msg.data)
    else:
        with (path / (str(sid) + '.bin')).open('rb') as f:
            rows = iter(index['rows'])
            at = 0
            lengths = index.get('gop_lengths', [1] * len(index['sizes']))
            for (count, n) in zip(lengths, index['sizes'], strict=True):
                blob = f.read(n)
                if len(blob) != n:
                    raise EOFError('Stored candidate extent')
                profiles = [index['layouts'][i] for i in index['profiles'][at:at + count]] if 'layouts' in index else [None]
                wires = sensors.decode_gop(blob, profiles) if 'gop_lengths' in index else [decode_packet(mode, blob, profiles[0])]
                for wire in wires:
                    yield (next(rows), wire)
                at += count
            if f.read(1) or next(rows, None) is not None:
                raise ValueError('Trailing candidate data or identity rows')

def mixed_originals(path):
    meta = json.loads(zs.decompress((path / 'catalog.zst').read_bytes()))
    for (sid, topic) in enumerate(meta['topics']):
        index = json.loads(zs.decompress((path / (str(sid) + '.index.zst')).read_bytes()))
        for (row, wire) in topic_originals(path, sid, topic, index):
            yield (row[0], sid, row[1:], wire)
