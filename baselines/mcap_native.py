"""§6.2 and §6.5. Indexed native MCAP with Zstd and its workload reader."""
from collections import Counter, defaultdict
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
from itertools import groupby
import json
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from statistics import median
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from time import perf_counter
from types import SimpleNamespace
import numpy as np
import zstandard as zs
from dream.message import NS, identity, packed, layout, stamp
from mcap.data_stream import ReadDataStream
from mcap.records import Chunk, Message as NativeMessage
from mcap.stream_reader import breakup_chunk
from mcap.writer import Writer, CompressionType
import mcap.writer as native_module
HEADER = struct.Struct('<BQ')

def chunk_messages(data, verify_crc=False):
    (opcode, length) = HEADER.unpack_from(data)
    if opcode != 6 or length != len(data) - HEADER.size:
        raise ValueError('invalid native MCAP chunk extent')
    chunk = Chunk.read(ReadDataStream(BytesIO(data[HEADER.size:])))
    return [r for r in breakup_chunk(chunk, validate_crc=verify_crc) if isinstance(r, NativeMessage)]

@contextmanager
def compressor_level(level):
    old = native_module.zstandard
    native_module.zstandard = SimpleNamespace(compress=lambda x: zs.compress(x, level))
    try:
        yield
    finally:
        native_module.zstandard = old

def schema_info(source, sid):
    item = source.meta['inventory'][source.names[sid]]
    return {'original_type': item['type']}

def register_channels(writer, source):
    schemas = {}
    registered = {}
    for shard in source.meta.get('support', []):
        for item in shard.get('schemas', []):
            blob = item['data']
            schemas[item['name']] = (item['name'], item['encoding'], b64decode(blob['base64']))
        for item in shard.get('connections', []):
            schemas[item['schema']] = (item['schema'].replace('/msg/', '/'), 'ros1msg', item['definition'].encode())
    for (sid, name) in enumerate(source.names):
        t = schema_info(source, sid)['original_type']
        encoding = getattr(source, 'encoding', 'cdr')
        schema = schemas.get(t)
        if not schema and '/msg/' in t:
            from rosbags.typesys import get_typestore, Stores
            ros1 = encoding == 'ros1'
            store = get_typestore(Stores.ROS1_NOETIC if ros1 else Stores.ROS2_HUMBLE)
            if t in store.types:
                (msgdef, _) = store.generate_msgdef(t, ros_version=1 if ros1 else 2)
                schema = (t.replace('/msg/', '/') if ros1 else t, 'ros1msg' if ros1 else 'ros2msg', msgdef.encode())
        if schema and schema not in registered:
            registered[schema] = writer.register_schema(*schema)
        channel = writer.register_channel(name, encoding, registered.get(schema, 0), schema_info(source, sid))
        if channel != sid + 1:
            raise ValueError('unexpected channel identity')

