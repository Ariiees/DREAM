"""§4.1, Eq. (1). Expose the recorded prefix, sensor array and suffix with stable wire identity."""
import json, struct
from dataclasses import dataclass
from collections import namedtuple
import numpy as np
NS = 10 ** 9
HEADER = struct.Struct('<QQQQIII')

@dataclass
class Message:
    ts: int
    pub: int
    sid: int
    key: int
    shard: int
    channel: int
    seq: int
    data: bytes

def identity(i, msg):
    return HEADER.pack(msg.ts, msg.pub, i, msg.key, msg.shard, msg.channel, msg.seq) + struct.pack('<I', msg.sid)

def packed(v):
    return json.dumps(v, separators=(',', ':'), allow_nan=False).encode()
Ref = namedtuple('Ref', 'ts pub sid key shard channel seq n')
DTYPE = {1: 'i1', 2: 'u1', 3: '<i2', 4: '<u2', 5: '<i4', 6: '<u4', 7: '<f4', 8: '<f8'}

def typed(l):
    return dict(width=l['w'], height=l['h'], stride=l['step'], fields=sorted(([off, DTYPE[t]] for (off, t) in l['fields'].values())))

def stamp(data):
    if len(data) < 12:
        return None
    (sec, ns) = struct.unpack_from('<iI', data, 4)
    return sec * 10 ** 9 + ns if ns < 10 ** 9 else None

def numeric_layout(info):
    """Translate serialization types and image channel packing into numeric array descriptors."""
    if info is None:
        return dict(width=0, height=0, stride=0, fields=[])
    if 'fields' in info:
        return typed(info)
    enc = info['enc'].lower()
    stride = info['step'] // max(info['w'], 1)
    (width, height) = (info['w'], info['h'])
    channels = {'mono8': ['u1'], 'mono16': ['<u2'], '16uc1': ['<u2'], '8uc1': ['u1'], 'rgb8': ['u1'] * 3, 'bgr8': ['u1'] * 3, 'rgba8': ['u1'] * 4, 'bgra8': ['u1'] * 4, '32fc1': ['<f4']}
    types = channels.get(enc, ['u1'] if enc.startswith('bayer_') and enc.endswith('8') else [])
    fields = []
    offset = 0
    for dtype in types:
        fields.append([offset, dtype])
        offset += np.dtype(dtype).itemsize
    result = dict(width=width, height=height, stride=stride, fields=fields)
    if enc in ('yuv422', 'uyvy'):
        result['packing'] = 'uyvy'
    return result

def optical_frame(data):
    (length,) = struct.unpack_from('<I', data, 12)
    if not length or 16 + length > len(data):
        raise ValueError('invalid optical frame extent')
    return data[16:15 + length].decode()

def camera_parameters(data):
    """Decode the little-endian ROS2 CameraInfo CDR fields needed for grid operators."""

    def aligned(pos, boundary):
        return 4 + (pos - 4 + boundary - 1) // boundary * boundary
    frame = optical_frame(data)
    (length,) = struct.unpack_from('<I', data, 12)
    pos = aligned(16 + length, 4)
    (height, width, model_length) = struct.unpack_from('<III', data, pos)
    pos = aligned(pos + 12 + model_length, 4)
    (count,) = struct.unpack_from('<I', data, pos)
    pos += 4
    result = dict(width=width, height=height, frame_id=frame)
    for (key, size) in [('d', count), ('k', 9), ('r', 9), ('p', 12)]:
        if size:
            pos = aligned(pos, 8)
            if size > (len(data) - pos) // 8:
                raise ValueError('camera calibration extent')
            result[key] = list(struct.unpack_from('<' + 'd' * size, data, pos))
            pos += size * 8
        else:
            result[key] = []
    return result

def calibrations(source, groups):
    models = {}
    for (sid, rows) in groups.items():
        typename = source.bag.topics[source.names[sid]]['type'].split('/')[-1]
        if typename == 'CameraInfo':
            model = camera_parameters(rows[0].data)
            models[model['frame_id'], model['width'], model['height']] = model
    return models

def kind(typ):
    return {'Image': 'Camera', 'PointCloud2': 'LiDAR'}.get(typ.split('/')[-1], 'Other')

def cstring(b, p):
    p = (p + 3) // 4 * 4
    (n,) = struct.unpack_from('<I', b, p)
    return (b[p + 4:p + 3 + n].decode(), p + 4 + n)

def packed_cloud(height, width, point_step, row_step, length):
    """Recognize a complete packed array when the recorded row stride disagrees."""
    return row_step * height != length and width * height * point_step == length


def cdr_layout(b, k):
    (_, p) = cstring(b, 12)
    p = (p + 3) // 4 * 4
    (h, w) = struct.unpack_from('<II', b, p)
    p += 8
    if k == 'Camera':
        (enc, p) = cstring(b, p)
        p = (p + 4) // 4 * 4
        (step, n) = struct.unpack_from('<II', b, p)
        return dict(h=h, w=w, enc=enc, step=step, n=n, off=p + 8)
    fields = {}
    (count,) = struct.unpack_from('<I', b, p)
    p += 4
    for _ in range(count):
        (name, p) = cstring(b, p)
        p = (p + 3) // 4 * 4
        (offset, dt) = struct.unpack_from('<IB', b, p)
        fields[name] = [offset, dt]
        p += 12
    p = (p + 4) // 4 * 4
    (step, row, n) = struct.unpack_from('<III', b, p)
    off = p + 12
    if packed_cloud(h, w, step, row, n):
        if off + n >= len(b):
            raise ValueError("Truncated PointCloud2 array or dense flag")
        row = w * step
    return dict(h=h, w=w, step=step, row=row, n=n, off=off, fields=fields)

def layout(k, data):
    return cdr_layout(data, k) if k in ('Camera', 'LiDAR') else None

def ros1_layout(kind, data):
    if kind == 'Other':
        return None
    pos = 12

    def u32():
        nonlocal pos
        (value,) = struct.unpack_from('<I', data, pos)
        pos += 4
        return value

    def string():
        nonlocal pos
        n = u32()
        text = data[pos:pos + n].decode()
        pos += n
        return text
    string()
    h = u32()
    w = u32()
    if kind == 'Camera':
        enc = string()
        big = data[pos]
        pos += 1
        step = u32()
        n = u32()
        if big or pos + n != len(data):
            raise ValueError('unsupported ROS1 image extent')
        return dict(off=pos, n=n, w=w, h=h, step=step, enc=enc)
    fields = {}
    for _ in range(u32()):
        name = string()
        offset = u32()
        kind_id = data[pos]
        pos += 1
        count = u32()
        if kind_id not in DTYPE:
            raise ValueError('unknown point field type')
        width = int(DTYPE[kind_id][-1])
        for i in range(count):
            fields[name if count == 1 else f'{name}[{i}]'] = [offset + i * width, kind_id]
    big = data[pos]
    pos += 1
    step = u32()
    row = u32()
    n = u32()
    if packed_cloud(h, w, step, row, n):
        row = w * step
    if big or n != row * h or pos + n + 1 != len(data):
        raise ValueError('unsupported ROS1 cloud extent')
    return dict(off=pos, n=n, w=w, h=h, step=step, row=row, fields=fields)

def string(data, pos):
    (size,) = struct.unpack_from('<I', data, pos)
    if pos + 4 + size > len(data):
        raise ValueError('ROS string extends past record')
    return (data[pos + 4:pos + 4 + size].decode(), pos + 4 + size)

def ros1_camera_info(data):
    (frame, pos) = string(data, 12)
    (height, width) = struct.unpack_from('<II', data, pos)
    (model, pos) = string(data, pos + 8)
    (count,) = struct.unpack_from('<I', data, pos)
    pos += 4
    if count > (len(data) - pos) // 8:
        raise ValueError('Invalid CameraInfo D array')
    calibration = {'frame_id': frame, 'width': width, 'height': height, 'distortion_model': model}
    for (key, n) in (('d', count), ('k', 9), ('r', 9), ('p', 12)):
        calibration[key] = list(struct.unpack_from('<' + 'd' * n, data, pos))
        pos += 8 * n
    return calibration

def image_info(data):
    (frame, pos) = string(data, 12)
    (h, w) = struct.unpack_from('<II', data, pos)
    (enc, pos) = string(data, pos + 8)
    (endian, step, n) = struct.unpack_from('<BII', data, pos)
    off = pos + 9
    if n != h * step or off + n != len(data):
        raise ValueError('Length differs from ROS Image')
    return dict(off=off, n=n, w=w, h=h, step=step, enc=enc, endian=endian, frame=frame)

def info_for(src, msg):
    return src.message_layout(msg) if hasattr(src, 'message_layout') else layout(src.kinds[msg.sid], msg.data)

def schema(src, sid):
    return src.bag.topics[src.names[sid]]['type'].split('/')[-1]

def sensor_clock(src, msg):
    """The first field is std_msgs/Header for these ROS1 and ROS2 schemas."""
    import struct
    typ = schema(src, msg.sid)
    if typ not in ('Image', 'CompressedImage', 'PointCloud2', 'CameraInfo', 'Imu', 'Odometry', 'PoseStamped', 'PoseWithCovarianceStamped', 'TransformStamped', 'NavSatFix', 'TwistStamped', 'PointStamped', 'Vector3Stamped', 'LaserScan', 'JointState', 'MagneticField', 'Temperature', 'FluidPressure', 'TimeReference', 'Range'):
        return None
    wire = msg.data
    if len(wire) < 12:
        return None
    endian = '>' if getattr(src, 'encoding', 'cdr') == 'cdr' and wire[:2] == b'\x00\x00' else '<'
    (seconds, nanos) = struct.unpack_from(endian + 'iI', wire, 4)
    return seconds * NS + nanos if nanos < NS else None

def frame_id(src, msg):
    import struct
    if schema(src, msg.sid) not in ('Image', 'CompressedImage', 'CameraInfo', 'PointCloud2'):
        return ''
    wire = msg.data
    if len(wire) < 16:
        return ''
    big = getattr(src, 'encoding', 'cdr') == 'cdr' and wire[:2] == b'\x00\x00'
    (n,) = struct.unpack_from('>I' if big else '<I', wire, 12)
    if n > len(wire) - 16:
        return ''
    return wire[16:16 + n].rstrip(b'\x00').decode('utf-8', errors='surrogateescape')
