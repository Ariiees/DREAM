"""§5. Record extents, fitted programs, receipt order and sensor-time indexes."""
import sqlite3, os
from collections import Counter, defaultdict
from hashlib import sha256
import zstandard as zs
from dream.message import packed, frame_id
SQL = '\ncreate table meta(data blob);\ncreate table programs(id integer primary key,sid integer,program blob);\ncreate table records(id integer primary key,sid int,off int,bytes int,mode text,pre int,post int,sizes blob);\ncreate table messages(i integer primary key,sid int,ts int,pub int,src int,shard int,channel int,seq int,\n stamp int,pid int,n int,rec int,inner_off int,deps blob,sha blob,frame text);\ncreate index receipt on messages(sid,ts,i);\ncreate index sensor_time on messages(sid,stamp,i);\n'

class Store:

    def __init__(self, path, src):
        path.mkdir(parents=True, exist_ok=False)
        self.path = path
        self.src = src
        self.logical = Counter()
        self.hashes = defaultdict(sha256)
        self.db = sqlite3.connect(path / 'catalog.sqlite')
        self.db.executescript('pragma journal_mode=MEMORY;' + SQL)
        self.db.execute('insert into meta values(?)', (zs.compress(packed(src.meta), 3),))
        self.files = {sid: (path / f'{sid}.bin').open('x+b') for sid in range(len(src.names))}
        self.rid = 0

    def program(self, sid, p):
        return self.db.execute('insert into programs(sid,program) values(?,?)', (sid, packed(p))).lastrowid

    def record(self, sid, mode, pre, post, sections):
        f = self.files[sid]
        start = self.logical[sid]
        sizes = [[len(part) for part in g] for g in sections]
        blobs = [pre, post, *[part for g in sections for part in g]]
        charge = sum(map(len, blobs))
        f.writelines(blobs)
        for blob in blobs:
            self.hashes[sid].update(blob)
        self.logical[sid] += charge
        self.rid += 1
        self.db.execute('insert into records values(?,?,?,?,?,?,?,?)', (self.rid, sid, start, charge, mode, len(pre), len(post), packed(sizes)))
        return (self.rid, charge)

    def message(self, i, m, stamp, pid, rec, inner, deps, dig):
        self.db.execute('insert into messages values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (i, m.sid, m.ts, m.pub, m.key, m.shard, m.channel, m.seq, stamp, pid, len(m.data), rec, inner, packed(deps) if deps else None, dig, frame_id(self.src, m)))

    def close(self):
        self.db.commit()
        self.db.close()
        for f in self.files.values():
            f.flush()
            os.fsync(f.fileno())
            f.close()
