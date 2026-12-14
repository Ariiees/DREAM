"""Exercise a one-record literal and a small multi-message archive on synthetic wires."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from dream.build import verify
from dream.layout import materialize
from dream.message import Message

def main():
    from hashlib import sha256
    from dream.native import read_wire
    import zstandard
    program = read_wire.Program('{"packet":"per-message Zstd19"}')
    payload = b"one verified direct record"
    encoded = zstandard.ZstdCompressor(level=19).compress(payload)
    args = (b"", b"", encoded, b"", len(payload))
    assert program.restore(*args) == payload
    assert program.restore(*args, sha256(payload).digest()) == payload
    assert program.restore(*args, bytes(32)) is None
    msgs = [Message(i, i, 0, i, 0, 1, i, wire) for i, wire in enumerate((b"first", b"second", b"\x00" * 500))]
    meta = dict(start=0, end=2, topics=["/opaque"], kinds=["Other"], inventory={"/opaque": {"type":"Opaque"}})
    src = SimpleNamespace(names=meta["topics"], kinds=meta["kinds"], meta=meta, bag=SimpleNamespace(topics=meta["inventory"]), message=lambda r:r, refs=msgs)
    with TemporaryDirectory() as directory:
        archive = Path(directory) / "archive"
        materialize(src, archive, {"programs": {0: {"mode":"zstd"}}, "thresholds":{0:.05}})
        verify(src, archive)

if __name__ == "__main__":
    main()
