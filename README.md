# DREAM

DREAM is a lossless archive for robot recordings. When a sensor stores rendered values, DREAM tries to recover a compact measurement state and a program that renders those values again. It stores the remaining differences so that a reader can recover each original serialized message, including its metadata and order. Direct encodings bound the cost when the fitted model offers little savings.

Start with the [paper](paper/source/main.tex), the [paper map](PAPER_MAP.md) or the [reproduction guide](REPRODUCE.md). The [verification report](paper/VERIFICATION.md) gives the host and Docker checks and the six archive comparisons. Each row in the map connects a printed number, table or figure to the raw files, calculation and evaluation command. The [result inventory](results/README.md) distinguishes the primary observations, agreement repeats and excluded attempts.

## Three reproduction levels

| Level | What to run | What you need |
|---|---|---|
| 1 · Released results | `make check-paper`, `make displays` and `make paper`. Select a single display with `make fig4` or `make table5`. | A laptop with the [paper dependencies](REPRODUCE.md#level-1--released-results), a few minutes and no recordings |
| 2 · Raw measurement receipts | `make displays RAW=1` and `make check` rebuild and compare every derived file byte for byte. | A few minutes to an hour, no recordings |
| 3 · Public recordings | [Fetch and verify the inputs](REPRODUCE.md#complete-public-sweep), then run `make q1`, `make q2`, `make q3`, `make q5` and `make q6` with the documented device settings. `make review-smoke` checks two complete recordings. | Hours to days on a workstation with HDD and NVMe |

The ten-minute vehicle drive has 149,942 messages and occupies 91.2 GB. It is too large to bundle. A download service could reveal reviewer identities during single-blind review, so we will host it on Google Drive and link it here upon acceptance. Until then, `make q4` recomputes the drive rows of Table 7, Figure 8 data and the Q4/Q6 quantities from the [released aggregates and hashes](results/raw/q5/).

## From paper to code

Use the [paper map](PAPER_MAP.md) to look up a caption, section line or macro. [The audit](paper/CHECK_PAPER.md) lists the disagreements and the quantities the released data cannot establish. The [snapshot](paper/source/main.tex) has nine figures and seven tables. For example, `make fig6` draws replay, `make fig7` draws expansion and `make table6` expands the read stages.

| Paper element | Implementation |
|---|---|
| §3.1, Equation (1), restore | [record.rebuild](dream/record.py#L45) reconstructs the message. [restore](dream/restore.py#L2) shows the prefix, XOR and suffix operation. |
| §3.1, Equation (2), objective | [equations.archive_bytes](dream/equations.py#L2) counts archive files. [verify](dream/verify.py#L13) checks identity, source order and serialized bytes. |
| §§4.1–4.2, renderer families | [binding](dream/binding.py#L13) locates fields. [fit.candidates](dream/fit.py#L5) and [select.builtin_families](dream/select.py#L57) enumerate [renderers](dream/families/). |
| Fitting interval P | [parameters](dream/parameters.py#L3) sets the duration and CPU budget. [select.sample](dream/select.py#L208) takes the prefix. |
| §4.3, Equation (3), selection | [select.certified_price and select.select](dream/select.py#L116) price a shared program and the cheaper verified encoding on each sample. |
| §4.4, per record | [record.certified](dream/record.py#L69) and [certify.choose](dream/certify.py#L10) compare complete records and verify digests. |
| §4.4, per group and Equation (4), bound | [layout.materialize](dream/layout.py#L41) compares a topic’s records in each recorder second. [guards.direct_wins](dream/guards.py#L5) includes new headers. |
| Refit test | [select.discover](dream/select.py#L222) sets the threshold. [layout](dream/layout.py#L140) calls [guards.needs_refit](dream/guards.py#L9) and queues a crossing for the next projection scan. |
| Algorithm 1 | [build.build](dream/build.py#L16) selects, writes, reopens and verifies the archive. |
| §5.1, topic files and records | [catalog.Store.record](dream/catalog.py#L26) writes sections and offsets. [layout](dream/layout.py) groups small messages into chunks. |
| §5.2, two-clock catalog | [catalog.Store](dream/catalog.py#L9) stores recorder time and sensor time. [workloads.resolve](dream/workloads.py#L4) selects W1–W4 and their support. |
| §§5.3–5.4, Equation (5), read | [reader.Reader](dream/reader.py#L56) uses [read_plan.blocks and Pipeline](dream/read_plan.py#L145) to coalesce reads and overlap decoding. [equations.read_time](dream/equations.py#L7) models sustained replay. |

## Reproduce the paper

From a clean clone, follow [REPRODUCE.md](REPRODUCE.md) for the host dependencies or the Docker image. These commands need no recording.

~~~sh
make displays       # released derived inputs → figures and TeX tables
make check-paper    # sealed receipts → calculations and a discrepancy report
make check          # also compare the calculations and map with the release
make paper          # typeset the snapshot and verify its cross-references
~~~

Host outputs go to `.build/review/`. For the image, run `make image`, `make test` and `make PAPER_DOCKER=1 check-paper`. See [reproduction levels and resources](REPRODUCE.md) for the complete public run. The private vehicle recording is excluded. `make q4` checks its released aggregates and hashes.

| Paper question | Runner | Receipts |
|---|---|---|
| Q1 · Storage | [make q1](evaluation/q1_size/) | [q1](results/raw/q1/) |
| Q2 · Reads | [make q2](evaluation/q2_reads/) | [q2](results/raw/q2/) |
| Q3 · Generalisation to new sensors | [make q3](evaluation/q3_sensors/) | [q3](results/raw/q3/) |
| Q4 · Stability on the real drive | [make q4](evaluation/q5_vehicle/) | [q5](results/raw/q5/) |
| Q5 · Build cost and payback | [make q5](evaluation/q4_cost/) | [q4](results/raw/q4/) |
| Q6 · Limits | [make q6](evaluation/q6_boundaries/) | [storage](results/raw/q1/), [reads](results/raw/q2/), [drive mix](results/raw/q5/) |

See [MCAP](baselines/mcap/), [Best-per-topic](baselines/best_per_topic/), [acquisition evidence](evaluation/findings/) and [correctness](evaluation/correctness/).


## Search spaces and budget

| Choice | Candidates and limits | Source |
|---|---|---|
| Fit | First two recorder seconds. 600 CPU seconds per stream. | [parameters.py](dream/parameters.py#L3-L11), [select.py](dream/select.py#L208-L244) |
| Order | Transpose, packed chroma, projection, grid, shared, reprojection, image pair, image geometry, range geometry, image state, fixed-point colour. | [select.py](dream/select.py#L57-L83) |
| Binding | Valid field extents and types, at least two shortest periods, more than eight varying samples and 16 valid triples. Integer axes require score ≤ 0.5. Range agreement must exceed 99% within max(0.51, scale × 0.0001). Clock signs use a 97% cutoff. | [binding.py](dream/binding.py#L13-L125) |
| Beams | Periods 8, 16, 32, 40, 64, 80, 128. Range steps 1, 2, 4, 5, 10, 20 mm. Azimuth ticks 0.01, 0.005, 0.001 degrees or continuous. Fit angles and ring offsets from the sample. | [beams.py](dream/families/beams.py#L10-L136) |
| Projection | Float32 or float64 distance, trig and products, degrees or radians, direct or angle addition. Origin variants also admit table trig on a grid and test differencing. | [beams.py](dream/families/beams.py#L121-L148), [projection.py](dream/families/projection.py#L88-L167) |
| Colour | Red/blue weights (0.299, 0.114) or (0.2126, 0.0722), full and limited ranges. Horizontal factor 2, vertical 1 or 2, all phases. Point, centred or cosited interpolation. Integer lattice search, shifts 6–16 and half-up, floor, half-even or add-then-shift rounding. | [coefficients.py](dream/families/coefficients.py#L10-L82), [candidate scoring](dream/families/coefficients.py#L99-L158) |
| Depth | Up to 65,536 dictionary entries, 8- or 16-bit low planes for split lookup, integer origin/step, repeated and constant lanes. | [depth_lookup.py](dream/families/depth_lookup.py#L177-L215) |
| Refit | The prefix sets max(5%, twice correction bytes divided by raw bytes). The crossing flag starts unset. A second above the threshold queues a refit if the preceding flag was clear. Only stored projection mode consumes the queue. | [parameters.py](dream/parameters.py#L6-L7), [select.py](dream/select.py#L222-L244), [layout.py](dream/layout.py#L140-L169) |

See the [data manifest](data/manifest.csv), [host description](environment/hardware.md), [dependency notices](environment/third-party.md), [license](LICENSE) and [citation](CITATION.cff).
