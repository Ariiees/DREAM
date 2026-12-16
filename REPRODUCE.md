# Reproduce the DREAM evaluation

Use Linux x86-64, Docker Engine, Git, Make, Bash and Python 3.10 or later. Run the commands from the root of a clean clone. Keep input and output directories outside that clone. The commands below use a cache directory under the current account.

```sh
export DREAM_DATA="$HOME/.cache/dream/data"
export DREAM_WORK="$HOME/.cache/dream/work"
mkdir -p "$DREAM_DATA" "$DREAM_WORK"
git rev-parse HEAD
make image
make test
```

The build streams the tracked commit into Docker. Rebuild after changing commits. The image records the commit and includes the native modules, ROS 2, MCAP, plotting dependencies and TeX Live. Allow 25 GB or more for Docker and 10–30 minutes for the first build. The ROS and TeX bases are selected by digest. [Python versions](environment/requirements.txt) and the [system package lock](environment/system.lock) document the environment. The build checks every installed system package against the lock. If the package mirror has moved, inspect the printed diff before interpreting a result.

[The wrapper](bin/review) runs each target in an offline container with a read-only root, inputs at `/data` and outputs at `/work`. Only the explicit host fetch step below downloads recordings. The tests exercise the dependency boundary, map coverage, round trips, selective access, typed codecs and generated sensor fixtures. For direct CLI help run `make q2 ARGS=--help` or substitute any other question.

## Level 1 · Check the published results

Allow a few minutes, two cores, 8 GB of RAM and 1 GB of work space. No recording or measurement device is required.

```sh
make paper-values
make check
make paper
```

1. `paper-values` rebuilds the read statistics, plot series, tables, literal audit, map, ten TeX files and six figures under `$DREAM_WORK/reproduction`. The article source remains read-only. [The map](PAPER_MAP.md) gives the individual input, script, function and command for each element.
2. `check` includes `paper-values`. It checks the 13 integrated source hashes, each question's inventory, trial coverage, callback and order consistency, all derived CSV and JSON files and the TeX bytes. It compares plot coordinates and both 144 dpi PNG renders of each figure. Expect zero reproduction differences. PDF metadata can vary.
3. The checker also prints each disagreement between the paper and the calculations. The [literal audit](results/derived/literals.csv) contains unrounded values and rounding rules. The integrated copy has five discrepancies. The NVMe agreement bound of 4% rounds correctly but the maximum exceeds the bound. The HDD whole-recording LZ4 rate rounds to 3.0 instead of the printed 2.9. Three Table 6 Zstd19 cells use two rounding steps. The byte comparison reproduces that typesetting, while the literal audit rounds the original rates directly. `make check-strict` also fails on these text discrepancies. Any change to the audit itself fails `make check`.
4. `paper` typesets the pinned source into `$DREAM_WORK/reproduction/typeset/main.pdf`. Expect 13 pages and zero unresolved references or citations. See `main.log` and `build.log` alongside it.

For an individual integrity check, run `(cd results/raw/q2 && sha256sum -c checksums.sha256)`. The [result notes](results/README.md) explain which attempts enter the estimates.

## Level 2 · Rebuild a recording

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
| DREAM default | 272,865,842 |
| DREAM Max | 131,608,653 |
| Direct-only Max | 141,414,629 |
| Best-per-topic | 140,391,981 |
| MCAP-Zstd3 | 324,118,842 |
| MCAP-Zstd19 | 259,759,115 |
| MCAP-LZ4 | 493,089,437 |

Q1 re-encodes the recorded choices, including the winning verified codec, and compares the per-topic byte charges. `ARGS="--search --refit"` also discovers the programs and prices all candidates. `JOBS` controls independent archive builders. Choose a fresh `ARCHIVES` path for each retained build. Without it Q1 discards its scratch archives and the untimed Q2 check builds its own inputs.

Q2 verifies the 12 reader files against the placement hashes. Each reader must deliver the first message, all 4,104 messages and all 459 depth messages with the expected identities. The full W1–W4 anchor set belongs to the five matched recordings. The smoke queries use their own small fixture. Sizes, serialized messages, digests and full-recording decisions must match exactly. Each command prints its output directory. `OUT=/work/example` names a fresh directory explicitly. The command, commit, host, input hashes and start and end times are in `provenance.json`.

### Other questions and diagnostics

Fetch each additional recording once. The two build-cost commands in this guide, `make q4` and `make all-public`, include timed work. Run them only when reproducing those measurements on an appropriate host.

```sh
make correctness RECORDING=tum-freiburg3-far
python3 data/fetch.py hesai
make q3 RECORDING=hesai
DREAM_CPUS=17 make q4 RECORDING=tum-freiburg3-far
make q5
make q6 RECORDING=tum-freiburg3-far
make q6
```

CPU 17 is the recorded single efficiency core. Substitute a permitted physical core on another host. Q5 verifies the published totals and 6,001 scan records without access to private messages. Q6 uses published Q1 and Q2 rows by default. The [correctness](evaluation/correctness/), [Q1](evaluation/q1_size/) and [findings](evaluation/findings/) guides give the separate writer, anchor, complement and acquisition checks.

## Level 3 · Complete public sweep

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

For the complete sweep, run the following command once. The wrapper binds the two selected directories at `/hdd` and `/nvme`. The [public driver](environment/public.sh) uses the supplied affinity, so its single-core build runs on the first allowed core. For a CPU 17 comparison, run the separate Q4 command above. The driver runs the public questions and the auxiliary checks, stages both devices, executes the registered orders, verifies SHA-256 and traces syscalls, joins the two devices and audits, and computes Q6 from the local Q1 and replay outputs. Private Q5 remains a receipt check.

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
