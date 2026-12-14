"""§4.1. Resolve original message offsets from MCAP chunk and channel indexes."""
from dataclasses import dataclass
import struct, os
RECORD = struct.Struct('<BQ')
MESSAGE = struct.Struct('<HIQQ')
CHUNK = struct.Struct('<QQQIIQ')
ENTRY = struct.Struct('<QQ')

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def get(fd, pos, size):
    data = os.pread(fd, size, pos)
    check(len(data) == size, f'short read at {pos}')
    return data

def record_at(fd, pos):
    return RECORD.unpack(get(fd, pos, RECORD.size))

@dataclass(frozen=True)
class Original:
    ordinal: int
    channel: int
    log_time: int
    publish_time: int
    sequence: int
    offset: int
    wire_size: int
    big: bool

    @property
    def cdr_size(self):
        return self.wire_size - RECORD.size - MESSAGE.size

def scan_chunk(fd, idx, channels, large_names, first_ordinal):
    pos = idx.chunk_start_offset
    (opcode, size) = record_at(fd, pos)
    check(opcode == 6 and idx.chunk_length == size + RECORD.size, 'chunk address/length')
    (start, end, raw_size, _, codec_len, data_len) = CHUNK.unpack(get(fd, pos + RECORD.size, CHUNK.size))
    check((start, end) == (idx.message_start_time, idx.message_end_time), 'chunk clocks')
    check(codec_len == 0 and idx.compression == '', 'uncompressed chunk required')
    check(raw_size == data_len == idx.uncompressed_size == idx.compressed_size == size - CHUNK.size, 'native data boundaries')
    indexed = {}
    for (channel, address) in sorted(idx.message_index_offsets.items()):
        (opcode, length) = record_at(fd, address)
        check(opcode == 7 and pos + idx.chunk_length <= address and (address + RECORD.size + length <= pos + idx.chunk_length + idx.message_index_length), 'message index address')
        data = get(fd, address + RECORD.size, length)
        (cid, span) = struct.unpack_from('<HI', data)
        check(cid == channel and span == length - 6 and (span % ENTRY.size == 0), 'channel index header')
        for (log_time, rel) in ENTRY.iter_unpack(data[6:]):
            check(rel not in indexed, 'duplicate message address')
            indexed[rel] = (cid, log_time)
    base = pos + RECORD.size + CHUNK.size
    offset = 0
    messages = []
    while offset < data_len:
        (opcode, length) = record_at(fd, base + offset)
        wire_size = RECORD.size + length
        check(offset + wire_size <= data_len, 'record overruns chunk')
        if opcode == 5:
            (cid, seq, log_time, pub) = MESSAGE.unpack(get(fd, base + offset + RECORD.size, MESSAGE.size))
            check(length >= MESSAGE.size and indexed.pop(offset, None) == (cid, log_time), 'wire record disagrees with the native message index')
            messages.append(Original(first_ordinal + len(messages), cid, log_time, pub, seq, base + offset, wire_size, channels[cid].topic in large_names))
        offset += wire_size
    check(offset == data_len and (not indexed), 'unmatched index or incomplete traversal')
    return messages
