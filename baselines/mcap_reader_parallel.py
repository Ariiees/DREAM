"""§6.1. Indexed stock and parallel reads of the same physical MCAP."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import groupby
import json
import os
from pathlib import Path

from mcap.data_stream import ReadDataStream
from mcap.reader import make_reader
from mcap.records import MessageIndex
import zstandard as zs
from baselines.mcap_native import chunk_messages


class IndexedMCAP:
    def __init__(self, path):
        self.path = Path(path)
        self.chunks = []
        self.locator = {}
        self.occurrence = defaultdict(list)
        sidecar = self.path.with_name("catalog.zst")
        # Best indexes each of its single-topic MCAP files separately.
        topic_index = self.path.with_suffix(".index.zst")
        use_catalog = sidecar.is_file() and not topic_index.is_file()
        self.catalog = json.loads(zs.decompress(sidecar.read_bytes())) if use_catalog else None
        with self.path.open("rb") as f:
            summary = make_reader(f).get_summary()
            if summary is None:
                raise ValueError("A chunk index is required")
            self.names = {k: v.topic for k, v in summary.channels.items()}
            extents = {}
            if self.catalog is not None:
                for group in self.catalog["chunks"].values():
                    for offset, size, ids in group:
                        if offset in extents:
                            raise ValueError("Duplicate chunk extent in MCAP catalog")
                        extents[offset] = (size, ids)
            for chunk in sorted(summary.chunk_indexes, key=lambda c: c.chunk_start_offset):
                group = len(self.chunks)
                if self.catalog is not None:
                    size, ids = extents.pop(chunk.chunk_start_offset)
                    if size != chunk.chunk_length:
                        raise ValueError("MCAP catalog and native chunk length disagree")
                    for pos, ordinal in enumerate(ids):
                        r = self.catalog["rows"][ordinal]
                        channel = r["sid"] + 1
                        env = r["env"]
                        if (r["i"] != ordinal or ordinal in self.locator
                                or channel not in chunk.message_index_offsets or self.names[channel] != r["topic"]):
                            raise ValueError("MCAP source ordinal or native channel differs")
                        self.locator[ordinal] = (group, channel, r["ts"], pos)
                        self.occurrence[channel, r["ts"], env["publish_time"], env["sequence"]].append(ordinal)
                else:
                    entries = []
                    for position in chunk.message_index_offsets.values():
                        f.seek(position + 9)
                        idx = MessageIndex.read(ReadDataStream(f))
                        entries.extend((off, idx.channel_id, stamp) for stamp, off in idx.records)
                    first = len(self.locator)
                    ids = range(first, first + len(entries))
                    for pos, (_, channel, stamp) in enumerate(sorted(entries)):
                        ordinal = first + pos
                        self.locator[ordinal] = (group, channel, stamp, pos)
                        self.occurrence[channel, stamp].append(ordinal)
                self.chunks.append((chunk.chunk_start_offset, chunk.chunk_length, ids))
            if self.catalog is not None and (extents or len(self.locator) != len(self.catalog["rows"])):
                raise ValueError("MCAP catalog and native index coverage differ")
        self.fd = os.open(self.path, os.O_RDONLY)

    def close(self):
        os.close(self.fd)

    def _chunk(self, g):
        start, size, ids = self.chunks[g]
        decoded = chunk_messages(os.pread(self.fd, size, start), verify_crc=True)
        if len(decoded) != len(ids):
            raise ValueError("Chunk and message index disagree")
        return decoded

    def _stock(self, selected):
        topics = {self.names[self.locator[i][1]] for i in selected}
        times = [self.locator[i][2] for i in selected]
        seen = Counter()
        with self.path.open("rb") as f:
            reader = make_reader(f, validate_crcs=True)
            stream = reader.iter_messages(topics=topics, start_time=min(times), end_time=max(times) + 1,
                                          log_time_order=True)
            for _, ties in groupby(stream, lambda entry: entry[2].log_time):
                matched = []
                for _, _, m in ties:
                    key = (m.channel_id, m.log_time)
                    if self.catalog is not None:
                        key += (m.publish_time, m.sequence)
                    ordinal = self.occurrence[key][seen[key]]
                    seen[key] += 1
                    if ordinal in selected:
                        matched.append((ordinal, m))
                yield from sorted(matched, key=lambda pair: pair[0])

    def records(self, indices, workers=1, stock=False):
        selected = sorted(set(indices))
        if not selected:
            return
        if stock:
            yield from self._stock(set(selected))
            return
        groups = [self.locator[i][0] for i in selected]
        upcoming = iter(dict.fromkeys(groups))
        last = {g: i for g, i in zip(groups, selected)}
        ready = {}
        if workers == 1:
            for ordinal, g in zip(selected, groups):
                if g not in ready:
                    ready[g] = self._chunk(g)
                yield ordinal, ready[g][self.locator[ordinal][3]]
                if last[g] == ordinal:
                    del ready[g]
            return
        with ThreadPoolExecutor(max_workers=workers) as pool:
            pending = {}
            for ordinal, g in zip(selected, groups):
                if g not in ready:
                    while len(pending) < workers:
                        nxt = next(upcoming, None)
                        if nxt is None:
                            break
                        pending[nxt] = pool.submit(self._chunk, nxt)
                    ready[g] = pending.pop(g).result()
                yield ordinal, ready[g][self.locator[ordinal][3]]
                if last[g] == ordinal:
                    del ready[g]

    def read(self, indices, expected, workers=4, stock=False):
        out = []
        for i, m in self.records(indices, workers, stock):
            sid, ts, pub, seq, n, h = expected[i]
            if (m.channel_id, m.log_time, m.publish_time, m.sequence, len(m.data), sha256(m.data).digest()) != (
                    sid + 1, ts, pub, seq, n, h):
                raise ValueError(f"MCAP identity or SHA-256 differs at ordinal {i}")
            out.append(i)
        if out != sorted(set(indices)):
            raise ValueError("MCAP delivery order differs")
        return out
