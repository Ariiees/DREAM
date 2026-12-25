# Q4 · Does the fitted program remain stable?

## Recompute the drive statistics during review

After [Docker setup](../../REPRODUCE.md#docker-environment), run `make q4` offline. It takes seconds and requires no access request. The [runner](run.py) verifies [file hashes](../../results/raw/q4/), topic totals and scan order. It then [computes the statistics](aggregates.py) from recorded byte counts, program hashes and refit flags.

| Output | What to check |
|---|---|
| `summary.json` | 149,942 messages, 6,001 Hesai scans, one program, zero program changes and zero refits. Includes scan medians, the refit threshold and Q6 topic weights and ratios. |
| `fig8-correction.csv` | Correction bytes divided by original bytes for each of 600 recorder seconds. |
| `table7.csv` | The three drive decisions. See [Q3](../q3_sensors/README.md#table-7-predictions) for the two public sensor predictions and decisions. |

## Verify the original recording

To protect reviewer anonymity, we will [release the recording upon acceptance](../../README.md#data-availability). Byte comparisons require all 22 MCAP files and `metadata.yaml`.

Place the [listed files](../../data/manifest.csv) under `$DREAM_DATA/vehicle/`. From the repository root, run

```sh
python3 data/fetch.py vehicle --verify-only
make q4 RECORDING=vehicle
```

The first command verifies file sizes and SHA-256 digests locally. The second rebuilds the archives, compares each restored LiDAR scan with its original serialized bytes and checks program hashes and record sizes. Allow 91.2 GB for the recording, about 100 GB of scratch space and several hours.
