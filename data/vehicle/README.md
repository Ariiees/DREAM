# Our drive

Hesai, Basler cameras, GNSS, IMU, steering. Used in §6.3, Q4 and Figure 8.

Selected topics

- /camera101/pylon_ros2_camera_node/camera_info
- /camera101/pylon_ros2_camera_node/image_raw
- /camera102/pylon_ros2_camera_node/camera_info
- /camera102/pylon_ros2_camera_node/image_raw
- /novatel/oem7/fix
- /lidar_points
- /vehicle/steering_report
- /novatel/oem7/imu/data

The [review policy](../../REPRODUCE.md#the-vehicle-drive-during-review) explains why we provide aggregates now and plan to publish the recording on Google Drive upon acceptance. The [measured drive and scan receipts](../../results/raw/q4/) suffice to regenerate Figure 8 and the published sizes. The manifest lists SHA-256 for 22 shards and the metadata file. A local replay requires authorized access to all of them. The fetcher makes no network requests for this recording.
