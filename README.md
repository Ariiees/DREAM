# DREAM

DREAM stores robot sensor recordings as compact measurements, a shared rendering program and exact corrections so that every message can be read back bit for bit.

[![Paper PDF](docs/img/paper.svg)](paper/DREAM.pdf) [![VLDB 2027 submission](docs/img/venue.svg)](CITATION.cff) [![Apache-2.0 licence](docs/img/license.svg)](LICENSE) [![Python 3.10+](docs/img/python.svg)](environment/requirements.txt) [![Docker](docs/img/docker.svg)](environment/Dockerfile) [![Bit-exact 466,215/466,215](docs/img/exact.svg)](results/raw/correctness/)

[![Figure 3. A RELLIS scan passes through the writer, topic files, two-clock catalog and reader.](docs/img/architecture.png)](paper/source/figures/fig3-architecture.pdf)

**Figure 3.** The writer compares a fitted record with direct encoding and verifies the original bytes.<br>
The reader uses the catalog to fetch each requested record and the program it shares with other scans.

[Paper map](PAPER_MAP.md) · [Reproduction guide](REPRODUCE.md) · [Numerical audit](paper/CHECK_PAPER.md) · [Verification results](paper/VERIFICATION.md)

## Results at a glance

| Question | Result | Paper | Reproduce |
|---|---|---|---|
| Q1 · Storage | DREAM uses **33% less space** than MCAP-Zstd3 across 57 topics. | Fig. 4a | `make fig4` |
| Q1 · De-rendering | The saving reaches **54%** on ten de-rendered topics. | Fig. 4a, Table 5 | `make table5` |
| Q1 · Fitting | DREAM-Max saves **36%** against Best-per-topic. Enabling fitting with codecs and layout fixed also saves **36%**. | Fig. 4a | `make fig4 RAW=1` |
| Q1 · Exactness | **466,215/466,215** public messages reproduced bit for bit. | §6.1, Table 3 | `make check-paper` |
| Q2 · Scan and support | W3 median per-request speedup over MCAP-Zstd3 is **1.68× on HDD** and **2.22× on NVMe**. | Fig. 5a | `make fig5` |
| Q4 · Stability | One program served **6,001 scans** over ten minutes, with zero refits. | Fig. 8, Table 7 | `make q4` |

## Reproduce in three levels

```mermaid
flowchart LR
    A["Level 1 · Rebuild displays"] --> B["Level 2 · Verify receipts"]
    B --> C["Level 3 · Rebuild archives"]
```

Run from the repository root. Levels 1 and 2 work offline with the [host dependencies](REPRODUCE.md#level-1--released-results) or the [Docker image](REPRODUCE.md#docker-environment).

### Level 1 · Released results

![About one minute](docs/img/level-1.svg) Rebuild the paper, figures and tables on a laptop without downloading recordings.

<details>
<summary>Run the paper checks</summary>

```sh
make check-paper
make displays
make paper
```

**Expected output**

```text
PASS typeset measurements, figures and tables
62 label numbers verified against main.aux
```

Open `.build/review/typeset/main.pdf`. The [audit](paper/CHECK_PAPER.md) separates unused macros and cited numbers from measured results.

</details>

### Level 2 · Raw measurement receipts

![Minutes to one hour](docs/img/level-2.svg) Recompute all derived files from sealed measurements on a laptop without sensor data.

<details>
<summary>Verify hashes and regenerate every derived file</summary>

```sh
make displays RAW=1
make check
```

**Expected output**

```text
PASS 575 receipt files and all provenance paths
27 derived files and PAPER_MAP.md reproduced byte for byte
```

`make check-strict` also checks unused definitions and external claims. See the [documented exceptions](paper/CHECK_PAPER.md#macro-and-display-differences).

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

## Paper → command

Each display command uses the released results. Add `RAW=1` to recompute its inputs. The question runners use the [Docker setup](REPRODUCE.md#docker-environment). Times are planning estimates.

| Question or section | Display or task | Command | Time | Needs recordings? |
|---|---|---|---|---|
| Q1 | Storage and bit-exact readback | `make q1` | Hours to days | Yes |
| Q2 | Verify reads and full replay · [timed protocol](REPRODUCE.md#complete-public-sweep) | `make q2` | Hours | Yes |
| Q3 | Generalisation to new sensors | `make q3` | Minutes to hours | Yes |
| Q4 | Drive stability and topic mix | `make q4` | Seconds | No |
| Q5 | Build cost and payback | `make q5` | Minutes to hours | Yes |
| Q6 | Limits across topics and devices | `make q6` | Seconds | No |
| §1 | Figure 1 · Data flow and widths | `make fig1` | Seconds | No |
| §2 | Figure 2 · Sensor patterns | `make fig2` | Seconds | No |
| §3 | Figure 3 · Architecture | `make fig3` | Seconds | No |
| Q1 | Figure 4 · Storage | `make fig4` | Seconds | No |
| Q2 | Figure 5 · Selective reads and replay | `make fig5` | Seconds | No |
| Q2 | Figure 6 · Replay model | `make fig6` | Seconds | No |
| Q3 | Figure 7 · Expansion and exact matches | `make fig7` | Seconds | No |
| Q4 | Figure 8 · Drive stability | `make fig8` | Seconds | No |
| Q5 | Figure 9 · Build cost and payback | `make fig9` | Seconds | No |
| §1 | Table 1 · Acquisition paths | `make table1` | Seconds | No |
| §5 | Table 2 · W1–W4 | `make table2` | Seconds | No |
| §6.1 | Table 3 · Public recordings | `make table3` | Seconds | No |
| §6.1 | Table 4 · Comparisons | `make table4` | Seconds | No |
| Q1 | Table 5 · Topic sizes | `make table5` | Seconds | No |
| Q2 | Table 6 · Read stages | `make table6` | Seconds | No |
| Q3, Q4 | Table 7 · Predictions and outcomes | `make table7` | Seconds | No |

## Paper terms → code

| Paper term | Implementation |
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
| Two clocks | [The catalog](dream/catalog.py#L40-L41) stores recorder time `ts` and sensor time `stamp`. [The RELLIS example](paper/scripts/clock_example.py) shows why they differ. |
| W1, W2 | [W1](dream/workloads.py#L5-L8) reads a topic window. [W2](dream/workloads.py#L9-L11) replays all topics from a recorder time to the end. |
| W3, W4 | [W3](dream/workloads.py#L28-L55) finds the nearest image, calibration and motion data. [W4](dream/workloads.py#L19-L26) selects scan history. Both use [motion support](dream/workloads.py#L57-L72). |

### From paper to code

[Equation (1)](dream/record.py#L45) restores each message. [Equation (2)](dream/equations.py#L2) charges all archive files. [Algorithm 1](dream/build.py#L16) builds and verifies the archive.

The writer [fits on the prefix P](dream/select.py#L208), [scores candidates in Equation (3)](dream/select.py#L116), [checks each record](dream/record.py#L69) and [compares group sizes in Equation (4)](dream/layout.py#L110). A [threshold crossing](dream/layout.py#L141-L162) queues a projection refit. See [search spaces and budget](REPRODUCE.md#search-spaces-and-budget).

[Topic records](dream/catalog.py#L26) give each scan or frame an entry point. The [reader](dream/reader.py#L56) [coalesces reads](dream/read_plan.py#L145) and [overlaps decoding](dream/read_plan.py#L193) as in [Equation (5)](dream/equations.py#L7).

## Repository layout

```text
dream/        Writer, renderer families, catalog, native kernels and reader
baselines/    MCAP-Zstd3, MCAP-Zstd19, MCAP-LZ4 and Best-per-topic
evaluation/   Q1–Q6 runners and correctness checks
results/      Measurements, provenance, checksums and derived tables
paper/        Submitted PDF, pinned sources, generators and audit
data/         Recording manifest, fetcher and selection rules
environment/  Docker recipe, dependencies and hardware settings
tests/        Unit tests and complete-recording verification
```

## Data availability

> [!NOTE]
> [data/fetch.py](data/fetch.py) downloads the ten public recordings and checks the file sizes and SHA-256 hashes in [data/manifest.csv](data/manifest.csv).

> [!NOTE]
> The ten-minute vehicle drive contains 149,942 messages and occupies 91.2 GB. It is too large to bundle. A download service could reveal reviewer identities during single-blind review, so we do not host the drive during review. Upon acceptance we will release it on Google Drive and link it here. Meanwhile, `make q4` recomputes Figure 8, the drive rows of Table 7 and the Q4/Q6 numbers from the [released aggregates and hashes](results/raw/q4/).

## Troubleshooting

- **Docker build** — Allow 10–30 minutes and at least 25 GB for the image. The two-recording check needs another 12 GB of scratch space.
- **Different read times** — Seek costs, CPU speed and storage bandwidth vary by machine. Compare workload patterns. Archive sizes and bit-exact readback should match exactly.
- **`laspy` cast warning** — The NarrowWide DREAM-Max check can emit this warning. It is harmless when the file hashes and ordered byte checks pass. Treat any verification failure as an error.

## Citation

> Yuxin Wang and Weisong Shi. *DREAM: De-Rendering Exact Archives for Autonomous Mobility Sensor Recordings*. VLDB 2027 submission. [Citation metadata](CITATION.cff)
