# Q1 · How many bytes does each archive use?

For Figure 4 and Table 5 (§6.2), [the runner](run.py) rebuilds DREAM, DREAM-Max, DREAM-Max without fitting, Best-per-topic, MCAP-Zstd3, MCAP-Zstd19 and MCAP-LZ4. Each must restore every selected message byte for byte.

The [MCAP writer](../../baselines/mcap/writer.py) starts a new chunk at each topic or recorder-second boundary. The 4 MiB target can be exceeded by the last message in a chunk.

After [setup and download](../../REPRODUCE.md#inspect-a-single-recording), try one recording.

```sh
make q1 RECORDING=tum-freiburg3-far ARCHIVES=/work/archives JOBS=6
```

This example uses the recorded choices and takes about 10–30 minutes with 12 GB of scratch space. Compare the JSON and CSV outputs with the [topic sizes](../../results/raw/q1/topics.csv), [component sizes](../../results/raw/q1/components.csv) and [controls](../../results/raw/q1/controls/).

Omit `RECORDING` to process all ten recordings (58.62 GB). Add `ARGS="--search --refit"` to fit programs and compare all candidates. A full search can take a day or more.

To [separate framing, catalog and coding costs](../../results/analysis/complement.py) for the remaining topics, reuse the DREAM archive from the example.

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$DREAM_WORK:/work" \
  "dream-review:$(git rev-parse --short HEAD)" python3 -m results.analysis.complement \
  --archive /work/archives/tum-freiburg3-far/DREAM --case Freiburg3-far --output /work/complement.json
```
