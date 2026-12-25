# Q2 · Read cost and latency

Section 6.2, Figures 5–6 and Table 6 compare DREAM with MCAP-Zstd3, MCAP-Zstd19 and MCAP-LZ4 separately. DREAM uses four decode workers. The official MCAP 1.3.1 reader checks chunk CRCs. It uses DREAM's catalog only to synchronise W2 and find support messages for W3 and W4.

## Verify a recording

After [setup and download](../../REPRODUCE.md#inspect-a-single-recording), allow 12 GB and 10–30 minutes. If Q1 kept the archives, add `ARCHIVES=/work/archives` to skip encoding.

```sh
make q2 RECORDING=tum-freiburg3-far ARGS=--verify
```

This untimed check verifies file hashes, message identities, order and callbacks against the source. Freiburg3-far covers the first message, all 459 depth messages and the full 4,104-message replay. Five other recordings supply W1–W4.

## Reading the results

- **Requests** · [W3](../../dream/workloads.py#L28-L55) pairs a scan with its nearest image and available calibration. [W4](../../dream/workloads.py#L19-L26) selects 5 or 10 scans. Both include motion data.
- **Speedup** · Divide MCAP time by DREAM time for the same request. Report the median and 95th percentile of the [ratios](../../results/derived/by-request.csv). Use the maximum instead of the percentile for W2 and the first message.
- **Timing** · [Figure 5 startup](../../results/derived/absolute.csv) includes opening and request resolution. [Table 6](../../results/derived/explanation.csv) times the first delivery from the end of resolution.
- **Repeatability** · For each repeated request, divide the longer time by the shorter. Take the median in log space. [`multiplicative_pct`](../../results/derived/repeat-metrics.csv) expresses this ratio as a percentage above one. The separate `median_shift_pct` compares the two latency medians.

## Complete protocol

Follow the [setup commands](../../REPRODUCE.md#complete-public-sweep) and [device protocol](registration.md). Keep logs off both devices. Reserve at least 145 GB on each. The accepted runs took about four hours, excluding builds, staging, traces and hash checks.

1. Use the [registered order](../../results/raw/q2/design/) on four physical cores. Each reader serves 30 W1 windows, 5 W2 suffixes, 500 W3 scans, 500 W4 histories, 10 first messages, 10 topic replays and 10 whole recordings. That gives 4,260 primary trials per device across the four readers.
2. Evict all relevant files and confirm zero resident pages with `mincore`. On HDD, also read 192 MiB from a separate purge file with `O_DIRECT`. The pilot compares two shuffles of 60 pairs. Stop if either reader's median time ratio falls outside 0.85–1.15.
3. Time from before opening through the last delivery, including synchronisation. Close afterwards. Run 426 repeats per device, then 40 topic replays from memory with zero physical reads. See [which trials count](../../results/README.md#which-q2-trials-count).
4. Run the [hash and trace checks](audit.py) separately, outside timing. Match the NVMe trace to both devices by request and reader. See the [audit checksums](../../results/raw/q2/audits/complete.json).
5. [Analyse local runs](../../results/analysis/public_reads.py) with the [released calculations](../../results/analysis/read_analysis.py). Replay rates are recorded seconds per wall second. The topic comparison uses the geometric mean of rate ratios.

See [delivery](delivery.py), [DREAM](../../dream/reader.py) and the [MCAP adapter](../../baselines/mcap/reader.py) for the reader calls.
