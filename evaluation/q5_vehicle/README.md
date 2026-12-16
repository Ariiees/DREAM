# Q5 · Does the fitted program remain stable?

Section 6.6 and Figure 8 report one 600-second drive. The [vehicle recording](../../data/vehicle/README.md) is private. Run `make q5` in seconds with no recording. The [receipt check](run.py) verifies the sealed inputs, per-topic totals, order of the scan series, number of refits and medians. It writes a summary and provenance under the work root. Expect 149,942 messages, 6,001 Hesai scans and zero refits. [Scan records](../../results/raw/q5/scans.csv.gz) feed both panels of Figure 8.

Only a holder of the original 22 shards can run `make q5 RECORDING=vehicle`. That path requires 91.21 GB of source data, about 100 GB scratch and several hours. It compares each reopened scan with the wire and verifies the program and record sizes. The released material supports the plotted series and arithmetic. Independent source-to-wire verification of the private drive requires access to the recording. See [the guide](../../REPRODUCE.md).
