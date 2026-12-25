# Measured results

Run `make check` from the repository root after [setup](../REPRODUCE.md#host-setup). It checks [575 file hashes](receipts.sha256), recomputes the [derived tables](derived/) at full precision and rebuilds the [plot data](plot-data/).

## Find a measurement

| Question | Inputs and outputs |
|---|---|
| [Q1 · Storage](raw/q1/) | [§2 observations](raw/q1/findings/), source selections, encoding choices, topic sizes and controls |
| [Q2 · Reads](raw/q2/) | [Paired speedups](derived/paired.csv), [absolute latencies](derived/absolute.csv) and [replay rates](derived/replay.csv) |
| [Q3 · New sensors](raw/q3/) | [Expansion and writer decisions](raw/q3/axes.csv) and [Table 7 predictions](../evaluation/q3_sensors/README.md#table-7-predictions) |
| [Q4 · Vehicle drive](raw/q4/) | [Scan records](raw/q4/scans.csv.gz), [correction series](derived/fig8-correction.csv) and topic weights |
| [Q5 · Build cost](raw/q5/) | [Timed intervals](raw/q5/topics.csv), [whole builds](raw/q5/whole-build.csv) and [prices](raw/q5/prices.json) |
| [Q6 · Limits](../evaluation/q6_boundaries/) | Q1 sizes, Q2 replay rates and the Q4 vehicle mix |
| [Correctness](raw/correctness/) | Archive hashes and readback checks. [Smoke test timings](VERIFICATION.md) are for planning only. |

Use `make q4` to check the drive statistics offline. To protect reviewer anonymity, we will [release the original recording upon acceptance](../README.md#data-availability). Independent byte comparisons require that recording.

## Which Q2 trials count?

Use the `used` entries in the [block index](raw/q2/timed/complete.json). The pilot sets the purge length. Repeats measure agreement only. The release keeps the two flagged NVMe passes and the interrupted resident pass alongside their full replacements.

The [read analysis](analysis/read_analysis.py) divides MCAP time by DREAM time for each matched request. The per-request summaries include access counts and byte totals. The release omits full kernel logs and message payloads.

## Provenance

The [provenance index](provenance.csv) lists current commands. Q4 and Q5 retain their original commands in their provenance files. Host names and paths are anonymised. Unknown times remain null. Where available, the inventory includes the original digest.

The research repository recorded the [protocol](../evaluation/q2_reads/registration.md) at `1f82645` and the public measurements at `a1545109`. Earlier selections and runs are at `e7ff160`, `a5e3780` and `1d08a18`. Only the [reference replays](raw/q2/reference-1d08a18/) for the eight unchanged recordings are needed here. The public repository has separate history.

[Receipt checks](analysis/receipt_checks.py) verify the design, selected trials and read statistics. The [analysis script](analysis/measurements.py) combines the six questions. [CSV exports](analysis/exports.py) generate the plot data.
