"""§6.2. Exact png representation."""
import imagecodecs as ic

def image_encode(data, maximal):
    b = ic.png_encode(data, level=9 if maximal else None)
    return b

def image_decode(b):
    a = ic.png_decode(b)
    return a
