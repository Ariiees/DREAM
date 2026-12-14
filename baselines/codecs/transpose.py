"""§6.2. Byte transpose and inverse for fixed-stride arrays."""
import numpy as np

def array(b, m):
    return np.frombuffer(b, np.uint8, count=m['n'], offset=m['off'])

def transpose(b, m, decode=False):
    width = m['step'] if 'fields' in m else 4 if 'yuv' in m['enc'].lower() else max(1, m['step'] // m['w'])
    a = array(b, m)
    view = a.reshape(width, -1) if decode else a.reshape(-1, width)
    return b[:m['off']] + view.T.copy().tobytes() + b[m['off'] + m['n']:]
