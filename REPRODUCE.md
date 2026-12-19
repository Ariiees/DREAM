# Reproduce the DREAM evaluation

Run commands at the repository root on Linux x86-64. The first two levels are offline. Read [the paper](paper/DREAM.pdf), [the map](PAPER_MAP.md) or the [verification log](paper/VERIFICATION.md) without installing anything. They do not fetch recordings or start timed trials.

| Level | Inputs and command | Time and hardware estimates |
|---|---|---|
| 1 · Figures and tables | Released derived results and drawing sources, `make displays` | About 1–3 minutes, two CPU cores, 4 GB RAM, 1 GB scratch. No sensor data. |
| 2 · Derived results | Sealed raw measurements, `make check-paper` and `make check` | Allow minutes to an hour, two CPU cores, 8 GB RAM, 1 GB scratch. No special devices. |
| 3 · Full public rerun | [Public recordings](data/manifest.csv), `make all-public` after setup below | Budget 48–96 hours plus downloads. Four performance cores, one efficiency core for comparable build measurements, 64 GB RAM, 67 GB inputs, ≥200 GB scratch and ≥145 GB free on each dedicated HDD and NVMe device. |

### The vehicle drive during review

The ten-minute drive contains 149,942 messages (91.2 GB), too much data to bundle with the repository. We do not host it during single-blind review because a download service could reveal reviewer identities. Upon acceptance we will release it on Google Drive and link it from this repository.

Run `make q4` after the Docker setup below. [The reducer](evaluation/q4_vehicle/aggregates.py) uses [per-scan aggregates and hashes](results/raw/q4/) to regenerate 600 recorder seconds, the scan medians, the refit test, the drive rows of Table 7 and the Q6 weights and ratios. It checks the [correction series](results/derived/fig8-correction.csv) and [table decisions](results/derived/table7.csv) and writes both under the run directory alongside `summary.json`. The default `make q4` also renders Figure 8 from the receipts. Use `make table7 RAW=1` for the full table, including the separate Hesai and Livox tests. Checking the serialized messages independently requires the original drive.

## Level 1 · Released results

Use Python 3.10 or later, NumPy, Pillow, GNU Make, Bash, Poppler (`pdftotext`, `pdftoppm`, `pdfinfo`), latexmk, BibTeX and TeX Live with pdfLaTeX, TikZ, standalone, libertine and newtxmath. The Docker setup below supplies these dependencies. For host tools the default output directory is `.build/review`. Run each command separately.

~~~sh
make check-paper
make displays
for i in 1 2 3 4 5 6 7 8 9; do make "fig$i"; done
for i in 1 2 3 4 5 6 7; do make "table$i"; done
make paper
~~~

`make fig1` through `make fig9` write standalone PDFs under `figures/`. Figure 1 has two panels. `make table1` through `make table7` write insertable TeX under `tables/`. Levels 1 and 2 use the same table layout, conceptual diagrams and measurement adapters. The [map](PAPER_MAP.md) identifies author-defined cells. Figures 4 and 7 use the pinned generator and measured coordinates. The [report](paper/CHECK_PAPER.md) lists all drawing and rounding checks. The article build always uses the pinned figures.

`make paper` writes `typeset/main.pdf`, checks references and citations and verifies the 62 LaTeX labels in `main.aux` against [the counters](paper/numbering.json). The source compiled to 13 pages on the reference build. Page breaks can vary by TeX installation.

A passing run prints `PASS typeset measurements, figures and tables`. The first command reads the sealed receipts and checks every literal and macro. The display targets use released derived tables by default. The two loops demonstrate individual commands, so omit them if `make displays` has already produced everything you need. See [the map](PAPER_MAP.md) for the inputs to each output. The author manifest defines the snapshot. Additional files in the repository outside that list are excluded from the map.

## Level 2 · Raw measurement receipts

~~~sh
make displays RAW=1
make check
make check-strict  # expected to exit nonzero on the documented paper differences
~~~

`make check-paper` verifies the [snapshot hashes](paper/author.sha256), sealed receipt inventories, measured targets and published design. It then recomputes the ledgers and every display, writes `CHECK_PAPER.md`, `PAPER_MAP.md` and `results/derived/` under the output directory, and reports all discrepancies. `make paper-values` has the same inputs. The tracked [report](paper/CHECK_PAPER.md) and [numerical ledgers](results/derived/) are a reference run. `make check` additionally compares the map and derived files byte for byte. The comparison covers all 27 derived files, including the regression output. If a local BLAS implementation changes the last digits, use the supplied image to compare in a common environment. `make check-strict` also fails on disagreements or untraceable claims in the article. The measured values in the typeset paper match. The strict audit exits with status 2 because it also checks unused inputs and citation-only quantities. See [the three unused macro bodies and external references](paper/CHECK_PAPER.md).

Add `RAW=1` to any display target to regenerate inputs from receipts first. The [result notes](results/README.md) explain which attempts enter the estimates. For one inventory, run `(cd results/raw/q2 && sha256sum -c checksums.sha256)`.

The receipt directories follow the paper. [Q4](results/raw/q4/) holds the drive data and [Q5](results/raw/q5/) holds the build costs. The [command index](results/provenance.csv) maps the sealed measurement records to the current runners. Their embedded command strings identify how the authors first recorded them. Run `sha256sum -c results/receipts.sha256` from the root to verify every path, including the six per-directory manifests.

### Updating the snapshot in a separate review branch

For maintainers only, `python3 -B paper/scripts/snapshot.py "$PAPER_ROOT"` takes an input-only path to the author project. It preserves unlisted files, refreshes the [manifest](paper/author.sha256) and marks imported copies read-only. Git does not preserve a read-only permission bit. The hash check protects a fresh checkout. Only paths on the manifest participate in this snapshot. Use `paper/source/fig/raw/data/` for the measurement inputs.

Compile with `make paper`. When the manifest changes, the label check asks for a refresh after compilation. Inspect the resulting counters and run `python3 -B paper/scripts/numbering.py .build/review/typeset/main.aux --write`. Review the literal locations in `paper/scripts/claims.py` and display adapters in `paper/scripts/displays.py` if a section or figure changed. Run `make paper check-paper` again. Compare the outputs before copying the regenerated map, report and ledgers to their release locations. No reviewer target updates tracked files. After reviewing a changed manuscript, refresh the [paper PDF](paper/DREAM.pdf) and Figure 3 preview from the verified build.

~~~sh
cp .build/review/typeset/main.pdf paper/DREAM.pdf
pdftoppm -r 288 -singlefile -png paper/source/figures/fig3-architecture.pdf docs/img/architecture
~~~

## Docker environment

Levels 1 and 2 can also run inside the image. Add `PAPER_DOCKER=1` to their Make commands, for example `make PAPER_DOCKER=1 displays`. Outputs then live under `$DREAM_WORK/reproduction`. Use this environment for the question runners and full public rerun.


```sh
export DREAM_DATA="$HOME/.cache/dream/data"
export DREAM_WORK="$HOME/.cache/dream/work"
mkdir -p "$DREAM_DATA" "$DREAM_WORK"
git rev-parse HEAD
make image
make test
```

The build streams the tracked commit into Docker. Rebuild after changing commits. The image records the commit and includes the native modules, ROS 2, MCAP, plotting dependencies and TeX Live. Allow 25 GB or more for Docker and 10–30 minutes for the first build. The ROS and TeX bases are selected by digest. [Python versions](environment/requirements.txt) and the [system package lock](environment/system.lock) document the environment. The build checks every installed system package against the lock. If the package mirror has moved, inspect the printed diff before interpreting a result.

[The wrapper](bin/review) runs the image targets in an offline container with a read-only root, inputs at `/data` and outputs at `/work`. Only the explicit host fetch step below downloads recordings. The tests exercise the dependency boundary, map coverage, round trips, selective access, typed codecs and generated sensor fixtures. For direct CLI help run `make q2 ARGS=--help` or substitute any other question.

## Level 3 · Public recordings

The reference workstation has an Intel Core i7-13700F, 64 GB RAM, a WD Blue HDD over 5 Gbit/s USB and a WD SN810 NVMe drive. [Hardware and affinity](environment/hardware.md) give the measured settings. Archive sizes, checksums and bit-exact readback should reproduce exactly with the released choices and dependencies. Read times depend on the CPU and storage devices. Compare the patterns across workloads and devices rather than expecting the same milliseconds.

| Question | Entry point after setup | Time to budget | Storage and CPU |
|---|---|---|---|
| Q1 · Storage | `make q1`, or `make q1 ARGS="--search --refit"` for discovery | Hours with recorded choices, a day or more with search | 58.62 GB source, 200 GB scratch budget. Builds DREAM, DREAM-Max, fitting disabled, MCAP-Zstd3, MCAP-Zstd19, MCAP-LZ4 and Best-per-topic. Verifies bytes and identities. |
| Q2 · Reads | `make q2` checks readback. Use the [device commands below](#complete-public-sweep) to measure. | About four hours for the recorded blocks plus hours to build, verify and trace | Four physical cores. 145 GB free per device and separate work space. W1–W4, startup, topic and full replay use DREAM and the three MCAP files. |
| Q3 · New sensors | `make q3`, or restrict with `RECORDING=hesai` or `RECORDING=livox` | Minutes to hours per input | 6.12 GB of path tests in addition to the shared public inputs. Allow room for one DREAM-Max archive in the 200 GB scratch budget. |
| Q4 · Drive | `make q4` | Seconds | Released receipts only, one core and less than 100 MB of work space |
| Q5 · Cost and payback | `DREAM_CPUS=17 make q5` | Minutes to hours for the ten-second prefixes | One quiet core, shared public inputs and at least 12 GB scratch for the small case. Reserve the full scratch budget for the sweep. |
| Q6 · Limits | `make q6` and the Q4 drive mix | Seconds | Less than 10 MB scratch for Q6. Reuse Q1 charges and Q2 replay rows. |

These estimates exclude downloads and image construction. The scratch budgets overlap when the steps run in sequence.

### Check two complete recordings

~~~sh
for name in tum-freiburg3-far narrowwide; do
  python3 data/fetch.py "$name"
  python3 data/fetch.py "$name" --verify-only
done
make review-smoke
~~~

See the [completed checks](paper/VERIFICATION.md) for expected bytes and ordered digests. Place `DREAM_WORK` on NVMe. Allow 2.4 GB for the two bags, 12 GB for work files and roughly 15–30 minutes after building the image. The [verification](tests/review_smoke.py) builds DREAM, DREAM-Max and MCAP-Zstd3 one at a time, compares every file and topic charge and reopens the archives for complete, ordered SHA-256 verification. Only NarrowWide has registered W1 and W3 anchors in this pair. The verification takes the first three of each in design order for each archive. Wall times include hashing and have no cold-cache controls. Output inventories remain in `DREAM_WORK`, while the temporary archives are removed automatically.

### Inspect a single recording

The first two commands below use the public TUM recording. The [manifest](data/manifest.csv) gives the publisher, licence, object names, member selection, selected topics, byte lengths and SHA-256 values. The fetcher verifies the selected files, including members extracted from downloads. Existing files are verified in place. When a publisher requires manual access, put the named file in `$DREAM_DATA/<id>/` and use `--verify-only`.

```sh
python3 data/fetch.py tum-freiburg3-far
python3 data/fetch.py tum-freiburg3-far --verify-only
make smoke
export ARCHIVES=/work/archives JOBS=6
make q1 RECORDING=tum-freiburg3-far
make q2 RECORDING=tum-freiburg3-far ARGS=--verify
unset ARCHIVES JOBS
```

Allow 227 MB of data, 12 GB of scratch and about 10–40 minutes on a multicore workstation. The smoke test builds a 1,831,391-byte archive from 15 messages. It checks W1–W4 counts of 3, 12, 3 and 3. The full recording has 4,104 messages, with ordered SHA-256 `f93e18c661b271080b71d194b4409792446fbd88b9f8350196c41413ea8d5ff4`.

| Profile | Expected bytes |
|---|---:|
| DREAM | 272,865,842 |
| DREAM-Max | 131,608,653 |
| DREAM-Max with fitting disabled | 141,414,629 |
| Best-per-topic | 140,391,981 |
| MCAP-Zstd3 | 324,118,842 |
| MCAP-Zstd19 | 259,759,115 |
| MCAP-LZ4 | 493,089,437 |

Q1 re-encodes the recorded choices, including the winning verified codec, and compares the per-topic byte charges. `ARGS="--search --refit"` also discovers the programs and prices all candidates. `JOBS` controls independent archive builders. Choose a fresh `ARCHIVES` path for each retained build. Without it Q1 discards its scratch archives and the untimed Q2 check builds its own inputs.

Q2 verifies the 12 reader files against the placement hashes. Each reader must deliver the first message, all 4,104 messages and all 459 depth messages with the expected identities. The full W1–W4 anchor set belongs to the five matched recordings. The smoke queries use their own small fixture. Sizes, serialized messages, digests and full-recording decisions must match exactly. Each command prints its output directory. `OUT=/work/example` names a fresh directory explicitly. The command, commit, host, input hashes and start and end times are in `provenance.json`.

### Other questions and diagnostics

Fetch each additional recording once. The two build-cost commands in this guide, `make q5` and `make all-public`, include timed work. Run them only when reproducing those measurements on an appropriate host.

```sh
make correctness RECORDING=tum-freiburg3-far
python3 data/fetch.py hesai
make q3 RECORDING=hesai
DREAM_CPUS=17 make q5 RECORDING=tum-freiburg3-far
make q4
make q6 RECORDING=tum-freiburg3-far
make q6
```

CPU 17 is the recorded single efficiency core. Substitute a permitted physical core on another host. Q4 verifies the published totals and 6,001 scan records without access to private messages. Q6 uses published Q1 and Q2 rows by default. The [correctness](evaluation/correctness/), [Q1](evaluation/q1_size/) and [findings](evaluation/findings/) guides give the separate writer, anchor, complement and acquisition checks.

### Complete public sweep

[The manifest](data/manifest.csv) lists each publisher URL, archive member, selected filename, byte count and SHA-256. [The fetcher](data/fetch.py) verifies each selected file, including files already present. The loop below fetches all ten public recordings plus the separate inputs for Q3 and the acquisition evidence. It skips the drive.

Budget 48–96 hours for all builders, discovery, checks, trace and reads on a comparable workstation. This is a capacity estimate. The search charge alone is about 34 CPU-hours. The accepted storage and resident blocks took about four hours on the [measurement host](environment/hardware.md). Reserve 64 GB of RAM, 67 GB of unpacked public inputs including path tests and acquisition evidence, extra space for downloads, 200 GB or more of separate scratch and at least 145 GB free on **each** device. The four reader placements occupy 129,137,417,500 bytes per device. Reuse verified inputs when possible.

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

**Use two dedicated, already mounted devices.** The next example assumes the variables point to separate, empty directories on an HDD and an NVMe drive. Set them to real paths before proceeding. Store the source data, Docker image, logs and work directory on other devices. Check mount identity and available bytes before creating the purge file. Avoid unrelated CPU or I/O work and keep the SMT siblings free.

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

For the complete sweep, run the following command once. The wrapper binds the two selected directories at `/hdd` and `/nvme`. The [public driver](environment/public.sh) uses the supplied affinity, so its single-core build runs on the first allowed core. For a CPU 17 comparison, run the separate Q5 command above. The driver runs the public questions and the auxiliary checks, stages both devices, executes the registered orders, verifies SHA-256 and traces syscalls, joins the two devices and audits, and computes Q6 from the local Q1 and replay outputs. Private Q4 remains a receipt check.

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
  python3 paper/scripts/public_reads.py /work/reads
make q6 ARGS="--replays /work/reads/derived/replay.csv"
```

The measurement harness uses the recorded 192 MiB setting and stops on a failed pilot. Keep all attempts and investigate interference before using results. The [Q2 protocol](evaluation/q2_reads/) specifies the counts, separate 10% repeat and paired statistics. Compare the access patterns, the direction and range of per-request ratios, and the fit of the extent, physical-byte and CPU model. Wall times, agreement spreads, CPU charges and the regression coefficients depend on hardware. No uniform tolerance in milliseconds applies.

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
