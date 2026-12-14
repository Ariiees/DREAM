"""§4.4. XOR is its own inverse, also for padding and noncanonical NaNs."""
import numpy as np


def xor(a, b):
    left, right = np.frombuffer(a, dtype="u1"), np.frombuffer(b, dtype="u1")
    if left.size != right.size:
        raise ValueError("Correction length differs from the predicted span")
    return np.bitwise_xor(left, right).tobytes()
