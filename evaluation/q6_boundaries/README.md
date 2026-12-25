# Q6 · Where do the savings and replay advantages end?

Section 6.4 uses the [topic charges](../../results/raw/q1/topics.csv) and [paired replays](../../results/derived/replay.csv). Run `make q6` for the complete set or `make q6 RECORDING=rellis DEVICE=HDD` for a subset. Expect a few seconds and less than 10 MB of workspace. No recordings or device measurements are required. For the vehicle mix, run [`make q4`](../q4_vehicle/README.md).

[The runner](run.py) checks that the byte-weighted sum equals the full archive ratio and verifies the replay charges against Q1 for all four readers. Its summary JSON contains whole-recording ratios, group weights and measured replay comparisons. `ARGS="--topics /work/q1-run/topics.csv --replays /work/reads/derived/replay.csv"` selects a locally regenerated pair of files. The [public sweep](../../REPRODUCE.md#complete-public-sweep) supplies those paths automatically.
