# Correctness · Source identities and stored files

After [setup and download](../../REPRODUCE.md#inspect-a-single-recording), run `make correctness RECORDING=tum-freiburg3-far`. Allow a few minutes and several GB of free space. Omit `RECORDING` to check all ten public recordings.

In the Freiburg3-far example, DREAM and DREAM-Max must each restore all 4,104 messages with identical bytes, timestamps and order (§6.1). Compare the JSON output with the [recorded checks](../../results/raw/correctness/gates/) and [archive hashes](../../results/raw/correctness/writer-references.json).

## Independent checks

The first command checks writer output (W/R). The next two build a RELLIS archive and verify its query anchors (E). Fetch [RELLIS](../../data/rellis/README.md) first.

```sh
image="dream-review:$(git rev-parse --short HEAD)"
docker run --rm --network none --user "$(id -u):$(id -g)" -e TMPDIR=/work \
  -v "$DREAM_DATA:/data:ro" -v "$DREAM_WORK:/work" "$image" python3 -m evaluation.correctness.writer \
  --data /data --work /work --recording tum-freiburg3-far --output /work/writer
make q1 RECORDING=rellis ARCHIVES=/work/anchor-input ARGS="--profiles default"
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$DREAM_WORK:/work" "$image" \
  python3 -m evaluation.correctness.anchors --recording rellis \
  --archive /work/anchor-input/rellis/DREAM --output /work/anchors.json
```

[The Q2 audit](../q2_reads/) checks each reader independently of timing.
