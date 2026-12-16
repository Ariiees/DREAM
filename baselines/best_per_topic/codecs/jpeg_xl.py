"""§6.2. Exact jpeg_xl representation."""
import imagecodecs as ic

def image_encode(data, maximal):
    b = ic.jpegxl_encode(data, lossless=True, effort=10 if maximal else 7, numthreads=1)
    return b

def image_decode(b):
    a = ic.jpegxl_decode(b, numthreads=1)
    return a
