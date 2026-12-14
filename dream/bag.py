"""§4.1. Inventory ROS 2 shards and preserve their acquisition metadata."""
import base64
import heapq
import json
import sqlite3
from pathlib import Path
import yaml
from mcap.reader import make_reader

def connect(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro&immutable=1', uri=True)

def json_value(value):
    if isinstance(value, bytes):
        return {'base64': base64.b64encode(value).decode()}
    return value

class Bag:

    def __init__(self, path):
        self.path = Path(path).resolve()
        self.root = self.path if self.path.is_dir() else self.path.parent
        meta = self.root / 'metadata.yaml'
        self.metadata = yaml.safe_load(meta.read_text()) if meta.exists() else {}
        info = self.metadata.get('rosbag2_bagfile_information', {})
        if self.path.is_dir():
            names = info.get('relative_file_paths')
            self.shards = [self.root / n for n in names] if names else sorted(list(self.root.glob('*.db3')) + list(self.root.glob('*.mcap')))
        else:
            self.shards = [self.path]
        if not self.shards or any((not p.is_file() for p in self.shards)):
            raise ValueError('No readable bag shards')
        for p in self.shards:
            if not p.resolve().is_relative_to(self.root):
                raise ValueError('Shard path escapes bag directory')
        self.format = 'sqlite3' if all((p.suffix == '.db3' for p in self.shards)) else 'mcap'
        if self.format == 'mcap' and (not all((p.suffix == '.mcap' for p in self.shards))):
            raise ValueError('Mixed or unsupported storage format')
        if info.get('compression_mode') not in (None, '', 'none'):
            raise ValueError('ROS bag compression requires a separately costed decompression adapter')
        self.files = sorted((p for p in self.root.rglob('*') if p.is_file())) if self.path.is_dir() else [self.path]
        if self.path.is_file() and meta.exists():
            self.files.append(meta)
        self.original_bytes = sum((p.stat().st_size for p in self.files))
        self.stats = {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in self.files}
        self.topics = {}
        self.support = []
        self.count = 0
        self.start = None
        self.end = None
        self._inventory()

    def _add_topic(self, name, typ, count=0, size=0):
        if name in self.topics and self.topics[name]['type'] != typ:
            raise ValueError(f'Topic type changes across shards: {name}')
        t = self.topics.setdefault(name, {'topic': name, 'type': typ, 'count': 0, 'payload_bytes': 0})
        t['count'] += count
        t['payload_bytes'] += size

    def _bounds(self, count, lo, hi):
        self.count += count
        if lo is not None:
            self.start = lo if self.start is None else min(self.start, lo)
            self.end = hi if self.end is None else max(self.end, hi)

    def _inventory(self):
        for p in self.shards:
            if self.format == 'sqlite3':
                with connect(p) as db:
                    tables = {}
                    for (name, sql) in db.execute("SELECT name,sql FROM sqlite_master WHERE type='table'"):
                        if name == 'messages':
                            continue
                        quoted = '"' + name.replace('"', '""') + '"'
                        cur = db.execute('SELECT * FROM ' + quoted)
                        tables[name] = {'sql': sql, 'columns': [d[0] for d in cur.description], 'rows': [[json_value(x) for x in r] for r in cur]}
                    self.support.append({'shard': p.name, 'tables': tables, 'schema': db.execute('SELECT name,sql FROM sqlite_master').fetchall()})
                    counts = {r[0]: r[1:] for r in db.execute('SELECT topic_id,count(*),sum(length(data)) FROM messages GROUP BY topic_id')}
                    for (tid, name, typ) in db.execute('SELECT id,name,type FROM topics'):
                        self._add_topic(name, typ, *counts.get(tid, (0, 0)))
                    self._bounds(*db.execute('SELECT count(*),min(timestamp),max(timestamp) FROM messages').fetchone())
            else:
                with p.open('rb') as f:
                    reader = make_reader(f)
                    summary = reader.get_summary()
                    if summary is None or summary.statistics is None:
                        raise ValueError('MCAP summary/index required; recovery must be costed explicitly')
                    st = summary.statistics
                    for (cid, ch) in summary.channels.items():
                        schema = summary.schemas.get(ch.schema_id)
                        self._add_topic(ch.topic, schema.name if schema else ch.metadata.get('ros2_type', 'unknown'), st.channel_message_counts.get(cid, 0))
                    self.support.append({'shard': p.name, 'channels': [vars(c) for c in summary.channels.values()], 'schemas': [{**vars(s), 'data': json_value(s.data)} for s in summary.schemas.values()], 'metadata': [vars(x) for x in reader.iter_metadata()], 'attachments': [{**vars(x), 'data': json_value(x.data)} for x in reader.iter_attachments()]})
                    self._bounds(st.message_count, st.message_start_time, st.message_end_time)
        if not self.count:
            raise ValueError('Empty recording')

    def check_unchanged(self):
        for (path, before) in self.stats.items():
            p = Path(path)
            assert (p.stat().st_size, p.stat().st_mtime_ns) == before, f'Source changed: {p}'
