# CED

Color-DAVIS346. Table 3 lists this Bayer image recording as a separate acquisition-path test. The [Q3 runner](../../evaluation/q3_sensors/README.md) processes it and excludes its two image rows from the expansion score.

Run `python3 data/fetch.py ced` from the repository root. [Files and checksums](../manifest.csv)

[Publisher](https://rpg.ifi.uzh.ch/CED.html) · CC BY-NC-SA 3.0

## Selected topics (whole recording, source order)

- /dvs/events
- /dvs/image_raw
- /dvs/image_color

## If the publisher times out

Retry the [CED calibration download](https://rpg.ifi.uzh.ch/datasets/CED/CED_calibration.zip) later or use a local copy of `CED_calibration.zip`. Extract `calib_fluorescent.bag` (149,317,594 bytes). See [placement and verification](../../REPRODUCE.md#manual-downloads).
