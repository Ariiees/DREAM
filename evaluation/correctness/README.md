# Correctness · Source identities and stored files

Section 6.1 checks the complete selected wires, clocks, source order and archive hashes. Run `make correctness RECORDING=tum-freiburg3-far` on the verified input. The 227 MB example takes a few minutes and requires several GB of scratch. Omitting the recording runs the ten public cases. Both profiles must reproduce all 4,104 messages in the example. The JSON outputs identify differing files. Compare the [gate receipts](../../results/raw/correctness/gates/) and [writer reference hashes](../../results/raw/correctness/writer-references.json).

For independent W/R file checks and E anchor verification, use the same offline image after [preparing the inputs](../../REPRODUCE.md). The anchor command uses a complete RELLIS archive retained by Q1.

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
