#!/bin/bash
# Offline entry point for both host tools and the read-only review image.
set -euo pipefail
# Retain the selected Python environment when TeX gets its private home.
python_bin=$(command -v python3)
export PYTHONUSERBASE="$("$python_bin" -B -m site --user-base)"
export PATH="/opt/texlive/bin:/usr/bin:$PATH"
out=$(realpath -m "$DREAM_OUTPUT")
case "$out/" in
    "$PWD/.build/"*) ;;
    "$PWD/"*) echo 'Choose an output directory under .build or outside the checkout.' >&2; exit 2 ;;
esac
mkdir -p "$out"/{tmp,cache,home}
export DREAM_OUTPUT="$out" HOME="$out/home" TMPDIR="$out/tmp" XDG_CACHE_HOME="$out/cache"
export TEXMFVAR="$out/texmf-var" TEXMFCONFIG="$out/texmf-config" MPLCONFIGDIR="$out/matplotlib"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD"
if [[ $1 = paper ]]; then
    "$python_bin" -B paper/scripts/snapshot.py
    sh environment/paper.sh
    "$python_bin" -B paper/scripts/numbering.py "$out/typeset/main.aux"
else
    "$python_bin" -B paper/scripts/check.py "$@"
fi
