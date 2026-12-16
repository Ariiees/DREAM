"""§6.2. Independent Zstandard records at the measured message or transpose level."""
import zstandard as zs

def encode(wire, level=19):
    return zs.compress(wire, level)

def decode(blob):
    return zs.decompress(blob)
