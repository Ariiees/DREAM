"""§6.3. Evict, warm and count resident pages of the measured archive files."""
import ctypes as C
import mmap
import os
from pathlib import Path
PAGE = os.sysconf('SC_PAGE_SIZE')
libc = C.CDLL(None, use_errno=True)
libc.mmap.argtypes = (C.c_void_p, C.c_size_t, C.c_int, C.c_int, C.c_int, C.c_long)
libc.mmap.restype = C.c_void_p
libc.mincore.argtypes = (C.c_void_p, C.c_size_t, C.POINTER(C.c_ubyte))
libc.munmap.argtypes = (C.c_void_p, C.c_size_t)

def file_pages(fd):
    size = os.fstat(fd).st_size
    pages = (size + PAGE - 1) // PAGE
    if not pages:
        return (0, 0)
    address = libc.mmap(None, size, mmap.PROT_READ, mmap.MAP_PRIVATE, fd, 0)
    if address == C.c_void_p(-1).value:
        raise OSError(C.get_errno(), 'mmap')
    try:
        vec = (C.c_ubyte * pages)()
        if libc.mincore(address, size, vec):
            raise OSError(C.get_errno(), 'mincore')
        return (pages, bytes(vec).count(1))
    finally:
        libc.munmap(address, size)

def cache_files(files, condition):
    files = sorted(files)
    block = bytearray(2 << 20)
    for p in files:
        with p.open('rb', buffering=0) as f:
            if condition == 'cold':
                os.fsync(f.fileno())
                os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
            elif condition == 'warm':
                while f.readinto(block):
                    pass
            else:
                raise ValueError(condition)
    state = {}
    for p in files:
        with p.open('rb', buffering=0) as f:
            state[p.name] = file_pages(f.fileno())
    total = sum((x[0] for x in state.values()))
    resident = sum((x[1] for x in state.values()))
    return dict(files=state, pages=total, resident=resident, label='cold' if resident == 0 else 'warm' if total == resident else 'partial reread')


def cache(path, condition):
    return cache_files((p for p in path.iterdir() if p.is_file()), condition)
