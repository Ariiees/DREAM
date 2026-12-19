# DREAM paper audit

Run `make check-paper` from the repository root. [Map](../PAPER_MAP.md) · [Reproduction](../REPRODUCE.md) · [Literal ledger](../results/derived/literals.csv) · [Commands](../results/derived/commands.csv) · [Display cells](../results/derived/display-values.csv)

Snapshot manifest SHA-256 `7b614384bcc0f0ca0bd22ac36ed92ff6ab0b00d31eb13956ef3c9183ac7dd1d5`. The check verified 76 snapshot files, 569 sealed result files and 21,992 receipt consistency checks. No benchmark is executed.

## Coverage

- 624 literal occurrences, including captions and descriptions. 448 numeric matches, 5 mismatches, 4 untraceable occurrences, 62 definitions and 105 names or identifiers.
- 3,811 macro bodies. 3,111 calculated matches, 700 explicit dashes and 0 mismatches. The dashes are reserved fields, with no measurements. The command ledger lists each by name. 41 macros have direct section uses.
- 4,486 data and drawing checks, including every plot CSV cell. 10 differences are listed below.
- 10 of 10 PDF number sequences and 7 of 7 complete table bodies match. Figure 1 has two PDFs.

### Numerical conventions

For literal values, round decimal inputs once to the printed places, half up. Apply strict inequalities before rounding. “About 160” uses the nearest ten. “About half” uses 0.4–0.6 and the other “about” comparisons use 10% relative tolerance. These are audit conventions. The ledger shows each exact rule. A count written in words has integer precision. Configuration names, mathematical constants and design examples are indexed separately from observations.

Macro bodies are compared exactly after trimming outer whitespace. The generators use their published formatting, including five significant figures for Q2 floating-point fields and decimal half-up for the summary. Table 6 rounds median trace extents half up. CSV numbers are compared as decimals and categorical cells as strings. Drawing coordinates use the indicated displayed precision, with 1e−12 tolerance for binary conversion. Figure 8a retains the author’s vector simplification. Each vertex is checked against the nearest scan time and the logarithmic byte scale to 0.00005 of each axis.

## Differences in the text

| Location | Quantity | Printed | Unrounded | Expected or bound |
| --- | --- | --- | --- | --- |
| 06-evaluation L52 C269 | NVMe maximum median multiplicative repeat difference (%) | 4 | 4.181776732736502 | <= 4.0 |
| 06-evaluation L68 C332 | Complement vs MCAP-Zstd19 (%) | 1 | 1.1311226352642034 | <= 1.0 |
| 06-evaluation L86 C491 | Left excess MB | 16.6 | 16.655213 | 16.7 |
| 06-evaluation L88 C180 | Complement gap GB | 3.5 | 3.445214349 | 3.4 |
| 06-evaluation L90 C323 | Overhead MB | 1.3 | 1.244778 | 1.2 |

The differences on lines 86, 88 and 90 can be recovered by subtraction after rounding. The ZED left cells give 954.3 − 937.7 = 16.6 MB. The complement totals give 14.9 − 11.4 = 3.5 GB. The NarrowWide residual gives 564.2 − 251.6 − 311.3 = 1.3 MB. The audit above uses the raw bytes.

### Measurement definitions and scope

1. **§6.1 L52, repeats.** The registered statistic is 100 × expm1(median(abs(log(repeat / primary)))). A change between two medians on the repeated subset is a different statistic. The [repeat ledger](../results/derived/repeat-metrics.csv) shows both by reader and pattern.

| Device | Largest registered W3/W4 change | Largest absolute shift of medians |
| --- | --- | --- |
| HDD | 12.9944% | 7.9107% |
| NVMe | 4.1818% | 15.6276% |

2. **§6.1 L5 and L48, order.** The registered MCAP controls allow permutations of messages tied in recorder time. Each of the three MCAP readers on each device changes 71 positions in three primary requests, RELLIS whole (2), GEODE W2 (21) and GEODE whole (48). DREAM changes none. The audit verifies identities and payload hashes. Exact source order for both readers is stronger than the [receipts](../results/derived/order.csv) support. See `evaluation/q2_reads/delivery.py`.
3. **§6.1 L34, chunk size and layout.** The writer passes a 4 MiB chunk target and flushes at topic/second boundaries. One RELLIS message is 6,291,671 bytes, so 4 MiB cannot be a hard maximum. [Layout measurements](../results/raw/q1/controls/layout.csv) cover eight recordings for MCAP-Zstd19 and MCAP-LZ4. The pooled comparison is within 0.3%. The file does not establish this for all recordings individually or MCAP-Zstd3. GEODE alone exceeds 0.3% with Zstd19.
4. **§4.4 L99 and §6.3 L176, refitting.** The sector encoder sums compressed correction lengths in `dream/families/firing_groups.py`. `dream/layout.py` accumulates a topic total per recorder second and tracks a single crossing flag per topic. Only stored `projection` mode consumes the queued refit. The paper can be read as testing independent sector thresholds. The released scan series verifies the plotted aggregate only.
5. **Code cross-references.** Some module docstrings retain different equation and section numbers, including `dream/select.py`, `dream/guards.py` and `dream/equations.py`. Follow [main.aux counters](numbering.json) and the [implementation map](../README.md#from-paper-to-code). Internal q4 is cost and q5 is the drive. Sealed provenance retains those command names.

## Untraceable and partially supported quantities

| Location | Printed | Quantity | Available evidence |
| --- | --- | --- | --- |
| 01-introduction L34 C83 | one | Vehicles in cited estimate | Wang et al. (hot), external vehicle |
| 01-introduction L34 C134 | 14 | TB per day | Wang et al. (hot), estimate external to these recordings |
| 06-evaluation L133 C97 | 30 | Hesai one-second groups (duration proxy) | 30 |
| 06-evaluation L133 C210 | 16 | Livox one-second groups (duration proxy) | 16 |

- §6.3 L133 gives 30 s and 16 s. The Hesai and Livox rows verify 30 and 16 one-second groups. The independent elapsed spans are absent from the release.
- §6.3 L162 gives four near ties within 2% of unity. Their lower bounds meet that test, but all four X_upper fields are blank. The upper limit on effective expansion cannot be verified independently.
- Figure 3b supplies 395,672 state and side bytes and 85,609 XOR bytes in `fig/raw/opening/assets/fig3-rellis.json`. Their sum plus the 215-byte envelope matches 481,496 bytes. The independent DREAM-Max split is unavailable. The released stream breakdown is for DREAM. The original 16-bit range width and table expansions are nominal inputs. The §5.2 L25 example pairing RELLIS scan 123 and image 113 (9.3 and 17.6 ms) requires the recording or its message catalog. The supplied figure assets do not give both timestamps.
- §6.4 L186 gives 9.3 CPU-s/s on direct Freiburg3 frames. The receipt gives the entire coder stage. It does not itemize that cost by frame or codec.
- Figure 4a and §6.2 use the sum of the ten direct prices from `q3/axes.csv` as the fitting-disabled comparator. This checks the reported percentage. A separately sealed fitting-disabled archive size is unavailable. Figure 4b “Direct” includes the shared and residual bytes after subtracting displayed state and XOR.
- Table 7 decisions can be checked against `q3/axes.csv` and `q5/drive.csv`. The displayed sensor predictions are distinct from the expansion hypothesis. The receipts alone cannot establish when an author made a prediction. Private vehicle payloads are unavailable.

## Macro and display differences

| File or figure | Series | Field | Source | Recomputed |
| --- | --- | --- | --- | --- |
| Figure 7 | UrbanNav main | X | 1.2 | 1.49 |
| Figure 7 | UrbanNav main | upper endpoint | 1.5 | point |
| Figure 7 | UrbanNav right | X | 1.2 | 1.45 |
| Figure 7 | UrbanNav right | upper endpoint | 1.5 | point |
| Figure 7 | ZED left | Y | 0.9895 | 0.9892 |
| Figure 7 | ZED right | Y | 0.9917 | 0.9914 |
| Table 6 | NVMe W1 MCAP-Zstd3 | to_first_s | 18.1 | 18.04950350197032 |
| topic-reads-final.tex | UrbanNav main | NVMe MCAP-Zstd19 | 36.5 | 36.55045122147383 |
| topic-reads-final.tex | NarrowWide points | HDD MCAP-Zstd19 | 26.6 | 26.547384260787858 |
| topic-reads-final.tex | CitrusFarm confidence | NVMe MCAP-Zstd19 | 15.2 | 15.149207914257596 |

Figure 7 draws both UrbanNav LiDARs with the same 1.2–1.5 interval as NarrowWide. The two UrbanNav [axis rows](../results/raw/q3/axes.csv) have coincident endpoints. The generated figure shows points. The ZED match fractions use `production_Y`. The auxiliary `topic-reads-final.tex` rounds to two decimal places before formatting. The source macro reproduces exactly, but rounding once gives 36.6, 26.5 and 15.1. These three cells are absent from Table 6. In Table 6 itself, NVMe W1 MCAP-Zstd3 first delivery is 18.0495035 ms. The five-significant-figure intermediate 18.050 rounds to 18.1, while one rounding gives 18.0.

### PDF comparison

Numeric tokens follow Poppler reading order. Raster comparisons use RGB at 144 dpi. The pixel count is diagnostic because glyph positioning depends on the TeX and Poppler builds. The host build showed spacing differences in Figure 3. The Docker rendering matched Figure 3 and differed by 81 pixels in Figure 8 with the same numerical labels. The Figure 7 marks differ on both systems.

| PDF | Source numbers | Rebuilt numbers | Numbers | Changed pixels | Text ignoring spaces |
| --- | --- | --- | --- | --- | --- |
| fig1-flow.pdf | 1 | 1 | match | 0 | same |
| fig1-widths.pdf | 8 | 8 | match | 0 | same |
| fig2-patterns.pdf | 21 | 21 | match | 0 | same |
| fig3-architecture.pdf | 29 | 29 | match | 3107 | same |
| fig4.pdf | 41 | 41 | match | 0 | same |
| fig5.pdf | 72 | 72 | match | 0 | same |
| fig6.pdf | 7 | 7 | match | 0 | same |
| fig7.pdf | 20 | 20 | match | 246 | same |
| fig8.pdf | 30 | 30 | match | 0 | same |
| fig9.pdf | 55 | 55 | match | 0 | same |

| Table | Expanded body |
| --- | --- |
| 1 | match |
| 2 | match |
| 3 | match |
| 4 | match |
| 5 | match |
| 6 | match |
| 7 | match |

| Plot data | Cells checked | Differences | Byte identical |
| --- | --- | --- | --- |
| fig4-topics.csv | 80 | 0 | yes |
| fig5-speedups.csv | 504 | 0 | yes |
| fig8-correction.csv | 3000 | 0 | yes |
| fig9-build.csv | 40 | 0 | yes |
| fig9-model.csv | 30 | 0 | yes |
| matched-reads.csv | 320 | 0 | yes |
| replay-rates.csv | 200 | 0 | yes |

## Key recalculations

The checks below come from the raw receipts via `claims.collect`, `make_values.expansion_counts` and `read_values.selective`. W3 uses the median of matched time ratios per device. Startup has a separate population. The model uses CPU and storage prices in `q4/prices.json`.

| Macro | Calculated | Function |
| --- | --- | --- |
| ScanSpeedDisk | 1.68 | read_values.selective → q2.add → prepare-summary.py |
| ScanSpeedFlash | 2.22 | read_values.selective → q2.add → prepare-summary.py |
| BuildFullPayback | 13.2 | measurements.costs |
| BuildMCAPPerSecond | 0.11 | measurements.costs |
| BuildSearchCPU | 123,907 | measurements.costs |
| BuildSearchPerSecond | 80 | measurements.costs |
| BuildSharedPayback | 2.2 | measurements.costs |
| PricedTopics | 31 | make_values.expansion_counts |
| FittedWins | 14 | make_values.expansion_counts |
| ResolvedWins | 13 | make_values.expansion_counts |
| ExpansionWins | 11 | make_values.expansion_counts |
| ExpansionLosses | 7 | make_values.expansion_counts |
| BuildExtractShort | 0.24 | measurements.costs |
| MainPayback | 1.0 | measurements.costs |

| Source | Quantity | Printed | Recomputed |
| --- | --- | --- | --- |
| 00-abstract L6 C289 | DREAM-Max vs Best-per-topic (%) | 36 | 36.44050365041866 |
| 01-introduction L45 C310 | DREAM-Max vs fitting disabled (%) | 36 | 36.44867599249366 |
| 06-evaluation L70 C94 | De-rendered topics | ten | 10 |
| 06-evaluation L70 C133 | Best-per-topic GB | 10.34 | 10.33586513 |
| 06-evaluation L70 C144 | Excess over DREAM (%) | 33 | 33.266126213116955 |
| 06-evaluation L70 C333 | Direct price vs Best-per-topic (%) | 0.1 | 0.012859436373080513 |
| 06-evaluation L70 C394 | Fitting enabled vs disabled (%) | 36 | 36.44867599249366 |
| 06-evaluation L176 C147 | Correction on P (%) | 3.2 | 3.2335266918171803 |
| 06-evaluation L176 C182 | Correction minimum (%) | 2.2 | 2.1998464260675057 |
| 06-evaluation L176 C187 | Correction maximum (%) | 4.9 | 4.869154267611851 |
| 06-evaluation L176 C257 | First minute (%) | 3.5 | 3.4691742062564686 |
| 06-evaluation L176 C267 | Last minute (%) | 3.4 | 3.4148527136959013 |
| 06-evaluation L176 C275 | Multiplier | Twice | 2 |
| 06-evaluation L176 C319 | Refit threshold (%) | 6.5 | 6.467053383634361 |
| 06-evaluation L176 C344 | Threshold relative to Zstd3 | quarter | 0.25883197497566446 |
| 06-evaluation L176 C371 | Per-scan median Zstd3 share (%) | 25 | 24.985527326144293 |
| 06-evaluation L184 C48 | Fixed-choice seconds | ten | 10 |
| 06-evaluation L184 C251 | DREAM faster builds | nine | 9 |
| 06-evaluation L184 C405 | Pooled fit CPU-s/s | 0.005 | 0.005265187150000002 |
| 06-evaluation L184 C460 | Extraction vs MCAP-Zstd3 encode | twice | 2.046366641099389 |
| 06-evaluation L197 C6 | USD per hour | 0.085 | 0.085 |
| 06-evaluation L197 C41 | USD per GiB-month | 0.023 | 0.023 |
| 06-evaluation L197 C89 | Fixed months | 1.0 | 1.0019877610188965 |
| 06-evaluation L197 C93 | Search months | 12.2 | 12.21970280729176 |
| 06-evaluation L197 C183 | Fixed months | one | 1.0019877610188965 |
| 06-evaluation L201 C56 | IA months | 1.8 | 1.8436574802747696 |
| 06-evaluation L201 C64 | Glacier months | 5.8 | 5.761429625858655 |
| 06-evaluation L201 C80 | IA price | 0.0125 | 0.0125 |
| 06-evaluation L201 C93 | Glacier price | 0.004 | 0.004 |
| 06-evaluation L201 C132 | Disk months | 12.6 | 12.591291759851314 |
| 06-evaluation L201 C164 | Replicas | three | 3 |
| 06-evaluation L211 C43 | Camera weight (%) | 80 | 80.4300909097047 |
| 06-evaluation L211 C82 | Camera ratio (%) | 70 | 70.01112216580782 |
| 06-evaluation L211 C111 | LiDAR ratio (%) | 34 | 33.66618980881323 |
| 06-evaluation L211 C144 | Camera weight | 0.80 | 0.804300909097047 |
| 06-evaluation L211 C154 | Camera ratio | 0.70 | 0.7001112216580783 |
| 06-evaluation L211 C159 | LiDAR weight | 0.20 | 0.19527361701785886 |
| 06-evaluation L211 C169 | LiDAR ratio | 0.34 | 0.3366618980881323 |
| 06-evaluation L211 C181 | Full drive incl. small topics | 0.63 | 0.6294118690434742 |

[Figure 8b](../results/derived/fig8-correction.csv) covers all 600 seconds and 6,001 scans. Twice the unrounded ratio on the first two seconds gives 6.467053%, displayed as 6.47% in the figure notes and 6.5% in the paper.
