# Hardware and measurement procedure

The v17 host was an Intel Core i7-13700F with 64 GB RAM, Ubuntu 22.04 and Linux 6.8. The WD Blue HDD used XFS. The host and storage NVMe drives used ext4. For manuscript Figure 5a, the v17 selective anchors were measured on the HDD across five recordings, on the storage NVMe for RELLIS and on the host NVMe for the other four. The 26× W3 median pools one- and four-core results. Table 5 uses four-core per-topic measurements.

For the authorized measurement session use four distinct performance cores, numbered 0, 2, 4 and 6 on this host. Keep their SMT siblings 1, 3, 5 and 7 free of other heavy CPU work. Stage and checksum archives before timing. Run each block as a background user service. Log host load, top CPU and I/O processes and device counters before and after the block. Keep the measured device free of compilation, builds, file copies and unrelated heavy I/O during the block. Check logs at intervals of several minutes. The supplied launcher uses `systemd-run --user` with `AllowedCPUs`, and writes its evidence in the chosen log directory. [Timed block launcher](timed-block)

Cold trials flush the archive’s stored files, request per-file page-cache eviction with `POSIX_FADV_DONTNEED`, and inspect residency with `mincore`. Only zero resident pages qualify as cold. The immediate repeat follows the matched cold request. The one-core preloaded replay reads the measured files into cache and checks residency before timing. All read arms consume identical message targets in source order. Measurements using other devices or core sets must retain those labels.

The full Q2 design uses three cold trials per request for DREAM default, both MCAP-Zstd3 readers and Best-per-topic. A limited Docker run with one registered anchor per family and one cold trial measures time and space on the target host. Use `--limit 1 --repeats 1` for the limited run.

## Recovering a partial preload

The one-core check verifies that every page of the measured archive is resident before timing. The kernel can reclaim early pages during a large sequential scan when other benchmark archives still occupy RAM. A rejected preload ends the service before that delivery. Keep its receipt. Before repeating the complete service, release file-backed pages from the benchmark's staged archive directories while the measured devices are idle.

From the checkout, set `HDD_ARCHIVES` and `NVME_ARCHIVES` to the host paths of the staged recording on each device. Each directory contains the three physical archives. Pass additional staged recordings as further arguments if needed. Run the command during the interval between services.

```sh
python3 - "${HDD_ARCHIVES:?Set the HDD recording directory}" "${NVME_ARCHIVES:?Set the NVMe recording directory}" <<'PYTHON'
from pathlib import Path
import sys
from environment.residency import cache

if len(sys.argv) < 2:
    raise SystemExit("Pass the staged recording directories as arguments")
for recording in map(Path, sys.argv[1:]):
    for arm in ("default", "MCAP-Zstd3", "Best"):
        state = cache(recording / arm, "cold")
        if state["resident"]:
            raise SystemExit(f"{recording / arm} still has resident pages")
PYTHON
```

A cold trial also requires zero resident pages before delivery. If pages remain resident, keep the failed run, repeat the per-file eviction while the devices are idle and repeat the complete service. The full artifact records both recovery procedures in its verification report.
