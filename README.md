# DREAM

DREAM is a lossless archive toolkit for robot sensor recordings. This repository contains the implementation, baseline readers, verification tests and measured results for Q1–Q6.

[![Apache-2.0 licence](docs/img/license.svg)](LICENSE) [![Python 3.10+](docs/img/python.svg)](environment/requirements.txt) [![Docker](docs/img/docker.svg)](environment/Dockerfile) [![Bit-exact 466,215/466,215](docs/img/exact.svg)](results/raw/correctness/)

[Reproduction guide](REPRODUCE.md) · [Measurement inventory](results/README.md) · [Raw results](results/raw/) · [Derived results](results/derived/) · [Plot data](results/plot-data/)

## Reproduce in three levels

```mermaid
flowchart LR
    A["Level 1 · Inspect results"] --> B["Level 2 · Recompute results"]
    B --> C["Level 3 · Rebuild archives"]
```

Run from the repository root. Levels 1 and 2 work offline with Python 3.10+ and NumPy. Each command reads only the data shipped with the repository.

### Level 1 · Inspect the released results

![About one minute](docs/img/level-1.svg) Show the numerical summary and inspect the [per-request measurements](results/derived/by-request.csv).

<details>
<summary>Read the summary</summary>

```sh
make summary
```

Expected output includes

```text
Verified public messages: 466215
Space saved against MCAP-Zstd3: 33.06%
W3 paired median on HDD: 1.68x
W3 paired median on NVMe: 2.22x
Drive scans: 6001 refits: 0
```

</details>

### Level 2 · Recompute the results

![Minutes to one hour](docs/img/level-2.svg) Verify the [SHA-256 inventory](results/receipts.sha256) and regenerate the numerical results from the original receipts.

<details>
<summary>Verify the receipts and reproduce the CSV and JSON files</summary>

```sh
make check
```

Expected output includes

```text
PASS 575 receipt files and all provenance paths
569 sealed receipts and 21992 integrity checks passed
PASS 22 derived files reproduced byte for byte
PASS 7 plot-data files reproduced byte for byte
```

The generated copies are under `.build/review/results/`. The six directory inventories account for the difference between 575 files and 569 receipts.

</details>

### Level 3 · Public recordings

![Hours to days](docs/img/level-3.svg) Rebuild and verify archives with Docker and the public recordings. The full read experiment needs dedicated HDD and NVMe storage.

<details>
<summary>Start with two complete recordings, then run the public sweep</summary>

```sh
make image
make test
python3 data/fetch.py tum-freiburg3-far
python3 data/fetch.py narrowwide
make review-smoke
```

**Expected output** includes these lines. Elapsed times follow the byte counts.

```text
tum-freiburg3-far default whole 4104 messages 0 tie positions 272865842 B
narrowwide default whole 108745 messages 0 tie positions 996119056 B
```

The [two-recording check](REPRODUCE.md#check-two-complete-recordings) takes about 15–30 minutes after setup. For the full run, follow the [download and device instructions](REPRODUCE.md#complete-public-sweep) before running `DREAM_DEDICATED=yes make all-public`.

</details>

## Experiment commands

Use the [Docker setup](REPRODUCE.md#docker-environment) for the six runners. The linked measurements are available immediately.

| Question | Runner | Released data | Needs recordings? |
|---|---|---|---|
| Q1 · Storage and readback | `make q1` | [Topic sizes](results/plot-data/fig4-topics.csv) · [Recording totals](results/raw/q1/default.csv) | Yes |
| Q2 · Selective queries and replay | `make q2` · [device protocol](REPRODUCE.md#complete-public-sweep) | [Matched requests](results/plot-data/matched-reads.csv) · [Speedups](results/plot-data/fig5-speedups.csv) · [Replay rates](results/plot-data/replay-rates.csv) | Yes |
| Q3 · Generalisation | `make q3` | [Decisions and prices](results/raw/q3/axes.csv) | Yes |
| Q4 · Drive stability | `make q4` | [Correction series](results/plot-data/fig8-correction.csv) · [Decisions](results/derived/table7.csv) | No |
| Q5 · Build cost and payback | `make q5` | [Build times](results/plot-data/fig9-build.csv) · [Payback model](results/plot-data/fig9-model.csv) | Yes |
| Q6 · Limits | `make q6` | [Drive mix](results/raw/q4/drive.csv) · [Model residuals](results/derived/residuals.csv) | No |

## Implementation guide

| Component | Implementation |
|---|---|
| Depth lookup | [`image_state/lookup` and `split_lookup`](dream/families/depth_lookup.py#L169-L193) store ranks and any remaining low bits. |
| Projection | [Beam estimation](dream/families/beams.py#L61), [`projection`](dream/families/projection.py#L107) and [`range_geometry`](dream/families/range_geometry.py#L249) recover coordinates. |
| Colour conversion | [`image_state/color`](dream/families/coefficients.py#L99-L114) fits the colour transform and chroma layout. |
| Demosaicing | [Mosaic reconstruction](dream/families/mosaic.py#L83-L107) and [`image_pair`](dream/families/demosaic.py#L9-L35) use the mosaic or a companion image. |
| Reprojection | [Reprojection candidates](dream/families/reprojection.py#L23) map values between views. |
| Reuse of fields | [Shared fields](dream/families/shared_fields.py#L158) predict fields from other messages. |
| Byte reordering | [Transpose and permutation](dream/program.py#L27-L28), [packed chroma](dream/families/packed.py#L9-L28) and [grid](dream/families/grid.py#L18) alone do not count as de-rendering. |
| DREAM | [Transpose with Zstd3 or per-message Zstd19](dream/build.py#L41-L51) for direct candidates. [State planes](dream/coders.py#L21-L48) use Zstd3 with optional median-edge prediction. |
| DREAM-Max | [State planes](dream/state_planes.py#L15) allow `zstd3`, `ffv1`, `med` and `jpegxl7`. [Direct records](dream/build.py#L41-L51) admit Best-per-topic modes with individual access, excluding native MCAP and inter-frame video. |
| Best-per-topic | [Price each candidate](baselines/best_per_topic/prices.py#L61) and [choose the smallest verified encoding](baselines/best_per_topic/__init__.py#L222-L226) per topic. |
| Two clocks | [The catalog](dream/catalog.py#L40-L41) stores recorder time `ts` and sensor time `stamp`. [The RELLIS example](results/analysis/clock_example.py) shows why they differ. |
| W1, W2 | [W1](dream/workloads.py#L5-L8) reads a topic window. [W2](dream/workloads.py#L9-L11) replays all topics from a recorder time to the end. |
| W3, W4 | [W3](dream/workloads.py#L28-L55) finds the nearest image, calibration and motion data. [W4](dream/workloads.py#L19-L26) selects scan history. Both use [motion support](dream/workloads.py#L57-L72). |

See also the [writer](dream/build.py), [reader](dream/reader.py), [read plan](dream/read_plan.py) and [search spaces](REPRODUCE.md#search-spaces-and-budget).

## Repository layout

```text
dream/        Writer, renderer families, catalog, native kernels and reader
baselines/    MCAP-Zstd3, MCAP-Zstd19, MCAP-LZ4 and Best-per-topic
evaluation/   Q1–Q6 runners and correctness checks
results/      Measurements, provenance, checksums and derived tables
data/         Recording manifest, fetcher and selection rules
environment/  Docker recipe, dependencies and hardware settings
tests/        Unit tests and complete-recording verification
```

## Data availability

> [!NOTE]
> [data/fetch.py](data/fetch.py) downloads the ten public recordings and checks the file sizes and SHA-256 hashes in [data/manifest.csv](data/manifest.csv).

> [!NOTE]
> **Our vehicle recording** contains 149,942 messages across eight topics from a ten-minute drive in our autonomous vehicle. The raw files total 91.2 GB and require separate hosting. We are deferring their release until acceptance to avoid asking reviewers to identify themselves or request file access from us.
>
> We provide [per-topic totals and measurements for all 6,001 LiDAR scans](results/raw/q4/), including correction sizes, program hashes and refit flags. Run `make q4` to recompute the drive statistics offline. Checking the recovered messages byte for byte against the originals requires the raw recording. See [what reviewers can verify](REPRODUCE.md#the-vehicle-drive-during-review).
>
> Upon acceptance, we will publish the complete recording on Google Drive and add a direct download link and SHA-256 verification instructions here.

## Troubleshooting

- **Docker build** — Allow 10–30 minutes and at least 25 GB for the image. The two-recording check needs another 12 GB of scratch space.
- **Different read times** — Seek costs, CPU speed and storage bandwidth vary by machine. Compare workload patterns. Archive sizes and bit-exact readback should match exactly.
- **`laspy` cast warning** — The NarrowWide DREAM-Max check can emit this warning. It is harmless when the file hashes and ordered byte checks pass. Treat any verification failure as an error.

## Citation

Use the [software citation](CITATION.cff) to reference this release.
