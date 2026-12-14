"""§4.7 and §5.4. Check complete serialized messages and ordered identities."""
from hashlib import sha256
from dream.message import sensor_clock, frame_id, identity


def checked(wire, row):
    from dream.native.read_wire import verified
    if not verified(wire, row["n"], row["sha"]):
        raise ValueError(f"Message SHA-256 or length differs at ordinal {row['i']}")
    return wire


def verify(source, path):
    from dream.reader import Reader
    ordered = sha256()
    with Reader(path) as reader:
        count = reader.db.execute("SELECT count(*) FROM messages").fetchone()[0]
        if source is not None and count != len(source.refs):
            raise ValueError("Source and catalog message counts differ")
        ordinals = (r[0] for r in reader.db.execute("select i from messages order by i"))
        for row, wire in reader.deliver_checked(ordinals, long_read=True):
            i = row["i"]
            if source is None:
                continue
            m = source.message(source.refs[i])
            keys = ("sid","ts","pub","src","shard","channel","seq","stamp","frame")
            expected = (m.sid,m.ts,m.pub,m.key,m.shard,m.channel,m.seq,sensor_clock(source,m),frame_id(source,m))
            if tuple(row[k] for k in keys) != expected or bytes(wire) != m.data:
                raise ValueError(f"Original identity or bytes differ at ordinal {i}")
            ordered.update(identity(i,m) + row["sha"])
    return dict(messages=count, ordered_sha256=ordered.hexdigest() if source is not None else None)
