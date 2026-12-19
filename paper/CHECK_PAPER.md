# DREAM paper audit

Run `make check-paper` from the repository root. [Map](../PAPER_MAP.md) · [Reproduction](../REPRODUCE.md) · [Literal ledger](../results/derived/literals.csv) · [Commands](../results/derived/commands.csv) · [Display cells](../results/derived/display-values.csv)

Snapshot manifest SHA-256 `f8784c023a61a967e019dc3b09ef078b54a99781bc646f4d5a2fd6ef8cff6dec`. The check verified 76 snapshot files, 575 receipt files (569 results and six inventories) and 21,992 receipt consistency checks. No benchmark is executed.

## Coverage

**All measured quantities in the typeset paper match.**
The strict audit also covers unused macro bodies and numbers attributed to external sources. The explicit dashes are reserved fields with no measurements.

- 673 literal occurrences, including captions and descriptions. 422 numeric matches, 0 mismatches, 3 untraceable occurrences, 118 definitions and 130 names or identifiers.
- 3,811 macro bodies. 3,108 calculated matches, 700 explicit dashes and 3 mismatches. The command ledger lists each by name. 39 macros have direct section uses.
- 4,488 data and drawing checks, including every plot CSV cell. 3 differences are listed below.
- 10 of 10 PDF number sequences and 7 of 7 complete table bodies match. Figure 1 has two PDFs.

### Numerical conventions

For literal values, round decimal inputs once to the printed places, half up. Apply strict inequalities before rounding. “About half” uses 0.4–0.6 and the other “about” comparisons use 10% relative tolerance. These are audit conventions. The ledger shows each exact rule. Spelled-out counts have integer precision. A third denotes 1/3. Configuration names, mathematical constants and design examples are indexed separately from observations.

Macro bodies are compared exactly after trimming outer whitespace. The generators use their published formatting, normally five significant figures for Q2, six for the four W1 NVMe MCAP-Zstd3 first-delivery fields, and decimal half-up for the summary. Table 6 rounds median trace extents half up. CSV numbers are compared as decimals and categorical cells as strings. Drawing coordinates use the indicated displayed precision, with 1e−12 tolerance for binary conversion. Figure 8a retains the author’s vector simplification. Each vertex is checked against the nearest scan time and the logarithmic byte scale to 0.00005 of each axis.

## Differences in the text

Every measured text literal agrees at the stated precision.

### Measurement definitions and scope

1. **§6.1 L52, repeats.** The registered statistic is 100 × expm1(median(abs(log(repeat / primary)))). A change between two medians on the repeated subset is a different statistic. The [repeat ledger](../results/derived/repeat-metrics.csv) shows both by reader and pattern.

| Device | Largest registered W3/W4 change | Largest absolute shift of medians |
| --- | --- | --- |
| HDD | 12.9944% | 7.9107% |
| NVMe | 4.1818% | 15.6276% |

The 5% NVMe bound holds for the registered paired statistic. Read literally as a change of medians, L52 would be too strong. On the repeated NVMe subset DREAM shifts by 15.6276% for W3 and 13.0202% for W4. The corresponding median per-request changes are 4.1818% and 3.4977%.

2. **§6.1 L5 and L48, order.** The registered MCAP controls allow permutations of messages tied in recorder time. Each of the three MCAP readers on each device changes 71 positions in three primary requests, RELLIS whole (2), GEODE W2 (21) and GEODE whole (48). DREAM changes none. The audit verifies identities and payload hashes. The qualification in L48 agrees with [the order ledger](../results/derived/order.csv). See `evaluation/q2_reads/delivery.py`.
3. **§6.1 L34, chunk size and layout.** The writer passes a 4 MiB chunk target and flushes at topic/second boundaries. One RELLIS message is 6,291,671 bytes, so 4 MiB cannot be a hard maximum. [Layout measurements](../results/raw/q1/controls/layout.csv) cover eight recordings for MCAP-Zstd19 and MCAP-LZ4. The pooled comparison is within 0.3%. The file does not establish this for all recordings individually or MCAP-Zstd3. GEODE alone exceeds 0.3% with Zstd19.
4. **§4.4 L97 and §6.3 L150, refitting.** The sector encoder sums compressed correction lengths in `dream/families/firing_groups.py`. `dream/layout.py` accumulates a topic total per recorder second and tracks a single crossing flag per topic. Only stored `projection` mode consumes the queued refit. The scan series verifies the plotted aggregate. No drive scan triggered a refit, so the drive does not test recovery from drift.
5. **Code cross-references.** Some module docstrings retain different equation and section numbers, including `dream/select.py`, `dream/guards.py` and `dream/equations.py`. Follow [main.aux counters](numbering.json) and the [implementation map](../README.md#paper-terms--code). The [provenance index](../results/provenance.csv) pairs sealed measurement commands with current targets.

## Untraceable and partially supported quantities

| Location | Printed | Quantity | Available evidence |
| --- | --- | --- | --- |
| 01-introduction L34 C83 | one | Vehicles in cited estimate | Wang et al. (hot), external vehicle |
| 01-introduction L34 C134 | 14 | TB per day | Wang et al. (hot), estimate external to these recordings |
| 08-related-work L6 C131 | 1,024 | Values per vector | ALP vector size from the cited paper |

- The cited 14 TB per vehicle per day in §1 and the ALP vector length in §8 are external citations. They have no independent measurement in this release.
- Figure 3b supplies 395,672 state and side bytes and 85,609 XOR bytes in `fig/raw/opening/assets/fig3-rellis.json`. Together with the 215-byte envelope these sum to 481,496 bytes. Only the total is independently derived for DREAM-Max. The released stream breakdown is for DREAM. The 16-bit range width and nominal expansions are design inputs.
- §5.2 L25 uses global ordinals. [The clock extract](evidence/rellis-clocks.csv) comes from the hashed RELLIS catalog. All 2,231 left-camera stamps identify image 113 as the nearest to scan 123. It leads by 9.279128 ms in sensor time and 17.628630 ms in recorder time.
- The Freiburg3 coder stage costs 9.3 CPU-s/s in §6.4 L156. The timings do not split the stage further by frame.
- Figure 4a and §6.2 use the sum of the ten direct prices from `q3/axes.csv` as the fitting-disabled comparator. This checks the reported percentage. A separately sealed fitting-disabled archive size is unavailable. Figure 4b “Direct” includes the shared and residual bytes after subtracting displayed state and XOR.
- Table 7 decisions can be checked against `q3/axes.csv` and `q4/drive.csv`. The displayed sensor predictions are distinct from the expansion hypothesis. The receipts alone cannot establish when an author made a prediction. Private vehicle payloads are unavailable.

## Macro and display differences

**Table 6, §6.2** · `fig/raw/data/evaluation-summary.tex` L16 reports 18.0 ms for NVMe W1 MCAP-Zstd3 First. The median measured from resolution is 18.0495035020 ms. The two `AfterResolveMS` macros retain six significant digits before the table rounds to a tenth of a millisecond.

### Macro comparisons

The two `ToFirstMS` macros measure from the end of opening (`t_first − t_open`), including resolution. The source gives them the `AfterResolveMS` value (`t_first − t_resolve`). Table 6 uses `AfterResolveMS`. Neither `ToFirstMS` alias nor `TopicReadsFinal` contributes to the typeset results.

| Source | Macro | Direct section uses | Snapshot | Recomputed |
| --- | --- | --- | --- | --- |
| q2-values.tex L2539 | QtwoWOneNVMeStockToFirstMS | None | 18.0495 | 18.0502 |
| q2-values.tex L2591 | QtwoWOneNVMeZstdThreeToFirstMS | None | 18.0495 | 18.0502 |
| topic-reads-final.tex L1 | TopicReadsFinal | None | See cells below | See cells below |

| File or figure | Series | Field | Snapshot | Recomputed |
| --- | --- | --- | --- | --- |
| topic-reads-final.tex | UrbanNav main | NVMe MCAP-Zstd19 | 36.5 | 36.6 |
| topic-reads-final.tex | NarrowWide points | HDD MCAP-Zstd19 | 26.6 | 26.5 |
| topic-reads-final.tex | CitrusFarm confidence | NVMe MCAP-Zstd19 | 15.2 | 15.1 |

**Auxiliary rates** · `fig/raw/data/topic-reads-final.tex` L5–7. The snapshot formats replay rates to two decimal places before applying display precision. The artifact now formats all 80 rates directly from `replay.csv`. The source remains pinned. The independent check recomputes every rate at the printed precision.

### PDF comparison

Numeric tokens follow Poppler reading order. The raster check compares RGB pixels at 144 dpi. TeX and Poppler versions can change glyph placement. See [verification](VERIFICATION.md) for the host and container comparison.

| PDF | Source numbers | Rebuilt numbers | Numbers | Changed pixels | Text ignoring spaces |
| --- | --- | --- | --- | --- | --- |
| fig1-flow.pdf | 1 | 1 | match | 0 | same |
| fig1-widths.pdf | 8 | 8 | match | 0 | same |
| fig2-patterns.pdf | 21 | 21 | match | 0 | same |
| fig3-architecture.pdf | 29 | 29 | match | 3107 | same |
| fig4.pdf | 43 | 43 | match | 0 | same |
| fig5.pdf | 72 | 72 | match | 0 | same |
| fig6.pdf | 7 | 7 | match | 0 | same |
| fig7.pdf | 20 | 20 | match | 0 | same |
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

The checks below come from the raw receipts via `claims.collect`, `make_values.expansion_counts` and `read_values.selective`. W3 uses the median of matched time ratios per device. Startup has a separate population. The model uses CPU and storage prices in `q5/prices.json`.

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
| 06-evaluation L68 C54 | De-rendered topics | ten | 10 |
| 06-evaluation L68 C93 | Best-per-topic GB | 10.34 | 10.33586513 |
| 06-evaluation L68 C104 | Excess over DREAM (%) | 33 | 33.266126213116955 |
| 06-evaluation L68 C337 | Direct price vs Best-per-topic (%) | 0.1 | 0.012859436373080513 |
| 06-evaluation L68 C400 | Fitting enabled vs disabled (%) | 36 | 36.44867599249366 |
| 06-evaluation L68 C416 | Paired builds | two | 2 |
| 06-evaluation L68 C555 | DREAM-Max GB | 6.57 | 6.56942382 |
| 06-evaluation L68 C567 | Best-per-topic GB | 10.34 | 10.33586513 |
| 06-evaluation L150 C36 | Fitting interval | two | 2 |
| 06-evaluation L150 C59 | Scans | 6,001 | 6001 |
| 06-evaluation L150 C167 | Median scan vs recorded (%) | 8 | 8.21522051213568 |
| 06-evaluation L150 C195 | Median scan vs per-scan Zstd3 | third | 0.3287991646083634 |
| 06-evaluation L150 C229 | Zstd level | 3 | 3 |
| 06-evaluation L150 C393 | Correction on P (%) | 3.2 | 3.2335266918171803 |
| 06-evaluation L150 C428 | Correction minimum (%) | 2.2 | 2.1998464260675057 |
| 06-evaluation L150 C433 | Correction maximum (%) | 4.9 | 4.869154267611851 |
| 06-evaluation L150 C503 | First minute (%) | 3.5 | 3.4691742062564686 |
| 06-evaluation L150 C513 | Last minute (%) | 3.4 | 3.4148527136959013 |
| 06-evaluation L150 C542 | Multiplier | twice | 2 |
| 06-evaluation L150 C570 | Refit threshold (%) | 6.5 | 6.467053383634361 |
| 06-evaluation L150 C585 | Threshold relative to Zstd3 | quarter | 0.25883197497566446 |
| 06-evaluation L150 C612 | Per-scan median Zstd3 share (%) | 25 | 24.985527326144293 |
| 06-evaluation L150 C793 | Camera image topics | two | 2 |
| 06-evaluation L156 C39 | Fixed-choice seconds | ten | 10 |
| 06-evaluation L156 C242 | DREAM faster builds | nine | 9 |
| 06-evaluation L156 C396 | Pooled fit CPU-s/s | 0.005 | 0.005265187150000002 |
| 06-evaluation L156 C451 | Extraction vs MCAP-Zstd3 encode | twice | 2.046366641099389 |
| 06-evaluation L156 C572 | Zstd level | 19 | 19 |
| 06-evaluation L156 C593 | Depth coder | 9.3 | 9.328407078300003 |
| 06-evaluation L156 C608 | Depth DREAM | 9.4 | 9.404862184299994 |
| 06-evaluation L156 C645 | Depth Best-per-topic | 12.4 | 12.444738590099977 |
| 06-evaluation L156 C711 | ZED Best-per-topic mean | 5.6 | 5.633105410400009 |
| 06-evaluation L156 C731 | Right DREAM | 0.75 | 0.7483416163000042 |
| 06-evaluation L156 C737 | Left DREAM | 1.03 | 1.0302357722000002 |
| 06-evaluation L156 C819 | Main Best-per-topic | 0.072 | 0.07220927499999945 |
| 06-evaluation L156 C832 | Main DREAM | 0.254 | 0.2535614624000001 |
| 06-evaluation L167 C6 | USD per hour | 0.085 | 0.085 |
| 06-evaluation L167 C41 | USD per GiB-month | 0.023 | 0.023 |
| 06-evaluation L167 C89 | Fixed months | 1.0 | 1.0019877610188965 |
| 06-evaluation L167 C93 | Search months | 12.2 | 12.21970280729176 |
| 06-evaluation L167 C182 | Fixed months | one | 1.0019877610188965 |
| 06-evaluation L167 C223 | Recordings sharing search | ten | 10 |
| 06-evaluation L167 C361 | IA months | 1.8 | 1.8436574802747696 |
| 06-evaluation L167 C369 | Glacier months | 5.8 | 5.761429625858655 |
| 06-evaluation L167 C385 | IA price | 0.0125 | 0.0125 |
| 06-evaluation L167 C398 | Glacier price | 0.004 | 0.004 |
| 06-evaluation L167 C426 | Disk months | 12.6 | 12.591291759851314 |
| 06-evaluation L167 C458 | Replicas | three | 3 |
| 06-evaluation L177 C57 | Camera weight (%) | 80 | 80.4300909097047 |
| 06-evaluation L177 C96 | Camera ratio (%) | 70 | 70.01112216580782 |
| 06-evaluation L177 C125 | LiDAR ratio (%) | 34 | 33.66618980881323 |
| 06-evaluation L177 C158 | Camera weight | 0.80 | 0.804300909097047 |
| 06-evaluation L177 C168 | Camera ratio | 0.70 | 0.7001112216580783 |
| 06-evaluation L177 C173 | LiDAR weight | 0.20 | 0.19527361701785886 |
| 06-evaluation L177 C183 | LiDAR ratio | 0.34 | 0.3366618980881323 |
| 06-evaluation L177 C195 | Full drive incl. small topics | 0.63 | 0.6294118690434742 |

[Figure 8b](../results/derived/fig8-correction.csv) covers all 600 seconds and 6,001 scans. Twice the unrounded ratio on the first two seconds gives 6.467053%, displayed as 6.47% in the figure notes and 6.5% in the paper.
