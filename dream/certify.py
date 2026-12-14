"""§4.6–4.7, Eq. 8. Compare the stored record with the literal and verify its full-wire digest."""
from collections import Counter
from hashlib import sha256
import struct
from time import perf_counter, thread_time
import zstandard
from dream.entropy import av
INPUT_ERRORS = (ValueError, ArithmeticError, IndexError, KeyError, struct.error, zstandard.ZstdError, av.error.FFmpegError)

def choose(source, literal, candidate, size, decode):
    timers = Counter()
    cpu = thread_time()
    expected = sha256(source).digest()
    timers['source_sha'] = thread_time() - cpu
    cpu = thread_time()
    wall = perf_counter()
    safe = literal()
    limit = size(safe)
    record = safe
    if candidate is not None:
        try:
            proposed = candidate()
            if size(proposed) <= limit:
                record = proposed
            else:
                timers['size_fallback_count'] = 1
        except INPUT_ERRORS:
            timers['encode_fallback_count'] = 1
    timers.update(encode=thread_time() - cpu, encode_service_wall=perf_counter() - wall, literal_limit_B=limit)
    cpu = thread_time()
    wall = perf_counter()
    try:
        ok = sha256(decode(record)).digest() == expected
    except INPUT_ERRORS:
        ok = False
    if not ok:
        record = safe
        if sha256(decode(record)).digest() != expected:
            raise ValueError('literal certification failed')
        timers['certification_fallback_count'] = 1
    timers.update(rebuild_sha=thread_time() - cpu, rebuild_sha_service_wall=perf_counter() - wall)
    return (record, expected, timers)
