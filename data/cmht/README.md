# CMHT

LiDAR, RGB, thermal, GNSS, IMU, radar. Used in §2, correctness, Q1–Q3 and Q6. [Q5](../../evaluation/q5_cost/README.md) uses its [whole-recording costs](../../results/raw/q5/whole-build.csv) for payback only.

Run `python3 data/fetch.py cmht` from the repository root. [Files and checksums](../manifest.csv)

[Publisher](https://macdrive.mcmaster.ca/d/2d54f23bc41f48bd9a2d/) · Check the release terms before reuse.

## Selected topics (whole recording, source order)

- /Cam_Image
- /Gps
- /IR_Image
- /Imu
- /PCL
- /Radar

## If MacDrive times out

Retry later or follow the [dataset publication](https://pmc.ncbi.nlm.nih.gov/articles/PMC12175244/) to the publisher's files. From `drive_night_rain_2_bag.zip`, extract `to_downtown_hamilton_sub1_0.db3` (3,335,245,824 bytes). See [placement and verification](../../REPRODUCE.md#manual-downloads).
