"""Streaming SHA-256 over an entire stored archive file."""
from hashlib import sha256
from pathlib import Path


def sha(path):
    digest = sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(4 << 20), b""):
            digest.update(block)
    return digest.hexdigest()
