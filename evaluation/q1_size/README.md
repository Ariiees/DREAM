# Q1 · How many bytes does each archive use?

Section 6.2, Figure 4 and Table 5 use the complete public recordings. [The harness](run.py) rebuilds default and Max, direct-only Max, Best-per-topic and three native MCAP controls. The [writer](../../baselines/mcap/writer.py) flushes each topic and recorder-second and uses a 4 MiB chunk target. The official writer can close a chunk after crossing the target. Every profile must restore the selected source wires.

```sh
make q1 RECORDING=tum-freiburg3-far ARCHIVES=/work/archives JOBS=6
```

Allow 12 GB scratch and about 10–30 minutes for the 227 MB example. The ten full inputs use 58.62 GB. Allow a day or more for a complete search. The default path re-encodes and verifies the recorded choices. `ARGS="--search --refit"` also prices all candidates and rediscovers programs. The outputs include physical bytes, per-topic charges and ordered identities in JSON and CSV. Compare with [topics](../../results/raw/q1/topics.csv), [component charges](../../results/raw/q1/components.csv) and [controls](../../results/raw/q1/controls/).

For the complement decomposition, use the retained default archive. The [additional calculation](../../results/analysis/complement.py) separates framing, catalog and coder charges.

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$DREAM_WORK:/work" \
  "dream-review:$(git rev-parse --short HEAD)" python3 -m results.analysis.complement \
  --archive /work/archives/tum-freiburg3-far/DREAM --case Freiburg3-far --output /work/complement.json
```

See [input setup](../../REPRODUCE.md).
