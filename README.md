# DREAM

DREAM compresses robot sensor recordings and restores each message bit for bit. You can read a single scan or image without replaying the whole recording.

[![Apache-2.0 licence](docs/img/license.svg)](LICENSE) [![Python 3.10+](docs/img/python.svg)](environment/requirements.txt) [![Docker](docs/img/docker.svg)](environment/Dockerfile) [![Bit-exact 466,215/466,215](docs/img/exact.svg)](results/raw/correctness/)

[Reproduction guide](REPRODUCE.md) · [Measurement inventory](results/README.md) · [Raw results](results/raw/) · [Derived results](results/derived/) · [Plot data](results/plot-data/)

## Reproduce in three levels

```mermaid
flowchart LR
    A["Level 1 · Inspect results"] --> B["Level 2 · Recompute results"]
    B --> C["Level 3 · Rebuild archives"]
```

Run these commands from the repository root. For an exact match, use [Python 3.10 and NumPy 1.26.4](REPRODUCE.md#host-setup) or the [Docker image](REPRODUCE.md#docker-environment). Levels 1 and 2 work offline after setup.

| Level | Command | What to expect |
|---|---|---|
| ![About one minute](docs/img/level-1.svg) | `make summary` | Read the released results, including storage savings and [per-request speedups](results/derived/by-request.csv). |
| ![Minutes to one hour](docs/img/level-2.svg) | `make check` | Check [file hashes](results/receipts.sha256) and reproduce 22 derived files and 7 plotting tables byte for byte. |
| ![Hours to days for the full sweep](docs/img/level-3.svg) | [Full sweep and device setup](REPRODUCE.md#complete-public-sweep) | Rebuild archives and measure reads. For a quick test, [fetch one recording and run `make smoke`](REPRODUCE.md#inspect-a-single-recording) on 15 messages. |

<details>
<summary>Key lines from make summary and make check</summary>

```text
Verified public messages: 466215
Space saved against MCAP-Zstd3: 33.06%
W3 paired median on HDD: 1.68x
W3 paired median on NVMe: 2.22x
Drive scans: 6001 refits: 0
```

```text
PASS 575 receipt files and all provenance paths
569 sealed receipts and 21992 integrity checks passed
PASS 22 derived files reproduced byte for byte
PASS 7 plot-data files reproduced byte for byte
```

The 575 files include six checksum lists. See [numerical troubleshooting](REPRODUCE.md#numerical-troubleshooting) if a comparison fails.

</details>

## Experiment commands

[Set up Docker](REPRODUCE.md#docker-environment) to run an experiment, or open its data directly.

| Question | Runner | Released data | Needs recordings? |
|---|---|---|---|
| [Q1 · Storage and readback](evaluation/q1_size/README.md) | `make q1` | [Topic sizes](results/plot-data/fig4-topics.csv) · [Recording totals](results/raw/q1/default.csv) | Yes |
| [Q2 · Selective queries and replay](evaluation/q2_reads/README.md) | `make q2` (verify) · [measure](REPRODUCE.md#complete-public-sweep) | [Matched requests](results/plot-data/matched-reads.csv) · [Speedups](results/plot-data/fig5-speedups.csv) · [Replay rates](results/plot-data/replay-rates.csv) | Yes |
| [Q3 · Generalisation](evaluation/q3_sensors/README.md) | `make q3` | [Sensor predictions](evaluation/q3_sensors/README.md#table-7-predictions) · [Decisions and prices](results/raw/q3/axes.csv) | Yes |
| [Q4 · Drive stability](evaluation/q4_vehicle/README.md) | `make q4` | [Correction series](results/plot-data/fig8-correction.csv) · [Drive decisions](results/derived/table7.csv) | No |
| [Q5 · Build cost and payback](evaluation/q5_cost/README.md) | `make q5` | [Build times](results/plot-data/fig9-build.csv) · [Payback model](results/plot-data/fig9-model.csv) | Yes |
| [Q6 · Limits](evaluation/q6_boundaries/README.md) | `make q6` | [Replay rates](results/derived/replay.csv) · [Drive mix via Q4](evaluation/q4_vehicle/README.md) | No |

## Implementation guide

The [writer](dream/build.py) selects an encoding for each topic. The [reader](dream/reader.py) uses the catalog to [plan reads](dream/read_plan.py). See [search spaces and budget](REPRODUCE.md#search-spaces-and-budget) for the fitting rules.

<details>
<summary>Find a renderer, codec or query in the source code</summary>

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
| W3, W4 | [W3](dream/workloads.py#L28-L55) pairs a scan with its nearest image and available calibration. [W4](dream/workloads.py#L19-L26) selects a scan history. Both include [motion support](dream/workloads.py#L57-L72). |

</details>

## Data availability

[data/fetch.py](data/fetch.py) verifies downloads against the [manifest](data/manifest.csv). See [manual downloads](REPRODUCE.md#manual-downloads) for publisher quotas and timeouts.

> [!NOTE]
> **Our vehicle recording** contains 149,942 messages across eight topics from a ten-minute drive. The 91.2 GB recording needs separate hosting. We are deferring release until acceptance to avoid access requests that could identify reviewers.
>
> Run `make q4` to verify the [drive statistics](REPRODUCE.md#the-vehicle-drive-during-review) offline using [measurements for all 6,001 LiDAR scans](results/raw/q4/). Independent byte comparisons require the original recording.
>
> Upon acceptance, we will publish the complete recording on Google Drive and add a direct download link and SHA-256 verification instructions here.

## Troubleshooting

- **Docker builds** take 10–30 minutes and need at least 25 GB.
- **Read times** vary with the machine. Archive sizes and recovered bytes should match exactly.
- **A `laspy` warning** about a numeric cast can appear for NarrowWide with DREAM-Max. Accept the run only if all file hashes and ordered byte checks pass.

## Citation

Use the [software citation](CITATION.cff) to reference this release.
