"""§6.2. Exact jpeg_ls representation."""
import imagecodecs as ic

def image_encode(data):
    b = ic.jpegls_encode(data, level=0)
    return b

def image_decode(b):
    a = ic.jpegls_decode(b)
    return a
