"""§5.3 matched queries using the control's own charged indexes and original wires."""
from collections import namedtuple
from heapq import nlargest
from itertools import accumulate
import os
import struct

from baselines.codecs import sensor
from baselines.mcap_reader_parallel import IndexedMCAP
from dream.message import Message, frame_id, schema, sensor_clock
from dream.reader import workload_roles

Header = namedtuple("Header", "i sid ts stamp frame")


def packet_headers(path, index):
    """Read the retained ROS prefix of each typed Best packet without decoding its raster."""
    if sensor.base(index["mode"]) not in sensor.SETTINGS or "profiles" not in index:
        return None
    lengths = index.get("gop_lengths")
    result = []
    with path.open("rb") as f:
        def length(offset):
            return struct.unpack("<I", os.pread(f.fileno(), 4, offset))[0]
        j = 0
        for unit, (offset, size) in enumerate(zip(accumulate(index["sizes"], initial=0), index["sizes"])):
            position, bound = offset, offset + size
            for _ in range(lengths[unit] if lengths is not None else 1):
                start, end = position, bound
                if lengths is not None:
                    n = length(position)
                    start += 4
                    position = end = start + n
                    if end > bound:
                        raise ValueError("Best video envelope crosses its stored GOP")
                layout = index["layouts"][index["profiles"][j]]
                env = length(start)
                start += 4
                if start + env > end:
                    raise ValueError("Invalid Best packet envelope")
                if lengths is not None and "fields" not in layout:
                    dtype, channels = sensor.image_layout(layout)
                    if dtype.itemsize == 1 and channels == 4:
                        nested = length(start)
                        if nested + 4 > env:
                            raise ValueError("Invalid Best alpha envelope")
                        start, env = start + 4, nested
                n = layout["off"]
                if n > env:
                    raise ValueError("ROS prefix exceeds the Best envelope")
                data = os.pread(f.fileno(), n, start)
                if len(data) != n:
                    raise EOFError("Short Best ROS prefix")
                result.append(data)
                j += 1
    if len(result) != len(index["rows"]):
        raise ValueError("Best header count and topic index disagree")
    return result


class ControlQuery:
    def __init__(self, reader, source, workers, stock):
        self.reader = reader
        self.src = source
        self.workers = workers
        self.stock = stock
        self.roles = workload_roles(source.meta)
        self.mcap = isinstance(reader, IndexedMCAP)
        self.headers = {}
        if self.mcap and reader.catalog is None:
            raise ValueError("A registered MCAP query needs its charged identity catalog")

    def select(self, sids=None, start=None, end=None):
        if self.mcap:
            rows = ((r["i"], r["sid"], r["ts"]) for r in self.reader.catalog["rows"])
        else:
            rows = ((r[0], sid, r[1]) for sid, index in enumerate(self.reader.topics)
                    if sids is None or sid in sids for r in index["rows"])
        return sorted(i for i, sid, ts in rows if (sids is None or sid in sids) and
                      (start is None or start <= ts) and (end is None or ts < end))

    def originals(self, ids):
        if self.mcap:
            for i, m in self.reader.records(ids, self.workers, self.stock):
                r = self.reader.catalog["rows"][i]
                env = r["env"]
                if (r["sid"]+1, r["ts"], env["publish_time"], env["sequence"]) != (
                        m.channel_id, m.log_time, m.publish_time, m.sequence):
                    raise ValueError(f"Native MCAP envelope differs at {i}")
                yield i, Message(m.log_time, m.publish_time, r["sid"], env["source"], env["shard"],
                                 env["channel"], m.sequence, m.data)
        else:
            for i, sid, r, wire in self.reader.deliver(ids):
                yield i, Message(r[1], r[2], sid, r[3], r[4], r[5], r[6], wire)

    def header(self, i, m):
        return Header(i, m.sid, m.ts, sensor_clock(self.src, m), frame_id(self.src, m))

    def records(self, sids, start=None, end=None):
        for i, m in self.originals(self.select(sids, start, end)):
            yield self.header(i, m), m

    def indexed_headers(self, sids):
        if not sids:
            return None
        for sid in sids:
            if sid in self.headers:
                continue
            if self.mcap:
                if self.src.kinds[sid] == "Other" and schema(self.src, sid) not in ("Imu", "CameraInfo"):
                    return None
                hs = [Header(r["i"], sid, r["ts"], r["stamp"], "") for r in self.reader.catalog["rows"]
                      if r["sid"] == sid]
            else:
                index = self.reader.topics[sid]
                prefixes = packet_headers(self.reader.path/f"{sid}.bin", index)
                if prefixes is None:
                    return None
                hs = [self.header(r[0], Message(r[1], r[2], sid, r[3], r[4], r[5], r[6], prefix))
                      for r, prefix in zip(index["rows"], prefixes, strict=True)]
            if not hs or any(r.stamp is None for r in hs):
                return None
            self.headers[sid] = hs
        return sorted((r for s in sids for r in self.headers[s]), key=lambda r: r.i)

    def fetch(self, header):
        i, m = next(self.originals([header.i]))
        return self.header(i, m), m

    def calibration(self, image):
        infos = self.roles.get("infos", [])
        if not infos:
            return None
        start = end = None
        headers = self.indexed_headers(infos)
        order = lambda r: (r.stamp, r.i)
        if headers is not None:
            eligible = [r for r in headers if r.stamp <= image.stamp]
            if not eligible:
                return None
            latest = nlargest(len(infos), eligible, key=order)
            for r in latest:
                h, m = self.fetch(r)
                if h.frame == image.frame:
                    return h, m
            rest = [r.ts for r in eligible if order(r) < order(latest[-1])]
            if not rest:
                return None
            start, end = min(rest), max(rest) + 1
        candidates = ((r, m) for r, m in self.records(infos, start, end)
                      if r.frame == image.frame and r.stamp is not None and r.stamp <= image.stamp)
        return max(candidates, key=lambda x: order(x[0]), default=None)

    def support(self, q):
        sid, anchor = q["sid"], q["anchor"]
        if q["family"] == "W4":
            ids = [i for i in self.select([sid], end=q["begin"] + 1) if i <= anchor][-q["n"]:]
        else:
            ids = [i for i in self.select([sid], q["begin"], q["begin"] + 1) if i == anchor]
        selected = dict(self.originals(ids))
        ticks = {s for m in selected.values() if (s := sensor_clock(self.src, m)) is not None}
        if not selected:
            return {}
        if q["family"] == "W3":
            if not ticks or q.get("camera") is None:
                return {}
            stamp = next(iter(ticks))
            key = lambda r: (abs(r.stamp - stamp), r.stamp, r.i)
            camera = [q["camera"]]
            headers = self.indexed_headers(camera)
            if headers is None:
                best = min(((r, m) for r, m in self.records(camera) if r.stamp is not None),
                           key=lambda x: key(x[0]), default=None)
            else:
                best = self.fetch(min(headers, key=key))
            if best is None:
                return {}
            h, m = best
            selected[h.i] = m
            ticks.add(h.stamp)
            cal = self.calibration(h)
            if cal is not None:
                selected[cal[0].i] = cal[1]
        poses = self.roles.get("pose", [])[:1]
        if poses and ticks:
            headers = self.indexed_headers(poses)
            if headers is None:
                support = self.records(poses)
            else:
                needed = set()
                for t in ticks:
                    left = max((r for r in headers if r.stamp <= t), key=lambda r:(r.stamp,r.i), default=None)
                    right = min((r for r in headers if r.stamp > t), key=lambda r:(r.stamp,r.i), default=None)
                    needed.update(r for r in (left, right) if r is not None)
                support = (self.fetch(r) for r in sorted(needed))
            before, after = {}, {}
            for h, m in support:
                if h.stamp is None:
                    continue
                for t in ticks:
                    if h.stamp <= t:
                        if t not in before or (h.stamp, h.i) > (before[t][0].stamp, before[t][0].i):
                            before[t] = h, m
                    elif t not in after or (h.stamp, h.i) < (after[t][0].stamp, after[t][0].i):
                        after[t] = h, m
            selected.update((r.i, m) for r, m in (*before.values(), *after.values()))
        return selected

    def query(self, q, callbacks):
        if q["family"] == "W1":
            yield from self.originals(self.select([q["sid"]], q["begin"], q["end"]))
        elif q["family"] == "W2":
            sids = self.roles.get("sync", [])
            if callbacks.handle:
                headers = self.indexed_headers(sids)
                if headers is None:
                    history = (r for r, _ in self.records(sids, end=q["begin"]))
                else:
                    history = (r for r in headers if r.ts < q["begin"])
                for h in history:
                    callbacks.feed(h.i, h.sid, h.stamp)
            for i, m in self.originals(self.select(start=q["begin"])):
                if m.sid in callbacks.sides:
                    callbacks.feed(i, m.sid, sensor_clock(self.src, m))
                yield i, m
        else:
            yield from sorted(self.support(q).items())
