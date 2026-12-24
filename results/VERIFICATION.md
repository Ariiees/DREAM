# Recording verification

The offline Docker smoke test built and reopened two complete recordings with DREAM, DREAM-Max and MCAP-Zstd3. All six runs matched their reference file hashes, per-topic charges and original message order. The times below are observations from 18 December 2026 for planning a rerun.

## Complete recordings on NVMe

Run `make review-smoke` after fetching [the two recordings](../REPRODUCE.md#check-two-complete-recordings). The build used the recorded choices and native code in offline Docker. Each archive was reopened for a separate ordered replay. All 4,104 Freiburg3-far and 108,745 NarrowWide messages per configuration matched their source identities and SHA-256 hashes. No position changed order.

Topic sizes use decimal MB. Difference below is relative to that displayed one-decimal number. The exact topic and recording differences from [Q1 topic charges](../results/raw/q1/topics.csv) and [Q1 totals](../results/raw/q1/default.csv) are zero bytes throughout. Each time covers `build_all`, including the source digest pass, encoding and verification. It excludes the initial inventory, additional full replay and selective checks. These times are for planning only.

| Recording | Topic | Configuration | Rounded MB | Rebuilt MB | Difference | Recording bytes | Bit-exact | Wall s |
|---|---|---|---:|---:|---:|---:|---|---:|
| Freiburg3-far | `/camera/depth/image` | DREAM | 17.0 | 16.956004 | -0.2588% | 272,865,842 | Yes | 202.517 |
| Freiburg3-far | `/camera/depth/image` | DREAM-Max | 7.2 | 7.175256 | -0.3437% | 131,608,653 | Yes | 342.727 |
| Freiburg3-far | `/camera/depth/image` | MCAP-Zstd3 | 31.7 | 31.700880 | +0.0028% | 324,118,842 | Yes | 33.437 |
| NarrowWide | `/velodyne_points` | DREAM | 564.2 | 564.177392 | -0.0040% | 996,119,056 | Yes | 27.884 |
| NarrowWide | `/velodyne_points` | DREAM-Max | 535.2 | 535.192695 | -0.0014% | 967,134,359 | Yes | 136.094 |
| NarrowWide | `/velodyne_points` | MCAP-Zstd3 | 1,224.2 | 1,224.248257 | +0.0039% | 1,642,898,660 | Yes | 17.195 |

The largest difference from a rounded topic size was 0.3437%, below 0.5%. The LAZ dependency issued an invalid-cast warning during the NarrowWide DREAM-Max build. The checks compared the final serialized bytes including repairs, all archive file hashes, the shared charges and the ordered stream digest. None differed.

| Recording | Ordered source SHA-256 |
|---|---|
| Freiburg3-far | `f93e18c661b271080b71d194b4409792446fbd88b9f8350196c41413ea8d5ff4` |
| NarrowWide | `4d01500063bf7182d27634d5481e1f061a71f9255d320af9557f91c0aa17d812` |

## Functional requests

The [registered design](../results/raw/q2/design/units.json.gz) contains W1 and W3 for NarrowWide. Freiburg3-far has first-message, depth and whole-recording requests only. The first three registered W1 anchors returned 150, 900 and 49 messages. The first three W3 anchors returned seven each. All 18 checks matched the recorded membership and SHA-256. Times below include hashing, without cache controls or device isolation, and do not enter the benchmark results.

| Configuration | W1/0 ms | W1/1 ms | W1/2 ms | W3/7 ms | W3/8 ms | W3/9 ms |
|---|---:|---:|---:|---:|---:|---:|
| DREAM | 13.22 | 59.33 | 27.58 | 4.43 | 3.94 | 4.57 |
| DREAM-Max | 11.06 | 87.75 | 106.08 | 16.67 | 12.52 | 13.27 |
| MCAP-Zstd3 | 15.58 | 44.34 | 56.63 | 17.74 | 16.12 | 17.62 |
