# Reproduce the DREAM experiments

Run from the repository root on Linux. Use [Python](#host-setup) to check the released results or [Docker](#docker-environment) to rebuild archives.

## Host setup

For Levels 1 and 2, install GNU Make, Python 3.10 and its `venv` module. Then set up the [pinned NumPy version](environment/requirements.txt#L2).

```sh
python3.10 -m venv "$HOME/.venvs/dream-review"
. "$HOME/.venvs/dream-review/bin/activate"
python -m pip install numpy==1.26.4
```

Setup needs internet access or a cached wheel. In each new shell, repeat the activation line.

## Level 1 · Released results

Run `make summary` to read the released results. This takes seconds on a laptop. The [summary](results/derived/measurements.json) and [series](results/derived/series.json) contain the machine-readable values.

## Level 2 · Raw measurement receipts

Allow a few minutes on two CPU cores with 4 GB RAM and 1 GB free disk space. No recordings or TeX installation are required.

```sh
sha256sum --quiet -c results/receipts.sha256
make check
```

The [checker](results/analysis/check.py) verifies 575 inputs and compares regenerated [results](results/derived/) and [plot data](results/plot-data/) byte for byte. A mismatch stops the check. Copies go to `.build/review/results/`. Set `DREAM_OUTPUT` to a fresh directory under `.build/` or outside the checkout to keep runs separate.

`make check-paper` is an alias for the same data checks. It does not read the manuscript.

### Numerical troubleshooting

If a receipt hash fails, check the original input. If only `least-squares.csv`, `residuals.csv` and `measurements.json` differ, run `python3 -c 'import numpy; print(numpy.__version__)'`. NumPy 1.21.5 changed the last digits of the regression results enough to fail the byte comparison.

Retry with the [pinned environment](#host-setup) or run `make PAPER_DOCKER=1 check` after [building the image](#docker-environment). If a difference remains, compare the generated files with [the release](results/derived/).

### The vehicle drive during review

To protect reviewer anonymity, we will release the [vehicle recording](data/vehicle/README.md) upon acceptance. The statistics are available now without an access request.

After [Docker setup](#docker-environment), run `make q4`. It verifies [per-topic counts](results/raw/q4/drive.csv) and [6,001 ordered scan records](results/raw/q4/scans.csv.gz). Look under `$DREAM_WORK/q4/` for the [summary, correction series and Table 7 rows](evaluation/q4_vehicle/README.md). The summary also contains the Q6 drive weights and storage ratios.

Rebuilding the drive archives and comparing each recovered message with the original requires all 22 MCAP files and `metadata.yaml`. See the [release plan](README.md#data-availability).

## Docker environment

Use Docker for Q1–Q6 and the smoke tests. You can also run Levels 1 and 2 with `make PAPER_DOCKER=1 summary` and `make PAPER_DOCKER=1 check`. Docker writes these outputs under `$DREAM_WORK/reproduction`.

```sh
export DREAM_DATA="$HOME/.cache/dream/data"
export DREAM_WORK="$HOME/.cache/dream/work"
mkdir -p "$DREAM_DATA" "$DREAM_WORK"
git rev-parse HEAD
make image
make test
```

Allow 10–30 minutes and at least 25 GB. Rebuild the image after switching commits. The [Dockerfile](environment/Dockerfile) pins the ROS and TeX bases and checks installed packages against [system.lock](environment/system.lock). If a mirror has changed, inspect the package differences.

[bin/review](bin/review) runs offline with read-only inputs at `/data` and writable outputs at `/work`. Fetch recordings on the host. For help with a runner, try `make q2 ARGS=--help`.

## Level 3 · Public recordings

See [hardware and CPU settings](environment/hardware.md) for the reference machine. With the same encoding choices, compare archive sizes and exact readback. Read times depend on the CPU and storage devices.

| Question | After setup | Time and resources |
|---|---|---|
| [Q1 · Storage](evaluation/q1_size/) | `make q1` or `make q1 ARGS="--search --refit"` | Hours with recorded choices, a day or more with search. Allow 58.62 GB for inputs and 200 GB for scratch. |
| [Q2 · Reads](evaluation/q2_reads/) | `make q2` verifies. [Measure on two devices](#complete-public-sweep). | About four hours of reads plus setup and tracing. Four physical cores and 145 GB free per device. |
| [Q3 · New sensors](evaluation/q3_sensors/) | `make q3` | Minutes to hours per input. Add 6.12 GB for three separate inputs. |
| [Q4 · Drive](evaluation/q4_vehicle/) | `make q4` | Seconds, one core, under 100 MB. Uses the released measurements. |
| [Q5 · Build cost](evaluation/q5_cost/) | `DREAM_CPUS=17 make q5` | Minutes to hours for ten topics from six recordings. One quiet core. |
| [Q6 · Limits](evaluation/q6_boundaries/) | `make q6` | Seconds, under 10 MB. Uses Q1 and Q2 results. Run Q4 for the vehicle mix. |

Estimates exclude downloads and the Docker build. You can reuse scratch space between runs.

### Inspect a single recording

After [Docker setup](#docker-environment), fetch the 227 MB Freiburg3-far bag and run the smoke test.

```sh
python3 data/fetch.py tum-freiburg3-far
python3 data/fetch.py tum-freiburg3-far --verify-only
make smoke
```

Expect 1,831,391 archive bytes, 15 verified messages and W1–W4 counts of 3, 12, 3 and 3. To check all 4,104 messages, allow 12 GB of scratch and about 10–40 minutes.

```sh
export ARCHIVES=/work/archives JOBS=6
make q1 RECORDING=tum-freiburg3-far
make q2 RECORDING=tum-freiburg3-far ARGS=--verify
unset ARCHIVES JOBS
```

Compare the [ordered source digest](results/VERIFICATION.md#complete-recordings-on-nvme) and archive sizes.

| Profile | Expected bytes |
|---|---:|
| DREAM | 272,865,842 |
| DREAM-Max | 131,608,653 |
| DREAM-Max with fitting disabled | 141,414,629 |
| Best-per-topic | 140,391,981 |
| MCAP-Zstd3 | 324,118,842 |
| MCAP-Zstd19 | 259,759,115 |
| MCAP-LZ4 | 493,089,437 |

Q1 uses the recorded choices. `JOBS` controls concurrent builders. Set `ARCHIVES` to a fresh path to keep the archives for Q2. Otherwise Q1 removes its scratch archives and Q2 builds its own inputs.

Q2 checks 12 files and verifies the first message, all 459 depth messages and the whole recording. The [registered W1–W4 requests](evaluation/q2_reads/registration.md) use five other recordings. Each command prints its output directory. To name one, set `OUT=/work/example` to an unused path. Read `provenance.json` there for the command, commit, host, hashes and timestamps.

### Check two complete recordings

```sh
for name in tum-freiburg3-far narrowwide; do
  python3 data/fetch.py "$name"
  python3 data/fetch.py "$name" --verify-only
done
make review-smoke
```

Allow 2.4 GB for the bags, 12 GB of NVMe scratch and about 15–30 minutes. [The test](tests/review_smoke.py) checks DREAM, DREAM-Max and MCAP-Zstd3 against file hashes, topic sizes and ordered source digests. It also runs the first three W1 and W3 requests on NarrowWide. See [expected output and timings](results/VERIFICATION.md). The test keeps inventories and removes temporary archives.

### Other questions and diagnostics

Fetch each additional recording once. `make q5` and `make all-public` include timed measurements. Use a quiet host.

```sh
make correctness RECORDING=tum-freiburg3-far
python3 data/fetch.py hesai
make q3 RECORDING=hesai
DREAM_CPUS=17 make q5 RECORDING=tum-freiburg3-far
make q4
make q6 RECORDING=tum-freiburg3-far
make q6
```

CPU 17 was the reference efficiency core. Substitute an allowed core on your host. See [correctness](evaluation/correctness/) for archive and query checks, [Q1](evaluation/q1_size/) for the storage breakdown and [findings](evaluation/findings/) for §2.

### Manual downloads

If a publisher limits downloads or times out, retry later or use an exact local copy. Create the recording's folder under [`DREAM_DATA`](#docker-environment). Follow the linked instructions to select the correct file.

| Recording | File to place under `$DREAM_DATA` | Verify from the repository root |
|---|---|---|
| [GEODE](data/geode/README.md) | `geode/Offroad7_beta.bag` | `python3 data/fetch.py geode --verify-only` |
| [CMHT](data/cmht/README.md) | `cmht/to_downtown_hamilton_sub1_0.db3` | `python3 data/fetch.py cmht --verify-only` |
| [CED](data/ced/README.md) | `ced/calib_fluorescent.bag` | `python3 data/fetch.py ced --verify-only` |

Verification checks the selected file against the [manifest](data/manifest.csv) by byte count and SHA-256. For ZIP and TAR downloads, verify the extracted member. Once it passes, rerun the loop below. Until then, [Levels 1 and 2](#host-setup) work without the recordings.

### Complete public sweep

The loop fetches the ten public recordings and the separate test inputs, reusing verified files. It skips the vehicle recording. For quotas or timeouts, see [manual downloads](#manual-downloads).

Allow 48–96 hours on [comparable hardware](environment/hardware.md), including about 34 CPU-hours for search. Reserve 64 GB RAM, 67 GB for extracted inputs, space for downloads and 200 GB for scratch. Each device needs at least 145 GB free for the four readers (129,137,417,500 bytes) and working space.

```sh
python3 - <<'PY'
import os
from pathlib import Path
from data.fetch import fetch, manifest
for name, item in manifest().items():
    if item["role"] != "vehicle":
        fetch(name, Path(os.environ["DREAM_DATA"]))
PY
```

**Use a dedicated HDD and NVMe drive.** Replace both example paths with empty directories on the mounted devices. Keep the inputs, Docker image, logs and work directory elsewhere. Leave the SMT siblings idle and avoid other CPU or disk activity. Check the mounts and free space before creating the purge file.

```sh
export DREAM_HDD=/path/to/dedicated-hdd/dream
export DREAM_NVME=/path/to/dedicated-nvme/dream
export DREAM_CPUS=0,2,4,6
findmnt -T "$DREAM_HDD"
findmnt -T "$DREAM_NVME"
df -B1 "$DREAM_HDD" "$DREAM_NVME" "$DREAM_WORK"
lscpu -e=CPU,CORE,SOCKET
dd if=/dev/urandom of="$DREAM_HDD/purge.bin" bs=1M count=384 oflag=excl conv=fsync
```

The file is separate from all archive extents. Each HDD trial reads the first 192 MiB using aligned `O_DIRECT`. The [cache routine](environment/residency.py) requests per-file eviction with `POSIX_FADV_DONTNEED`. The [block runner](evaluation/q2_reads/block.py) checks zero resident pages with `mincore` before purging. NVMe uses eviction alone. The resident pass checks every page and requires zero physical reads. No global cache flush is needed.

Choose **one** of the two paths below. The [full sweep](environment/public.sh) runs the public experiments, including Q2, and calculates Q6 from local results. It runs Q5 on the first allowed core. For comparison with CPU 17, use the separate Q5 command above. Run Q4 separately for the vehicle statistics.

```sh
DREAM_DEDICATED=yes make all-public
```

To run only Q2 instead, use these commands with the same dedicated devices. Each output name must be unused. A verified placement can be reused without running the two prepare commands again.

```sh
make q2 ARCHIVES=/hdd ARGS=--prepare
make q2 ARCHIVES=/nvme ARGS=--prepare
make q2 DEVICE=HDD ARCHIVES=/hdd ARGS=--measure OUT=/work/reads/HDD
make q2 DEVICE=NVMe ARCHIVES=/nvme ARGS=--measure OUT=/work/reads/NVMe
make q2 ARCHIVES=/nvme ARGS=--verify OUT=/work/reads/sha
make q2 ARCHIVES=/nvme ARGS=--trace OUT=/work/reads/trace
docker run --rm --network none --read-only --user "$(id -u):$(id -g)" \
  -e TMPDIR=/work -v "$DREAM_WORK:/work" "dream-review:$(git rev-parse --short HEAD)" \
  python3 results/analysis/public_reads.py /work/reads
make q6 ARGS="--replays /work/reads/derived/replay.csv"
```

The harness stops if the 192 MiB purge fails the pilot. Keep every attempt and check for interference. See the [Q2 guide](evaluation/q2_reads/README.md#reading-the-results) for paired speedups, repeatability and timing definitions.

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
