#!/bin/sh
# Called only by the explicit full-public target.
set -eu
test "${DREAM_DEDICATED:-}" = yes && test -s /hdd/purge.bin && test -d /nvme || {
    echo "Read REPRODUCE.md and supply dedicated devices before requesting measurements." >&2
    exit 2
}
unset RECORDING DEVICE ARGS OUT ARCHIVES
root=$(mktemp -d "$DREAM_WORK/public-XXXXXXXX")
echo "Public evaluation under $root"
make test smoke
make q1 ARGS="--search --refit" OUT="$root/q1"
make correctness OUT="$root/correctness"
make findings OUT="$root/findings"
make q3 OUT="$root/q3"
make q5 OUT="$root/q5"
make q2 ARCHIVES=/hdd ARGS=--prepare OUT="$root/stage-hdd"
make q2 ARCHIVES=/nvme ARGS=--prepare OUT="$root/stage-nvme"
make q2 DEVICE=HDD ARCHIVES=/hdd ARGS=--measure OUT="$root/HDD"
make q2 DEVICE=NVMe ARCHIVES=/nvme ARGS=--measure OUT="$root/NVMe"
make q2 ARCHIVES=/nvme ARGS=--verify OUT="$root/sha"
make q2 ARCHIVES=/nvme ARGS=--trace OUT="$root/trace"
python3 -B results/analysis/public_reads.py "$root"
make q6 OUT="$root/q6" ARGS="--topics $root/q1/topics.csv --replays $root/derived/replay.csv"
