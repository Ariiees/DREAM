# CMHT

LiDAR, RGB, thermal, GNSS, IMU, radar. Used in §2, correctness and Q1–Q3, Q5 and Q6.

Selected topics

- /Cam_Image
- /Gps
- /IR_Image
- /Imu
- /PCL
- /Radar

Select the whole recording in source order.

See the [publisher](https://macdrive.mcmaster.ca/d/2d54f23bc41f48bd9a2d/files/?p=%2Fdrive_night_rain_2_bag.zip&dl=1) for the terms recorded as “Publisher terms; inspect release before reuse”. The [cmht entry](../manifest.csv) lists every download and SHA-256. Run `python3 data/fetch.py cmht` with `DREAM_DATA` set to an external directory. Add `--verify-only` to check a local copy.
