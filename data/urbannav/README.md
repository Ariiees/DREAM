# UrbanNav-HK-Tunnel

Spinning LiDARs, stereo colour, navigation. Used in §2, correctness and Q1–Q3, Q5 and Q6.

Selected topics

- /imu/data
- /left/lslidar_point_cloud
- /novatel_data/inspvax
- /right/velodyne_points
- /time_reference
- /velodyne_points
- /zed2/camera/left/camera_info
- /zed2/camera/left/image_raw
- /zed2/camera/right/camera_info
- /zed2/camera/right/image_raw

Select the whole recording in source order.

See the [publisher](https://github.com/IPNL-POLYU/UrbanNavDataset#license) for the terms recorded as “MIT (dataset and repository)”. The [urbannav entry](../manifest.csv) lists every download and SHA-256. Run `python3 data/fetch.py urbannav` with `DREAM_DATA` set to an external directory. Add `--verify-only` to check a local copy.
