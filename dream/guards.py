"""§4.6, Eq. 8. The bound holds per topic and recorder-second.
Fitted records are capped one by one. Direct groups are capped only as a whole.
Framing, the catalog, programs and small-message chunks are charged separately.
"""
def direct_wins(guarded_bytes, direct_bytes, new_headers):
    return direct_bytes + sum(map(len, new_headers)) < guarded_bytes


def needs_refit(correction_bytes, original_bytes, threshold):
    return original_bytes > 0 and correction_bytes / original_bytes > threshold
