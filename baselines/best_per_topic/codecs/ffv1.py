"""§6.2. Intra-frame lossless coding of packed UYVY."""
import av, struct, numpy as np
from fractions import Fraction
from baselines.best_per_topic.codecs.transpose import array

def write_part(f, data):
    f.write(struct.pack('<I', len(data)))
    f.write(data)

def read_part(f):
    (n,) = struct.unpack('<I', f.read(4))
    data = f.read(n)
    if len(data) != n:
        raise EOFError('truncated packet')
    return data

def planes(blob, layout):
    if layout['enc'].lower() != 'yuv422' or layout['step'] != 2 * layout['w']:
        raise ValueError('expected packed UYVY camera schema')
    a = array(blob, layout).reshape(layout['h'], -1, 4)
    return (a[:, :, [1, 3]].reshape(layout['h'], -1), a[:, :, 0], a[:, :, 2])

def video_frame(arrays, fmt):
    (h, w) = arrays[0].shape
    frame = av.VideoFrame(w, h, fmt)
    for (dst, src) in zip(frame.planes, arrays):
        np.frombuffer(dst, np.uint8).reshape(-1, dst.line_size)[:h, :src.shape[1]] = src
    return frame

def encoder(w, h):
    ctx = av.CodecContext.create('ffv1', 'w')
    (ctx.width, ctx.height) = (w, h)
    ctx.pix_fmt = 'yuv422p'
    ctx.time_base = Fraction(1, 30)
    ctx.thread_count = 1
    ctx.gop_size = 1
    ctx.options = {'level': '3', 'slices': '4', 'slicecrc': '1'}
    ctx.open()
    if ctx.options:
        raise ValueError(ctx.options)
    return ctx

def decoded_video(f, info):
    ctx = av.CodecContext.create('ffv1', 'r')
    (ctx.width, ctx.height) = (info['w'], info['h'])
    ctx.pix_fmt = 'yuv422p'
    ctx.extradata = read_part(f)
    ctx.thread_count = 1
    ctx.thread_type = 'SLICE'
    ctx.open()
    env = read_part(f)
    frames = ctx.decode(av.Packet(read_part(f)))
    if len(frames) != 1 or ctx.decode(None) or f.read():
        raise ValueError('FFV1 packet extent')
    plane = frames[0].reformat(format='uyvy422').planes[0]
    data = np.frombuffer(plane, np.uint8).reshape(-1, plane.line_size)[:info['h'], :info['step']].tobytes()
    off = info['off']
    return env[:off] + data + env[off:]
