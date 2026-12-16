# DREAM

DREAM is a lossless archive for robot recordings. When a sensor stores rendered values, DREAM tries to recover a compact measurement state and a program that renders those values again. It stores the remaining differences so that a reader can recover each original serialized message, including its metadata and order. Direct encodings bound the cost when the fitted model offers little savings.

Start with the [paper](paper/source/main.tex), the [paper map](PAPER_MAP.md) or the [reproduction guide](REPRODUCE.md). Each row in the map connects a printed number, table or figure to the raw files, calculation and evaluation command. The [result inventory](results/README.md) distinguishes the primary observations, agreement repeats and excluded attempts.

## Choose a reproduction level

| Level | Command after building the image | Host and resources | Planning time |
|---|---|---|---|
| 1 · Audit the paper | `make check` and `make paper` | Linux x86-64, Docker, 2 cores, 8 GB RAM. No recordings. Allow 25 GB of image and build space and 1 GB of work space. | A few minutes after the image build |
| 2 · Rebuild one recording | `make q1 RECORDING=tum-freiburg3-far` and `make q2 RECORDING=tum-freiburg3-far` | Four physical cores, 16 GB RAM, 227 MB input, 12 GB scratch for the example | About 10–40 minutes, depending on core count and retained archives |
| 3 · Reproduce the public evaluation | `make all-public` with dedicated devices | Four performance cores, 64 GB RAM, 67 GB input, at least 200 GB workspace, 145 GB free on each of two dedicated devices | Budget 48–96 hours including search, builds, verification and reads |

These are planning estimates. A first image build can take 10–30 minutes or longer on a slow connection. The recording needed for the vehicle study is private. Level 1 and `make q5` use the released drive and scan receipts.

```sh
make image
make test
make check
make paper
```

The image includes the exact Git snapshot, native code and typesetting tools. Each subsequent Make command runs without network access. The [guide](REPRODUCE.md) covers the real-data smoke test and explains the distinction between reproducing the files and checking the claims in the prose.

## System and evaluation

| Paper | Implementation |
|---|---|
| §3 · Representation and exactness | [Programs](dream/program.py), [correction](dream/correction.py), [certification](dream/certify.py) and [verification](dream/verify.py) |
| §4 · Writer | [Build](dream/build.py), [selection](dream/select.py), [families](dream/families/), [coders](dream/coders.py), [guards](dream/guards.py) |
| §5 · Storage and reads | [Layout](dream/layout.py), [catalog](dream/catalog.py), [workloads](dream/workloads.py), [read plan](dream/read_plan.py), [reader](dream/reader.py), [native kernels](dream/native/) |
| §6 · Controls | [MCAP](baselines/mcap/) and [Best-per-topic](baselines/best_per_topic/) |
| §6 · Questions | [Q1](evaluation/q1_size/), [Q2](evaluation/q2_reads/), [Q3](evaluation/q3_sensors/), [Q4](evaluation/q4_cost/), [Q5](evaluation/q5_vehicle/), [Q6](evaluation/q6_boundaries/) |
| §2 and §6.1 | [Acquisition evidence](evaluation/findings/) and [correctness](evaluation/correctness/) |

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
