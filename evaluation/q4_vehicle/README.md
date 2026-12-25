# Q4 · Does the fitted program remain stable?

## Recompute the drive statistics during review

After [Docker setup](../../REPRODUCE.md#docker-environment), run `make q4`. This takes seconds and works offline without the raw recording or a request to the authors. We have deferred distribution of the [vehicle recording](../../data/vehicle/README.md) until acceptance to protect reviewer anonymity.

The [runner](run.py) checks the [measurement files](../../results/raw/q4/) against their SHA-256 inventory and checks per-topic totals and scan order. The [reducer](aggregates.py) uses the recorded byte counts, program hashes and refit flags to compute the drive statistics.

| Output | What to check |
|---|---|
| `summary.json` | 149,942 messages, 6,001 Hesai scans, one program, zero program changes and zero refits. Includes scan medians, the refit threshold and Q6 topic weights and ratios. |
| `fig8-correction.csv` | Correction bytes divided by original bytes for each of 600 recorder seconds. |
| `table7.csv` | The three drive decisions. Use `make check` for the two additional public sensor results. |

## Verify the original recording

Independent byte-for-byte verification requires the 22 MCAP files and `metadata.yaml`. Upon acceptance, we will release them on Google Drive and post the direct download link and verification instructions in the [repository README](../../README.md#data-availability).

If you have the complete recording, place the files under `$DREAM_DATA/vehicle/` as listed in the [manifest](../../data/manifest.csv). Run these commands from the repository root after Docker setup.

```sh
python3 data/fetch.py vehicle --verify-only
make q4 RECORDING=vehicle
```

The first command verifies file sizes and SHA-256 digests locally. The second rebuilds the archives, compares each restored LiDAR scan with its original serialized bytes and checks program hashes and record sizes. Allow 91.2 GB for the recording, about 100 GB of scratch space and several hours.
