# Our vehicle recording

We recorded 149,942 messages across eight topics during a ten-minute drive in our autonomous vehicle. The topics cover a Hesai LiDAR, two Basler cameras, GNSS fixes, IMU data and steering reports.

To protect reviewer anonymity, we are deferring distribution of the 91.2 GB recording until acceptance. Run [`make q4`](../../evaluation/q4_vehicle/README.md) offline to verify the released statistics. Independent byte comparisons require the original recording.

The [manifest](../manifest.csv) lists all 22 MCAP files and `metadata.yaml` with sizes and SHA-256 digests. The [fetcher](../fetch.py) can verify local copies. See the [README](../../README.md#data-availability) for the Google Drive release plan.

## Selected topics

- /camera101/pylon_ros2_camera_node/camera_info
- /camera101/pylon_ros2_camera_node/image_raw
- /camera102/pylon_ros2_camera_node/camera_info
- /camera102/pylon_ros2_camera_node/image_raw
- /novatel/oem7/fix
- /lidar_points
- /vehicle/steering_report
- /novatel/oem7/imu/data
