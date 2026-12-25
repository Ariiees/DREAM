# Our vehicle recording

We recorded 149,942 messages across eight topics during a ten-minute drive in our autonomous vehicle. The topics cover a Hesai LiDAR, two Basler cameras, GNSS fixes, IMU data and steering reports.

The 91.2 GB recording requires separate hosting. We are deferring distribution until acceptance to avoid access requests that could identify reviewers to us. The [released measurements](../../results/raw/q4/) support [offline verification](../../REPRODUCE.md#the-vehicle-drive-during-review) of the drive statistics with `make q4`. Independent byte comparisons require the original messages.

Upon acceptance, we will publish all 22 MCAP files and `metadata.yaml` on Google Drive and add a direct download link and SHA-256 verification instructions to the [repository README](../../README.md#data-availability). The [manifest](../manifest.csv) already lists the size and digest of each file. The [fetcher](../fetch.py) only verifies local files for this recording during review.

## Selected topics

- /camera101/pylon_ros2_camera_node/camera_info
- /camera101/pylon_ros2_camera_node/image_raw
- /camera102/pylon_ros2_camera_node/camera_info
- /camera102/pylon_ros2_camera_node/image_raw
- /novatel/oem7/fix
- /lidar_points
- /vehicle/steering_report
- /novatel/oem7/imu/data
