"""MCAP schema registration and compressor selection shared by both controls."""
from base64 import b64decode
from contextlib import contextmanager
import struct
from types import SimpleNamespace

import mcap.writer as native_module
import zstandard as zs

HEADER = struct.Struct('<BQ')


@contextmanager
def compressor_level(level):
    previous = native_module.zstandard
    native_module.zstandard = SimpleNamespace(compress=lambda x: zs.compress(x, level))
    try:
        yield
    finally:
        native_module.zstandard = previous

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
