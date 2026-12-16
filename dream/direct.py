"""§4.4. Compete with the same exact formats priced by Best-per-topic."""
import json
from hashlib import sha256
import zstandard as zs
from dream.message import packed
from baselines.best_per_topic import encode_packet, decode_packet, packet_layout
from baselines.best_per_topic.codecs import sensor as sensors

def encode_group(mode, jobs):
    frames = [(job[1].data, packet_layout(mode, job[4])) for (job, record, digest) in jobs]
    if sensors.base(mode) == sensors.VIDEO:
        raise ValueError("Direct records require independent frame access")
    groups = [([i], encode_packet(mode, wire, d)) for i, (wire, d) in enumerate(frames)]
    result = []
    for (indices, blob) in groups:
        layouts = []
        profiles = []
        for i in indices:
            d = frames[i][1]
            if d not in layouts:
                layouts.append(d)
            profiles.append(layouts.index(d))
        hdr = zs.compress(packed([mode, layouts, profiles]), 3)
        emitted = originals(hdr, blob)
        for (i, wire) in zip(indices, emitted, strict=True):
            if sha256(wire).digest() != jobs[i][2]:
                raise ValueError(('DREAM direct SHA', mode, i))
        result.append((indices, hdr, blob))
    return result

def originals(header, blob, last=None):
    (mode, layouts, profiles) = json.loads(zs.decompress(header))
    infos = [layouts[j] for j in profiles]
    if sensors.base(mode) == sensors.VIDEO:
        yield from sensors.decode_gop(blob, infos, last)
    else:
        if len(infos) != 1:
            raise ValueError('Per-message codec extent')
        yield decode_packet(mode, bytes(blob), infos[0])
