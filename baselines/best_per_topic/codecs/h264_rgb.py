"""§6.2. Exact RGB video in one-second groups."""
from fractions import Fraction
import av, numpy as np

def video_parts(wire, d):
    from baselines.best_per_topic.codecs.sensor import image_parts, image_wire, image_layout, section, split
    (a, env) = image_parts(wire, d)
    a = np.ascontiguousarray(a)
    if a.dtype.itemsize == 1 and a.ndim == 3 and (a.shape[2] in (3, 4)):
        if a.shape[2] == 4:
            env = section(env, a[:, :, 3].tobytes())
        return (np.ascontiguousarray(a[:, :, :3]), env)
    gray = a.view('u1').reshape(d['h'], -1)
    return (np.repeat(gray[:, :, None], 3, axis=2), env)

def video_wire(rgb, env, d):
    from baselines.best_per_topic.codecs.sensor import image_parts, image_wire, image_layout, section, split
    (dt, ch) = image_layout(d)
    if dt.itemsize == 1 and ch in (3, 4):
        if ch == 4:
            (env, alpha) = split(env)
            rgb = np.dstack((rgb, np.frombuffer(alpha, 'u1').reshape(d['h'], d['w'])))
        a = rgb
    else:
        a = np.ascontiguousarray(rgb[:, :, 0]).view(dt.newbyteorder('='))
    return image_wire(a, env, d)

def video_encode(mode, frames):
    codec = av.CodecContext.create('libx264rgb', 'w')
    for (i, (wire, d)) in enumerate(frames):
        (rgb, env) = video_parts(wire, d)
        if i == 0:
            (h, w) = rgb.shape[:2]
            codec.height = h
            codec.width = w
            codec.pix_fmt = 'rgb24'
            codec.time_base = Fraction(1, 30)
            codec.thread_count = 1
            codec.options = {'qp': '0', 'preset': 'placebo' if mode.endswith('/max') else 'medium', 'x264-params': 'bframes=0:scenecut=0:keyint=2147483647:repeat-headers=1'}
            codec.open()
        if rgb.shape[:2] != (h, w):
            raise ValueError('Video extent changed within a recorded second')
        frame = av.VideoFrame.from_ndarray(rgb, format='rgb24')
        frame.pts = i
        if i == 0:
            frame.pict_type = av.video.frame.PictureType.I
        yield (env, list(codec.encode(frame)))
    yield (None, list(codec.encode(None)))

def encode_gop(mode, frames):
    from baselines.best_per_topic.codecs.sensor import image_parts, image_wire, image_layout, section, split
    env = []
    packets = []
    for (e, pk) in video_encode(mode, frames):
        if e is not None:
            env.append(e)
        packets.extend(pk)
    if len(packets) != len(frames) or not packets[0].is_keyframe:
        raise ValueError('H264 keyframe cadence')
    return section(*(section(e, bytes(p)) for (e, p) in zip(env, packets, strict=True)))

def decode_gop(blob, layouts, last=None):
    from baselines.best_per_topic.codecs.sensor import image_parts, image_wire, image_layout, section, split
    codec = av.CodecContext.create('h264', 'r')
    codec.thread_count = 1
    for (i, (record, d)) in enumerate(zip(split(blob), layouts, strict=True)):
        (env, pkt) = split(record)
        frames = codec.decode(av.Packet(pkt))
        if len(frames) != 1:
            raise ValueError('H264 delayed display')
        yield video_wire(frames[0].to_ndarray(format='rgb24'), env, d)
        if i == last:
            return
    if codec.decode(None):
        raise ValueError('H264 extra frame')
