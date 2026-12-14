"""§4.1. Read ROS 1 connection indexes and original serialized arrays."""
from collections import Counter
from pathlib import Path
from io import BytesIO
from types import SimpleNamespace
import os, struct
from rosbags.rosbag1 import Reader
from rosbags.rosbag1.reader import Header, RecordType, read_bytes, read_uint32
from dream.message import Message, Ref, numeric_layout, ros1_camera_info, image_info, ros1_layout

class FlexibleIndexReader(Reader):

    def read_index_data(self, pos, indexes):
        self.index_data_header_offsets = None
        return super().read_index_data(pos, indexes)

class PublicSource:
    profile = 'ros1'
    encoding = 'ros1'

    def __init__(self, drive, paths, topics=None):
        self.drive = drive
        self.names = list(topics)
        self.handles = []
        self.entries = {}
        self.refs = []
        self.kinds = [None] * len(self.names)
        definitions = []
        inventory = {}
        stats = []
        for (shard, path) in enumerate(paths):
            reader = FlexibleIndexReader(Path(path))
            reader.open()
            self.handles.append(reader)
            positions = sorted(reader.chunks)
            ids = {offset: j for (j, offset) in enumerate(positions)}
            self.entries[shard] = positions
            conns = []
            for conn in reader.connections:
                if conn.topic not in self.names:
                    continue
                sid = self.names.index(conn.topic)
                k = {'Image': 'Camera', 'PointCloud2': 'LiDAR'}.get(conn.msgtype.split('/')[-1], 'Other')
                self.kinds[sid] = k
                item = inventory.setdefault(conn.topic, dict(type=conn.msgtype, count=0))
                conns.append(dict(topic=conn.topic, id=conn.id, schema=conn.msgtype, definition=conn.msgdef, md5=conn.digest))
                for entry in reader.indexes.get(conn.id, ()):
                    key = ids[entry.chunk_pos] << 32 | entry.offset
                    self.refs.append(Ref(entry.time, entry.time, sid, key, shard, conn.id, 0, -1))
                    item['count'] += 1
            definitions.append(dict(shard=Path(path).name, connections=conns, chunk_offsets=positions))
            stats.append((Path(path), Path(path).stat().st_size, Path(path).stat().st_mtime_ns))
        if not self.refs:
            raise ValueError(f'no declared stream in supplied shards: {self.names}')
        missing = [n for n in self.names if not inventory.get(n, {}).get('count')]
        for name in missing:
            inventory[name] = dict(type='unobserved', count=0)
        self.missing = missing
        self.stats = stats
        self.refs.sort(key=lambda r: (r.ts, r.shard, r.key))
        self.bag = SimpleNamespace(topics=inventory)
        self.meta = dict(start=self.refs[0].ts, end=self.refs[-1].ts, kinds=self.kinds, topics=self.names, inventory=inventory, support=definitions, metadata=dict(missing_declared_streams=missing), shards=[p.name for (p, _, _) in stats])

    def message(self, r):
        reader = self.handles[r.shard]
        pos = self.entries[r.shard][r.key >> 32]
        if reader.current_chunk[0] != pos:
            reader.current_chunk[1].close()
            h = reader.chunks[pos]
            reader.bio.seek(h.datapos)
            reader.current_chunk = (pos, BytesIO(h.decompressor(read_bytes(reader.bio, h.datasize))))
        buf = reader.current_chunk[1]
        buf.seek(r.key & 4294967295)
        while True:
            header = Header.read(buf)
            op = header.get_uint8('op')
            if op != RecordType.CONNECTION:
                break
            buf.seek(read_uint32(buf), os.SEEK_CUR)
        if op != RecordType.MSGDATA or header.get_uint32('conn') != r.channel or header.get_time('time') != r.ts:
            raise ValueError('source index and message disagree')
        data = read_bytes(buf, read_uint32(buf))
        return Message(*r[:-1], data)

    def close(self):
        for reader in self.handles:
            reader.close()
        for (p, size, mtime) in self.stats:
            if (p.stat().st_size, p.stat().st_mtime_ns) != (size, mtime):
                raise ValueError('source changed')

class Recording(PublicSource):

    def __init__(self, entry, paths):
        self.drive = entry['name']
        self.names = list(entry['topics'])
        names = self.names
        self.file_paths = list(paths)
        self.calibration_bank = {}
        self.kinds = [None] * len(names)
        self.handles = []
        self.entries = {}
        self.refs = []
        self.stats = []
        self.connection_counts = []
        inventory = {}
        definitions = []
        for (shard, (file, path)) in enumerate(zip(entry['file_specs'], self.file_paths)):
            reader = FlexibleIndexReader(path)
            reader.open()
            self.handles.append(reader)
            positions = sorted(reader.chunks)
            self.entries[shard] = positions
            terminal = Counter()
            for chunk in reader.chunk_infos:
                terminal.update(chunk.connection_counts)
            index = {p: i for (i, p) in enumerate(positions)}
            connections = []
            allowed_ids = {c['id'] for c in entry.get('connections', []) if isinstance(c, dict)}
            allowed_names = entry.get('membership', {}).get(file.get('stream'), names)
            for conn in reader.connections:
                if conn.topic not in allowed_names or (allowed_ids and conn.id not in allowed_ids):
                    continue
                if len(reader.indexes[conn.id]) != terminal[conn.id]:
                    raise ValueError('ROS1 message index differs from terminal chunk census')
                self.connection_counts.append(dict(shard=path.name, channel=conn.id, topic=conn.topic, messages=terminal[conn.id]))
                sid = names.index(conn.topic)
                schema = conn.msgtype.split('/')[-1]
                self.kinds[sid] = {'Image': 'Camera', 'PointCloud2': 'LiDAR'}.get(schema, 'Other')
                topic = inventory.setdefault(conn.topic, dict(type=conn.msgtype, count=0))
                if topic['type'] != conn.msgtype:
                    raise ValueError('Multiple schemas share a stream')
                connections.append(dict(topic=conn.topic, id=conn.id, schema=conn.msgtype, definition=conn.msgdef, md5=conn.digest))
                for item in reader.indexes[conn.id]:
                    self.refs.append(Ref(item.time, item.time, sid, index[item.chunk_pos] << 32 | item.offset, shard, conn.id, 0, -1))
                    topic['count'] += 1
            definitions.append(dict(shard=path.name, connections=connections, chunk_offsets=positions))
            self.stats.append((path, path.stat().st_size, path.stat().st_mtime_ns))
        self.refs.sort(key=lambda r: (r.ts, r.shard, r.key))
        if not self.refs or set(inventory) != set(names):
            raise ValueError('Topic membership differs')
        self.bag = SimpleNamespace(topics=inventory)
        self.meta = dict(start=self.refs[0].ts, end=self.refs[-1].ts, kinds=self.kinds, topics=names, inventory=inventory, support=definitions, metadata={}, shards=[p.name for p in self.file_paths])
        self.schemas = [self.bag.topics[n]['type'].split('/')[-1] for n in self.names]

    def message_layout(self, m):
        return image_info(m.data) if self.schemas[m.sid] == 'Image' else ros1_layout(self.kinds[m.sid], m.data)

    def adapt(self, messages):
        for m in messages:
            if self.schemas[m.sid] == 'CameraInfo':
                c = ros1_camera_info(m.data)
                key = (c['frame_id'], c['width'], c['height'])
                if c not in self.calibration_bank.setdefault(key, []):
                    self.calibration_bank[key].append(c)
        rows = []
        for m in messages:
            info = self.message_layout(m)
            (off, n) = (info['off'], info['n']) if info else (0, len(m.data))
            numeric = numeric_layout(info)
            if self.schemas[m.sid] == 'Image':
                numeric.update(image=True, encoding=info['enc'].lower(), bigendian=bool(info['endian']))
                key = (info['frame'], info['w'], info['h'])
                cals = self.calibration_bank.get(key, [])
                if cals:
                    numeric['calibrations'] = [{k: v for (k, v) in c.items() if k not in ('frame_id', 'width', 'height')} for c in cals]
                    numeric['calibration'] = {k: cals[0][k] for k in ('k', 'd', 'r', 'p')}
                    numeric['intrinsics'] = cals[0]['k']
            if self.schemas[m.sid] == 'PointCloud2':
                numeric['point_record'] = True
            rows.append(dict(stream=m.sid, topic='', type='', layout=numeric, offset=off, length=n, data=m.data, stamp=struct.unpack_from('<II', m.data, 4) if self.schemas[m.sid] in ('Image', 'CameraInfo', 'PointCloud2') else None))
        return rows

class IndexedRecording(PublicSource):
    message_layout = Recording.message_layout
    adapt = Recording.adapt

    def __init__(self, entry, paths):
        super().__init__(entry['name'], paths, entry['topics'])
        self.schemas = [self.bag.topics[n]['type'].split('/')[-1] for n in self.names]
        self.calibration_bank = {}
