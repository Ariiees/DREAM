"""W2 qualification against the registered ROS approximate-time callback sequence."""
from ctypes import CDLL, c_int64, c_size_t, c_void_p
from hashlib import sha256
from pathlib import Path
import numpy as np


class Callbacks:
    def __init__(self, sides, first):
        self.sides = {sid: j for j, sid in enumerate(sides[:2])}
        self.first = first
        self.rows = []
        self.digest = sha256()
        self.count = 0
        self.handle = None
        if len(self.sides) == 2:
            self.lib = CDLL(str(Path(__file__).resolve().parents[2]/"dream/native/stamp_sync.so"))
            self.lib.start_sync.restype = c_void_p
            self.lib.end_sync.argtypes = [c_void_p]
            self.lib.push_sync.argtypes = [c_void_p, c_void_p, c_void_p, c_void_p, c_size_t, c_void_p, c_size_t]
            self.lib.push_sync.restype = c_int64
            self.handle = self.lib.start_sync()
            if not self.handle:
                raise MemoryError("Cannot start the W2 synchronizer")

    def feed(self, i, sid, stamp):
        if self.handle and sid in self.sides and stamp is not None:
            if not 0 <= i < 2**32:
                raise ValueError("W2 ordinal exceeds the synchronizer's stored identity width")
            self.rows.append((stamp, i, self.sides[sid]))
            if len(self.rows) == 512:
                self.flush()

    def flush(self):
        if not self.rows:
            return
        stamps, ids, sides = zip(*self.rows)
        stamps = np.asarray(stamps, dtype="<i8")
        ids = np.asarray(ids, dtype="<u4")
        sides = np.asarray(sides, dtype="u1")
        result = np.empty((len(ids) + 10, 3), dtype="<u4")
        n = self.lib.push_sync(self.handle, stamps.ctypes.data, ids.ctypes.data, sides.ctypes.data,
                               len(ids), result.ctypes.data, len(result))
        if n < 0:
            raise ValueError("ROS rejected a W2 synchronization batch")
        pairs = result[:n]
        emitted = pairs[pairs[:, 0] >= self.first]
        self.count += len(emitted)
        self.digest.update(emitted.tobytes())
        self.rows.clear()

    def result(self):
        self.flush()
        return {"pairs": self.count, "sha256": self.digest.hexdigest()}

    def close(self):
        if self.handle:
            self.lib.end_sync(self.handle)
            self.handle = None
