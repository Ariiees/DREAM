"""§4.4. Thread-local entropy contexts for state and correction streams."""
from threading import local
import zstandard
import av

class WorkerCodec(local):

    def __init__(self):
        self.compress = zstandard.ZstdCompressor(level=3).compress
        self.decompress = zstandard.ZstdDecompressor().decompress
codec = WorkerCodec()
