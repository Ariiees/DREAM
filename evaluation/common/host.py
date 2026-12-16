"""Physical-core placement and process counters for measurements."""
import os
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def affinity(n):
    available=os.sched_getaffinity(0)
    if not 1<=n<=len(available):
        raise ValueError(f"{n} cores requested from affinity {sorted(available)}")
    # Prefer distinct physical cores within the caller's allowed CPU set.
    ids={}
    for cpu in sorted(available):
        root=Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
        key=tuple((root/k).read_text().strip() for k in ("physical_package_id","core_id")) if root.exists() else (cpu,)
        ids.setdefault(key,cpu)
    if len(ids)<n:
        raise ValueError("Requested distinct physical cores exceed the supplied affinity")
    chosen=list(ids.values())[:n]
    try:
        os.sched_setaffinity(0,chosen)
        yield chosen
    finally:
        os.sched_setaffinity(0,available)

def io_counts():
    with open("/proc/self/io", "rb", buffering=0) as counters:
        data = counters.read(1024)
    fields = dict(line.split(b": ", 1) for line in data.splitlines())
    return int(fields[b"rchar"]), int(fields[b"read_bytes"]), len(data)


def snapshot(root):
    """Observe the host without changing operating-system services."""
    import platform
    from datetime import datetime, timezone
    dev = root.stat().st_dev
    counters = Path(f"/sys/dev/block/{os.major(dev)}:{os.minor(dev)}").resolve()
    if (counters/"partition").exists():
        counters=counters.parent
    cpus=sorted(os.sched_getaffinity(0))
    governors=[]
    for cpu in cpus:
        path=Path(f"/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_governor")
        governors.append(path.read_text().strip() if path.exists() else "unavailable")
    return dict(utc=datetime.now(timezone.utc).isoformat(),
        boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        kernel=platform.release(),load=os.getloadavg(),cpus=cpus,governor=governors,
        written_sectors=int((counters/"stat").read_text().split()[6]) if (counters/"stat").exists() else None)
