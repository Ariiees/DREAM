# Q2 · Read cost and latency

Section 6.2, Figures 5–6 and Table 6 use four readers. DREAM reads its default archive with four decode workers. Each official MCAP 1.3.1 reader opens one of the Zstd3, Zstd19 and LZ4 files with `validate_crcs=True`. MCAP borrows DREAM's catalog only for W2 synchronization and W3/W4 support resolution. First message, W1, single-topic replay and whole replay use native access. Each MCAP comparison stands on its own.

## Verify a recording

```sh
make q2 RECORDING=tum-freiburg3-far ARGS=--verify
```

Without retained archives, allow 12 GB of scratch and about 10–30 minutes for the 227 MB source bag. With verified inputs retained by Q1, set `ARCHIVES=/work/archives` to skip encoding. The default mode is untimed. It checks the source oracle, placement file hashes, message identities, digest order and callbacks. Freiburg3 has a first message, a 4,104-message replay and a 459-message depth replay. The other registered selective requests use the five matched recordings.

## Complete protocol

Read the [recorded plan and device amendment](registration.md), [orders and seeds](../../results/raw/q2/design/) and [setup commands](../../REPRODUCE.md). The amendment selects the SN810. Allocate at least 145 GB on each dedicated device and keep logs elsewhere. The accepted blocks took roughly four hours including the pilot, repeats and resident pass. Allow additional hours for building, staging, trace and SHA checks.

1. The input set contains 30 W1 windows, 5 W2 suffixes, 500 W3 anchors, 500 W4 histories, 10 first messages, 10 topic replays and 10 whole replays. The same unit IDs apply to all readers. A seeded shuffle gives each device 4,260 primary trials, **one per reader and unit** on four physical P-cores.
2. Request eviction for all files a reader can touch and require zero resident pages with `mincore`. On HDD follow eviction with a **192 MiB** aligned `O_DIRECT` read from a separate purge file on that disk. The recorded pilot compared two shuffles of 60 pairs. The reproduction checks the chosen setting against the registered 0.85–1.15 interval. Stop on failure. NVMe uses eviction alone.
3. Time from before open through the last delivery, including synchronization. Close after delivery. Run 426 designated agreement repeats per device and 40 fully resident topic replays with zero physical reads. Keep repeats independent of primaries. The [attempt inventory](../../results/raw/q2/timed-inventory.json) identifies flagged attempts and the interrupted resident pass. Use only the [accepted blocks](../../results/raw/q2/timed/complete.json) for the corresponding statistics.
4. Use `make q2 ARCHIVES=/nvme ARGS=--verify` and `ARGS=--trace` in separate untimed passes. The [audit](audit.py) records open, read, pread and seek calls. Join the NVMe trace to each device by request and arm. The [published audit](../../results/raw/q2/audits/complete.json) contains their checksums.
5. [D1–D5](../../results/analysis/read_analysis.py) compute matched MCAP/DREAM ratios, disjoint stage medians, an extent/byte/CPU regression, replay rates and agreement. Use the median and interpolated p95 of ratios, with the maximum for W2 and first. Replays use recorded seconds per wall second and geometric means of topic ratios. [Derived CSVs](../../results/derived/) keep the strata and request rows. [The public reducer](../../results/analysis/public_reads.py) applies the same analysis to local folders.

The reader code is in [delivery.py](delivery.py), [DREAM](../../dream/reader.py) and the [MCAP adapter](../../baselines/mcap/reader.py). Each run emits its own provenance, checksums and either audit or trial logs under the work root.
