#!/bin/sh
set -eu
export PATH=/opt/texlive/bin:$PATH
out="$DREAM_OUTPUT/typeset"
mkdir -p "$out"
cd paper/source
latexmk -pdf -g -interaction=nonstopmode -halt-on-error -outdir="$out" main.tex > "$out/build.log" 2>&1 || {
    tail -50 "$out/build.log"
    exit 1
}
pdfinfo "$out/main.pdf" | grep -E 'Pages:|Page size:|File size:'
test "$(pdfinfo "$out/main.pdf" | awk '/^Pages:/ {print $2}')" = 13
if grep -Ei 'undefined (references|citations)|((reference|citation).*undefined)|multiply defined' "$out/main.log"; then exit 1; fi
echo "No undefined references or citations in $out/main.pdf"
