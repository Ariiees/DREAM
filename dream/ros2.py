"""§4.1. Original ROS 2 receipt order, schemas, metadata and payloads."""
from dream.message import Message, Ref, layout, kind, numeric_layout, calibrations, optical_frame
from dream.bag import Bag, connect, json_value
from dream.mcap_index import scan_chunk
from mcap.reader import make_reader
import os, yaml
from collections import OrderedDict, defaultdict
from io import BytesIO

def adapt(messages, kinds, models=None):
    rows = []
    for m in messages:
        l = layout(kinds[m.sid], m.data)
        (off, n) = (l['off'], l['n']) if l else (0, len(m.data))
        numeric = numeric_layout(l)
        if l and models:
            calibration = models.get((optical_frame(m.data), numeric['width'], numeric['height']))
            if calibration:
                numeric.update(calibration=calibration, intrinsics=calibration['k'])
        rows.append(dict(stream=m.sid, topic='', type='', layout=numeric, offset=off, length=n, data=m.data))
    return rows

class Source:

    def __init__(self, drive, path):
        self.drive = drive
        if any(path.glob('*.db3')):
            bag = object.__new__(Bag)
            bag.root = path
            bag.metadata = yaml.safe_load((path / 'metadata.yaml').read_text())
            bag.shards = [path / n for n in bag.metadata['rosbag2_bagfile_information']['relative_file_paths']]
            bag.topics = {}
            bag.format = 'sqlite3'
            bag.count = 0
            bag.start = bag.end = None
            bag.stats = {str(f): (f.stat().st_size, f.stat().st_mtime_ns) for f in [*bag.shards, path / 'metadata.yaml']}
            with connect(bag.shards[0]) as db:
                catalogue = list(db.execute('select name,sql from sqlite_master'))
                tables = {}
                for table in ('metadata', 'schema', 'topics'):
                    cur = db.execute('select * from ' + table)
                    tables[table] = dict(columns=[d[0] for d in cur.description], rows=[[json_value(v) for v in r] for r in cur], sql=dict(catalogue)[table])
                for (name, typ) in db.execute('select name,type from topics'):
                    bag._add_topic(name, typ)
                bag.support = [dict(shard=bag.shards[0].name, tables=tables, schema=catalogue)]
            self.bag = bag
        else:
            self.bag = Bag(path)
        self.names = sorted(self.bag.topics)
        ids = {name: i for (i, name) in enumerate(self.names)}
        self.kinds = [kind(self.bag.topics[n]['type']) for n in self.names]
        self.refs = []
        self.fds = []
        self.db = None
        self.compressed = {}
        self.chunk_cache = OrderedDict()
        if self.bag.format == 'sqlite3':
            self.db = connect(self.bag.shards[0])
            topics = {i: ids[n] for (i, n) in self.db.execute('select id,name from topics')}
            for (i, ch, t, n) in self.db.execute('select id,topic_id,timestamp,length(data) from messages order by timestamp,id'):
                sid = topics[ch]
                self.refs.append(Ref(t, t, sid, i, 0, ch, 0, n))
                item = self.bag.topics[self.names[sid]]
                item['count'] += 1
                item['payload_bytes'] += n
            self.bag.count = self.bag.metadata['rosbag2_bagfile_information']['message_count']
        else:
            for (shard, path) in enumerate(self.bag.shards):
                f = path.open('rb')
                self.fds.append(f)
                summary = make_reader(f).get_summary()
                logical = path.stat().st_size + 1
                for chunk in summary.chunk_indexes:
                    if chunk.compression:
                        rows = self._compressed_messages(shard, chunk.chunk_start_offset, chunk.chunk_length)
                        for (ordinal, row) in enumerate(rows):
                            sid = ids[summary.channels[row.channel_id].topic]
                            key = logical + ordinal
                            self.compressed[shard, key] = (chunk.chunk_start_offset, chunk.chunk_length, ordinal)
                            self.refs.append(Ref(row.log_time, row.publish_time, sid, key, shard, row.channel_id, row.sequence, len(row.data)))
                        logical += len(rows)
                        continue
                    for r in scan_chunk(f.fileno(), chunk, summary.channels, set(), 0):
                        sid = ids[summary.channels[r.channel].topic]
                        self.refs.append(Ref(r.log_time, r.publish_time, sid, r.offset, shard, r.channel, r.sequence, r.cdr_size))
            self.refs.sort(key=lambda r: (r.ts, r.shard, r.key))
        if len(self.refs) != self.bag.count:
            raise ValueError('incomplete source census')
        self.meta = dict(start=self.refs[0].ts, end=self.refs[-1].ts, topics=self.names, kinds=self.kinds, inventory=self.bag.topics, support=self.bag.support, metadata=self.bag.metadata, shards=[p.name for p in self.bag.shards])

    def _compressed_messages(self, shard, start, length):
        from mcap.records import Chunk, Message as MCAPMessage
        from mcap.stream_reader import breakup_chunk
        from mcap.data_stream import ReadDataStream
        key = (shard, start, length)
        if key not in self.chunk_cache:
            wire = os.pread(self.fds[shard].fileno(), length, start)
            if len(wire) != length:
                raise EOFError('short source chunk')
            chunk = Chunk.read(ReadDataStream(BytesIO(wire[9:])))
            rows = [r for r in breakup_chunk(chunk, validate_crc=True) if isinstance(r, MCAPMessage)]
            self.chunk_cache.clear()
            self.chunk_cache[key] = rows
        return self.chunk_cache[key]

    def message(self, r):
        if self.db is not None:
            data = self.db.execute('select data from messages where id=?', (r.key,)).fetchone()[0]
        elif self.compressed and (r.shard, r.key) in self.compressed:
            (start, size, ordinal) = self.compressed[r.shard, r.key]
            data = self._compressed_messages(r.shard, start, size)[ordinal].data
        else:
            data = os.pread(self.fds[r.shard].fileno(), r.n, r.key + 31)
        if len(data) != r.n:
            raise EOFError('truncated original')
        return Message(*r[:-1], data)

    def close(self):
        if self.db:
            self.db.close()
        for f in self.fds:
            f.close()
        self.bag.check_unchanged()

    def message_layout(self, m):
        return layout(self.kinds[m.sid], m.data)

    def adapt(self, messages):
        groups = defaultdict(list)
        for m in messages:
            groups[m.sid].append(m)
        rows = adapt(messages, self.kinds, calibrations(self, groups))
        for (m, row) in zip(messages, rows, strict=True):
            info = self.message_layout(m)
            if self.kinds[m.sid] == 'Camera' and info:
                row['layout'].update(image=True, encoding=info['enc'].lower(), bigendian=bool(info.get('endian')))
            if self.kinds[m.sid] == 'LiDAR':
                row['layout']['point_record'] = True
        return rows
