# Measurement host

The [machine summary](../results/raw/q2/host.json) and [block inventory](../results/raw/q2/timed-inventory.json) record the host and accepted attempts. The Intel Core i7-13700F host ran Ubuntu 22.04 with kernel 6.8.0-149, 64 GB of RAM and the powersave governor.

| Use | Configuration |
|---|---|
| Storage-backed and resident reads | CPUs 0, 2, 4, 6 on four distinct P-cores. SMT siblings 1, 3, 5, 7 idle. Four DREAM workers. |
| Build CPU (§6.4) | CPU 17, a single efficiency core |
| HDD | WDC WD10SPZX-00Z10T0, firmware 0214, XFS, USB 5 Gbit/s |
| NVMe | WDC PC SN810, firmware 61912524, 512 GB, ext4 |
| Reader software | MCAP 1.3.1, chunk CRC validation enabled, identical source selection for each reader |

Use dedicated filesystems and keep Docker, workspace, logs and other writes off the measured devices. Choose one logical CPU per physical core and keep the sibling idle. Confirm the host remains quiet throughout, including between primaries and agreement repeats. The runner records host state and checks NVMe write counters. Review the [registration and device amendment](../evaluation/q2_reads/registration.md) and [preparation steps](../REPRODUCE.md) before timing.

CPU identifiers refer to the measured machine. The correctness and paper checks run without those devices or processor IDs. The system package lock describes the reviewer image. The hardware and kernel above describe the measurements.
