"""§6.1. Build the physical MCAP controls and charge their stored files."""
from collections import Counter, defaultdict, deque
from contextlib import nullcontext
from hashlib import sha256
from itertools import groupby
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from mcap.writer import CompressionType, Writer
import zstandard as zs
from baselines.mcap_native import HEADER, compressor_level, register_channels, schema_info
from dream.message import NS, layout, packed, stamp


class ChunkSink:
    """Match each emitted native chunk to the source ordinals that it contains."""

    def __init__(self, file):
        self.file = file
        self.writer = None
        self.expected = deque()
        self.extents = []

    def tell(self):
        return self.file.tell()

    def write(self, data):
        if len(data) >= HEADER.size and HEADER.unpack_from(data) == (6, len(data) - HEADER.size):
            count = self.writer._Writer__chunk_builder.num_messages
            if count > len(self.expected):
                raise ValueError("MCAP emitted more messages than supplied for this unit")
            ordinals = [self.expected.popleft() for _ in range(count)]
            self.extents.append([self.tell(), len(data), ordinals])
        return self.file.write(data)


def write_zstd3(source, path):
    """Write one topic/recorder-second at a time and retain its source-identity catalog."""
    path = Path(path)
    catalog = path.with_name("catalog.zst")
    if path.exists() or catalog.exists():
        raise FileExistsError(f"MCAP destination already exists in {path.parent}")
    rows, units, chunks = [], [], {}
    charges = Counter()
    begin = source.meta["start"]

    with TemporaryDirectory(dir=path.parent) as tmp:
        payload = Path(tmp) / "control.mcap"
        sidecar = Path(tmp) / "catalog.zst"
        with payload.open("wb") as file, compressor_level(3):
            sink = ChunkSink(file)
            writer = Writer(sink, chunk_size=4 << 20, compression=CompressionType.ZSTD)
            sink.writer = writer
            writer.start(profile=getattr(source, "profile", "ros2"))
            register_channels(writer, source)
            for _, interval in groupby(source.refs, lambda ref: (ref.ts - begin) // NS):
                groups = defaultdict(list)
                for ref in interval:
                    m = source.message(ref)
                    sid, i = m.sid, len(rows)
                    kind = source.kinds[sid]
                    info = source.message_layout(m) if hasattr(source, "message_layout") else layout(kind, m.data)
                    stamped = kind != "Other" or schema_info(source, sid)["original_type"].split("/")[-1] in ("Imu", "CameraInfo")
                    rows.append(dict(i=i, sid=sid, k=kind, ts=m.ts, n=len(m.data), layout=info,
                                     topic=source.names[sid], stamp=stamp(m.data) if stamped else None,
                                     sha=sha256(m.data).hexdigest(), env=dict(source=m.key, shard=m.shard,
                                     channel=m.channel, publish_time=m.pub, sequence=m.seq)))
                    groups[sid].append((i, m))
                for sid, members in groups.items():
                    ids = [i for i, _ in members]
                    sink.expected.extend(ids)
                    start = sink.tell()
                    for _, m in members:
                        writer.add_message(sid + 1, m.ts, m.data, m.pub, m.seq)
                    writer._Writer__finalize_chunk()
                    if sink.expected:
                        raise ValueError("MCAP topic/second is missing messages")
                    unit = len(units)
                    units.append([unit, "z3", ids])
                    chunks[unit], sink.extents = sink.extents, []
                    charges[source.names[sid]] += sink.tell() - start
            writer.finish()
            size = sink.tell()
            sink.writer = None
        sidecar.write_bytes(zs.compress(packed(dict(begin=begin, meta=source.meta, rows=rows,
                                                     units=units, chunks=chunks)), 3))
        catalog_bytes = sidecar.stat().st_size
        os.link(payload, path)
        try:
            os.link(sidecar, catalog)
        except BaseException:
            path.unlink()
            raise
    return dict(bytes=size + catalog_bytes, payload_B=size, catalog_B=catalog_bytes,
                framing_B=size - sum(charges.values()), native_B=dict(charges))


def write(source, path, coder):
    if coder == "MCAP-Zstd3":
        return write_zstd3(source, path)["bytes"]
    if coder not in ("MCAP-Zstd19", "MCAP-LZ4"):
        raise ValueError(coder)
    mode = CompressionType.LZ4 if coder == "MCAP-LZ4" else CompressionType.ZSTD
    path = Path(path)
    with path.open("xb") as f, (nullcontext() if mode == CompressionType.LZ4 else compressor_level(19)):
        writer = Writer(f, chunk_size=4 << 20, compression=mode)
        writer.start(profile=getattr(source, "profile", "ros2"))
        register_channels(writer, source)
        for ref in source.refs:
            m = source.message(ref)
            writer.add_message(m.sid + 1, m.ts, m.data, m.pub, m.seq)
        writer.finish()
    return path.stat().st_size
