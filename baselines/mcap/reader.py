"""CRC-checked official MCAP access for size verification and replay."""
from collections import defaultdict, deque
from hashlib import sha256
from importlib.metadata import version
from mcap.reader import make_reader, SeekingReader


def open_reader(file):
    reader = make_reader(file, validate_crcs=True)
    if not isinstance(reader, SeekingReader):
        raise ValueError("Native input must support seeking")
    return reader


def native_support(reader, names, indices, topics):
    """One native query per topic. Drain the source-order prefix on each arrival."""
    position, received = 0, {}
    for sid, selected in topics.items():
        stamps = [key[0] for key in selected]
        stream = reader.iter_messages(topics=[names[sid]], start_time=min(stamps),
                                      end_time=max(stamps)+1, log_time_order=True)
        for _, channel, msg in stream:
            key = msg.log_time, msg.publish_time, msg.sequence
            if key not in selected:
                continue
            i = selected[key]
            received[i] = (i, channel.id-1, *key, msg.data, None)
            while position < len(indices) and indices[position] in received:
                yield received.pop(indices[position])
                position += 1
    if received or position != len(indices):
        raise ValueError('Missing selected native message')


def native_stream(reader, names, family, unit):
    args = {}
    if family == 'W1':
        q = unit['query']
        args = dict(topics=[names[q['sid']]], start_time=q['begin'], end_time=q['end'])
    elif family == 'W2':
        args = dict(start_time=unit['query']['begin'])
    elif family == 'topic':
        args = dict(topics=[names[unit['sid']]])
    for _, channel, m in reader.iter_messages(log_time_order=True, **args):
        yield None, channel.id-1, m.log_time, m.publish_time, m.sequence, m.data, None


def verify_control(path, names, rows):
    by_identity = defaultdict(deque)
    for i, (sid, ts, pub, seq, n, h, *_) in enumerate(rows):
        by_identity[names[sid], ts, pub, seq, n, h].append(i)
    changes = count = 0
    with path.open('rb') as file:
        rd = make_reader(file, validate_crcs=True)
        if not isinstance(rd, SeekingReader):
            raise ValueError('No seeking reader')
        summary = rd.get_summary()
        for i, (_, ch, m) in enumerate(rd.iter_messages(log_time_order=True)):
            key = ch.topic, m.log_time, m.publish_time, m.sequence, len(m.data), sha256(m.data).hexdigest()
            if not by_identity[key] or rows[i][1] != m.log_time:
                raise ValueError(('MCAP message differs', i, key))
            changes += by_identity[key].popleft() != i
            count += 1
        if count != len(rows) or any(by_identity.values()):
            raise ValueError('Incomplete control coverage')
    return dict(verified_messages=count, equal_time_positions=changes, chunks=len(summary.chunk_indexes),
                mcap=version('mcap'), validate_crcs=True, log_time_order=True)
