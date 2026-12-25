# GEODE

Ouster OS1-64. Used in §2, correctness, Q1–Q3 and Q6. [Q5](../../evaluation/q5_cost/README.md) uses it for both build time and payback.

Run `python3 data/fetch.py geode` from the repository root. [Files and checksums](../manifest.csv)

[Publisher](https://thisparticle.github.io/geode/) · The recording page does not specify a licence.

## Selected topics (whole recording, source order)

- /ouster/points
- /ouster/range_image
- /ouster/reflec_image
- /ouster/imu
- /left_camera/image/compressed
- /right_camera/image/compressed
- /imu/data

## If Google Drive reports a quota limit

The [GEODE download page](https://thisparticle.github.io/geode/) lists the Offroad7 sequences. Choose the **beta** ROS bag. A quota error can arrive as a short HTML page even when the HTTP status is 200. Wait for access to resume or use an existing copy of `Offroad7_beta.bag` (6,797,209,168 bytes). See [placement and verification](../../REPRODUCE.md#manual-downloads).
