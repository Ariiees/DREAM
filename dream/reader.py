"""§5. Resolve W1–W4 in the catalog, reconstruct sync history and return original wires."""
from dream.native import read_wire, whole_scan
from dream.read_plan import Pipeline, catalog, read_extent
from baselines.best_per_topic import decode_packet
from baselines.best_per_topic.codecs import sensor as sensors
from base64 import b64decode
from dream import record as archive
from dream.workloads import resolve
from functools import lru_cache
from pathlib import Path
import sqlite3
import json
import os
import zstandard as zs

@lru_cache(maxsize=1)
def stream_roles():
    path=Path(__file__).resolve().parents[1]/"data/streams.json"
    return {tuple(v["topics"]):v["roles"] for v in json.loads(path.read_text()).values() if "roles" in v}

def workload_roles(meta):
    """§5.3. Recover roles from the catalog topics when opening a published archive."""
    if "roles" in meta:
        return meta["roles"]
    topics=tuple(meta.get("topics",()))
    known=stream_roles().get(topics)
    if known is not None:
        return known
    schemas=[meta.get("inventory",{}).get(t,{}).get("type","").split("/")[-1] for t in topics]
    def ids(*types):
        return [i for i,v in enumerate(schemas) if v in types]
    return dict(cameras=ids("Image","CompressedImage"),clouds=ids("PointCloud2"),infos=ids("CameraInfo"),
                pose=ids("Odometry","PoseStamped","PoseWithCovarianceStamped","Imu"))

def split_sections(data, pre, post, sizes):
    at = pre + post
    sections = []
    for group in sizes:
        parts = []
        for n in group:
            parts.append(data[at:at+n])
            at += n
        sections.append(parts)
    if at != len(data):
        raise ValueError("Record section lengths disagree with the stored extent")
    return data[:pre], data[pre:pre+post], sections


class Selection(list):
    """Resolved ordinals retain their W1–W4 access pattern for ordinary delivery."""
    def __init__(self, ordinals, family):
        super().__init__(ordinals)
        self.sequential = family == "W2"


class Reader:
    def __init__(self, path, cores=4):
        if cores < 1:
            raise ValueError("The number of decode workers must be positive")
        path = Path(path)
        self.db = sqlite3.connect((path / "catalog.sqlite").resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
        self.db.row_factory = sqlite3.Row
        self.fds = {}
        self.pipeline = None
        self._explicit_bytes = 0
        self.programs, self.models, self.packets, self.scans = {}, {}, {}, {}
        try:
            for pid, encoded in self.db.execute("select id,program from programs"):
                p = self.programs[pid] = json.loads(encoded)
                description = p
                if "header" in p:
                    mode, layouts, indices = json.loads(zs.decompress(b64decode(p["header"])))
                    packet = self.packets[pid] = mode, [layouts[j] for j in indices]
                    if len(packet[1]) == 1:
                        description = dict(packet=mode, layout=packet[1][0])
                if p.get("mode") == "projection" and "state_plane_coders" not in p["program"]:
                    self.scans[pid] = whole_scan.bind(bytes(encoded))
                self.models[pid] = read_wire.Program(json.dumps(description))
            self.meta = json.loads(zs.decompress(self.db.execute("select data from meta").fetchone()[0]))
            for file in path.glob("*.bin"):
                self.fds[int(file.stem)] = os.open(file, os.O_RDONLY)
            self.pipeline = Pipeline(self.fds, cores, self._decode)
        except BaseException:
            self.close()
            raise

    @property
    def bytes(self):
        return self._explicit_bytes + self.pipeline.bytes

    def get(self, i):
        row = self.db.execute("select * from messages where i=?", (i,)).fetchone()
        if row is None:
            raise IndexError(i)
        return row

    def extent(self, record, off=0, n=None):
        n = record["bytes"]-off if n is None else n
        if min(off, n) < 0 or off+n > record["bytes"]:
            raise ValueError("Invalid record extent")
        data = read_extent(self.fds[record["sid"]], record["off"]+off, n)
        self._explicit_bytes += len(data)
        return data

    def pieces(self, record):
        return split_sections(memoryview(self.extent(record)), record["pre"], record["post"], json.loads(record["sizes"]))

    def resolve(self, family, **options):
        ordinals, missing = resolve(self.db, workload_roles(self.meta), family, **options)
        return Selection(ordinals, family), missing

    def deliver_checked(self, indices, *, long_read=None, topic=None):
        if long_read is None:
            long_read = getattr(indices, "sequential", isinstance(indices, range) and indices.step == 1)
        targets = list(indices)
        entries = catalog(self.db, targets, long_read, topic)
        yield from self.pipeline.deliver(targets, entries, long_read)

    def deliver(self, indices, *, long_read=None, topic=None):
        for row, wire in self.deliver_checked(indices, long_read=long_read, topic=topic):
            yield row["i"], wire

    def replay(self, topic=None):
        """Stream complete verified wires in source order, optionally for a single topic."""
        if topic is None:
            ids = self.db.execute("select i from messages order by i")
        else:
            ids = self.db.execute("select i from messages where sid=? order by i", (topic,))
        yield from self.deliver((row[0] for row in ids), long_read=True, topic=topic)

    def original(self, m, memo=None, uses=None):
        i = m if isinstance(m, int) else m["i"]
        if memo is not None and i in memo:
            return memo[i]
        _, value = next(self.deliver([i]))
        if memo is not None and (uses is None or i in uses):
            memo[i] = value
        return value

    def _decode(self, record, group, buffer, dependencies):
        data = buffer.result()
        pre, post, parts = split_sections(data, record.pre, record.post, record.parts)
        mode = record.mode
        chunk = video = None
        if mode == "chunk":
            chunk = zs.decompress(data)
        elif mode == "codec":
            pid = group[0].row["pid"]
            coder, layouts = self.packets[pid]
            if sensors.base(coder) == sensors.VIDEO:
                limit = max(e.row["inner_off"] for e in group)
                video = list(sensors.decode_gop(parts[0][0], layouts, limit))
        result = {}
        for entry in group:
            r = entry.row
            pid, n, i = r["pid"], r["n"], r["i"]
            if mode in ("codec", "renderer") and video is None and self.models[pid].supported:
                state, repair = parts[0] if mode == "renderer" else (parts[0][0], b"")
                wire = self.models[pid].restore(pre, post, state, repair, n, r["sha"])
                if wire is None:
                    raise ValueError(f"Message SHA-256 or length differs at ordinal {i}")
                result[i] = wire
                continue
            if mode == "chunk":
                at = r["inner_off"]
                if at < 0 or at+n > len(chunk):
                    raise ValueError(f"Chunk slice exceeds its extent at ordinal {i}")
                wire = chunk[at:at+n]
            elif mode == "zstd":
                wire = zs.decompress(data)
            elif mode == "scan":
                wire = whole_scan.render(self.scans[pid], *parts[0], pre, post, n)
            elif mode == "codec":
                if video is not None:
                    wire = video[r["inner_off"]]
                else:
                    coder, layouts = self.packets[pid]
                    if len(layouts) != 1:
                        raise ValueError("Invalid independent packet")
                    wire = decode_packet(coder, bytes(parts[0][0]), layouts[0])
            else:
                ctx = {sid: dependencies[j].result()[j][off:off+size] for sid,j,off,size in entry.deps}
                wire = archive.rebuild(mode, pre, post, parts, self.programs[pid], n, 1, ctx)
            if not read_wire.verified(wire, n, r["sha"]):
                raise ValueError(f"Message SHA-256 or length differs at ordinal {i}")
            result[i] = wire
        return result

    def close(self):
        if self.pipeline is not None:
            self.pipeline.close()
        self.db.close()
        for fd in self.fds.values():
            os.close(fd)
        self.fds.clear()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
