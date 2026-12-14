"""§3.1, Eq. 1. Restore the exact serialized prefix, predicted array and suffix."""
def restore(prefix, prediction, correction, suffix):
    from dream.correction import xor
    return b"".join((prefix, xor(prediction, correction), suffix))
