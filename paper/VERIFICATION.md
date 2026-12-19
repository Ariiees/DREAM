# Verification on 18 December 2026

## Clean-clone checks

Two independent local clones of `paper-alignment` at `c3c9131c3fbe8e89073db32e36128a346f97fb0c` ran the [reproduction commands](../REPRODUCE.md). The Docker run used the installed review image with the clean checkout mounted over its source directory, no network, a read-only root and separately compiled native modules. The host used its own TeX and Python installations. No new paper measurements were taken.

| Environment | Level 1 | Level 2 | `make check-strict` |
|---|---|---|---|
| Host | Pass, 23 s | Pass, 19 s | Exit 2, unused definitions and cited numbers |
| Offline Docker | Pass, 27 s | Pass, 21 s | Exit 2, unused definitions and cited numbers |

Level 1 ran `make check-paper`, `make displays`, all nine individual figure and seven table commands, and `make paper`. Both 13-page builds verified 62 LaTeX labels and had no undefined references or citations. Level 2 ran `make displays RAW=1`, `make fig4 RAW=1`, `make fig7 RAW=1`, `make table6 RAW=1` and `make check`. Both reproduced all 27 derived files and the paper map byte for byte. Docker also passed `make test`, `make q4`, `make q6`, `make q5 ARGS=--help` and the Q5 cost summary from receipts. The drive reduction returned 6,001 scans, one program, zero program changes and zero refits. Its 600-row correction series matched the Figure 8 CSV byte for byte. The three drive rows matched Table 7.

The 76 author files matched the snapshot. Comparing the 575 original receipt files against the contents of commit `f455079` confirmed identical bytes for every file, including the twelve that changed paths. The command strings in the sealed provenance records and two Figure 8 source annotations preserve the numbering at collection time. The command index and paper map use Q4 for drive stability and Q5 for cost.

A local Markdown render and link check covered nine documents, 200 local destinations including 64 anchors and ten images. It checked the three expandable command sections, the Mermaid code block and both data notes. GitHub's live renderer was not used.

**All 422 measured literals and all displayed values matched.** Both PDFs show 18.0 ms for W1 NVMe MCAP-Zstd3 First in Table 6. [The paper audit](CHECK_PAPER.md) explains the strict exit. Two unused `ToFirstMS` definitions have a different time origin, one unused topic table has three double-rounded cells and three numbers rely on external citations.

The ten PDF number sequences, seven expanded tables and seven plot CSVs matched in both environments. At 144 dpi the host showed 3,107 changed pixels in Figure 3, and Docker showed 104 in Figure 7 and 81 in Figure 8. These small differences occur in labels rendered by different TeX installations. The Figure 7 plot marks agree. The host matched both Figure 4 and Figure 7 pixel for pixel.

## Complete recordings on NVMe

Run `make review-smoke` after fetching [the two recordings](../REPRODUCE.md#check-two-complete-recordings). The build used the recorded choices and native code in offline Docker. The verification ran from a separate local copy while the paper and documentation were being prepared. The writer, readers, baseline code, archive builder, delivery functions and smoke test matched the checked commit byte for byte. Each archive was reopened for a separate ordered replay. All 4,104 Freiburg3-far and 108,745 NarrowWide messages per configuration matched their source identities and SHA-256 hashes. No position changed order.

Table 5 uses decimal MB. Difference below is relative to that displayed one-decimal number. The exact topic and recording differences from [Q1 topic charges](../results/raw/q1/topics.csv) and [Q1 totals](../results/raw/q1/default.csv) are zero bytes throughout. Each time covers `build_all`, including the source digest pass, encoding and verification. It excludes the initial inventory, additional full replay and selective checks. These times are for planning only.

| Recording | Topic | Configuration | Table 5 MB | Rebuilt MB | Difference | Recording bytes | Bit-exact | Wall s |
|---|---|---|---:|---:|---:|---:|---|---:|
| Freiburg3-far | `/camera/depth/image` | DREAM | 17.0 | 16.956004 | -0.2588% | 272,865,842 | Yes | 202.517 |
| Freiburg3-far | `/camera/depth/image` | DREAM-Max | 7.2 | 7.175256 | -0.3437% | 131,608,653 | Yes | 342.727 |
| Freiburg3-far | `/camera/depth/image` | MCAP-Zstd3 | 31.7 | 31.700880 | +0.0028% | 324,118,842 | Yes | 33.437 |
| NarrowWide | `/velodyne_points` | DREAM | 564.2 | 564.177392 | -0.0040% | 996,119,056 | Yes | 27.884 |
| NarrowWide | `/velodyne_points` | DREAM-Max | 535.2 | 535.192695 | -0.0014% | 967,134,359 | Yes | 136.094 |
| NarrowWide | `/velodyne_points` | MCAP-Zstd3 | 1,224.2 | 1,224.248257 | +0.0039% | 1,642,898,660 | Yes | 17.195 |

The largest difference from a rounded Table 5 value was 0.3437%, below 0.5%. The LAZ dependency issued an invalid-cast warning during the NarrowWide DREAM-Max build. The checks compared the final serialized bytes including repairs, all archive file hashes, the shared charges and the ordered stream digest. None differed.

| Recording | Ordered source SHA-256 |
|---|---|
| Freiburg3-far | `f93e18c661b271080b71d194b4409792446fbd88b9f8350196c41413ea8d5ff4` |
| NarrowWide | `4d01500063bf7182d27634d5481e1f061a71f9255d320af9557f91c0aa17d812` |

## Functional requests

The [registered design](../results/raw/q2/design/units.json.gz) contains W1 and W3 for NarrowWide. Freiburg3-far has first-message, depth and whole-recording requests only. The first three registered W1 anchors returned 150, 900 and 49 messages. The first three W3 anchors returned seven each. All 18 checks matched the recorded membership and SHA-256. Times below include hashing, without cache controls or device isolation, and do not enter the paper.

| Configuration | W1/0 ms | W1/1 ms | W1/2 ms | W3/7 ms | W3/8 ms | W3/9 ms |
|---|---:|---:|---:|---:|---:|---:|
| DREAM | 13.22 | 59.33 | 27.58 | 4.43 | 3.94 | 4.57 |
| DREAM-Max | 11.06 | 87.75 | 106.08 | 16.67 | 12.52 | 13.27 |
| MCAP-Zstd3 | 15.58 | 44.34 | 56.63 | 17.74 | 16.12 | 17.62 |
