# Q5 · What does a verified build cost?

## Figure 9a · Build time

`make q5` measures the first ten seconds of each of the ten de-rendered topics. The [six inputs](config.yaml) are RELLIS, GEODE, NarrowWide, UrbanNav, CitrusFarm and Freiburg3-far.

After [input setup](../../REPRODUCE.md#docker-environment), use `DREAM_CPUS=17 make q5 RECORDING=tum-freiburg3-far` on a quiet host. Replace 17 with an available core on your host. The reference machine used an efficiency core. Reserve 12 GB for this example and minutes to hours for the six recordings.

[The runner](run.py) keeps the codec and program family fixed, [refits parameters](estimate.py) and verifies each build. Times are CPU seconds per recorded second. The output CSV and JSON contain fitting, extraction, coding, assembly and verification costs. Message counts, original byte counts and the winning codec must match the [recorded intervals](../../results/raw/q5/topics.csv). CPU time depends on hardware.

## Figure 9b · Payback

The [payback calculation](../../results/analysis/measurements.py#L167-L194) uses [whole builds](../../results/raw/q5/whole-build.csv) from **all ten** public recordings, including CMHT, EuRoC, Minimal-circles and OpenLORIS. Those four have no eligible topic in Figure 9a. The [price inputs](../../results/raw/q5/prices.json) describe the scenario in §6.4.

Run `make check` with the [pinned environment](../../REPRODUCE.md#host-setup) to regenerate the [retention curve](../../results/plot-data/fig9-model.csv). The Q5 runner reports the released payback model alongside your local interval timings.
