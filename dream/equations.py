"""Equations used to interpret the archive and measurements in §§3, 5 and 6."""
def archive_bytes(path):
    """Eq. 2. Charge all files required to read the completed archive."""
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def read_time(stored_bytes,bandwidth,one_core_work,workers):
    """Eq. 9. Overlapped transfer and reconstruction, excluding startup and seeks."""
    return max(stored_bytes/bandwidth,one_core_work/workers)


def mix(dream,baseline):
    """Eq. 10. Baseline-byte-weighted ratio over the same partition."""
    if len(dream)!=len(baseline) or not baseline or min(baseline)<=0:
        raise ValueError("A positive baseline is required for each class")
    total=sum(baseline)
    return sum((b/total)*(d/b) for d,b in zip(dream,baseline))
