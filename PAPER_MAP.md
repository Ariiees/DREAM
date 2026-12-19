# From the paper to DREAM

[Snapshot](paper/source/main.tex) · [SHA-256 manifest](paper/author.sha256) · [LaTeX counters](paper/numbering.json) · [Audit and exceptions](paper/CHECK_PAPER.md) · [Reproduction](REPRODUCE.md)

Run `make check-paper` for an offline recomputation from the sealed measurements. `make displays` uses just the released derived files and the paper's drawing sources. Use `RAW=1` with an individual display target to rebuild all derived inputs from measurements and check their bytes before drawing. Neither path runs a benchmark.

| Paper question | Subject | Evaluation module | Receipt directory under results/raw | Entry point |
|---|---|---|---|---|
| Q1 | Storage | evaluation/q1_size | q1 | `make q1` |
| Q2 | Reads | evaluation/q2_reads | q2 | `make q2` |
| Q3 | Generalisation to new sensors | evaluation/q3_sensors | q3 | `make q3` |
| Q4 | Stability on the real drive | evaluation/q4_vehicle | q4 | `make q4` (released drive aggregates) |
| Q5 | Build cost and payback | evaluation/q5_cost | q5 | `make q5` |
| Q6 | Limits | evaluation/q6_boundaries | q1, q2, q4 | `make q6` |

The [provenance index](results/provenance.csv) associates each receipt with its current question and command. See the [runner arguments and hardware](REPRODUCE.md) before any full run. [Sections 3–5](README.md#paper-terms--code) describe the implementation and [search spaces](REPRODUCE.md#search-spaces-and-budget).

The two sealed provenance records preserve their command strings. For Figure 8, the scan file named in the pinned drawing notes and generator comment now lives at [results/raw/q4/scans.csv.gz](results/raw/q4/scans.csv.gz). Use the commands above for this checkout.

## How to read the map

Section files live in [paper/source/sections](paper/source/sections). Lines and columns start at 1. Display and definition paths below refer to [fig/raw](paper/source/fig/raw). Derived columns use [results/derived](results/derived), receipts use [results/raw](results/raw), and calculations use [paper/scripts](paper/scripts). The generated plot CSVs also appear in the working directory under `fig/raw/data`. Source line numbers in the command index identify definitions even where the paper never invokes a macro. Multiline values show TeX cells in reading order. A dash (`\textemdash{}`) denotes no observation.

For W3, divide MCAP-Zstd3 elapsed seconds by DREAM seconds at the **same request key and device**, then take the median. [by-request.csv](results/derived/by-request.csv) holds `value` and [paired.csv](results/derived/paired.csv) holds `p50`. The result is 1.68× on HDD and 2.22× on NVMe. Dividing the two marginal latency medians answers a different question.

The abstract and Figure 4a compare DREAM-Max to Best-per-topic. Section 1 and the last block of Figure 4a compare against direct prices with fitting disabled. Section 6.2 gives both comparisons. These denominators differ even though both savings round to 36%. The five counts under Figure 7 use whole-topic prices. A strict lower bound above one resolves expansion, an upper bound at most one resolves non-expansion, and a lower bound of one with no upper endpoint leaves the test unresolved.

For Figure 8b, use `sum(correction_B)/sum(original_B)` per recorder second. The prefix pools bytes over seconds 0 and 1. The plotted reference is max(5%, twice that fraction). The drive example in Equation (6) uses approximate weights and omits the small-message terms from its illustration. The full-drive calculation includes every topic.

The four NVMe W1 MCAP-Zstd3 first-delivery definitions carry six significant digits. Table 6 uses the median of `t_first − t_resolve`. The two unused `ToFirstMS` definitions include resolution in the artifact calculation. [The audit](paper/CHECK_PAPER.md) distinguishes these time origins and lists the auxiliary replay rates that differ when rounded once.

## Worked lookups

| Paper location | Calculation from the released files | Command |
|---|---|---|
| §5.2 L25 | Global source ordinal 123 on RELLIS. [clock_example.delays](paper/scripts/clock_example.py) selects image 113 from the [clock extract](paper/evidence/rellis-clocks.csv) by nearest sensor time. Subtracting stamp and ts gives 9.279128 and 17.628630 ms. Pass the rebuilt RELLIS DREAM catalog path to verify this extract against its placement hash. | `python3 paper/scripts/clock_example.py` |
| Abstract L6 and §1 L45 | 1 − sum(S_B) / sum(Best_B) in q1/topics.csv for the ten de-rendered topics gives 36.4405%. For §1 L45, §6 L68 (controlled comparison) replace the denominator with the same topics’ direct_B in q3/axes.csv. | `make check-paper` |
| §6 L137–140, Figure 7 | `make_values.expansion_counts` uses q3/axes.csv, both byte charges and priced_groups = total_groups. Of 31 priced topics, 14 fitted wins include 13 resolved and 11 above one. Seven direct wins also exceed one. | `make fig7 RAW=1` |
| §6 L147–150, Figure 8 | `displays.vehicle` reduces q4/scans.csv.gz to [600 second rows](results/derived/fig8-correction.csv). The refit threshold is 6.47% before rounding to 6.5% for the text. | `make fig8 RAW=1` |
| §6 L156–167, Figure 9 | `measurements.costs` uses q5/topics.csv for fitting (0.005), extraction (0.24) and MCAP-Zstd3 encoding (0.11 CPU-s/s). q5/whole-build.csv gives 123,907 CPU-s or 80 per recorded second. The price model gives 1.0, 13.2 and 2.2 months, with 1.8, 5.8 and 12.6 for the other storage choices. | `make fig9 RAW=1` |
| §6 L177, Equation (6) | `claims.collect` divides camera and LiDAR MCAP_B by TOTAL in q4/drive.csv for weights 0.80 and 0.20. The class F_B / MCAP_B ratios are 0.70 and 0.34. TOTAL gives 0.63. | `make check-paper` |

## Numbered displays

| Item and source | Printed display | Derived values or source | Raw files or definitions | Script and function | Command |
| --- | --- | --- | --- | --- | --- |
| Figure 1 · 01-introduction L4–13 | Nominal range and pixel widths · fig1-flow.pdf, fig1-widths.pdf | opening/fig1-{flow,widths}.tex + assets/fig1-widths.csv | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | displays.figure → build.check, compile_tex | `make fig1` |
| Figure 2 · 02-background L23–27 | Elevation and chroma · fig2-patterns.pdf | series.json patterns + opening/fig2-patterns.tex | q1/findings/elevations.json + q1/findings/rendering.csv | displays.figure → build.check, compile_tex | `make fig2` |
| Figure 3 · 03-overview L1–6 | RELLIS geometry and layout · fig3-architecture.pdf | fig3.json + opening/fig3-architecture.tex + assets/fig3-rellis.json and PNGs | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | displays.figure → build.check, compile_tex | `make fig3` |
| Figure 4 · 06-evaluation L58–61 | Storage by comparison, topic, recording · fig4.pdf | fig4-topics.csv + artwork.json components_MB, recording_Max_over_Best, controlled_saving_percent | q1/{topics,recordings,default,components}.csv + q1/*-streams.json + q1/components.csv + q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | displays.populate → evaluation/make_eval_figures.storage | `make fig4` |
| Figure 5 · 06-evaluation L71–74 | Paired completion and replay · fig5.pdf | fig5-speedups.csv DREAM_speedup + matched-reads.csv median_ms + replay-rates.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | displays.populate → evaluation/make_eval_figures.reads | `make fig5` |
| Figure 6 · 06-evaluation L108–111 | Replay against 4/W · fig6.pdf | replay-rates.csv DREAM_over_estimate, CPU_estimate_4_over_W | q2/timed/{complete.json,*/trials.jsonl.gz} | displays.populate → evaluation/make_eval_figures.replay | `make fig6` |
| Figure 7 · 06-evaluation L135–138 | Expansion and exact matches · fig7.pdf | artwork.json expansion + commands.csv PricedTopics through ExpansionLosses | q3/{axes.csv,other-counts.json} | displays.populate → evaluation/make_eval_figures.expansion | `make fig7` |
| Figure 8 · 06-evaluation L145–148 | Bytes and correction share · fig8.pdf | vehicle-series.json panel_a_sha256 + fig8-vertices.json + fig8-correction.csv correction_ratio | q4/scans.csv.gz + dream/parameters.py | displays.populate → evaluation/make_eval_figures.drive | `make fig8` |
| Figure 9 · 06-evaluation L158–161 | Verified build and payback · fig9.pdf | fig9-build.csv *_cpu_s + fig9-model.csv modelled_months | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | displays.populate → evaluation/make_eval_figures.cost_comparison | `make fig9` |
| Table 1 · 01-introduction L16–32 | Acquisition and nominal expansion · table1.tex | literals.csv nominal widths + author categories | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | displays.table_body → claims.collect | `make table1` |
| Table 2 · 05-access L4–13 | W1–W4 definitions · table2.tex | dream/workloads.py + dream/read_plan.py | Author definition at the cited source line | displays.table_body → claims.collect | `make table2` |
| Table 3 · 06-evaluation L7–28 | Recordings · table3.tex | literals.csv seconds, messages, GB, counts + data/manifest.csv | q1/{topics,recordings,default,components}.csv + q1/topics.csv + q1/findings/stream-types.csv | displays.table_body → claims.collect | `make table3` |
| Table 4 · 06-evaluation L38–46 | Comparisons by question · table4.tex | literals.csv comparison assignment + author protocol | Author definition at the cited source line | displays.table_body → claims.collect | `make table4` |
| Table 5 · 06-evaluation L75–82 | Storage and codecs · table5.tex | commands.csv ArchivePairs + TopicSizesSlim | q1/{topics,recordings,default,components}.csv | displays.table_body → claims.collect | `make table5` |
| Table 6 · 06-evaluation L95–102 | Stages, physical bytes, extents · table6.tex | commands.csv ReadStages + explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | displays.table_body → claims.collect | `make table6` |
| Table 7 · 06-evaluation L119–131 | Predictions and decisions · table7.tex | table7.csv selected, prediction + literals.csv counts + q3/axes.csv internal_outcome + q4/drive.csv expected, F_chosen | q3/{axes.csv,other-counts.json} + q4/drive.csv + q4/scans.csv.gz | displays.table_body → claims.collect | `make table7` |

[Display cells and coordinates](results/derived/display-values.csv) record the plot data and drawing checks. [Table 7](results/derived/table7.csv) records the selected modes. The literal and command ledgers carry the other table cells. The audit compares the numbers in both the PDF and the plot files. Tables 1, 2 and 4 use author definitions. Tables 3 and 7 combine author labels with measured values. Tables 5 and 6 expand generated commands.

## Sections, equations and algorithm

| LaTeX label | Number in main.aux | Source | Implementation | Command |
| --- | --- | --- | --- | --- |
| sec:intro | 1 | 01-introduction L1 | main.aux → numbering.counters | `make paper` |
| sec:background | 2 | 02-background L1 | main.aux → numbering.counters | `make paper` |
| sec:overview | 3 | 03-overview L8 | main.aux → numbering.counters | `make paper` |
| sec:objective | 3.1 | 03-overview L11 | main.aux → numbering.counters | `make paper` |
| eq:restore | 1 | 03-overview L31 | dream/record.py rebuild + dream/restore.py | `make test` |
| eq:objective | 2 | 03-overview L43 | dream/equations.py archive_bytes + dream/verify.py | `make q1` |
| sec:parts | 3.2 | 03-overview L47 | main.aux → numbering.counters | `make paper` |
| sec:method | 4 | 04-writer L1 | main.aux → numbering.counters | `make paper` |
| sec:library | 4.1 | 04-writer L4 | main.aux → numbering.counters | `make paper` |
| sec:binding | 4.1 | 04-writer L4 | main.aux → numbering.counters | `make paper` |
| alg:writer | 1 | 04-writer L14 | dream/build.py build | `make review-smoke` |
| sec:fitting | 4.2 | 04-writer L40 | main.aux → numbering.counters | `make paper` |
| sec:selection | 4.3 | 04-writer L64 | main.aux → numbering.counters | `make paper` |
| sec:keep | 4.3 | 04-writer L64 | main.aux → numbering.counters | `make paper` |
| sec:pays | 4.3 | 04-writer L64 | main.aux → numbering.counters | `make paper` |
| sec:corrections | 4.3 | 04-writer L64 | main.aux → numbering.counters | `make paper` |
| eq:selection | 3 | 04-writer L70 | dream/select.py certified_price, select | `make q1 ARGS="--refit"` |
| sec:bound | 4.4 | 04-writer L76 | main.aux → numbering.counters | `make paper` |
| sec:cert | 4.4 | 04-writer L76 | main.aux → numbering.counters | `make paper` |
| eq:bound | 4 | 04-writer L93 | dream/guards.py direct_wins + dream/layout.py materialize | `make test` |
| sec:layout | 5 | 05-access L1 | main.aux → numbering.counters | `make paper` |
| sec:reader | 5 | 05-access L1 | main.aux → numbering.counters | `make paper` |
| sec:records | 5.1 | 05-access L15 | main.aux → numbering.counters | `make paper` |
| sec:support | 5.2 | 05-access L22 | main.aux → numbering.counters | `make paper` |
| sec:requests | 5.2 | 05-access L22 | main.aux → numbering.counters | `make paper` |
| sec:rerender | 5.3 | 05-access L29 | main.aux → numbering.counters | `make paper` |
| sec:readrate | 5.4 | 05-access L36 | main.aux → numbering.counters | `make paper` |
| eq:read | 5 | 05-access L42 | dream/equations.py read_time + replay.csv W, rate | `make fig6 RAW=1` |
| sec:eval | 6 | 06-evaluation L1 | main.aux → numbering.counters | `make paper` |
| sec:setup | 6.1 | 06-evaluation L4 | main.aux → numbering.counters | `make paper` |
| sec:coders | 6.1 | 06-evaluation L4 | main.aux → numbering.counters | `make paper` |
| sec:removed | 6.2 | 06-evaluation L63 | main.aux → numbering.counters | `make paper` |
| sec:publicreads | 6.2 | 06-evaluation L88 | main.aux → numbering.counters | `make paper` |
| sec:principle | 6.3 | 06-evaluation L115 | main.aux → numbering.counters | `make paper` |
| sec:generalization | 6.3 | 06-evaluation L115 | main.aux → numbering.counters | `make paper` |
| sec:deploy | 6.3 | 06-evaluation L142 | main.aux → numbering.counters | `make paper` |
| sec:boundaries | 6.4 | 06-evaluation L152 | main.aux → numbering.counters | `make paper` |
| sec:exactcost | 6.4 | 06-evaluation L152 | main.aux → numbering.counters | `make paper` |
| sec:whole | 6.4 | 06-evaluation L169 | main.aux → numbering.counters | `make paper` |
| eq:mix | 6 | 06-evaluation L175 | dream/equations.py mix + claims.collect, q4/drive.csv F_B, MCAP_B | `make check-paper` |
| sec:lessons | 7 | 07-lessons L1 | main.aux → numbering.counters | `make paper` |
| sec:limits | 7 | 07-lessons L1 | main.aux → numbering.counters | `make paper` |
| sec:related | 8 | 08-related-work L1 | main.aux → numbering.counters | `make paper` |
| sec:conclusion | 9 | 09-conclusion L1 | main.aux → numbering.counters | `make paper` |

## Printed literals

Use `make check-paper` for any row. [literals.csv](results/derived/literals.csv) contains the unrounded values, printed precision, comparison rule and status. The ledger includes repeated occurrences, captions, accessibility descriptions, examples and configuration names. Cross-references use the counters above.

| Source and quantity | Printed | Derived file and column | Raw files or definition | Calculation | Command |
| --- | --- | --- | --- | --- | --- |
| 00-abstract L2 C286 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 00-abstract L2 C370 · Rendered wire share | `half` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 00-abstract L6 C4 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 00-abstract L6 C36 · DREAM vs MCAP-Zstd3, all (%) | `33` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 00-abstract L6 C107 · DREAM vs MCAP-Zstd3, de-rendered (%) | `54` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 00-abstract L6 C289 · DREAM-Max vs Best-per-topic (%) | `36` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 01-introduction L2 C309 · Workload, product or configuration name | `Robot Operating System~2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L2 C335 · Workload, product or configuration name | `ROS~2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L6 C13 · Diagram roles | `One` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L6 C39 · Diagram roles | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L10 C98 · Pixel pair and luma indices | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L10 C113 · Workload, product or configuration name | `YUV~4:2:2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L10 C190 · Pixel pair and luma indices | `0` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L10 C195 · Pixel pair and luma indices | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L12 C49 · Diagram consumers | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L12 C83 · Range bits | `16` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L12 C89 · XYZ bits | `96` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L12 C119 · Pair input bits | `32` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L12 C125 · Pair RGB bits | `48` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L18 C35 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 01-introduction L22 C65 · Nominal output/input width | `6` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L23 C78 · Nominal output/input width | `6` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L24 C79 · Nominal output/input width | `2` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L24 C90 · Workload, product or configuration name | `Freiburg3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L24 C105 · Workload, product or configuration name | `Freiburg3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L25 C9 · Workload, product or configuration name | `YUV~4:2:2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L25 C67 · Nominal output/input width | `1.5` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L27 C61 · Nominal output/input width | `1` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 01-introduction L34 C83 · Vehicles in cited estimate | `one` | literals.csv / unrounded (untraceable) | references.bib (hot), external estimate | claims.collect | `make check-paper` |
| 01-introduction L34 C134 · TB per day | `14` | literals.csv / unrounded (untraceable) | references.bib (hot), external estimate | claims.collect | `make check-paper` |
| 01-introduction L36 C128 · Nominal range | `16` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 01-introduction L36 C151 · XYZ fields | `three` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 01-introduction L36 C157 · Float width | `32` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 01-introduction L36 C594 · Per-message rendering | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L38 C40 · Design problems | `three` | literals.csv / unrounded (match) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L38 C327 · Scan example | `Third` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L38 C384 · Scan example | `single` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L40 C919 · Stored program | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L42 C18 · Contribution items | `three` | literals.csv / unrounded (match) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L44 C113 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 01-introduction L44 C174 · Rendered wire share (%) | `56` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 01-introduction L45 C310 · DREAM-Max vs fitting disabled (%) | `36` | literals.csv / unrounded (match) measurements.json q3.direct_bytes + q1.bytes.Fit | q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | claims.collect | `make check-paper` |
| 01-introduction L46 C68 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 01-introduction L46 C102 · DREAM vs MCAP-Zstd3, all (%) | `33` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 01-introduction L46 C138 · Zstd level | `3` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 01-introduction L46 C141 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 01-introduction L46 C157 · DREAM vs MCAP-Zstd3, de-rendered (%) | `54` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 01-introduction L46 C449 · New LiDARs | `two` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 01-introduction L46 C478 · Drive minutes | `ten` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 02-background L6 C3 · Driver example | `single` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L6 C205 · Driver example | `57` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L6 C225 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 02-background L8 C52 · Workload, product or configuration name | `RELLIS-3D` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L10 C125 · Timestamp example | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L10 C166 · Coordinate fields | `three` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L13 C10 · Finding number | `1` | literals.csv / unrounded (match) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L13 C13 · De-rendered topics | `Ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 02-background L13 C67 · Rendered wire share | `half` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 02-background L14 C22 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 02-background L14 C33 · Group in recorder seconds | `57` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L14 C94 · Group in recorder seconds | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L14 C139 · Clouds | `Five` | literals.csv / unrounded (match) | q1/topics.csv + q1/findings/stream-types.csv | claims.collect | `make check-paper` |
| 02-background L14 C164 · Depth | `two` | literals.csv / unrounded (match) | q1/topics.csv + q1/findings/stream-types.csv | claims.collect | `make check-paper` |
| 02-background L14 C186 · Confidence | `one` | literals.csv / unrounded (match) | q1/topics.csv + q1/findings/stream-types.csv | claims.collect | `make check-paper` |
| 02-background L14 C218 · Colour | `two` | literals.csv / unrounded (match) | q1/topics.csv + q1/findings/stream-types.csv | claims.collect | `make check-paper` |
| 02-background L18 C16 · Fields | `three` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L18 C51 · XYZ bytes | `12` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L18 C57 · Stride | `48` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L18 C80 · XYZ GB | `3.24` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L18 C96 · Scans | `2,061` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L18 C112 · Beams | `64` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L18 C121 · Columns | `2{,}048` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L18 C185 · Range field bits | `32` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L18 C202 · Nominal range bits | `16` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 02-background L20 C10 · Finding number | `2` | literals.csv / unrounded (match) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L25 C85 · Lower range cutoff (m) | `one` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L25 C104 · Bin width (degrees) | `0.1` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L25 C319 · Column origin | `zero` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L26 C29 · Occupied bins | `16` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L26 C35 · Bins | `321` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L26 C78 · Lower range cutoff (m) | `one` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L26 C126 · Even chroma (%) | `99.70` | literals.csv / unrounded (match) series.json patterns.pramuka_* | q1/findings/rendering.csv | claims.collect | `make check-paper` |
| 02-background L26 C136 · Odd chroma (%) | `63.04` | literals.csv / unrounded (match) series.json patterns.pramuka_* | q1/findings/rendering.csv | claims.collect | `make check-paper` |
| 02-background L26 C192 · Rectified even (%) | `74.85` | literals.csv / unrounded (match) series.json patterns.pramuka_* | q1/findings/rendering.csv | claims.collect | `make check-paper` |
| 02-background L26 C202 · Rectified odd (%) | `74.38` | literals.csv / unrounded (match) series.json patterns.pramuka_* | q1/findings/rendering.csv | claims.collect | `make check-paper` |
| 02-background L29 C10 · Finding number | `3` | literals.csv / unrounded (match) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L32 C134 · Sampled scans | `ten` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L32 C151 · Spacing in scans | `100` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L32 C172 · Points | `171,723` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L32 C194 · Lower range cutoff (m) | `1` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L32 C216 · Occupied bins | `16` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L32 C222 · Bins | `321` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L32 C311 · Range quantum (mm) | `2` | literals.csv / unrounded (match) series.json patterns.lidar | q1/findings/elevations.json | claims.collect | `make check-paper` |
| 02-background L34 C57 · Workload, product or configuration name | `YUV~4:2:2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L34 C75 · Pixel indices in the YUV example | `0` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L34 C81 · Pixel indices in the YUV example | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L34 C110 · Pixel indices in the YUV example | `2` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L34 C116 · Pixel indices in the YUV example | `3` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L34 C147 · Pixel indices in the YUV example | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L34 C159 · Pixel indices in the YUV example | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L34 C220 · Even chroma (%) | `99.70` | literals.csv / unrounded (match) series.json patterns.pramuka_* | q1/findings/rendering.csv | claims.collect | `make check-paper` |
| 02-background L34 C275 · Odd chroma (%) | `63.04` | literals.csv / unrounded (match) series.json patterns.pramuka_* | q1/findings/rendering.csv | claims.collect | `make check-paper` |
| 02-background L36 C10 · Finding number | `4` | literals.csv / unrounded (match) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L37 C142 · Gap before (pp) | `36.66` | literals.csv / unrounded (match) series.json patterns.pramuka_* | q1/findings/rendering.csv | claims.collect | `make check-paper` |
| 02-background L37 C151 · Gap after (pp) | `0.47` | literals.csv / unrounded (match) series.json patterns.pramuka_* | q1/findings/rendering.csv | claims.collect | `make check-paper` |
| 02-background L39 C115 · Clipping example | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 02-background L39 C158 · Ambiguous pixels (%) | `20.85` | literals.csv / unrounded (match) measurements.json findings.ambiguous_share | q1/findings/ambiguity.csv | claims.collect | `make check-paper` |
| 02-background L39 C169 · Sampled pixels | `73,728` | literals.csv / unrounded (match) measurements.json findings.ambiguous_share | q1/findings/ambiguity.csv | claims.collect | `make check-paper` |
| 03-overview L3 C53 · Point bytes | `48` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 03-overview L3 C139 · Scan count | `2,061` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 03-overview L9 C44 · Shared rendering | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 03-overview L12 C212 · Repeated payload example | `twice` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 03-overview L45 C26 · Single scan | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 03-overview L48 C44 · Topic processing | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 03-overview L52 C46 · Point bytes | `48` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 03-overview L52 C125 · Scan count | `2,061` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 03-overview L52 C143 · Shared program | `one` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 03-overview L52 C147 · Program bytes | `3,841` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 03-overview L52 C188 · Mean record B | `481,496` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 03-overview L52 C203 · Scan size (%) | `7.65` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 03-overview L54 C102 · Scans in Figure 3c | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L2 C217 · Decision stages | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L21 C30 · Program storage | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L41 C57 · Projection and colour examples | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L43 C36 · Example ordinal | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L45 C53 · Illustrative grid inputs in metres and mm | `5.002` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L45 C77 · Illustrative grid inputs in metres and mm | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L45 C89 · Illustrative grid inputs in metres and mm | `2` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L45 C224 · Range residual percentile | `99` | literals.csv / unrounded (match) | dream/families/beams.py (quanta and errors) | claims.collect | `make check-paper` |
| 04-writer L47 C96 · Beam firing | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L54 C36 · Example ordinal and YUV pair | `2` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L54 C95 · Example ordinal and YUV pair | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L54 C136 · Example ordinal and YUV pair | `0` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L54 C141 · Example ordinal and YUV pair | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L54 C192 · Example ordinal and YUV pair | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L56 C29 · Pixel mapping | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L58 C47 · RGB clipping limits | `0,255` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L60 C35 · Binary shift base | `2` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L62 C164 · Clipping limits and channel count | `0` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L62 C170 · Clipping limits and channel count | `255` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L62 C266 · Clipping limits and channel count | `three` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L65 C1 · Candidate comparison | `Two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L65 C208 · Candidate comparison | `single` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L67 C294 · Candidate costs | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L67 C333 · Candidate costs | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L72 C27 · Direct description | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L74 C85 · Candidate choice | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L79 C158 · Digest bits | `256` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 04-writer L79 C193 · Digest bits | `256` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 04-writer L81 C332 · Recorder-second group | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L81 C345 · Recorder-second group | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L83 C22 · Scans | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L83 C42 · Independent bytes | `100` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L83 C75 · First fit | `60` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L83 C82 · Second fit | `130` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L83 C103 · First guarded | `60` | literals.csv / unrounded (match) | §4.4 example L83 + dream/guards.py direct_wins | claims.collect | `make check-paper` |
| 04-writer L83 C106 · Second guarded | `100` | literals.csv / unrounded (match) | §4.4 example L83 + dream/guards.py direct_wins | claims.collect | `make check-paper` |
| 04-writer L83 C110 · Guarded group | `160` | literals.csv / unrounded (match) | §4.4 example L83 + dream/guards.py direct_wins | claims.collect | `make check-paper` |
| 04-writer L83 C134 · First direct | `110` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L83 C142 · Second direct | `40` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 04-writer L83 C178 · Direct group | `150` | literals.csv / unrounded (match) | §4.4 example L83 + dream/guards.py direct_wins | claims.collect | `make check-paper` |
| 04-writer L83 C200 · Bytes saved | `10` | literals.csv / unrounded (match) | §4.4 example L83 + dream/guards.py direct_wins | claims.collect | `make check-paper` |
| 04-writer L83 C257 · Cap per scan | `100` | literals.csv / unrounded (match) | §4.4 example L83 + dream/guards.py direct_wins | claims.collect | `make check-paper` |
| 04-writer L97 C236 · Refit floor (%) | `5` | literals.csv / unrounded (match) | dream/parameters.py, dream/select.py | claims.collect | `make check-paper` |
| 04-writer L97 C244 · Prefix multiplier | `twice` | literals.csv / unrounded (match) | dream/parameters.py, dream/select.py | claims.collect | `make check-paper` |
| 05-access L2 C104 · Record and layout | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L2 C208 · Selective workloads | `four` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 05-access L2 C389 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L2 C393 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L2 C580 · Record and layout | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L5 C14 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L5 C18 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L9 C24 · Topic window | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L9 C37 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L9 C41 · Topic window | `One` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L9 C74 · Topic window | `One` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L10 C29 · Workload, product or configuration name | `W2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L11 C28 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L11 C32 · Scan query | `One` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L12 C30 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L12 C114 · Shared support | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L16 C17 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L16 C145 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L16 C250 · Topic window | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L18 C65 · Direct group | `150` | literals.csv / unrounded (match) | §4.4 example L83 + dream/guards.py direct_wins | claims.collect | `make check-paper` |
| 05-access L18 C159 · Second direct | `40` | literals.csv / unrounded (match) | §4.4 example L83 + dream/guards.py direct_wins | claims.collect | `make check-paper` |
| 05-access L18 C384 · Workload, product or configuration name | `H.264` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L20 C102 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 05-access L20 C215 · Single message retrieval | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L23 C24 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L23 C42 · Workload, product or configuration name | `W2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L25 C38 · Scan ordinal | `123` | literals.csv / unrounded (match) clock_example.delays, all 2,231 left images | paper/evidence/rellis-clocks.csv (i, sid, stamp, ts) + q2/placement/sn810-placement.json + q1/topics.csv | claims.collect | `make check-paper` |
| 05-access L25 C51 · Nearest image ordinal | `113` | literals.csv / unrounded (match) clock_example.delays, all 2,231 left images | paper/evidence/rellis-clocks.csv (i, sid, stamp, ts) + q2/placement/sn810-placement.json + q1/topics.csv | claims.collect | `make check-paper` |
| 05-access L25 C72 · Sensor lead ms | `9.3` | literals.csv / unrounded (match) clock_example.delays, all 2,231 left images | paper/evidence/rellis-clocks.csv (i, sid, stamp, ts) + q2/placement/sn810-placement.json + q1/topics.csv | claims.collect | `make check-paper` |
| 05-access L25 C108 · Recorder lead ms | `17.6` | literals.csv / unrounded (match) clock_example.delays, all 2,231 left images | paper/evidence/rellis-clocks.csv (i, sid, stamp, ts) + q2/placement/sn810-placement.json + q1/topics.csv | claims.collect | `make check-paper` |
| 05-access L25 C195 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L27 C5 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L27 C111 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L27 C128 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L30 C79 · Reader paths | `Two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L30 C107 · Reader paths | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L32 C315 · Catalog lookup | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L34 C136 · Digest bits | `256` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 05-access L37 C26 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L37 C117 · Workload, product or configuration name | `W2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 05-access L37 C330 · Topic file | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L2 C29 · Workload, product or configuration name | `Q1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L2 C88 · Workload, product or configuration name | `Q2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L2 C136 · Workload, product or configuration name | `Q3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L2 C153 · Workload, product or configuration name | `Q4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L2 C159 · Drive minutes | `ten` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L2 C204 · Workload, product or configuration name | `Q5` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L2 C221 · Workload, product or configuration name | `Q6` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L5 C43 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L5 C163 · Public topics | `57` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L5 C240 · Drive minutes | `ten` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L5 C291 · Drive messages | `149,942` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L5 C312 · Drive GB | `91.2` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L5 C391 · Digest bits | `256` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L5 C536 · Public minutes | `25.7` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L5 C577 · One fit and one-second group | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L5 C591 · One fit and one-second group | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L5 C690 · Workload, product or configuration name | `Q4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L8 C10 · Public recordings | `Ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L12 C28 · UrbanNav LiDAR | `3` | literals.csv / unrounded (match) | q1/topics.csv + q1/findings/stream-types.csv | claims.collect | `make check-paper` |
| 06-evaluation L12 C46 · UrbanNav-HK-Tunnel seconds | `398.6` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L12 C54 · UrbanNav-HK-Tunnel messages | `196,057` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L12 C64 · UrbanNav-HK-Tunnel GB | `18.02` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L12 C72 · De-rendered LiDAR | `2` | literals.csv / unrounded (match) | q1/topics.csv + q1/findings/stream-types.csv | claims.collect | `make check-paper` |
| 06-evaluation L12 C81 · De-rendered RGB | `2` | literals.csv / unrounded (match) | q1/topics.csv + q1/findings/stream-types.csv | claims.collect | `make check-paper` |
| 06-evaluation L13 C37 · CMHT seconds | `67.1` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L13 C44 · CMHT messages | `4,700` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L13 C52 · CMHT GB | `3.33` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L14 C47 · RELLIS seconds | `206.2` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L14 C55 · RELLIS messages | `96,966` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L14 C64 · RELLIS GB | `24.90` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L15 C39 · GEODE seconds | `183.9` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L15 C47 · GEODE messages | `45,943` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L15 C56 · GEODE GB | `6.79` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L16 C44 · NarrowWide seconds | `403.0` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L16 C52 · NarrowWide messages | `108,745` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L16 C62 · NarrowWide GB | `2.13` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L17 C32 · Workload, product or configuration name | `ZED~2i` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L17 C48 · CitrusFarm seconds | `28.9` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L17 C55 · CitrusFarm messages | `1,152` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L17 C63 · CitrusFarm GB | `4.25` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L18 C1 · Workload, product or configuration name | `Freiburg3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L18 C42 · Freiburg3-far seconds | `16.1` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L18 C49 · Freiburg3-far messages | `4,104` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L18 C57 · Freiburg3-far GB | `1.00` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L19 C53 · Minimal-circles-02 seconds | `63.8` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L19 C60 · Minimal-circles-02 messages | `1,915` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L19 C68 · Minimal-circles-02 GB | `5.29` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L20 C46 · OpenLORIS-office1-1 seconds | `27.0` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L20 C53 · OpenLORIS-office1-1 messages | `809` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L20 C59 · OpenLORIS-office1-1 GB | `0.99` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L21 C36 · EuRoC seconds | `145.5` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L21 C44 · EuRoC messages | `5,824` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L21 C52 · EuRoC GB | `2.10` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L22 C28 · Total seconds | `1,540.1` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L22 C47 · Total messages | `466,215` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L22 C66 · Total GB | `68.81` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L22 C75 · Total de-rendered | `10` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L24 C92 · Workload, product or configuration name | `Q3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L27 C83 · Workload, product or configuration name | `Q3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L27 C87 · Workload, product or configuration name | `Q4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L30 C67 · Zstd level | `3` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L30 C73 · Zstd level | `19` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L30 C157 · FFV1 name | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L30 C160 · Workload, product or configuration name | `FFV1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L30 C264 · Fitting seconds | `two` | literals.csv / unrounded (match) | dream/parameters.py, dream/select.py | claims.collect | `make check-paper` |
| 06-evaluation L30 C373 · Zstd level | `3` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L32 C168 · Group in recorder seconds | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L32 C187 · De-rendered topics | `Ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L32 C201 · Recordings with de-rendered topics | `six` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L32 C235 · Recordings with no de-rendered topic | `four` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L32 C464 · CMHT reordering saving (%) | `0.02` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L34 C217 · Workload, product or configuration name | `ROS~2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L34 C283 · Zstd level | `3` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L34 C289 · Zstd level | `19` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L34 C308 · Chunk flush target MiB, see message boundary caveat | `4` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L34 C311 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L34 C323 · Workload, product or configuration name | `MCAP-Zstd19` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L34 C336 · Workload, product or configuration name | `MCAP-LZ4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L34 C411 · LZ4 name | `4` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L34 C529 · Largest pooled layout delta (%), eight recordings per codec | `0.3` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L36 C123 · Single representation | `single` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L36 C325 · Workload, product or configuration name | `FFV1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L36 C366 · Workload, product or configuration name | `H.264` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L39 C145 · Workload, product or configuration name | `Q3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L39 C213 · Workload, product or configuration name | `Q4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L39 C221 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L43 C9 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L43 C22 · Workload, product or configuration name | `Zstd19` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L43 C31 · Workload, product or configuration name | `LZ4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L43 C51 · Comparison assignment | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L43 C54 · Comparison assignment | `2` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L43 C57 · Comparison assignment | `4` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L43 C60 · Comparison assignment | `6` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L44 C37 · Comparison assignment | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L44 C40 · Comparison assignment | `6` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L45 C39 · Comparison assignment | `5` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L48 C294 · MCAP version | `1.3.1` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L48 C369 · Catalog MB | `76` | literals.csv / unrounded (match) | q2/placement/sn810-placement.json | claims.collect | `make check-paper` |
| 06-evaluation L48 C398 · Workload, product or configuration name | `W2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L48 C421 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L48 C425 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L50 C63 · Matched recordings | `five` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C142 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L50 C212 · W1 min seconds | `5` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C218 · W1 max seconds | `30` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C225 · Workload, product or configuration name | `W2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L50 C315 · W2 min messages | `2,352` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C322 · W2 max messages | `98,029` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C340 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L50 C360 · W3 anchors per recording | `100` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C409 · W3 min messages | `3` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C412 · W3 max messages | `7` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C430 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L50 C450 · W4 anchors per recording | `100` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C467 · W4 min n | `5` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C472 · W4 max n | `10` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C482 · W4 min messages | `6` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L50 C485 · W4 max messages | `30` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L52 C90 · Trials per request and reader | `once` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L52 C190 · Repeated requests (%) | `10` | literals.csv / unrounded (match) | q2/{design/units.json.gz,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L52 C210 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L52 C217 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L52 C237 · HDD maximum median multiplicative repeat difference (%) | `13` | literals.csv / unrounded (match) agreement.csv median_abs_log | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L52 C269 · NVMe maximum median multiplicative repeat difference (%) | `5` | literals.csv / unrounded (match) agreement.csv median_abs_log | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L52 C376 · Percentile, inclusive interpolation | `95` | literals.csv / unrounded (definition) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L54 C62 · Build cores | `one` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L54 C77 · Workload, product or configuration name | `i7-13700F` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L54 C92 · RAM GB | `64` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L54 C117 · Ubuntu | `22.04` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L54 C133 · Kernel | `6.8` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L54 C164 · Performance cores | `four` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L54 C230 · Workers | `four` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L54 C272 · Machine and reader thread counts | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L54 C287 · Workload, product or configuration name | `Q2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L54 C493 · Machine and reader thread counts | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L56 C1 · Storage devices | `Two` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L56 C72 · USB Gbit/s | `5` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L56 C151 · NVMe GB | `512` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L56 C162 · Workload, product or configuration name | `SN810` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L56 C347 · Purge MiB | `192` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L60 C165 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L61 C26 · DREAM vs MCAP-Zstd3, all (%) | `33` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L61 C49 · DREAM vs MCAP-Zstd3, de-rendered (%) | `54` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L61 C63 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L61 C86 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L61 C108 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L61 C156 · DREAM-Max vs fitting disabled (%) | `36` | literals.csv / unrounded (match) measurements.json q3.direct_bytes + q1.bytes.Fit | q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | claims.collect | `make check-paper` |
| 06-evaluation L65 C18 · Workload, product or configuration name | `Q1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L66 C12 · Public topics | `57` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C91 · DREAM vs MCAP-Zstd3 (%) | `33` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C97 · DREAM vs MCAP-Zstd19 (%) | `22` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C106 · DREAM vs MCAP-LZ4 (%) | `48` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C121 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L66 C133 · Workload, product or configuration name | `MCAP-Zstd19` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L66 C149 · Workload, product or configuration name | `MCAP-LZ4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L66 C189 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C245 · Cohort saved GB | `9.1` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C256 · All saved GB | `11.2` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C279 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L66 C293 · DREAM saved (%) | `54` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C332 · Complement topics | `47` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C432 · Complement vs MCAP-Zstd19 (%) | `1.2` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L66 C441 · Workload, product or configuration name | `MCAP-Zstd19` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L68 C54 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L68 C93 · Best-per-topic GB | `10.34` | literals.csv / unrounded (match) measurements.json q3.direct_bytes + q1.bytes.Fit | q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | claims.collect | `make check-paper` |
| 06-evaluation L68 C104 · Excess over DREAM (%) | `33` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L68 C181 · Paired representation choices | `twice` | literals.csv / unrounded (definition) measurements.json q3.direct_bytes + q1.bytes.Fit | q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | claims.collect | `make check-paper` |
| 06-evaluation L68 C337 · Direct price vs Best-per-topic (%) | `0.1` | literals.csv / unrounded (match) measurements.json q3.direct_bytes + q1.bytes.Fit | q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | claims.collect | `make check-paper` |
| 06-evaluation L68 C400 · Fitting enabled vs disabled (%) | `36` | literals.csv / unrounded (match) measurements.json q3.direct_bytes + q1.bytes.Fit | q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | claims.collect | `make check-paper` |
| 06-evaluation L68 C416 · Paired builds | `two` | literals.csv / unrounded (match) measurements.json q3.direct_bytes + q1.bytes.Fit | q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | claims.collect | `make check-paper` |
| 06-evaluation L68 C555 · DREAM-Max GB | `6.57` | literals.csv / unrounded (match) measurements.json q3.direct_bytes + q1.bytes.Fit | q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B) | claims.collect | `make check-paper` |
| 06-evaluation L68 C567 · Best-per-topic GB | `10.34` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L70 C63 · Confidence saving (%) | `4` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L70 C95 · RELLIS saving (%) | `61` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L70 C124 · Without RELLIS (%) | `29` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L70 C249 · GEODE saving (%) | `18` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L70 C262 · Nominal projection | `sixfold` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 06-evaluation L70 C285 · Workload, product or configuration name | `Freiburg3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L70 C303 · Freiburg3 saving (%) | `56` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L70 C318 · Nominal depth | `twofold` | literals.csv / unrounded (match) | fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions | claims.collect | `make check-paper` |
| 06-evaluation L70 C445 · Workload, product or configuration name | `Q3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L73 C26 · DREAM workers | `four` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L73 C49 · Thread count and parity | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L73 C79 · Thread count and parity | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L73 C120 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L73 C249 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L74 C22 · Selective workloads | `four` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L74 C71 · Parity | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L74 C87 · MCAP configurations | `three` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L74 C152 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L76 C30 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L79 C29 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L84 C149 · ZED left saved (%) | `29` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C153 · ZED right saved (%) | `30` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C225 · Workload, product or configuration name | `Freiburg3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L84 C281 · Depth saved (%) | `56` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C453 · Workload, product or configuration name | `Freiburg3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L84 C491 · Direct frames | `400` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C498 · All frames | `459` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C562 · Freiburg3 excess (%) | `3` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C589 · Zstd level | `19` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L84 C631 · Complement topics | `47` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C734 · Workload, product or configuration name | `H.264` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L84 C763 · Image codec gap GB | `3.3` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C774 · Complement gap GB | `3.4` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L84 C835 · Workload, product or configuration name | `H.264` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L86 C163 · Coded XOR GB | `2.1` | literals.csv / unrounded (match) series.json topics | q1/*-streams.json + q1/components.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C276 · NarrowWide XOR MB | `311.3` | literals.csv / unrounded (match) series.json topics | q1/*-streams.json + q1/components.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C290 · State MB | `251.6` | literals.csv / unrounded (match) series.json topics | q1/*-streams.json + q1/components.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C309 · State and correction components | `two` | literals.csv / unrounded (match) series.json topics | q1/*-streams.json + q1/components.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C329 · NarrowWide relative size | `half` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C337 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L86 C350 · MCAP-Zstd3 MB | `1,224.2` | literals.csv / unrounded (match) series.json topics | q1/*-streams.json + q1/components.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C540 · RELLIS scans | `2,061` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C580 · Records MB | `992.4` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C599 · Program B | `3,841` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C688 · Overhead MB | `0.3` | literals.csv / unrounded (match) | q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C889 · Minimum map savings (%) | `20` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C893 · Maximum map savings (%) | `25` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L86 C903 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L88 C70 · Workload, product or configuration name | `Q2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L89 C8 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L89 C12 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L89 C73 · Minimum paired median | `1.53` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L89 C89 · Maximum paired median | `2.60` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L89 C106 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L89 C128 · Parity | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L89 C212 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L89 C329 · Slower | `202` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L89 C367 · HDD slower | `192` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L89 C387 · UrbanNav W3 and W4 slower | `140` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L89 C399 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L89 C405 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L91 C179 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L91 C183 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L91 C248 · HDD R² (%) | `96` | literals.csv / unrounded (match) least-squares.csv R_squared, seconds_per_MB, seconds_per_extent | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L91 C284 · NVMe R² (%) | `90` | literals.csv / unrounded (match) least-squares.csv R_squared, seconds_per_MB, seconds_per_extent | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L91 C305 · Reader comparison | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L91 C377 · HDD ms/MB | `11` | literals.csv / unrounded (match) least-squares.csv R_squared, seconds_per_MB, seconds_per_extent | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L91 C399 · NVMe ms/MB | `2` | literals.csv / unrounded (match) least-squares.csv R_squared, seconds_per_MB, seconds_per_extent | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L91 C428 · HDD ms/extent | `0.30` | literals.csv / unrounded (match) least-squares.csv R_squared, seconds_per_MB, seconds_per_extent | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L91 C440 · NVMe ms/extent | `0.11` | literals.csv / unrounded (match) least-squares.csv R_squared, seconds_per_MB, seconds_per_extent | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L91 C558 · Reader comparison | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L93 C22 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L93 C26 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L93 C126 · Shared support | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L93 C232 · Workload, product or configuration name | `W3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L93 C261 · W3 relative physical bytes | `quarter` | literals.csv / unrounded (match) explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L93 C316 · W3 first delivery ratio | `three` | literals.csv / unrounded (match) explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L93 C550 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L96 C36 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L99 C69 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L104 C44 · Topic file and request | `One` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L104 C68 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L104 C241 · Workload, product or configuration name | `W4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L104 C269 · UrbanNav W4 requested bytes ratio | `half` | literals.csv / unrounded (match) trace.csv requested_B, extents | q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L104 C306 · UrbanNav W4 DREAM extents | `78` | literals.csv / unrounded (match) trace.csv requested_B, extents | q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L104 C328 · MCAP-Zstd3 extents | `26` | literals.csv / unrounded (match) trace.csv requested_B, extents | q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L104 C402 · UrbanNav W4 HDD no slower | `20` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L104 C408 · Count | `100` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L104 C431 · HDD paired p50 | `0.83` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L104 C502 · NVMe paired p50 | `2.13` | literals.csv / unrounded (match) by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L104 C638 · Topic file and request | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L106 C19 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L106 C23 · Workload, product or configuration name | `W2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L106 C168 · Workload, product or configuration name | `W1` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L106 C195 · HDD W1 MCAP-Zstd3 to_first_s ms | `95` | literals.csv / unrounded (match) explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L106 C201 · HDD W1 DREAM to_first_s ms | `156` | literals.csv / unrounded (match) explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L106 C232 · HDD W1 MCAP-Zstd3 tail_s ms | `401` | literals.csv / unrounded (match) explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L106 C239 · HDD W1 DREAM tail_s ms | `82` | literals.csv / unrounded (match) explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L106 C247 · Workload, product or configuration name | `W2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L106 C335 · Startup HDD DREAM MB | `56.8` | literals.csv / unrounded (match) explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L106 C347 · Startup HDD DREAM extents | `135` | literals.csv / unrounded (match) explanation.csv to_first_s, tail_s, physical_read_B, extents | q2/timed/{complete.json,*/trials.jsonl.gz} + q2/audits/trace/*/*/summary.json | claims.collect | `make check-paper` |
| 06-evaluation L106 C436 · Startup DREAM ms | `1,159` | literals.csv / unrounded (match) absolute.csv p50, p95 | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L106 C466 · Startup MCAP-Zstd3 ms | `97` | literals.csv / unrounded (match) absolute.csv p50, p95 | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L106 C527 · One startup per replay | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L106 C627 · DREAM HDD | `5.7` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L106 C664 · DREAM NVMe | `35.3` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L106 C694 · MCAP HDD min | `3.0` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L106 C701 · MCAP HDD max | `4.0` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L106 C717 · MCAP NVMe min | `13.1` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L106 C725 · MCAP NVMe max | `18.7` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L110 C74 · DREAM workers | `four` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L110 C97 · DREAM workers | `4` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L111 C40 · HDD minimum (%) | `5` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L111 C45 · HDD maximum (%) | `54` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L111 C91 · NVMe minimum (%) | `89` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L111 C97 · NVMe maximum (%) | `98` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C19 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L113 C130 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L113 C344 · DREAM workers | `4` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L113 C401 · RELLIS bytes (%) | `27` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C409 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L113 C439 · RELLIS rate ratio | `3.8` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C484 · Citrus depth bytes (%) | `71` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C500 · Citrus depth rate ratio | `1.13` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C567 · RELLIS NVMe DREAM | `39.3` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C598 · Four-worker ceiling | `40.1` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C758 · One-worker comparison | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L113 C775 · One-worker comparison | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L113 C821 · One-worker ceiling | `10.0` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C857 · RELLIS NVMe MCAP-Zstd3 | `12.7` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L113 C870 · Workload, product or configuration name | `Q6` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L116 C18 · Workload, product or configuration name | `Q3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L117 C300 · Hesai scans | `300` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L117 C317 · Hesai groups | `30` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L117 C320 · Recorder seconds per group | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L117 C391 · Direct MB | `370.4` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L117 C400 · Fitted MB | `246.8` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L117 C414 · Hesai saved (%) | `33` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L117 C423 · Livox scans | `157` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L117 C440 · Livox groups | `16` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L117 C490 · Vehicle predictions | `eight` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L125 C7 · Workload, product or configuration name | `Pandar64` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L125 C17 · Hesai scans | `300` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L126 C13 · Livox scans | `157` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L127 C41 · Duration s | `600` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L128 C14 · Hesai scans | `6,001` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L129 C1 · Cameras | `Two` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L130 C1 · Chunked | `Five` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L133 C327 · Expansion boundary or leading bits | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L133 C498 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L133 C574 · RELLIS Y (%) | `82` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L133 C609 · GEODE Y (%) | `49` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L133 C722 · Minimum LiDAR savings (%) | `40` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L133 C735 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L133 C766 · UrbanNav and NarrowWide lower Y (%) | `15` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L133 C770 · Upper Y (%) | `21` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L133 C856 · Expansion boundary or leading bits | `zero` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L137 C76 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L137 C199 · Priced both ways | `31` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L138 C18 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L138 C58 · Expansion boundary | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L138 C66 · PricedTopics | `31` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L138 C109 · FittedWins | `14` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L138 C120 · ResolvedWins | `13` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L138 C158 · ExpansionWins | `11` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L138 C182 · Expansion boundary | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L138 C235 · ExpansionLosses | `Seven` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L138 C269 · Expansion boundary | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L140 C173 · X upper | `1` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L140 C233 · Hesai saved (%) | `33` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L140 C244 · X lower | `0.86` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L140 C268 · UrbanNav left Y (%) | `1` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L140 C421 · Direct near ties | `four` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L140 C446 · Largest tie (%) | `0.1` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L140 C456 · Remaining direct | `three` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L140 C490 · CitrusFarm rectified | `two` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L140 C590 · Expansion boundary | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L140 C793 · Maximum extra program | `one` | literals.csv / unrounded (definition) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 06-evaluation L142 C65 · Workload, product or configuration name | `Q4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L143 C185 · Initial projection | `one` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L143 C205 · Vehicle minutes | `ten` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L147 C10 · Programs | `One` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L147 C29 · Scans | `6,001` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L147 C95 · Zstd level | `3` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L148 C16 · Programs | `single` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L148 C38 · Scans | `6,001` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L148 C75 · Median record MB | `half` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L148 C169 · Correction minimum (%) | `2.2` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L148 C177 · Correction maximum (%) | `4.9` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L148 C200 · Refit threshold (%) | `6.5` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C36 · Fitting interval | `two` | literals.csv / unrounded (match) | dream/parameters.py, dream/select.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C59 · Scans | `6,001` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C167 · Median scan vs recorded (%) | `8` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C195 · Median scan vs per-scan Zstd3 | `third` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C229 · Zstd level | `3` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C393 · Correction on P (%) | `3.2` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C428 · Correction minimum (%) | `2.2` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C433 · Correction maximum (%) | `4.9` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C503 · First minute (%) | `3.5` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C513 · Last minute (%) | `3.4` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C542 · Multiplier | `twice` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C570 · Refit threshold (%) | `6.5` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C585 · Threshold relative to Zstd3 | `quarter` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C612 · Per-scan median Zstd3 share (%) | `25` | literals.csv / unrounded (match) fig8-correction.csv correction_B, original_B + measurements.json q4 | q4/scans.csv.gz + dream/parameters.py | claims.collect | `make check-paper` |
| 06-evaluation L150 C768 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L150 C793 · Camera image topics | `two` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L150 C857 · Workload, product or configuration name | `Q6` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L154 C18 · Workload, product or configuration name | `Q5` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L154 C66 · Workload, product or configuration name | `Q3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L154 C73 · Workload, product or configuration name | `Q4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L154 C134 · One-time search | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L156 C39 · Fixed-choice seconds | `ten` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C242 · DREAM faster builds | `nine` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C396 · Pooled fit CPU-s/s | `0.005` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C451 · Extraction vs MCAP-Zstd3 encode | `twice` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C457 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L156 C547 · Workload, product or configuration name | `Freiburg3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L156 C572 · Zstd level | `19` | literals.csv / unrounded (match) | q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py | claims.collect | `make check-paper` |
| 06-evaluation L156 C593 · Depth coder | `9.3` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C608 · Depth DREAM | `9.4` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C645 · Depth Best-per-topic | `12.4` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C711 · ZED Best-per-topic mean | `5.6` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C731 · Right DREAM | `0.75` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C737 · Left DREAM | `1.03` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C819 · Main Best-per-topic | `0.072` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L156 C832 · Main DREAM | `0.254` | literals.csv / unrounded (match) series.json build + measurements.json q5 | q5/topics.csv | claims.collect | `make check-paper` |
| 06-evaluation L160 C128 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L160 C220 · Shared search | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L161 C59 · Full payback | `13.2` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L161 C75 · Known choices (months) | `one` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L161 C92 · Shared payback | `2.2` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L161 C108 · Recordings sharing search | `ten` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L161 C174 · Share per recording | `one` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L163 C58 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L165 C48 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L165 C127 · Search fraction numerator | `1` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L167 C6 · USD per hour | `0.085` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C41 · USD per GiB-month | `0.023` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C89 · Fixed months | `1.0` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C93 · Search months | `12.2` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C182 · Fixed months | `one` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C223 · Recordings sharing search | `ten` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C361 · IA months | `1.8` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C369 · Glacier months | `5.8` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C385 · IA price | `0.0125` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C398 · Glacier price | `0.004` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C426 · Disk months | `12.6` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L167 C458 · Replicas | `three` | literals.csv / unrounded (match) series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | claims.collect | `make check-paper` |
| 06-evaluation L169 C80 · Workload, product or configuration name | `Q6` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L170 C109 · Cost allocation | `once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L177 C26 · Workload, product or configuration name | `Q4` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L177 C57 · Camera weight (%) | `80` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L177 C65 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L177 C96 · Camera ratio (%) | `70` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L177 C125 · LiDAR ratio (%) | `34` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L177 C158 · Camera weight | `0.80` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L177 C168 · Camera ratio | `0.70` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L177 C173 · LiDAR weight | `0.20` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L177 C183 · LiDAR ratio | `0.34` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L177 C195 · Full drive incl. small topics | `0.63` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |
| 06-evaluation L179 C5 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C33 · Rendered wire share (%) | `56` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C70 · Cohort MCAP-Zstd3 share | `half` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C78 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L179 C104 · DREAM cohort saving (%) | `54` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C134 · Cohort contribution (pp) | `27` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C144 · All saving (%) | `33` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C347 · Min saved (%) | `6` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C350 · Max saved (%) | `29` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C421 · Minimal-circles saving (%) | `3` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C436 · CMHT excess (%) | `0.22` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C513 · Zstd19 maximum excess (%) | `7` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L179 C527 · Workload, product or configuration name | `MCAP-Zstd19` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L179 C553 · Workload, product or configuration name | `Freiburg3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L181 C150 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L181 C164 · More CPU topics | `nine` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L181 C172 · De-rendered topics | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 06-evaluation L181 C184 · Pooled DREAM W | `0.040` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L181 C197 · Pooled MCAP-Zstd3 W | `0.019` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L181 C269 · Workload, product or configuration name | `Q2` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 06-evaluation L181 C307 · DREAM workers | `four` | literals.csv / unrounded (match) | q2/{host.json,timed/complete.json} | claims.collect | `make check-paper` |
| 06-evaluation L181 C327 · ZED right DREAM | `81.3` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L181 C357 · ZED right MCAP-Zstd3 | `59.5` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 06-evaluation L181 C384 · ZED right W ratio | `3.25` | literals.csv / unrounded (match) replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio | q2/timed/{complete.json,*/trials.jsonl.gz} | claims.collect | `make check-paper` |
| 07-lessons L2 C311 · Temporal conjunction | `Once` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 08-related-work L2 C119 · Prior system classes | `two` | literals.csv / unrounded (definition) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 08-related-work L6 C131 · Values per vector | `1,024` | literals.csv / unrounded (untraceable) | references.bib (alp), external vector length | claims.collect | `make check-paper` |
| 09-conclusion L2 C82 · Public recordings | `ten` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 09-conclusion L2 C155 · Rendered wire share | `half` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 09-conclusion L2 C510 · DREAM vs MCAP-Zstd3, all (%) | `33` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 09-conclusion L2 C525 · Workload, product or configuration name | `MCAP-Zstd3` | literals.csv / unrounded (identifier) | Author definition at the cited source line | claims.positions | `make check-paper` |
| 09-conclusion L2 C631 · DREAM vs MCAP-Zstd3, de-rendered (%) | `54` | literals.csv / unrounded (match) measurements.json q1 | q1/{topics,recordings,default,components}.csv | claims.collect | `make check-paper` |
| 09-conclusion L2 C875 · New LiDARs | `two` | literals.csv / unrounded (match) measurements.json q3 | q3/{axes.csv,other-counts.json} | claims.collect | `make check-paper` |
| 09-conclusion L2 C918 · Fitting seconds | `two` | literals.csv / unrounded (match) | dream/parameters.py, dream/select.py | claims.collect | `make check-paper` |
| 09-conclusion L2 C939 · Drive minutes | `ten` | literals.csv / unrounded (match) measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | claims.collect | `make check-paper` |

## Macro definitions and uses

Each row links to [commands.csv](results/derived/commands.csv) by command name. The `value` column is the regenerated body. `printed` preserves the source body. Names with no section line have no direct invocation in the prose.

For the Q2 rows, **timed** means `q2/timed/complete.json` (used entries) and `q2/timed/*/trials.jsonl.gz`. **Paired** selects `by-request.csv / value`, `paired.csv / p50, p95, no_slower` and `by-recording.csv`. **Reader** selects `absolute.csv` and `measurements.json / q2.selective` for the device, pattern, reader and metric in the command. **Replay** selects `replay.csv / rate, W, read_B, recorded_s` and `geomeans.csv / rate_ratio`. All rows use `commands.csv / value` keyed by the macro.

| Definition and use | Printed value or TeX cells | Derived file and column | Raw files | Script and function | Command |
| --- | --- | --- | --- | --- | --- |
| fig/raw/data/deployment-values.tex L1 `\DeployBestGB` | `29.803` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L2 `\DeployDuration` | `600.1` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L3 `\DeployExact` | `149942` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L4 `\DeployFastGB` 06-evaluation L150 | `28.780` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L5 `\DeployFastMCAP` | `0.6294` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L6 `\DeployHesaiFastMCAP` | `0.3367` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L7 `\DeployHesaiFitShare` | `100.00\%` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L8 `\DeployHesaiZstdNineteenGB` | `8.328` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz + q4/drive-zstd19.json | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L9 `\DeployMCAPGB` 06-evaluation L150 | `45.725` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L10 `\DeployMessages` | `149942` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L11 `\DeployOriginalGB` | `91.202` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L12 `\DeployRefits` | `0` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L13 `\DeployRenderedShare` | `39.42\%` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L14 `\DeploySizeBest` | `0.8043` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L15 `\DeploySizeGB` | `23.970` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz | make_values.drive | `make check-paper` |
| fig/raw/data/deployment-values.tex L16 `\DeployZstdNineteenCandidateSumGB` | `41.110` | value ← measurements.json q4 | q4/drive.csv + q4/scans.csv.gz + q4/drive-zstd19.json | make_values.drive | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L2 `\ScanSpeedDisk` 00-abstract L6, 01-introduction L46, 06-evaluation L93, 09-conclusion L2 | `1.68` | value ← Paired | timed | read_values.selective → q2.add → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L3 `\HistorySpeedDisk` 06-evaluation L93 | `1.92` | value ← Paired | timed | read_values.selective → q2.add → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L4 `\TopicMeanDisk` 06-evaluation L113 | `2.51` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L5 `\ScanSpeedFlash` 00-abstract L6, 01-introduction L46, 06-evaluation L93, 09-conclusion L2 | `2.22` | value ← Paired | timed | read_values.selective → q2.add → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L6 `\HistorySpeedFlash` 06-evaluation L93 | `2.42` | value ← Paired | timed | read_values.selective → q2.add → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L7 `\TopicMeanFlash` 06-evaluation L113 | `2.43` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L8 `\ReadMedian` 06-evaluation L89 | `2.15` | value ← Paired | timed | read_values.selective → q2.add → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L9 `\ReadStages` 06-evaluation L102 | `HDD & W1 & 156 & \textbf{82} & \textbf{18.9} & 71 & \textbf{95} & 401 & 35.8 & 21\\ & W2 & 1,016 & \textbf{11,417} & \textbf{792} & 2,092 & \textbf{153} & 18,910 & 1,190 & 1,979\\ & W3 & \textbf{23} & \textbf{33} & \textbf{1.5} & 25 & 71 & 85 & 6.0 & 17\\ & W4 & \textbf{24} & \textbf{51} & \textbf{3.1} & 26 & 69 & 111 & 7.3 & 22\\ & Startup & 1,138 & -- & 56.8 & 135 & \textbf{88} & -- & \textbf{2.5} & 4\\ \midrule NVMe & W1 & 21.1 & \textbf{29} & \textbf{18.8} & 71 & \textbf{18.0} & 72 & 29.4 & 21\\ & W2 & 321 & \textbf{1,531} & \textbf{792} & 2,092 & \textbf{29} & 4,393 & 1,190 & 1,979\\ & W3 & \textbf{1.1} & \textbf{6.8} & \textbf{1.6} & 25 & 10.7 & 14.0 & 5.0 & 17\\ & W4 & \textbf{1.2} & \textbf{8.1} & \textbf{3.0} & 26 & 10.7 & 22.4 & 6.5 & 22\\ & Startup & 105 & -- & 95.0 & 135 & \textbf{12.5} & -- & \textbf{2.0} & 4\\` | value ← explanation.csv to_first_s, tail_s, physical_read_B, extents | timed + q2/audits/trace/*/*/summary.json | read_values.times → displays.derive + prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L21 `\FractionDisk` 06-evaluation L113 | `5--54\%` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L22 `\FractionFlash` 06-evaluation L113 | `89--98\%` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays → prepare-summary.py | `make check-paper` |
| fig/raw/data/evaluation-summary.tex L23 `\ArchivePairs` 06-evaluation L82 | `\multicolumn{6}{@{}l}{\emph{LiDAR points}}\\ RELLIS & 4,161.0 & 1,168.8 & 2,516.1 & 992.7 & LAZ\\ GEODE & 1,681.3 & 917.1 & 978.4 & 799.0 & LAZ\\ UrbanNav right & 673.8 & 382.3 & 521.3 & 358.1 & LAZ\\ UrbanNav main & 3,637.1 & 1,749.1 & 2,502.8 & 1,612.0 & Regroup\\ NarrowWide & 1,224.2 & 564.2 & 852.4 & 535.2 & LAZ\\ \multicolumn{6}{@{}l}{\emph{Depth and confidence}}\\ Citrus confidence & 938.2 & 749.8 & 696.9 & 670.8 & fpzip\\ Citrus depth & 416.5 & 313.0 & 377.4 & 277.5 & fpzip\\ Freiburg3 & 31.7 & 17.0 & 16.4 & 7.2 & Zstd 19\\ \multicolumn{6}{@{}l}{\emph{Colour images (UrbanNav)}}\\ ZED left & 2,045.8 & 954.3 & 937.7 & 664.8 & JPEG XL\\ ZED right & 2,023.4 & 940.1 & 936.5 & 652.1 & JPEG XL\\ \midrule \textbf{Ten topics} & 16,833.0 & 7,755.8 & 10,335.9 & 6,569.4 & \\` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes → prepare-summary.py | `make check-paper` |
| fig/raw/data/final-values.tex L1 `\AllBest` | `21.8` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L2 `\AllFast` 01-introduction L46, 06-evaluation L66, 09-conclusion L2 | `22.6` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L3 `\AllFastMCAP` | `0.67` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L4 `\AllMCAP` | `33.8` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L5 `\AllSize` | `18.1` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L6 `\AllSizeBest` | `0.83` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L7 `\BuildFullPayback` 06-evaluation L167 | `13.2` | value ← series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | measurements.costs | `make check-paper` |
| fig/raw/data/final-values.tex L8 `\BuildMCAPPerSecond` 06-evaluation L156 | `0.11` | value ← series.json build + measurements.json q5 | q5/topics.csv | measurements.costs | `make check-paper` |
| fig/raw/data/final-values.tex L9 `\BuildSearchCPU` 06-evaluation L163 | `123,907` | value ← series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | measurements.costs | `make check-paper` |
| fig/raw/data/final-values.tex L10 `\BuildSearchPerSecond` 06-evaluation L163 | `80` | value ← series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | measurements.costs | `make check-paper` |
| fig/raw/data/final-values.tex L11 `\BuildSearchRoundedCPU` | `123,900` | value ← series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | measurements.costs | `make check-paper` |
| fig/raw/data/final-values.tex L12 `\BuildSearchUSD` | `2.93` | value ← series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | measurements.costs | `make check-paper` |
| fig/raw/data/final-values.tex L13 `\BuildSharedPayback` 06-evaluation L167 | `2.2` | value ← series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | measurements.costs | `make check-paper` |
| fig/raw/data/final-values.tex L14 `\ComplementBest` 06-evaluation L84 | `11.4` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L15 `\ComplementCount` | `47` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L16 `\ComplementFast` 06-evaluation L84 | `14.9` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L17 `\ComplementMCAP` | `17.0` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L18 `\ComplementSize` | `11.6` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L19 `\CueAgreements` | `18` | value ← measurements.json q3 | q3/{axes.csv,other-counts.json} | measurements.sensors | `make check-paper` |
| fig/raw/data/final-values.tex L20 `\DecidableTopics` | `20` | value ← measurements.json q3 | q3/{axes.csv,other-counts.json} | measurements.sensors | `make check-paper` |
| fig/raw/data/final-values.tex L21 `\FitFastMCAP` | `0.46` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L22 `\FitSizeBest` | `0.64` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/final-values.tex L24 `\PricedTopics` 06-evaluation L140 | `31` | value ← priced_groups, total_groups, fitted_B, direct_B, X_lower, X_upper | q3/axes.csv | make_values.expansion_counts | `make check-paper` |
| fig/raw/data/final-values.tex L25 `\FittedWins` 06-evaluation L140 | `14` | value ← priced_groups, total_groups, fitted_B, direct_B, X_lower, X_upper | q3/axes.csv | make_values.expansion_counts | `make check-paper` |
| fig/raw/data/final-values.tex L26 `\ResolvedWins` 06-evaluation L140 | `13` | value ← priced_groups, total_groups, fitted_B, direct_B, X_lower, X_upper | q3/axes.csv | make_values.expansion_counts | `make check-paper` |
| fig/raw/data/final-values.tex L27 `\ExpansionWins` 06-evaluation L140 | `11` | value ← priced_groups, total_groups, fitted_B, direct_B, X_lower, X_upper | q3/axes.csv | make_values.expansion_counts | `make check-paper` |
| fig/raw/data/final-values.tex L28 `\ExpansionLosses` 06-evaluation L140 | `7` | value ← priced_groups, total_groups, fitted_B, direct_B, X_lower, X_upper | q3/axes.csv | make_values.expansion_counts | `make check-paper` |
| fig/raw/data/public-results.tex L1 `\RellisFidelity` | `75.64/73.85/96.27` | value ← bit_exact / count by field | q1/findings/word-counts.csv | measurements.findings | `make check-paper` |
| fig/raw/data/q2-values.tex L1 `\QtwoAllTopicRows` | `RELLIS & DREAM & 1,168.8 & 0.100 & 39.88 & 16.51 & 39.27\\ & Zstd3 & 4,161.0 & 0.073 & 13.73 & 4.34 & 12.73\\ & Zstd19 & 3,464.5 & 0.086 & 11.69 & 4.96 & 11.04\\ & LZ4 & 5,515.3 & 0.053 & 18.76 & 4.38 & 16.50\\ GEODE & DREAM & 917.1 & 0.055 & 71.66 & 15.57 & 69.48\\ & Zstd3 & 1,681.3 & 0.036 & 28.11 & 7.03 & 26.09\\ & Zstd19 & 1,309.0 & 0.038 & 25.99 & 10.97 & 24.31\\ & LZ4 & 2,307.3 & 0.026 & 39.10 & 8.08 & 34.00\\ UrbanNav right & DREAM & 382.3 & 0.009 & 416.45 & 107.00 & 404.17\\ & Zstd3 & 673.8 & 0.004 & 283.74 & 30.47 & 210.60\\ & Zstd19 & 611.1 & 0.004 & 244.77 & 30.47 & 190.88\\ & LZ4 & 819.3 & 0.002 & 426.51 & 21.48 & 269.39\\ UrbanNav main & DREAM & 1,749.1 & 0.043 & 89.65 & 25.65 & 89.26\\ & Zstd3 & 3,637.1 & 0.019 & 52.56 & 10.92 & 44.38\\ & Zstd19 & 3,236.5 & 0.024 & 41.09 & 11.71 & 36.55\\ & LZ4 & 4,448.4 & 0.013 & 79.24 & 5.85 & 60.91\\ NarrowWide & DREAM & 564.2 & 0.014 & 272.89 & 79.58 & 269.20\\ & Zstd3 & 1,224.2 & 0.006 & 165.23 & 18.56 & 138.86\\ & Zstd19 & 1,092.1 & 0.008 & 132.20 & 26.55 & 113.75\\ & LZ4 & 1,453.8 & 0.004 & 253.33 & 20.01 & 186.01\\ Citrus confid. & DREAM & 749.8 & 0.059 & 66.13 & 3.22 & 61.42\\ & Zstd3 & 938.2 & 0.048 & 21.03 & 2.71 & 18.04\\ & Zstd19 & 935.3 & 0.056 & 17.97 & 2.74 & 15.15\\ & LZ4 & 1,051.9 & 0.030 & 33.32 & 3.16 & 24.23\\ Citrus depth & DREAM & 313.0 & 0.051 & 74.75 & 6.52 & 73.87\\ & Zstd3 & 416.5 & 0.039 & 25.73 & 5.75 & 22.70\\ & Zstd19 & 402.7 & 0.044 & 22.62 & 5.97 & 20.42\\ & LZ4 & 505.7 & 0.030 & 32.85 & 6.18 & 27.31\\ Freiburg3 & DREAM & 17.0 & 0.027 & 138.77 & 64.79 & 138.18\\ & Zstd3 & 31.7 & 0.038 & 26.29 & 18.48 & 25.18\\ & Zstd19 & 16.4 & 0.030 & 33.61 & 23.40 & 32.87\\ & LZ4 & 76.0 & 0.031 & 31.95 & 18.58 & 29.05\\ ZED left & DREAM & 954.3 & 0.047 & 84.45 & 45.06 & 82.72\\ & Zstd3 & 2,045.8 & 0.014 & 69.09 & 17.22 & 59.64\\ & Zstd19 & 1,508.5 & 0.017 & 57.60 & 19.98 & 51.82\\ & LZ4 & 2,691.7 & 0.011 & 89.68 & 9.00 & 72.02\\ ZED right & DREAM & 940.1 & 0.047 & 82.87 & 45.76 & 81.26\\ & Zstd3 & 2,023.4 & 0.014 & 69.06 & 17.20 & 59.54\\ & Zstd19 & 1,493.7 & 0.017 & 58.09 & 20.20 & 51.90\\ & LZ4 & 2,668.4 & 0.011 & 89.42 & 8.76 & 72.59\\` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L42 `\QtwoAnchorsHDDCMHTPairedPfiftySpeedup` | `1.3459` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L43 `\QtwoAnchorsHDDCount` 06-evaluation L50 | `1,035` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L44 `\QtwoAnchorsHDDGeodePairedPfiftySpeedup` | `2.0163` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L45 `\QtwoAnchorsHDDLzFourCMHTPairedPfiftySpeedup` | `1.6779` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L46 `\QtwoAnchorsHDDLzFourCount` | `1,035` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L47 `\QtwoAnchorsHDDLzFourGeodePairedPfiftySpeedup` | `1.9744` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L48 `\QtwoAnchorsHDDLzFourMaxRecordingMedianSpeedup` | `2.6924` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L49 `\QtwoAnchorsHDDLzFourMinRecordingMedianSpeedup` | `1.0613` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L50 `\QtwoAnchorsHDDLzFourNarrowWidePairedPfiftySpeedup` | `2.6924` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L51 `\QtwoAnchorsHDDLzFourNoSlower` | `919` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L52 `\QtwoAnchorsHDDLzFourPairedMaxSpeedup` | `6.8701` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L53 `\QtwoAnchorsHDDLzFourPairedPfiftySpeedup` | `1.852` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L54 `\QtwoAnchorsHDDLzFourPairedPninetyfiveSpeedup` | `3.335` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L55 `\QtwoAnchorsHDDLzFourPfiftySpeedup` | `1.852` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L56 `\QtwoAnchorsHDDLzFourPninetyfiveSpeedup` | `3.335` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L57 `\QtwoAnchorsHDDLzFourRellisPairedPfiftySpeedup` | `2.0848` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L58 `\QtwoAnchorsHDDLzFourUrbanNavPairedPfiftySpeedup` | `1.0613` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L59 `\QtwoAnchorsHDDMaxRecordingMedianSpeedup` | `2.9243` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L60 `\QtwoAnchorsHDDMinRecordingMedianSpeedup` | `0.88945` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L61 `\QtwoAnchorsHDDNarrowWidePairedPfiftySpeedup` | `2.9243` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L62 `\QtwoAnchorsHDDNoSlower` | `843` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L63 `\QtwoAnchorsHDDNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L64 `\QtwoAnchorsHDDPairedMaxSpeedup` | `7.7814` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L65 `\QtwoAnchorsHDDPairedPfiftySpeedup` | `1.8198` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L66 `\QtwoAnchorsHDDPairedPninetyfiveSpeedup` | `3.4907` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L67 `\QtwoAnchorsHDDPfiftySpeedup` | `1.8198` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L68 `\QtwoAnchorsHDDPninetyfiveSpeedup` | `3.4907` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L69 `\QtwoAnchorsHDDRellisPairedPfiftySpeedup` | `2.1537` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L70 `\QtwoAnchorsHDDUrbanNavPairedPfiftySpeedup` | `0.88945` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L71 `\QtwoAnchorsHDDZstdNineteenCMHTPairedPfiftySpeedup` | `1.2492` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L72 `\QtwoAnchorsHDDZstdNineteenCount` | `1,035` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L73 `\QtwoAnchorsHDDZstdNineteenGeodePairedPfiftySpeedup` | `1.5569` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L74 `\QtwoAnchorsHDDZstdNineteenMaxRecordingMedianSpeedup` | `2.4006` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L75 `\QtwoAnchorsHDDZstdNineteenMinRecordingMedianSpeedup` | `0.88908` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L76 `\QtwoAnchorsHDDZstdNineteenNarrowWidePairedPfiftySpeedup` | `2.4006` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L77 `\QtwoAnchorsHDDZstdNineteenNoSlower` | `834` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L78 `\QtwoAnchorsHDDZstdNineteenPairedMaxSpeedup` | `6.4423` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L79 `\QtwoAnchorsHDDZstdNineteenPairedPfiftySpeedup` | `1.493` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L80 `\QtwoAnchorsHDDZstdNineteenPairedPninetyfiveSpeedup` | `2.9643` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L81 `\QtwoAnchorsHDDZstdNineteenPfiftySpeedup` | `1.493` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L82 `\QtwoAnchorsHDDZstdNineteenPninetyfiveSpeedup` | `2.9643` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L83 `\QtwoAnchorsHDDZstdNineteenRellisPairedPfiftySpeedup` | `1.847` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L84 `\QtwoAnchorsHDDZstdNineteenUrbanNavPairedPfiftySpeedup` | `0.88908` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L85 `\QtwoAnchorsHDDZstdThreeCMHTPairedPfiftySpeedup` | `1.3459` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L86 `\QtwoAnchorsHDDZstdThreeCount` | `1,035` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L87 `\QtwoAnchorsHDDZstdThreeGeodePairedPfiftySpeedup` | `2.0163` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L88 `\QtwoAnchorsHDDZstdThreeMaxRecordingMedianSpeedup` | `2.9243` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L89 `\QtwoAnchorsHDDZstdThreeMinRecordingMedianSpeedup` | `0.88945` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L90 `\QtwoAnchorsHDDZstdThreeNarrowWidePairedPfiftySpeedup` | `2.9243` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L91 `\QtwoAnchorsHDDZstdThreeNoSlower` | `843` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L92 `\QtwoAnchorsHDDZstdThreePairedMaxSpeedup` | `7.7814` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L93 `\QtwoAnchorsHDDZstdThreePairedPfiftySpeedup` | `1.8198` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L94 `\QtwoAnchorsHDDZstdThreePairedPninetyfiveSpeedup` | `3.4907` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L95 `\QtwoAnchorsHDDZstdThreePfiftySpeedup` | `1.8198` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L96 `\QtwoAnchorsHDDZstdThreePninetyfiveSpeedup` | `3.4907` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L97 `\QtwoAnchorsHDDZstdThreeRellisPairedPfiftySpeedup` | `2.1537` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L98 `\QtwoAnchorsHDDZstdThreeUrbanNavPairedPfiftySpeedup` | `0.88945` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L99 `\QtwoAnchorsNVMeCMHTPairedPfiftySpeedup` | `2.2332` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L100 `\QtwoAnchorsNVMeCount` | `1,035` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L101 `\QtwoAnchorsNVMeGeodePairedPfiftySpeedup` | `2.2485` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L102 `\QtwoAnchorsNVMeLzFourCMHTPairedPfiftySpeedup` | `1.8882` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L103 `\QtwoAnchorsNVMeLzFourCount` | `1,035` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L104 `\QtwoAnchorsNVMeLzFourGeodePairedPfiftySpeedup` | `2.0009` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L105 `\QtwoAnchorsNVMeLzFourMaxRecordingMedianSpeedup` | `3.8823` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L106 `\QtwoAnchorsNVMeLzFourMinRecordingMedianSpeedup` | `1.6665` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L107 `\QtwoAnchorsNVMeLzFourNarrowWidePairedPfiftySpeedup` | `3.8823` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L108 `\QtwoAnchorsNVMeLzFourNoSlower` | `1,019` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L109 `\QtwoAnchorsNVMeLzFourPairedMaxSpeedup` | `9.3191` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L110 `\QtwoAnchorsNVMeLzFourPairedPfiftySpeedup` | `2.0535` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L111 `\QtwoAnchorsNVMeLzFourPairedPninetyfiveSpeedup` | `4.4495` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L112 `\QtwoAnchorsNVMeLzFourPfiftySpeedup` | `2.0535` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L113 `\QtwoAnchorsNVMeLzFourPninetyfiveSpeedup` | `4.4495` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L114 `\QtwoAnchorsNVMeLzFourRellisPairedPfiftySpeedup` | `2.4258` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L115 `\QtwoAnchorsNVMeLzFourUrbanNavPairedPfiftySpeedup` | `1.6665` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L116 `\QtwoAnchorsNVMeMaxRecordingMedianSpeedup` | `4.2959` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L117 `\QtwoAnchorsNVMeMinRecordingMedianSpeedup` | `1.7695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L118 `\QtwoAnchorsNVMeNarrowWidePairedPfiftySpeedup` | `4.2959` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L119 `\QtwoAnchorsNVMeNoSlower` | `1,025` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L120 `\QtwoAnchorsNVMeNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L121 `\QtwoAnchorsNVMePairedMaxSpeedup` | `9.3327` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L122 `\QtwoAnchorsNVMePairedPfiftySpeedup` | `2.2791` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L123 `\QtwoAnchorsNVMePairedPninetyfiveSpeedup` | `4.8848` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L124 `\QtwoAnchorsNVMePfiftySpeedup` | `2.2791` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L125 `\QtwoAnchorsNVMePninetyfiveSpeedup` | `4.8848` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L126 `\QtwoAnchorsNVMeRellisPairedPfiftySpeedup` | `2.8308` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L127 `\QtwoAnchorsNVMeUrbanNavPairedPfiftySpeedup` | `1.7695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L128 `\QtwoAnchorsNVMeZstdNineteenCMHTPairedPfiftySpeedup` | `2.2494` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L129 `\QtwoAnchorsNVMeZstdNineteenCount` | `1,035` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L130 `\QtwoAnchorsNVMeZstdNineteenGeodePairedPfiftySpeedup` | `2.323` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L131 `\QtwoAnchorsNVMeZstdNineteenMaxRecordingMedianSpeedup` | `4.7263` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L132 `\QtwoAnchorsNVMeZstdNineteenMinRecordingMedianSpeedup` | `1.8438` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L133 `\QtwoAnchorsNVMeZstdNineteenNarrowWidePairedPfiftySpeedup` | `4.7263` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L134 `\QtwoAnchorsNVMeZstdNineteenNoSlower` | `1,024` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L135 `\QtwoAnchorsNVMeZstdNineteenPairedMaxSpeedup` | `9.2912` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L136 `\QtwoAnchorsNVMeZstdNineteenPairedPfiftySpeedup` | `2.3391` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L137 `\QtwoAnchorsNVMeZstdNineteenPairedPninetyfiveSpeedup` | `5.2486` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L138 `\QtwoAnchorsNVMeZstdNineteenPfiftySpeedup` | `2.3391` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L139 `\QtwoAnchorsNVMeZstdNineteenPninetyfiveSpeedup` | `5.2486` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L140 `\QtwoAnchorsNVMeZstdNineteenRellisPairedPfiftySpeedup` | `3.0445` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L141 `\QtwoAnchorsNVMeZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.8438` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L142 `\QtwoAnchorsNVMeZstdThreeCMHTPairedPfiftySpeedup` | `2.2332` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L143 `\QtwoAnchorsNVMeZstdThreeCount` | `1,035` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L144 `\QtwoAnchorsNVMeZstdThreeGeodePairedPfiftySpeedup` | `2.2485` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L145 `\QtwoAnchorsNVMeZstdThreeMaxRecordingMedianSpeedup` | `4.2959` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L146 `\QtwoAnchorsNVMeZstdThreeMinRecordingMedianSpeedup` | `1.7695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L147 `\QtwoAnchorsNVMeZstdThreeNarrowWidePairedPfiftySpeedup` | `4.2959` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L148 `\QtwoAnchorsNVMeZstdThreeNoSlower` | `1,025` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L149 `\QtwoAnchorsNVMeZstdThreePairedMaxSpeedup` | `9.3327` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L150 `\QtwoAnchorsNVMeZstdThreePairedPfiftySpeedup` | `2.2791` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L151 `\QtwoAnchorsNVMeZstdThreePairedPninetyfiveSpeedup` | `4.8848` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L152 `\QtwoAnchorsNVMeZstdThreePfiftySpeedup` | `2.2791` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L153 `\QtwoAnchorsNVMeZstdThreePninetyfiveSpeedup` | `4.8848` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L154 `\QtwoAnchorsNVMeZstdThreeRellisPairedPfiftySpeedup` | `2.8308` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L155 `\QtwoAnchorsNVMeZstdThreeUrbanNavPairedPfiftySpeedup` | `1.7695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L156 `\QtwoAnchorsPooledCMHTPairedPfiftySpeedup` | `1.7907` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L157 `\QtwoAnchorsPooledCount` 06-evaluation L89 | `2,070` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L158 `\QtwoAnchorsPooledGeodePairedPfiftySpeedup` | `2.1792` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L159 `\QtwoAnchorsPooledLzFourCMHTPairedPfiftySpeedup` | `1.7902` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L160 `\QtwoAnchorsPooledLzFourCount` | `2,070` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L161 `\QtwoAnchorsPooledLzFourGeodePairedPfiftySpeedup` | `1.9866` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L162 `\QtwoAnchorsPooledLzFourMaxRecordingMedianSpeedup` | `2.957` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L163 `\QtwoAnchorsPooledLzFourMinRecordingMedianSpeedup` | `1.1827` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L164 `\QtwoAnchorsPooledLzFourNarrowWidePairedPfiftySpeedup` | `2.957` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L165 `\QtwoAnchorsPooledLzFourNoSlower` | `1,938` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L166 `\QtwoAnchorsPooledLzFourPairedMaxSpeedup` | `9.3191` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L167 `\QtwoAnchorsPooledLzFourPairedPfiftySpeedup` | `1.9785` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L168 `\QtwoAnchorsPooledLzFourPairedPninetyfiveSpeedup` | `4.1477` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L169 `\QtwoAnchorsPooledLzFourPfiftySpeedup` | `1.9785` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L170 `\QtwoAnchorsPooledLzFourPninetyfiveSpeedup` | `4.1477` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L171 `\QtwoAnchorsPooledLzFourRellisPairedPfiftySpeedup` | `2.1887` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L172 `\QtwoAnchorsPooledLzFourUrbanNavPairedPfiftySpeedup` | `1.1827` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L173 `\QtwoAnchorsPooledMaxRecordingMedianSpeedup` | `3.2227` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L174 `\QtwoAnchorsPooledMinRecordingMedianSpeedup` | `1.1059` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L175 `\QtwoAnchorsPooledNarrowWidePairedPfiftySpeedup` | `3.2227` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L176 `\QtwoAnchorsPooledNoSlower` 06-evaluation L89 | `1,868` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L177 `\QtwoAnchorsPooledNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L178 `\QtwoAnchorsPooledPairedMaxSpeedup` | `9.3327` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L179 `\QtwoAnchorsPooledPairedPfiftySpeedup` | `2.1508` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L180 `\QtwoAnchorsPooledPairedPninetyfiveSpeedup` | `4.5632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L181 `\QtwoAnchorsPooledPfiftySpeedup` | `2.1508` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L182 `\QtwoAnchorsPooledPninetyfiveSpeedup` | `4.5632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L183 `\QtwoAnchorsPooledRellisPairedPfiftySpeedup` | `2.3043` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L184 `\QtwoAnchorsPooledUrbanNavPairedPfiftySpeedup` | `1.1059` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L185 `\QtwoAnchorsPooledZstdNineteenCMHTPairedPfiftySpeedup` | `1.6746` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L186 `\QtwoAnchorsPooledZstdNineteenCount` | `2,070` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L187 `\QtwoAnchorsPooledZstdNineteenGeodePairedPfiftySpeedup` | `2.0905` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L188 `\QtwoAnchorsPooledZstdNineteenMaxRecordingMedianSpeedup` | `3.1438` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L189 `\QtwoAnchorsPooledZstdNineteenMinRecordingMedianSpeedup` | `1.1303` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L190 `\QtwoAnchorsPooledZstdNineteenNarrowWidePairedPfiftySpeedup` | `3.1438` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L191 `\QtwoAnchorsPooledZstdNineteenNoSlower` | `1,858` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L192 `\QtwoAnchorsPooledZstdNineteenPairedMaxSpeedup` | `9.2912` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L193 `\QtwoAnchorsPooledZstdNineteenPairedPfiftySpeedup` | `2.0235` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L194 `\QtwoAnchorsPooledZstdNineteenPairedPninetyfiveSpeedup` | `4.8434` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L195 `\QtwoAnchorsPooledZstdNineteenPfiftySpeedup` | `2.0235` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L196 `\QtwoAnchorsPooledZstdNineteenPninetyfiveSpeedup` | `4.8434` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L197 `\QtwoAnchorsPooledZstdNineteenRellisPairedPfiftySpeedup` | `1.9808` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L198 `\QtwoAnchorsPooledZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.1303` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L199 `\QtwoAnchorsPooledZstdThreeCMHTPairedPfiftySpeedup` | `1.7907` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L200 `\QtwoAnchorsPooledZstdThreeCount` | `2,070` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L201 `\QtwoAnchorsPooledZstdThreeGeodePairedPfiftySpeedup` | `2.1792` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L202 `\QtwoAnchorsPooledZstdThreeMaxRecordingMedianSpeedup` | `3.2227` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L203 `\QtwoAnchorsPooledZstdThreeMinRecordingMedianSpeedup` | `1.1059` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L204 `\QtwoAnchorsPooledZstdThreeNarrowWidePairedPfiftySpeedup` | `3.2227` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L205 `\QtwoAnchorsPooledZstdThreeNoSlower` | `1,868` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L206 `\QtwoAnchorsPooledZstdThreePairedMaxSpeedup` | `9.3327` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L207 `\QtwoAnchorsPooledZstdThreePairedPfiftySpeedup` | `2.1508` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L208 `\QtwoAnchorsPooledZstdThreePairedPninetyfiveSpeedup` | `4.5632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L209 `\QtwoAnchorsPooledZstdThreePfiftySpeedup` | `2.1508` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L210 `\QtwoAnchorsPooledZstdThreePninetyfiveSpeedup` | `4.5632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L211 `\QtwoAnchorsPooledZstdThreeRellisPairedPfiftySpeedup` | `2.3043` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L212 `\QtwoAnchorsPooledZstdThreeUrbanNavPairedPfiftySpeedup` | `1.1059` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L213 `\QtwoCpuCitrusDepthDream` | `0.051272` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L214 `\QtwoCpuCitrusDepthLzFour` | `0.030437` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L215 `\QtwoCpuCitrusDepthRatio` | `1.3192` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L216 `\QtwoCpuCitrusDepthStock` | `0.038867` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L217 `\QtwoCpuCitrusDepthZstdNineteen` | `0.044208` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L218 `\QtwoCpuCitrusDepthZstdThree` | `0.038867` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L219 `\QtwoCpuConfidenceDream` | `0.059264` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L220 `\QtwoCpuConfidenceLzFour` | `0.030017` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L221 `\QtwoCpuConfidenceRatio` | `1.2464` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L222 `\QtwoCpuConfidenceStock` | `0.047549` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L223 `\QtwoCpuConfidenceZstdNineteen` | `0.055636` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L224 `\QtwoCpuConfidenceZstdThree` | `0.047549` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L225 `\QtwoCpuFreiburgDream` | `0.026804` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L226 `\QtwoCpuFreiburgLzFour` | `0.031302` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L227 `\QtwoCpuFreiburgRatio` | `0.70467` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L228 `\QtwoCpuFreiburgStock` | `0.038038` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L229 `\QtwoCpuFreiburgZstdNineteen` | `0.029752` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L230 `\QtwoCpuFreiburgZstdThree` | `0.038038` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L231 `\QtwoCpuGeodeDream` | `0.055319` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L232 `\QtwoCpuGeodeLzFour` | `0.025575` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L233 `\QtwoCpuGeodeRatio` | `1.5553` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L234 `\QtwoCpuGeodeStock` | `0.035569` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L235 `\QtwoCpuGeodeZstdNineteen` | `0.038476` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L236 `\QtwoCpuGeodeZstdThree` | `0.035569` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L237 `\QtwoCpuNarrowWideDream` | `0.013875` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L238 `\QtwoCpuNarrowWideLzFour` | `0.0039475` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L239 `\QtwoCpuNarrowWideRatio` | `2.2926` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L240 `\QtwoCpuNarrowWideStock` | `0.0060521` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L241 `\QtwoCpuNarrowWideZstdNineteen` | `0.0075623` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L242 `\QtwoCpuNarrowWideZstdThree` | `0.0060521` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L243 `\QtwoCpuPooledDream` | `0.0398` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L244 `\QtwoCpuPooledLzFour` | `0.013976` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L245 `\QtwoCpuPooledRatio` | `2.0566` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L246 `\QtwoCpuPooledStock` | `0.019353` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L247 `\QtwoCpuPooledZstdNineteen` | `0.022848` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L248 `\QtwoCpuPooledZstdThree` | `0.019353` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L249 `\QtwoCpuRatioHigh` | `3.2547` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L250 `\QtwoCpuRatioLow` | `0.70467` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L251 `\QtwoCpuRellisDream` | `0.099699` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L252 `\QtwoCpuRellisLzFour` | `0.053308` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L253 `\QtwoCpuRellisRatio` | `1.3689` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L254 `\QtwoCpuRellisStock` | `0.072829` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L255 `\QtwoCpuRellisZstdNineteen` | `0.085566` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L256 `\QtwoCpuRellisZstdThree` | `0.072829` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L257 `\QtwoCpuUrbanMainDream` | `0.043038` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L258 `\QtwoCpuUrbanMainLzFour` | `0.01262` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L259 `\QtwoCpuUrbanMainRatio` | `2.262` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L260 `\QtwoCpuUrbanMainStock` | `0.019027` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L261 `\QtwoCpuUrbanMainZstdNineteen` | `0.024333` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L262 `\QtwoCpuUrbanMainZstdThree` | `0.019027` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L263 `\QtwoCpuUrbanRightDream` | `0.0087807` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L264 `\QtwoCpuUrbanRightLzFour` | `0.0023444` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L265 `\QtwoCpuUrbanRightRatio` | `2.4914` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L266 `\QtwoCpuUrbanRightStock` | `0.0035244` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L267 `\QtwoCpuUrbanRightZstdNineteen` | `0.0040855` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L268 `\QtwoCpuUrbanRightZstdThree` | `0.0035244` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L269 `\QtwoCpuZedLeftDream` | `0.046602` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L270 `\QtwoCpuZedLeftLzFour` | `0.01115` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L271 `\QtwoCpuZedLeftRatio` | `3.2196` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L272 `\QtwoCpuZedLeftStock` | `0.014474` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L273 `\QtwoCpuZedLeftZstdNineteen` | `0.017362` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L274 `\QtwoCpuZedLeftZstdThree` | `0.014474` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L275 `\QtwoCpuZedRightDream` | `0.04713` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L276 `\QtwoCpuZedRightLzFour` | `0.01118` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L277 `\QtwoCpuZedRightRatio` | `3.2547` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L278 `\QtwoCpuZedRightStock` | `0.014481` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L279 `\QtwoCpuZedRightZstdNineteen` | `0.017214` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L280 `\QtwoCpuZedRightZstdThree` | `0.014481` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L281 `\QtwoExplanationRows` | `W1 & HDD & DREAM & 17.60 & 16.74 & 155.6 & 81.59 & 144.7 & 18.88 & 8 & 121.5 & 71 & 18.44 & 42.18 & 1,120.5\\ W1 & HDD & Zstd3 & 18.35 & 0.00267 & 94.59 & 400.8 & 167.9 & 35.81 & 1 & 154 & 21 & 25.80 & 3,620.1 & 1,088.9\\ W1 & HDD & Zstd19 & 13.66 & 0.00329 & 65.98 & 331.6 & 163.8 & 30.82 & 1 & 154 & 21.5 & 22.53 & 2,998.8 & 1,079.7\\ W1 & HDD & LZ4 & 16.09 & 0.00288 & 98.64 & 532.9 & 199.4 & 43.06 & 1 & 153 & 20.5 & 30.39 & 4,661.4 & 1,066.3\\ W2 & HDD & DREAM & 13.85 & 184.6 & 1,015.9 & 11,417.2 & 7,069.5 & 792.3 & 8 & 7,281 & 2,092 & 797.1 & 200.0 & 1,152.2\\ W2 & HDD & Zstd3 & 28.57 & 184.4 & 153.0 & 18,909.8 & 7,742.8 & 1,189.9 & 2 & 7,334 & 1,979 & 1,192.5 & 5,408.5 & 1,090.0\\ W2 & HDD & Zstd19 & 18.30 & 175.0 & 145.6 & 12,965.0 & 6,319.2 & 985.6 & 2 & 7,340 & 1,979 & 988.2 & 4,501.2 & 1,119.5\\ W2 & HDD & LZ4 & 33.16 & 223.6 & 168.2 & 15,761.8 & 6,806.7 & 1,532.6 & 2 & 7,335 & 1,980 & 1,535.2 & 6,927.9 & 1,087.7\\ W3 & HDD & DREAM & 24.11 & 30.76 & 23.17 & 32.54 & 31.75 & 1.53 & 8 & 26 & 25 & 1.50 & 52.45 & 1,075.5\\ W3 & HDD & Zstd3 & 29.05 & 31.59 & 70.96 & 85.43 & 53.25 & 6.02 & 2 & 66 & 17 & 4.45 & 3,982.0 & 1,077.1\\ W3 & HDD & Zstd19 & 23.95 & 30.39 & 54.03 & 74.62 & 52.76 & 5.49 & 2 & 66 & 17 & 3.95 & 3,279.0 & 1,082.9\\ W3 & HDD & LZ4 & 31.37 & 33.19 & 73.99 & 94.95 & 50.74 & 7.59 & 2 & 66 & 17 & 5.74 & 5,336.5 & 1,079.3\\ W4 & HDD & DREAM & 24.39 & 22.47 & 23.64 & 50.59 & 64.93 & 3.07 & 8 & 29 & 26 & 2.87 & 45.39 & 1,082.7\\ W4 & HDD & Zstd3 & 31.11 & 27.66 & 68.57 & 110.5 & 68.01 & 7.31 & 2 & 78 & 22 & 6.12 & 3,850.8 & 1,082.3\\ W4 & HDD & Zstd19 & 24.53 & 28.14 & 54.50 & 94.20 & 67.75 & 6.72 & 2 & 78 & 22 & 5.45 & 3,177.0 & 1,079.7\\ W4 & HDD & LZ4 & 30.08 & 29.72 & 74.05 & 123.2 & 67.55 & 9.16 & 2 & 78 & 22 & 7.79 & 5,134.0 & 1,081.2\\ first & HDD & DREAM & 22.31 & 0.00162 & 1,137.9 & 0.00109 & 228.8 & 56.77 & 5.5 & 199.5 & 134.5 & 111.2 & 2.98 & 1,211.7\\ first & HDD & Zstd3 & 16.03 & 0.00281 & 87.74 & 0.00079 & 30.04 & 2.46 & 1 & 26 & 4 & 1.80 & 3,285.8 & 990.1\\ first & HDD & Zstd19 & 13.05 & 0.00357 & 71.60 & 0.00077 & 31.56 & 2.46 & 1 & 26 & 4 & 1.54 & 2,837.2 & 1,122.3\\ first & HDD & LZ4 & 13.74 & 0.00298 & 84.10 & 0.00088 & 24.41 & 3.51 & 1 & 25.5 & 4 & 2.67 & 4,767.2 & 987.4\\ W1 & NVMe & DREAM & 2.09 & 0.386 & 21.08 & 28.87 & 85.83 & 18.80 & 8 & 121.5 & 71 & 18.44 & 42.18 & 1,100.7\\ W1 & NVMe & Zstd3 & 0.124 & 0.00071 & 18.05 & 71.83 & 100.6 & 29.39 & 1 & 154 & 21 & 25.80 & 3,620.1 & 1,054.9\\ W1 & NVMe & Zstd19 & 0.125 & 0.00070 & 18.32 & 79.99 & 117.5 & 25.92 & 1 & 154 & 21.5 & 22.53 & 2,998.8 & 1,039.7\\ W1 & NVMe & LZ4 & 0.120 & 0.00076 & 15.57 & 66.69 & 85.73 & 33.84 & 1 & 153 & 20.5 & 30.39 & 4,661.4 & 1,059.6\\ W2 & NVMe & DREAM & 2.05 & 38.41 & 320.6 & 1,531.0 & 6,185.3 & 792.3 & 8 & 7,281 & 2,092 & 797.1 & 200.0 & 1,160.7\\ W2 & NVMe & Zstd3 & 0.336 & 32.68 & 29.34 & 4,393.0 & 4,117.6 & 1,189.9 & 2 & 7,334 & 1,979 & 1,192.5 & 5,408.5 & 1,053.8\\ W2 & NVMe & Zstd19 & 0.296 & 33.13 & 30.22 & 4,715.9 & 4,443.8 & 985.6 & 2 & 7,340 & 1,979 & 988.2 & 4,501.2 & 1,069.7\\ W2 & NVMe & LZ4 & 0.314 & 33.85 & 42.65 & 3,493.0 & 3,165.4 & 1,532.6 & 2 & 7,335 & 1,980 & 1,535.2 & 6,927.9 & 1,091.2\\ W3 & NVMe & DREAM & 2.10 & 0.747 & 1.12 & 6.82 & 9.71 & 1.61 & 8 & 26 & 25 & 1.50 & 52.45 & 1,065.5\\ W3 & NVMe & Zstd3 & 0.343 & 0.929 & 10.70 & 13.97 & 19.57 & 4.96 & 2 & 66 & 17 & 4.45 & 3,982.0 & 1,071.0\\ W3 & NVMe & Zstd19 & 0.330 & 0.934 & 10.69 & 15.10 & 20.51 & 4.39 & 2 & 66 & 17 & 3.95 & 3,279.0 & 1,071.0\\ W3 & NVMe & LZ4 & 0.340 & 0.928 & 10.71 & 11.57 & 17.64 & 6.28 & 2 & 66 & 17 & 5.74 & 5,336.5 & 1,071.0\\ W4 & NVMe & DREAM & 2.10 & 1.01 & 1.17 & 8.07 & 23.16 & 3.04 & 8 & 29 & 26 & 2.87 & 45.39 & 1,065.5\\ W4 & NVMe & Zstd3 & 0.340 & 1.28 & 10.74 & 22.44 & 39.49 & 6.46 & 2 & 78 & 22 & 6.12 & 3,850.8 & 1,065.5\\ W4 & NVMe & Zstd19 & 0.326 & 1.27 & 10.67 & 22.49 & 40.17 & 5.94 & 2 & 78 & 22 & 5.45 & 3,177.0 & 1,054.8\\ W4 & NVMe & LZ4 & 0.332 & 1.31 & 10.71 & 17.20 & 37.79 & 8.21 & 2 & 78 & 22 & 7.79 & 5,134.0 & 1,079.4\\ first & NVMe & DREAM & 1.01 & 0.00063 & 105.3 & 0.00088 & 232.2 & 95.03 & 5.5 & 199.5 & 134.5 & 111.2 & 2.98 & 1,109.6\\ first & NVMe & Zstd3 & 0.147 & 0.00084 & 12.52 & 0.00044 & 11.74 & 2.04 & 1 & 26 & 4 & 1.80 & 3,285.8 & 1,099.5\\ first & NVMe & Zstd19 & 0.124 & 0.00079 & 12.68 & 0.00036 & 11.66 & 1.76 & 1 & 26 & 4 & 1.54 & 2,837.2 & 1,043.7\\ first & NVMe & LZ4 & 0.127 & 0.00084 & 11.33 & 0.00057 & 10.37 & 2.89 & 1 & 25.5 & 4 & 2.67 & 4,767.2 & 1,041.4\\` | value ← explanation.csv to_first_s, tail_s, physical_read_B, extents | timed + q2/audits/trace/*/*/summary.json | read_values.reads | `make check-paper` |
| fig/raw/data/q2-values.tex L322 `\QtwoFigureDevices` | `HDD and NVMe` | value ← paired.csv device | q2/host.json + q2/timed/complete.json | read_analysis.DEVICES → read_values.reads | `make check-paper` |
| fig/raw/data/q2-values.tex L323 `\QtwoFirstHDDBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L324 `\QtwoFirstHDDBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L325 `\QtwoFirstHDDBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L326 `\QtwoFirstHDDBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L327 `\QtwoFirstHDDBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L328 `\QtwoFirstHDDBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L329 `\QtwoFirstHDDBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L330 `\QtwoFirstHDDBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L331 `\QtwoFirstHDDBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L332 `\QtwoFirstHDDCMHTPairedPfiftySpeedup` | `0.041739` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L333 `\QtwoFirstHDDCitrusFarmPairedPfiftySpeedup` | `0.10206` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L334 `\QtwoFirstHDDCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L335 `\QtwoFirstHDDDreamAfterResolveMS` | `1137.9` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L336 `\QtwoFirstHDDDreamCpuSeconds` | `0.22879` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L337 `\QtwoFirstHDDDreamMaxMS` | `2877.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L338 `\QtwoFirstHDDDreamMaxRSSMiB` | `1329.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L339 `\QtwoFirstHDDDreamMedianRSSMiB` | `1211.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L340 `\QtwoFirstHDDDreamOpenMS` | `22.309` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L341 `\QtwoFirstHDDDreamPfiftyMS` | `1158.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L342 `\QtwoFirstHDDDreamPhysicalMB` | `56.771` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L343 `\QtwoFirstHDDDreamPninetyfiveMS` | `2428.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L344 `\QtwoFirstHDDDreamResolveMS` | `0.0016175` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L345 `\QtwoFirstHDDDreamTailMS` | `0.0010925` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L346 `\QtwoFirstHDDDreamToFirstMS` | `1137.9` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L347 `\QtwoFirstHDDEuRoCPairedPfiftySpeedup` | `0.12971` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L348 `\QtwoFirstHDDFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L349 `\QtwoFirstHDDFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L350 `\QtwoFirstHDDFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L351 `\QtwoFirstHDDFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L352 `\QtwoFirstHDDFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L353 `\QtwoFirstHDDFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L354 `\QtwoFirstHDDFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L355 `\QtwoFirstHDDFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L356 `\QtwoFirstHDDFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L357 `\QtwoFirstHDDFreiburgPairedPfiftySpeedup` | `0.13195` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L358 `\QtwoFirstHDDGeodePairedPfiftySpeedup` | `0.10662` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L359 `\QtwoFirstHDDLzFourAfterResolveMS` | `84.096` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L360 `\QtwoFirstHDDLzFourCMHTPairedPfiftySpeedup` | `0.12007` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L361 `\QtwoFirstHDDLzFourCitrusFarmPairedPfiftySpeedup` | `0.073914` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L362 `\QtwoFirstHDDLzFourCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L363 `\QtwoFirstHDDLzFourCpuSeconds` | `0.024414` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L364 `\QtwoFirstHDDLzFourEuRoCPairedPfiftySpeedup` | `0.12699` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L365 `\QtwoFirstHDDLzFourFreiburgPairedPfiftySpeedup` | `0.072222` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L366 `\QtwoFirstHDDLzFourGeodePairedPfiftySpeedup` | `0.10286` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L367 `\QtwoFirstHDDLzFourMaxMS` | `129.31` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L368 `\QtwoFirstHDDLzFourMaxRSSMiB` | `1266.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L369 `\QtwoFirstHDDLzFourMaxRecordingMedianSpeedup` | `0.54145` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L370 `\QtwoFirstHDDLzFourMedianRSSMiB` | `987.38` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L371 `\QtwoFirstHDDLzFourMinRecordingMedianSpeedup` | `0.014114` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L372 `\QtwoFirstHDDLzFourMinimalPairedPfiftySpeedup` | `0.30255` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L373 `\QtwoFirstHDDLzFourNarrowWidePairedPfiftySpeedup` | `0.014114` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L374 `\QtwoFirstHDDLzFourNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L375 `\QtwoFirstHDDLzFourOpenLorisPairedPfiftySpeedup` | `0.54145` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L376 `\QtwoFirstHDDLzFourOpenMS` | `13.743` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L377 `\QtwoFirstHDDLzFourPairedMaxSpeedup` | `0.54145` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L378 `\QtwoFirstHDDLzFourPairedPfiftySpeedup` | `0.088389` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L379 `\QtwoFirstHDDLzFourPairedPninetyfiveSpeedup` | `0.43394` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L380 `\QtwoFirstHDDLzFourPfiftyMS` | `103.67` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L381 `\QtwoFirstHDDLzFourPfiftySpeedup` | `0.088389` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L382 `\QtwoFirstHDDLzFourPhysicalMB` | `3.5103` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L383 `\QtwoFirstHDDLzFourPninetyfiveMS` | `128.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L384 `\QtwoFirstHDDLzFourPninetyfiveSpeedup` | `0.43394` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L385 `\QtwoFirstHDDLzFourRellisPairedPfiftySpeedup` | `0.028958` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L386 `\QtwoFirstHDDLzFourResolveMS` | `0.002978` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L387 `\QtwoFirstHDDLzFourTailMS` | `0.00088252` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L388 `\QtwoFirstHDDLzFourToFirstMS` | `84.1` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L389 `\QtwoFirstHDDLzFourUrbanNavPairedPfiftySpeedup` | `0.038226` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L390 `\QtwoFirstHDDMaxRecordingMedianSpeedup` | `0.45554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L391 `\QtwoFirstHDDMinRecordingMedianSpeedup` | `0.032466` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L392 `\QtwoFirstHDDMinimalPairedPfiftySpeedup` | `0.40444` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L393 `\QtwoFirstHDDNarrowWidePairedPfiftySpeedup` | `0.034843` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L394 `\QtwoFirstHDDNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L395 `\QtwoFirstHDDNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L396 `\QtwoFirstHDDOpenLorisPairedPfiftySpeedup` | `0.45554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L397 `\QtwoFirstHDDPairedMaxSpeedup` | `0.45554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L398 `\QtwoFirstHDDPairedPfiftySpeedup` | `0.10434` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L399 `\QtwoFirstHDDPairedPninetyfiveSpeedup` | `0.43255` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L400 `\QtwoFirstHDDParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L401 `\QtwoFirstHDDParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L402 `\QtwoFirstHDDParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L403 `\QtwoFirstHDDParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L404 `\QtwoFirstHDDParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L405 `\QtwoFirstHDDParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L406 `\QtwoFirstHDDParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L407 `\QtwoFirstHDDParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L408 `\QtwoFirstHDDParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L409 `\QtwoFirstHDDPfiftySpeedup` | `0.10434` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L410 `\QtwoFirstHDDPninetyfiveSpeedup` | `0.43255` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L411 `\QtwoFirstHDDRellisPairedPfiftySpeedup` | `0.066113` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L412 `\QtwoFirstHDDStockAfterResolveMS` | `87.738` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L413 `\QtwoFirstHDDStockCpuSeconds` | `0.030038` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L414 `\QtwoFirstHDDStockMaxMS` | `171.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L415 `\QtwoFirstHDDStockMaxRSSMiB` | `1485.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L416 `\QtwoFirstHDDStockMedianRSSMiB` | `990.09` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L417 `\QtwoFirstHDDStockOpenMS` | `16.03` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L418 `\QtwoFirstHDDStockPfiftyMS` | `96.933` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L419 `\QtwoFirstHDDStockPhysicalMB` | `2.4637` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L420 `\QtwoFirstHDDStockPninetyfiveMS` | `154.42` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L421 `\QtwoFirstHDDStockResolveMS` | `0.002813` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L422 `\QtwoFirstHDDStockTailMS` | `0.00079101` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L423 `\QtwoFirstHDDStockToFirstMS` | `87.741` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L424 `\QtwoFirstHDDUrbanNavPairedPfiftySpeedup` | `0.032466` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L425 `\QtwoFirstHDDZstdNineteenAfterResolveMS` | `71.604` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L426 `\QtwoFirstHDDZstdNineteenCMHTPairedPfiftySpeedup` | `0.070313` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L427 `\QtwoFirstHDDZstdNineteenCitrusFarmPairedPfiftySpeedup` | `0.092758` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L428 `\QtwoFirstHDDZstdNineteenCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L429 `\QtwoFirstHDDZstdNineteenCpuSeconds` | `0.031556` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L430 `\QtwoFirstHDDZstdNineteenEuRoCPairedPfiftySpeedup` | `0.10818` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L431 `\QtwoFirstHDDZstdNineteenFreiburgPairedPfiftySpeedup` | `0.051014` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L432 `\QtwoFirstHDDZstdNineteenGeodePairedPfiftySpeedup` | `0.070814` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L433 `\QtwoFirstHDDZstdNineteenMaxMS` | `155.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L434 `\QtwoFirstHDDZstdNineteenMaxRSSMiB` | `1266.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L435 `\QtwoFirstHDDZstdNineteenMaxRecordingMedianSpeedup` | `0.47157` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L436 `\QtwoFirstHDDZstdNineteenMedianRSSMiB` | `1122.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L437 `\QtwoFirstHDDZstdNineteenMinRecordingMedianSpeedup` | `0.027838` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L438 `\QtwoFirstHDDZstdNineteenMinimalPairedPfiftySpeedup` | `0.30617` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L439 `\QtwoFirstHDDZstdNineteenNarrowWidePairedPfiftySpeedup` | `0.027838` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L440 `\QtwoFirstHDDZstdNineteenNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L441 `\QtwoFirstHDDZstdNineteenOpenLorisPairedPfiftySpeedup` | `0.47157` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L442 `\QtwoFirstHDDZstdNineteenOpenMS` | `13.052` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L443 `\QtwoFirstHDDZstdNineteenPairedMaxSpeedup` | `0.47157` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L444 `\QtwoFirstHDDZstdNineteenPairedPfiftySpeedup` | `0.070563` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L445 `\QtwoFirstHDDZstdNineteenPairedPninetyfiveSpeedup` | `0.39714` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L446 `\QtwoFirstHDDZstdNineteenPfiftyMS` | `86.392` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L447 `\QtwoFirstHDDZstdNineteenPfiftySpeedup` | `0.070563` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L448 `\QtwoFirstHDDZstdNineteenPhysicalMB` | `2.4637` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L449 `\QtwoFirstHDDZstdNineteenPninetyfiveMS` | `131.87` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L450 `\QtwoFirstHDDZstdNineteenPninetyfiveSpeedup` | `0.39714` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L451 `\QtwoFirstHDDZstdNineteenRellisPairedPfiftySpeedup` | `0.035373` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L452 `\QtwoFirstHDDZstdNineteenResolveMS` | `0.0035745` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L453 `\QtwoFirstHDDZstdNineteenTailMS` | `0.00077402` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L454 `\QtwoFirstHDDZstdNineteenToFirstMS` | `71.607` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L455 `\QtwoFirstHDDZstdNineteenUrbanNavPairedPfiftySpeedup` | `0.035785` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L456 `\QtwoFirstHDDZstdThreeAfterResolveMS` | `87.738` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L457 `\QtwoFirstHDDZstdThreeCMHTPairedPfiftySpeedup` | `0.041739` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L458 `\QtwoFirstHDDZstdThreeCitrusFarmPairedPfiftySpeedup` | `0.10206` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L459 `\QtwoFirstHDDZstdThreeCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L460 `\QtwoFirstHDDZstdThreeCpuSeconds` | `0.030038` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L461 `\QtwoFirstHDDZstdThreeEuRoCPairedPfiftySpeedup` | `0.12971` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L462 `\QtwoFirstHDDZstdThreeFreiburgPairedPfiftySpeedup` | `0.13195` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L463 `\QtwoFirstHDDZstdThreeGeodePairedPfiftySpeedup` | `0.10662` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L464 `\QtwoFirstHDDZstdThreeMaxMS` | `171.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L465 `\QtwoFirstHDDZstdThreeMaxRSSMiB` | `1485.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L466 `\QtwoFirstHDDZstdThreeMaxRecordingMedianSpeedup` | `0.45554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L467 `\QtwoFirstHDDZstdThreeMedianRSSMiB` | `990.09` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L468 `\QtwoFirstHDDZstdThreeMinRecordingMedianSpeedup` | `0.032466` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L469 `\QtwoFirstHDDZstdThreeMinimalPairedPfiftySpeedup` | `0.40444` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L470 `\QtwoFirstHDDZstdThreeNarrowWidePairedPfiftySpeedup` | `0.034843` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L471 `\QtwoFirstHDDZstdThreeNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L472 `\QtwoFirstHDDZstdThreeOpenLorisPairedPfiftySpeedup` | `0.45554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L473 `\QtwoFirstHDDZstdThreeOpenMS` | `16.03` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L474 `\QtwoFirstHDDZstdThreePairedMaxSpeedup` | `0.45554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L475 `\QtwoFirstHDDZstdThreePairedPfiftySpeedup` | `0.10434` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L476 `\QtwoFirstHDDZstdThreePairedPninetyfiveSpeedup` | `0.43255` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L477 `\QtwoFirstHDDZstdThreePfiftyMS` | `96.933` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L478 `\QtwoFirstHDDZstdThreePfiftySpeedup` | `0.10434` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L479 `\QtwoFirstHDDZstdThreePhysicalMB` | `2.4637` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L480 `\QtwoFirstHDDZstdThreePninetyfiveMS` | `154.42` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L481 `\QtwoFirstHDDZstdThreePninetyfiveSpeedup` | `0.43255` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L482 `\QtwoFirstHDDZstdThreeRellisPairedPfiftySpeedup` | `0.066113` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L483 `\QtwoFirstHDDZstdThreeResolveMS` | `0.002813` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L484 `\QtwoFirstHDDZstdThreeTailMS` | `0.00079101` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L485 `\QtwoFirstHDDZstdThreeToFirstMS` | `87.741` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L486 `\QtwoFirstHDDZstdThreeUrbanNavPairedPfiftySpeedup` | `0.032466` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L487 `\QtwoFirstNVMeBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L488 `\QtwoFirstNVMeBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L489 `\QtwoFirstNVMeBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L490 `\QtwoFirstNVMeBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L491 `\QtwoFirstNVMeBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L492 `\QtwoFirstNVMeBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L493 `\QtwoFirstNVMeBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L494 `\QtwoFirstNVMeBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L495 `\QtwoFirstNVMeBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L496 `\QtwoFirstNVMeCMHTPairedPfiftySpeedup` | `0.19363` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L497 `\QtwoFirstNVMeCitrusFarmPairedPfiftySpeedup` | `0.35657` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L498 `\QtwoFirstNVMeCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L499 `\QtwoFirstNVMeDreamAfterResolveMS` | `105.33` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L500 `\QtwoFirstNVMeDreamCpuSeconds` | `0.23217` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L501 `\QtwoFirstNVMeDreamMaxMS` | `1304.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L502 `\QtwoFirstNVMeDreamMaxRSSMiB` | `1285.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L503 `\QtwoFirstNVMeDreamMedianRSSMiB` | `1109.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L504 `\QtwoFirstNVMeDreamOpenMS` | `1.0138` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L505 `\QtwoFirstNVMeDreamPfiftyMS` | `107.77` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L506 `\QtwoFirstNVMeDreamPhysicalMB` | `95.027` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L507 `\QtwoFirstNVMeDreamPninetyfiveMS` | `1054.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L508 `\QtwoFirstNVMeDreamResolveMS` | `0.00063451` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L509 `\QtwoFirstNVMeDreamTailMS` | `0.00088449` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L510 `\QtwoFirstNVMeDreamToFirstMS` | `105.33` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L511 `\QtwoFirstNVMeEuRoCPairedPfiftySpeedup` | `0.076472` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L512 `\QtwoFirstNVMeFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L513 `\QtwoFirstNVMeFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L514 `\QtwoFirstNVMeFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L515 `\QtwoFirstNVMeFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L516 `\QtwoFirstNVMeFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L517 `\QtwoFirstNVMeFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L518 `\QtwoFirstNVMeFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L519 `\QtwoFirstNVMeFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L520 `\QtwoFirstNVMeFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L521 `\QtwoFirstNVMeFreiburgPairedPfiftySpeedup` | `0.066772` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L522 `\QtwoFirstNVMeGeodePairedPfiftySpeedup` | `0.060015` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L523 `\QtwoFirstNVMeLzFourAfterResolveMS` | `11.33` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L524 `\QtwoFirstNVMeLzFourCMHTPairedPfiftySpeedup` | `0.16568` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L525 `\QtwoFirstNVMeLzFourCitrusFarmPairedPfiftySpeedup` | `0.28965` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L526 `\QtwoFirstNVMeLzFourCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L527 `\QtwoFirstNVMeLzFourCpuSeconds` | `0.010366` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L528 `\QtwoFirstNVMeLzFourEuRoCPairedPfiftySpeedup` | `0.059496` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L529 `\QtwoFirstNVMeLzFourFreiburgPairedPfiftySpeedup` | `0.058225` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L530 `\QtwoFirstNVMeLzFourGeodePairedPfiftySpeedup` | `0.053361` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L531 `\QtwoFirstNVMeLzFourMaxMS` | `55.846` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L532 `\QtwoFirstNVMeLzFourMaxRSSMiB` | `1146.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L533 `\QtwoFirstNVMeLzFourMaxRecordingMedianSpeedup` | `0.76048` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L534 `\QtwoFirstNVMeLzFourMedianRSSMiB` | `1041.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L535 `\QtwoFirstNVMeLzFourMinRecordingMedianSpeedup` | `0.014352` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L536 `\QtwoFirstNVMeLzFourMinimalPairedPfiftySpeedup` | `0.76048` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L537 `\QtwoFirstNVMeLzFourNarrowWidePairedPfiftySpeedup` | `0.014352` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L538 `\QtwoFirstNVMeLzFourNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L539 `\QtwoFirstNVMeLzFourOpenLorisPairedPfiftySpeedup` | `0.2546` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L540 `\QtwoFirstNVMeLzFourOpenMS` | `0.12711` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L541 `\QtwoFirstNVMeLzFourPairedMaxSpeedup` | `0.76048` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L542 `\QtwoFirstNVMeLzFourPairedPfiftySpeedup` | `0.06908` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L543 `\QtwoFirstNVMeLzFourPairedPninetyfiveSpeedup` | `0.54861` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L544 `\QtwoFirstNVMeLzFourPfiftyMS` | `11.541` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L545 `\QtwoFirstNVMeLzFourPfiftySpeedup` | `0.06908` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L546 `\QtwoFirstNVMeLzFourPhysicalMB` | `2.8877` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L547 `\QtwoFirstNVMeLzFourPninetyfiveMS` | `55.158` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L548 `\QtwoFirstNVMeLzFourPninetyfiveSpeedup` | `0.54861` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L549 `\QtwoFirstNVMeLzFourRellisPairedPfiftySpeedup` | `0.078664` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L550 `\QtwoFirstNVMeLzFourResolveMS` | `0.00083751` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L551 `\QtwoFirstNVMeLzFourTailMS` | `0.0005685` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L552 `\QtwoFirstNVMeLzFourToFirstMS` | `11.331` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L553 `\QtwoFirstNVMeLzFourUrbanNavPairedPfiftySpeedup` | `0.041642` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L554 `\QtwoFirstNVMeMaxRecordingMedianSpeedup` | `0.40618` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L555 `\QtwoFirstNVMeMinRecordingMedianSpeedup` | `0.014276` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L556 `\QtwoFirstNVMeMinimalPairedPfiftySpeedup` | `0.40618` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L557 `\QtwoFirstNVMeNarrowWidePairedPfiftySpeedup` | `0.014276` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L558 `\QtwoFirstNVMeNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L559 `\QtwoFirstNVMeNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L560 `\QtwoFirstNVMeOpenLorisPairedPfiftySpeedup` | `0.3516` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L561 `\QtwoFirstNVMePairedMaxSpeedup` | `0.40618` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L562 `\QtwoFirstNVMePairedPfiftySpeedup` | `0.071622` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L563 `\QtwoFirstNVMePairedPninetyfiveSpeedup` | `0.38386` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L564 `\QtwoFirstNVMeParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L565 `\QtwoFirstNVMeParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L566 `\QtwoFirstNVMeParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L567 `\QtwoFirstNVMeParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L568 `\QtwoFirstNVMeParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L569 `\QtwoFirstNVMeParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L570 `\QtwoFirstNVMeParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L571 `\QtwoFirstNVMeParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L572 `\QtwoFirstNVMeParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L573 `\QtwoFirstNVMePfiftySpeedup` | `0.071622` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L574 `\QtwoFirstNVMePninetyfiveSpeedup` | `0.38386` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L575 `\QtwoFirstNVMeRellisPairedPfiftySpeedup` | `0.056927` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L576 `\QtwoFirstNVMeStockAfterResolveMS` | `12.517` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L577 `\QtwoFirstNVMeStockCpuSeconds` | `0.011744` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L578 `\QtwoFirstNVMeStockMaxMS` | `40.414` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L579 `\QtwoFirstNVMeStockMaxRSSMiB` | `1152.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L580 `\QtwoFirstNVMeStockMedianRSSMiB` | `1099.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L581 `\QtwoFirstNVMeStockOpenMS` | `0.14668` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L582 `\QtwoFirstNVMeStockPfiftyMS` | `12.68` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L583 `\QtwoFirstNVMeStockPhysicalMB` | `2.0378` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L584 `\QtwoFirstNVMeStockPninetyfiveMS` | `39.599` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L585 `\QtwoFirstNVMeStockResolveMS` | `0.00084199` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L586 `\QtwoFirstNVMeStockTailMS` | `0.00044399` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L587 `\QtwoFirstNVMeStockToFirstMS` | `12.518` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L588 `\QtwoFirstNVMeUrbanNavPairedPfiftySpeedup` | `0.029593` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L589 `\QtwoFirstNVMeZstdNineteenAfterResolveMS` | `12.679` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L590 `\QtwoFirstNVMeZstdNineteenCMHTPairedPfiftySpeedup` | `0.18751` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L591 `\QtwoFirstNVMeZstdNineteenCitrusFarmPairedPfiftySpeedup` | `0.40249` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L592 `\QtwoFirstNVMeZstdNineteenCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L593 `\QtwoFirstNVMeZstdNineteenCpuSeconds` | `0.011658` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L594 `\QtwoFirstNVMeZstdNineteenEuRoCPairedPfiftySpeedup` | `0.086823` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L595 `\QtwoFirstNVMeZstdNineteenFreiburgPairedPfiftySpeedup` | `0.063568` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L596 `\QtwoFirstNVMeZstdNineteenGeodePairedPfiftySpeedup` | `0.062473` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L597 `\QtwoFirstNVMeZstdNineteenMaxMS` | `58.611` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L598 `\QtwoFirstNVMeZstdNineteenMaxRSSMiB` | `1255.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L599 `\QtwoFirstNVMeZstdNineteenMaxRecordingMedianSpeedup` | `0.40619` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L600 `\QtwoFirstNVMeZstdNineteenMedianRSSMiB` | `1043.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L601 `\QtwoFirstNVMeZstdNineteenMinRecordingMedianSpeedup` | `0.014211` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L602 `\QtwoFirstNVMeZstdNineteenMinimalPairedPfiftySpeedup` | `0.39698` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L603 `\QtwoFirstNVMeZstdNineteenNarrowWidePairedPfiftySpeedup` | `0.014211` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L604 `\QtwoFirstNVMeZstdNineteenNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L605 `\QtwoFirstNVMeZstdNineteenOpenLorisPairedPfiftySpeedup` | `0.40619` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L606 `\QtwoFirstNVMeZstdNineteenOpenMS` | `0.12428` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L607 `\QtwoFirstNVMeZstdNineteenPairedMaxSpeedup` | `0.40619` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L608 `\QtwoFirstNVMeZstdNineteenPairedPfiftySpeedup` | `0.084691` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L609 `\QtwoFirstNVMeZstdNineteenPairedPninetyfiveSpeedup` | `0.40452` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L610 `\QtwoFirstNVMeZstdNineteenPfiftyMS` | `13.004` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L611 `\QtwoFirstNVMeZstdNineteenPfiftySpeedup` | `0.084691` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L612 `\QtwoFirstNVMeZstdNineteenPhysicalMB` | `1.7613` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L613 `\QtwoFirstNVMeZstdNineteenPninetyfiveMS` | `57.214` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L614 `\QtwoFirstNVMeZstdNineteenPninetyfiveSpeedup` | `0.40452` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L615 `\QtwoFirstNVMeZstdNineteenRellisPairedPfiftySpeedup` | `0.082558` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L616 `\QtwoFirstNVMeZstdNineteenResolveMS` | `0.00078751` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L617 `\QtwoFirstNVMeZstdNineteenTailMS` | `0.00036351` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L618 `\QtwoFirstNVMeZstdNineteenToFirstMS` | `12.68` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L619 `\QtwoFirstNVMeZstdNineteenUrbanNavPairedPfiftySpeedup` | `0.042552` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L620 `\QtwoFirstNVMeZstdThreeAfterResolveMS` | `12.517` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L621 `\QtwoFirstNVMeZstdThreeCMHTPairedPfiftySpeedup` | `0.19363` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L622 `\QtwoFirstNVMeZstdThreeCitrusFarmPairedPfiftySpeedup` | `0.35657` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L623 `\QtwoFirstNVMeZstdThreeCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L624 `\QtwoFirstNVMeZstdThreeCpuSeconds` | `0.011744` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L625 `\QtwoFirstNVMeZstdThreeEuRoCPairedPfiftySpeedup` | `0.076472` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L626 `\QtwoFirstNVMeZstdThreeFreiburgPairedPfiftySpeedup` | `0.066772` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L627 `\QtwoFirstNVMeZstdThreeGeodePairedPfiftySpeedup` | `0.060015` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L628 `\QtwoFirstNVMeZstdThreeMaxMS` | `40.414` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L629 `\QtwoFirstNVMeZstdThreeMaxRSSMiB` | `1152.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L630 `\QtwoFirstNVMeZstdThreeMaxRecordingMedianSpeedup` | `0.40618` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L631 `\QtwoFirstNVMeZstdThreeMedianRSSMiB` | `1099.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L632 `\QtwoFirstNVMeZstdThreeMinRecordingMedianSpeedup` | `0.014276` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L633 `\QtwoFirstNVMeZstdThreeMinimalPairedPfiftySpeedup` | `0.40618` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L634 `\QtwoFirstNVMeZstdThreeNarrowWidePairedPfiftySpeedup` | `0.014276` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L635 `\QtwoFirstNVMeZstdThreeNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L636 `\QtwoFirstNVMeZstdThreeOpenLorisPairedPfiftySpeedup` | `0.3516` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L637 `\QtwoFirstNVMeZstdThreeOpenMS` | `0.14668` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L638 `\QtwoFirstNVMeZstdThreePairedMaxSpeedup` | `0.40618` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L639 `\QtwoFirstNVMeZstdThreePairedPfiftySpeedup` | `0.071622` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L640 `\QtwoFirstNVMeZstdThreePairedPninetyfiveSpeedup` | `0.38386` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L641 `\QtwoFirstNVMeZstdThreePfiftyMS` | `12.68` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L642 `\QtwoFirstNVMeZstdThreePfiftySpeedup` | `0.071622` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L643 `\QtwoFirstNVMeZstdThreePhysicalMB` | `2.0378` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L644 `\QtwoFirstNVMeZstdThreePninetyfiveMS` | `39.599` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L645 `\QtwoFirstNVMeZstdThreePninetyfiveSpeedup` | `0.38386` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L646 `\QtwoFirstNVMeZstdThreeRellisPairedPfiftySpeedup` | `0.056927` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L647 `\QtwoFirstNVMeZstdThreeResolveMS` | `0.00084199` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L648 `\QtwoFirstNVMeZstdThreeTailMS` | `0.00044399` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L649 `\QtwoFirstNVMeZstdThreeToFirstMS` | `12.518` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L650 `\QtwoFirstNVMeZstdThreeUrbanNavPairedPfiftySpeedup` | `0.029593` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L651 `\QtwoFirstPooledBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L652 `\QtwoFirstPooledBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L653 `\QtwoFirstPooledBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L654 `\QtwoFirstPooledBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L655 `\QtwoFirstPooledBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L656 `\QtwoFirstPooledBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L657 `\QtwoFirstPooledBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L658 `\QtwoFirstPooledBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L659 `\QtwoFirstPooledBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L660 `\QtwoFirstPooledCMHTPairedPfiftySpeedup` | `0.11768` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L661 `\QtwoFirstPooledCitrusFarmPairedPfiftySpeedup` | `0.22932` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L662 `\QtwoFirstPooledCount` | `20` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L663 `\QtwoFirstPooledDreamAfterResolveMS` | `549.21` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L664 `\QtwoFirstPooledDreamCpuSeconds` | `0.22879` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L665 `\QtwoFirstPooledDreamMaxMS` | `2877.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L666 `\QtwoFirstPooledDreamMaxRSSMiB` | `1329.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L667 `\QtwoFirstPooledDreamMedianRSSMiB` | `1124` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L668 `\QtwoFirstPooledDreamOpenMS` | `7.2317` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L669 `\QtwoFirstPooledDreamPfiftyMS` | `553.54` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L670 `\QtwoFirstPooledDreamPhysicalMB` | `81.56` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L671 `\QtwoFirstPooledDreamPninetyfiveMS` | `1929.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L672 `\QtwoFirstPooledDreamResolveMS` | `0.0011065` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L673 `\QtwoFirstPooledDreamTailMS` | `0.0009795` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L674 `\QtwoFirstPooledDreamToFirstMS` | `549.22` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L675 `\QtwoFirstPooledEuRoCPairedPfiftySpeedup` | `0.10309` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L676 `\QtwoFirstPooledFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L677 `\QtwoFirstPooledFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L678 `\QtwoFirstPooledFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L679 `\QtwoFirstPooledFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L680 `\QtwoFirstPooledFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L681 `\QtwoFirstPooledFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L682 `\QtwoFirstPooledFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L683 `\QtwoFirstPooledFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L684 `\QtwoFirstPooledFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L685 `\QtwoFirstPooledFreiburgPairedPfiftySpeedup` | `0.099363` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L686 `\QtwoFirstPooledGeodePairedPfiftySpeedup` | `0.083316` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L687 `\QtwoFirstPooledLzFourAfterResolveMS` | `39.014` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L688 `\QtwoFirstPooledLzFourCMHTPairedPfiftySpeedup` | `0.14287` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L689 `\QtwoFirstPooledLzFourCitrusFarmPairedPfiftySpeedup` | `0.18178` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L690 `\QtwoFirstPooledLzFourCount` | `20` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L691 `\QtwoFirstPooledLzFourCpuSeconds` | `0.019244` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L692 `\QtwoFirstPooledLzFourEuRoCPairedPfiftySpeedup` | `0.093242` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L693 `\QtwoFirstPooledLzFourFreiburgPairedPfiftySpeedup` | `0.065224` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L694 `\QtwoFirstPooledLzFourGeodePairedPfiftySpeedup` | `0.078112` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L695 `\QtwoFirstPooledLzFourMaxMS` | `129.31` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L696 `\QtwoFirstPooledLzFourMaxRSSMiB` | `1266.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L697 `\QtwoFirstPooledLzFourMaxRecordingMedianSpeedup` | `0.53151` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L698 `\QtwoFirstPooledLzFourMedianRSSMiB` | `1028.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L699 `\QtwoFirstPooledLzFourMinRecordingMedianSpeedup` | `0.014233` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L700 `\QtwoFirstPooledLzFourMinimalPairedPfiftySpeedup` | `0.53151` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L701 `\QtwoFirstPooledLzFourNarrowWidePairedPfiftySpeedup` | `0.014233` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L702 `\QtwoFirstPooledLzFourNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L703 `\QtwoFirstPooledLzFourOpenLorisPairedPfiftySpeedup` | `0.39802` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L704 `\QtwoFirstPooledLzFourOpenMS` | `0.34766` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L705 `\QtwoFirstPooledLzFourPairedMaxSpeedup` | `0.76048` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L706 `\QtwoFirstPooledLzFourPairedPfiftySpeedup` | `0.076289` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L707 `\QtwoFirstPooledLzFourPairedPninetyfiveSpeedup` | `0.5524` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L708 `\QtwoFirstPooledLzFourPfiftyMS` | `41.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L709 `\QtwoFirstPooledLzFourPfiftySpeedup` | `0.076289` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L710 `\QtwoFirstPooledLzFourPhysicalMB` | `3.1355` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L711 `\QtwoFirstPooledLzFourPninetyfiveMS` | `127.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L712 `\QtwoFirstPooledLzFourPninetyfiveSpeedup` | `0.5524` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L713 `\QtwoFirstPooledLzFourRellisPairedPfiftySpeedup` | `0.053811` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L714 `\QtwoFirstPooledLzFourResolveMS` | `0.002009` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L715 `\QtwoFirstPooledLzFourTailMS` | `0.00066051` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L716 `\QtwoFirstPooledLzFourToFirstMS` | `39.016` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L717 `\QtwoFirstPooledLzFourUrbanNavPairedPfiftySpeedup` | `0.039934` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L718 `\QtwoFirstPooledMaxRecordingMedianSpeedup` | `0.40531` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L719 `\QtwoFirstPooledMinRecordingMedianSpeedup` | `0.02456` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L720 `\QtwoFirstPooledMinimalPairedPfiftySpeedup` | `0.40531` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L721 `\QtwoFirstPooledNarrowWidePairedPfiftySpeedup` | `0.02456` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L722 `\QtwoFirstPooledNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L723 `\QtwoFirstPooledNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L724 `\QtwoFirstPooledOpenLorisPairedPfiftySpeedup` | `0.40357` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L725 `\QtwoFirstPooledPairedMaxSpeedup` | `0.45554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L726 `\QtwoFirstPooledPairedPfiftySpeedup` | `0.089267` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L727 `\QtwoFirstPooledPairedPninetyfiveSpeedup` | `0.40865` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L728 `\QtwoFirstPooledParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L729 `\QtwoFirstPooledParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L730 `\QtwoFirstPooledParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L731 `\QtwoFirstPooledParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L732 `\QtwoFirstPooledParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L733 `\QtwoFirstPooledParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L734 `\QtwoFirstPooledParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L735 `\QtwoFirstPooledParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L736 `\QtwoFirstPooledParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L737 `\QtwoFirstPooledPfiftySpeedup` | `0.089267` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L738 `\QtwoFirstPooledPninetyfiveSpeedup` | `0.40865` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L739 `\QtwoFirstPooledRellisPairedPfiftySpeedup` | `0.06152` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L740 `\QtwoFirstPooledStockAfterResolveMS` | `38.732` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L741 `\QtwoFirstPooledStockCpuSeconds` | `0.022005` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L742 `\QtwoFirstPooledStockMaxMS` | `171.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L743 `\QtwoFirstPooledStockMaxRSSMiB` | `1485.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L744 `\QtwoFirstPooledStockMedianRSSMiB` | `1079.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L745 `\QtwoFirstPooledStockOpenMS` | `0.24938` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L746 `\QtwoFirstPooledStockPfiftyMS` | `42.333` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L747 `\QtwoFirstPooledStockPhysicalMB` | `2.1852` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L748 `\QtwoFirstPooledStockPninetyfiveMS` | `135.88` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L749 `\QtwoFirstPooledStockResolveMS` | `0.0010735` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L750 `\QtwoFirstPooledStockTailMS` | `0.000546` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L751 `\QtwoFirstPooledStockToFirstMS` | `38.734` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L752 `\QtwoFirstPooledUrbanNavPairedPfiftySpeedup` | `0.03103` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L753 `\QtwoFirstPooledZstdNineteenAfterResolveMS` | `42.712` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L754 `\QtwoFirstPooledZstdNineteenCMHTPairedPfiftySpeedup` | `0.12891` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L755 `\QtwoFirstPooledZstdNineteenCitrusFarmPairedPfiftySpeedup` | `0.24762` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L756 `\QtwoFirstPooledZstdNineteenCount` | `20` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L757 `\QtwoFirstPooledZstdNineteenCpuSeconds` | `0.024231` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L758 `\QtwoFirstPooledZstdNineteenEuRoCPairedPfiftySpeedup` | `0.0975` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L759 `\QtwoFirstPooledZstdNineteenFreiburgPairedPfiftySpeedup` | `0.057291` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L760 `\QtwoFirstPooledZstdNineteenGeodePairedPfiftySpeedup` | `0.066644` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L761 `\QtwoFirstPooledZstdNineteenMaxMS` | `155.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L762 `\QtwoFirstPooledZstdNineteenMaxRSSMiB` | `1266.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L763 `\QtwoFirstPooledZstdNineteenMaxRecordingMedianSpeedup` | `0.43888` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L764 `\QtwoFirstPooledZstdNineteenMedianRSSMiB` | `1094.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L765 `\QtwoFirstPooledZstdNineteenMinRecordingMedianSpeedup` | `0.021024` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L766 `\QtwoFirstPooledZstdNineteenMinimalPairedPfiftySpeedup` | `0.35157` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L767 `\QtwoFirstPooledZstdNineteenNarrowWidePairedPfiftySpeedup` | `0.021024` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L768 `\QtwoFirstPooledZstdNineteenNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L769 `\QtwoFirstPooledZstdNineteenOpenLorisPairedPfiftySpeedup` | `0.43888` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L770 `\QtwoFirstPooledZstdNineteenOpenMS` | `0.41791` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L771 `\QtwoFirstPooledZstdNineteenPairedMaxSpeedup` | `0.47157` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L772 `\QtwoFirstPooledZstdNineteenPairedPfiftySpeedup` | `0.076686` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L773 `\QtwoFirstPooledZstdNineteenPairedPninetyfiveSpeedup` | `0.40946` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L774 `\QtwoFirstPooledZstdNineteenPfiftyMS` | `51.643` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L775 `\QtwoFirstPooledZstdNineteenPfiftySpeedup` | `0.076686` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L776 `\QtwoFirstPooledZstdNineteenPhysicalMB` | `2.0214` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L777 `\QtwoFirstPooledZstdNineteenPninetyfiveMS` | `105.61` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L778 `\QtwoFirstPooledZstdNineteenPninetyfiveSpeedup` | `0.40946` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L779 `\QtwoFirstPooledZstdNineteenRellisPairedPfiftySpeedup` | `0.058966` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L780 `\QtwoFirstPooledZstdNineteenResolveMS` | `0.001043` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L781 `\QtwoFirstPooledZstdNineteenTailMS` | `0.0006005` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L782 `\QtwoFirstPooledZstdNineteenToFirstMS` | `42.714` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L783 `\QtwoFirstPooledZstdNineteenUrbanNavPairedPfiftySpeedup` | `0.039169` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L784 `\QtwoFirstPooledZstdThreeAfterResolveMS` | `38.732` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L785 `\QtwoFirstPooledZstdThreeCMHTPairedPfiftySpeedup` | `0.11768` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L786 `\QtwoFirstPooledZstdThreeCitrusFarmPairedPfiftySpeedup` | `0.22932` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L787 `\QtwoFirstPooledZstdThreeCount` | `20` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L788 `\QtwoFirstPooledZstdThreeCpuSeconds` | `0.022005` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L789 `\QtwoFirstPooledZstdThreeEuRoCPairedPfiftySpeedup` | `0.10309` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L790 `\QtwoFirstPooledZstdThreeFreiburgPairedPfiftySpeedup` | `0.099363` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L791 `\QtwoFirstPooledZstdThreeGeodePairedPfiftySpeedup` | `0.083316` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L792 `\QtwoFirstPooledZstdThreeMaxMS` | `171.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L793 `\QtwoFirstPooledZstdThreeMaxRSSMiB` | `1485.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L794 `\QtwoFirstPooledZstdThreeMaxRecordingMedianSpeedup` | `0.40531` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L795 `\QtwoFirstPooledZstdThreeMedianRSSMiB` | `1079.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L796 `\QtwoFirstPooledZstdThreeMinRecordingMedianSpeedup` | `0.02456` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L797 `\QtwoFirstPooledZstdThreeMinimalPairedPfiftySpeedup` | `0.40531` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L798 `\QtwoFirstPooledZstdThreeNarrowWidePairedPfiftySpeedup` | `0.02456` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L799 `\QtwoFirstPooledZstdThreeNoSlower` | `0` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L800 `\QtwoFirstPooledZstdThreeOpenLorisPairedPfiftySpeedup` | `0.40357` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L801 `\QtwoFirstPooledZstdThreeOpenMS` | `0.24938` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L802 `\QtwoFirstPooledZstdThreePairedMaxSpeedup` | `0.45554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L803 `\QtwoFirstPooledZstdThreePairedPfiftySpeedup` | `0.089267` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L804 `\QtwoFirstPooledZstdThreePairedPninetyfiveSpeedup` | `0.40865` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L805 `\QtwoFirstPooledZstdThreePfiftyMS` | `42.333` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L806 `\QtwoFirstPooledZstdThreePfiftySpeedup` | `0.089267` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L807 `\QtwoFirstPooledZstdThreePhysicalMB` | `2.1852` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L808 `\QtwoFirstPooledZstdThreePninetyfiveMS` | `135.88` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L809 `\QtwoFirstPooledZstdThreePninetyfiveSpeedup` | `0.40865` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L810 `\QtwoFirstPooledZstdThreeRellisPairedPfiftySpeedup` | `0.06152` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L811 `\QtwoFirstPooledZstdThreeResolveMS` | `0.0010735` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L812 `\QtwoFirstPooledZstdThreeTailMS` | `0.000546` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L813 `\QtwoFirstPooledZstdThreeToFirstMS` | `38.734` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L814 `\QtwoFirstPooledZstdThreeUrbanNavPairedPfiftySpeedup` | `0.03103` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L815 `\QtwoPlacement` | `(all ten recordings on the WDC PC SN810, 512\,GB)` | value ← NVMe model and capacity_GB | q2/placement/sn810-placement.json + q2/host.json | read_values.reads | `make check-paper` |
| fig/raw/data/q2-values.tex L816 `\QtwoReplayMemoryDreamAfterResolveMS` | `52.924` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L817 `\QtwoReplayMemoryDreamCpuSeconds` | `7.8812` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L818 `\QtwoReplayMemoryDreamMaxMS` | `5170.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L819 `\QtwoReplayMemoryDreamMaxRSSMiB` | `848.24` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L820 `\QtwoReplayMemoryDreamMedianRSSMiB` | `699.41` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L821 `\QtwoReplayMemoryDreamOpenMS` | `1.2276` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L822 `\QtwoReplayMemoryDreamPfiftyMS` | `2021.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L823 `\QtwoReplayMemoryDreamPhysicalMB` | `0` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L824 `\QtwoReplayMemoryDreamPninetyfiveMS` | `5008.5` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L825 `\QtwoReplayMemoryDreamResolveMS` | `0.00070999` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L826 `\QtwoReplayMemoryDreamTailMS` | `1967.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L827 `\QtwoReplayMemoryDreamToFirstMS` | `52.924` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L828 `\QtwoReplayMemoryLzFourAfterResolveMS` | `26.941` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L829 `\QtwoReplayMemoryLzFourCpuSeconds` | `3.0178` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L830 `\QtwoReplayMemoryLzFourMaxMS` | `10992` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L831 `\QtwoReplayMemoryLzFourMaxRSSMiB` | `702.1` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L832 `\QtwoReplayMemoryLzFourMedianRSSMiB` | `605.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L833 `\QtwoReplayMemoryLzFourOpenMS` | `0.031753` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L834 `\QtwoReplayMemoryLzFourPfiftyMS` | `3017.8` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L835 `\QtwoReplayMemoryLzFourPhysicalMB` | `0` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L836 `\QtwoReplayMemoryLzFourPninetyfiveMS` | `8309.5` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L837 `\QtwoReplayMemoryLzFourResolveMS` | `0.0007225` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L838 `\QtwoReplayMemoryLzFourTailMS` | `2992.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L839 `\QtwoReplayMemoryLzFourToFirstMS` | `26.942` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L840 `\QtwoReplayMemoryZstdNineteenAfterResolveMS` | `28.461` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L841 `\QtwoReplayMemoryZstdNineteenCpuSeconds` | `4.9547` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L842 `\QtwoReplayMemoryZstdNineteenMaxMS` | `17643` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L843 `\QtwoReplayMemoryZstdNineteenMaxRSSMiB` | `625.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L844 `\QtwoReplayMemoryZstdNineteenMedianRSSMiB` | `602.04` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L845 `\QtwoReplayMemoryZstdNineteenOpenMS` | `0.031213` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L846 `\QtwoReplayMemoryZstdNineteenPfiftyMS` | `4955.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L847 `\QtwoReplayMemoryZstdNineteenPhysicalMB` | `0` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L848 `\QtwoReplayMemoryZstdNineteenPninetyfiveMS` | `14069` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L849 `\QtwoReplayMemoryZstdNineteenResolveMS` | `0.0006655` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L850 `\QtwoReplayMemoryZstdNineteenTailMS` | `4926.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L851 `\QtwoReplayMemoryZstdNineteenToFirstMS` | `28.462` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L852 `\QtwoReplayMemoryZstdThreeAfterResolveMS` | `36.067` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L853 `\QtwoReplayMemoryZstdThreeCpuSeconds` | `4.1044` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L854 `\QtwoReplayMemoryZstdThreeMaxMS` | `15017` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L855 `\QtwoReplayMemoryZstdThreeMaxRSSMiB` | `624.42` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L856 `\QtwoReplayMemoryZstdThreeMedianRSSMiB` | `614.02` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L857 `\QtwoReplayMemoryZstdThreeOpenMS` | `0.031639` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L858 `\QtwoReplayMemoryZstdThreePfiftyMS` | `4104.5` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L859 `\QtwoReplayMemoryZstdThreePhysicalMB` | `0` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L860 `\QtwoReplayMemoryZstdThreePninetyfiveMS` | `11673` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L861 `\QtwoReplayMemoryZstdThreeResolveMS` | `0.00072601` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L862 `\QtwoReplayMemoryZstdThreeTailMS` | `4063.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L863 `\QtwoReplayMemoryZstdThreeToFirstMS` | `36.068` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L864 `\QtwoReplayPreloadedHDDDreamMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L865 `\QtwoReplayPreloadedHDDDreamMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L866 `\QtwoReplayPreloadedHDDDreamMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L867 `\QtwoReplayPreloadedHDDDreamOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L868 `\QtwoReplayPreloadedHDDDreamPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L869 `\QtwoReplayPreloadedHDDDreamPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L870 `\QtwoReplayPreloadedHDDDreamPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L871 `\QtwoReplayPreloadedHDDDreamTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L872 `\QtwoReplayPreloadedHDDDreamToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L873 `\QtwoReplayPreloadedHDDStockMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L874 `\QtwoReplayPreloadedHDDStockMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L875 `\QtwoReplayPreloadedHDDStockMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L876 `\QtwoReplayPreloadedHDDStockOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L877 `\QtwoReplayPreloadedHDDStockPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L878 `\QtwoReplayPreloadedHDDStockPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L879 `\QtwoReplayPreloadedHDDStockPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L880 `\QtwoReplayPreloadedHDDStockTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L881 `\QtwoReplayPreloadedHDDStockToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L882 `\QtwoReplayTopicHDDBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L883 `\QtwoReplayTopicHDDBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L884 `\QtwoReplayTopicHDDBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L885 `\QtwoReplayTopicHDDBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L886 `\QtwoReplayTopicHDDBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L887 `\QtwoReplayTopicHDDBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L888 `\QtwoReplayTopicHDDBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L889 `\QtwoReplayTopicHDDBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L890 `\QtwoReplayTopicHDDBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L891 `\QtwoReplayTopicHDDDreamAfterResolveMS` | `510.28` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L892 `\QtwoReplayTopicHDDDreamCpuSeconds` | `9.081` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L893 `\QtwoReplayTopicHDDDreamMaxMS` | `15544` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L894 `\QtwoReplayTopicHDDDreamMaxRSSMiB` | `1268.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L895 `\QtwoReplayTopicHDDDreamMedianRSSMiB` | `1167.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L896 `\QtwoReplayTopicHDDDreamOpenMS` | `28.787` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L897 `\QtwoReplayTopicHDDDreamPfiftyMS` | `8779.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L898 `\QtwoReplayTopicHDDDreamPhysicalMB` | `837.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L899 `\QtwoReplayTopicHDDDreamPninetyfiveMS` | `14170` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L900 `\QtwoReplayTopicHDDDreamResolveMS` | `0.001685` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L901 `\QtwoReplayTopicHDDDreamTailMS` | `7929.1` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L902 `\QtwoReplayTopicHDDDreamToFirstMS` | `510.28` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L903 `\QtwoReplayTopicHDDFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L904 `\QtwoReplayTopicHDDFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L905 `\QtwoReplayTopicHDDFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L906 `\QtwoReplayTopicHDDFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L907 `\QtwoReplayTopicHDDFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L908 `\QtwoReplayTopicHDDFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L909 `\QtwoReplayTopicHDDFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L910 `\QtwoReplayTopicHDDFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L911 `\QtwoReplayTopicHDDFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L912 `\QtwoReplayTopicHDDLzFourAfterResolveMS` | `113.83` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L913 `\QtwoReplayTopicHDDLzFourCpuSeconds` | `7.8182` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L914 `\QtwoReplayTopicHDDLzFourMaxMS` | `68156` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L915 `\QtwoReplayTopicHDDLzFourMaxRSSMiB` | `1266.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L916 `\QtwoReplayTopicHDDLzFourMedianRSSMiB` | `1091.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L917 `\QtwoReplayTopicHDDLzFourOpenMS` | `18.011` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L918 `\QtwoReplayTopicHDDLzFourPfiftyMS` | `21441` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L919 `\QtwoReplayTopicHDDLzFourPhysicalMB` | `2085.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L920 `\QtwoReplayTopicHDDLzFourPninetyfiveMS` | `58664` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L921 `\QtwoReplayTopicHDDLzFourResolveMS` | `0.0028475` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L922 `\QtwoReplayTopicHDDLzFourTailMS` | `21335` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L923 `\QtwoReplayTopicHDDLzFourToFirstMS` | `113.84` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L924 `\QtwoReplayTopicHDDParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L925 `\QtwoReplayTopicHDDParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L926 `\QtwoReplayTopicHDDParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L927 `\QtwoReplayTopicHDDParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L928 `\QtwoReplayTopicHDDParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L929 `\QtwoReplayTopicHDDParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L930 `\QtwoReplayTopicHDDParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L931 `\QtwoReplayTopicHDDParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L932 `\QtwoReplayTopicHDDParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L933 `\QtwoReplayTopicHDDStockAfterResolveMS` | `117.97` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L934 `\QtwoReplayTopicHDDStockCpuSeconds` | `8.6967` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L935 `\QtwoReplayTopicHDDStockMaxMS` | `47496` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L936 `\QtwoReplayTopicHDDStockMaxRSSMiB` | `1181.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L937 `\QtwoReplayTopicHDDStockMedianRSSMiB` | `1052.1` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L938 `\QtwoReplayTopicHDDStockOpenMS` | `16.789` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L939 `\QtwoReplayTopicHDDStockPfiftyMS` | `22431` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L940 `\QtwoReplayTopicHDDStockPhysicalMB` | `1656.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L941 `\QtwoReplayTopicHDDStockPninetyfiveMS` | `42557` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L942 `\QtwoReplayTopicHDDStockResolveMS` | `0.00294` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L943 `\QtwoReplayTopicHDDStockTailMS` | `22311` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L944 `\QtwoReplayTopicHDDStockToFirstMS` | `117.97` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L945 `\QtwoReplayTopicHDDZstdNineteenAfterResolveMS` | `108.69` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L946 `\QtwoReplayTopicHDDZstdNineteenCpuSeconds` | `7.6454` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L947 `\QtwoReplayTopicHDDZstdNineteenMaxMS` | `41541` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L948 `\QtwoReplayTopicHDDZstdNineteenMaxRSSMiB` | `1315.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L949 `\QtwoReplayTopicHDDZstdNineteenMedianRSSMiB` | `1065.5` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L950 `\QtwoReplayTopicHDDZstdNineteenOpenMS` | `13.607` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L951 `\QtwoReplayTopicHDDZstdNineteenPfiftyMS` | `15971` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L952 `\QtwoReplayTopicHDDZstdNineteenPhysicalMB` | `1406.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L953 `\QtwoReplayTopicHDDZstdNineteenPninetyfiveMS` | `38166` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L954 `\QtwoReplayTopicHDDZstdNineteenResolveMS` | `0.002884` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L955 `\QtwoReplayTopicHDDZstdNineteenTailMS` | `15869` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L956 `\QtwoReplayTopicHDDZstdNineteenToFirstMS` | `108.7` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L957 `\QtwoReplayTopicHDDZstdThreeAfterResolveMS` | `117.97` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L958 `\QtwoReplayTopicHDDZstdThreeCpuSeconds` | `8.6967` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L959 `\QtwoReplayTopicHDDZstdThreeMaxMS` | `47496` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L960 `\QtwoReplayTopicHDDZstdThreeMaxRSSMiB` | `1181.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L961 `\QtwoReplayTopicHDDZstdThreeMedianRSSMiB` | `1052.1` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L962 `\QtwoReplayTopicHDDZstdThreeOpenMS` | `16.789` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L963 `\QtwoReplayTopicHDDZstdThreePfiftyMS` | `22431` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L964 `\QtwoReplayTopicHDDZstdThreePhysicalMB` | `1656.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L965 `\QtwoReplayTopicHDDZstdThreePninetyfiveMS` | `42557` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L966 `\QtwoReplayTopicHDDZstdThreeResolveMS` | `0.00294` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L967 `\QtwoReplayTopicHDDZstdThreeTailMS` | `22311` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L968 `\QtwoReplayTopicHDDZstdThreeToFirstMS` | `117.97` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L969 `\QtwoReplayTopicNVMeBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L970 `\QtwoReplayTopicNVMeBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L971 `\QtwoReplayTopicNVMeBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L972 `\QtwoReplayTopicNVMeBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L973 `\QtwoReplayTopicNVMeBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L974 `\QtwoReplayTopicNVMeBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L975 `\QtwoReplayTopicNVMeBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L976 `\QtwoReplayTopicNVMeBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L977 `\QtwoReplayTopicNVMeBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L978 `\QtwoReplayTopicNVMeDreamAfterResolveMS` | `80.277` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L979 `\QtwoReplayTopicNVMeDreamCpuSeconds` | `7.9828` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L980 `\QtwoReplayTopicNVMeDreamMaxMS` | `5250.8` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L981 `\QtwoReplayTopicNVMeDreamMaxRSSMiB` | `1238` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L982 `\QtwoReplayTopicNVMeDreamMedianRSSMiB` | `1140.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L983 `\QtwoReplayTopicNVMeDreamOpenMS` | `1.6147` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L984 `\QtwoReplayTopicNVMeDreamPfiftyMS` | `2071.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L985 `\QtwoReplayTopicNVMeDreamPhysicalMB` | `837.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L986 `\QtwoReplayTopicNVMeDreamPninetyfiveMS` | `5095.4` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L987 `\QtwoReplayTopicNVMeDreamResolveMS` | `0.00065799` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L988 `\QtwoReplayTopicNVMeDreamTailMS` | `1992.1` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L989 `\QtwoReplayTopicNVMeDreamToFirstMS` | `80.277` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L990 `\QtwoReplayTopicNVMeFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L991 `\QtwoReplayTopicNVMeFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L992 `\QtwoReplayTopicNVMeFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L993 `\QtwoReplayTopicNVMeFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L994 `\QtwoReplayTopicNVMeFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L995 `\QtwoReplayTopicNVMeFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L996 `\QtwoReplayTopicNVMeFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L997 `\QtwoReplayTopicNVMeFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L998 `\QtwoReplayTopicNVMeFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L999 `\QtwoReplayTopicNVMeLzFourAfterResolveMS` | `27.555` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1000 `\QtwoReplayTopicNVMeLzFourCpuSeconds` | `3.2714` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1001 `\QtwoReplayTopicNVMeLzFourMaxMS` | `12493` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1002 `\QtwoReplayTopicNVMeLzFourMaxRSSMiB` | `1165.4` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1003 `\QtwoReplayTopicNVMeLzFourMedianRSSMiB` | `1005.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1004 `\QtwoReplayTopicNVMeLzFourOpenMS` | `0.11431` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1005 `\QtwoReplayTopicNVMeLzFourPfiftyMS` | `3787` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1006 `\QtwoReplayTopicNVMeLzFourPhysicalMB` | `1936.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1007 `\QtwoReplayTopicNVMeLzFourPninetyfiveMS` | `9816.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1008 `\QtwoReplayTopicNVMeLzFourResolveMS` | `0.000612` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1009 `\QtwoReplayTopicNVMeLzFourTailMS` | `3771.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1010 `\QtwoReplayTopicNVMeLzFourToFirstMS` | `27.555` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1011 `\QtwoReplayTopicNVMeParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1012 `\QtwoReplayTopicNVMeParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1013 `\QtwoReplayTopicNVMeParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1014 `\QtwoReplayTopicNVMeParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1015 `\QtwoReplayTopicNVMeParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1016 `\QtwoReplayTopicNVMeParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1017 `\QtwoReplayTopicNVMeParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1018 `\QtwoReplayTopicNVMeParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1019 `\QtwoReplayTopicNVMeParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1020 `\QtwoReplayTopicNVMeStockAfterResolveMS` | `29.518` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1021 `\QtwoReplayTopicNVMeStockCpuSeconds` | `4.2853` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1022 `\QtwoReplayTopicNVMeStockMaxMS` | `16193` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1023 `\QtwoReplayTopicNVMeStockMaxRSSMiB` | `1186` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1024 `\QtwoReplayTopicNVMeStockMedianRSSMiB` | `1091.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1025 `\QtwoReplayTopicNVMeStockOpenMS` | `0.12322` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1026 `\QtwoReplayTopicNVMeStockPfiftyMS` | `4792.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1027 `\QtwoReplayTopicNVMeStockPhysicalMB` | `1508.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1028 `\QtwoReplayTopicNVMeStockPninetyfiveMS` | `12948` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1029 `\QtwoReplayTopicNVMeStockResolveMS` | `0.0006175` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1030 `\QtwoReplayTopicNVMeStockTailMS` | `4764.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1031 `\QtwoReplayTopicNVMeStockToFirstMS` | `29.518` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1032 `\QtwoReplayTopicNVMeZstdNineteenAfterResolveMS` | `30.562` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1033 `\QtwoReplayTopicNVMeZstdNineteenCpuSeconds` | `5.179` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1034 `\QtwoReplayTopicNVMeZstdNineteenMaxMS` | `18678` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1035 `\QtwoReplayTopicNVMeZstdNineteenMaxRSSMiB` | `1185` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1036 `\QtwoReplayTopicNVMeZstdNineteenMedianRSSMiB` | `1046.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1037 `\QtwoReplayTopicNVMeZstdNineteenOpenMS` | `0.12832` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1038 `\QtwoReplayTopicNVMeZstdNineteenPfiftyMS` | `5552.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1039 `\QtwoReplayTopicNVMeZstdNineteenPhysicalMB` | `1256.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1040 `\QtwoReplayTopicNVMeZstdNineteenPninetyfiveMS` | `15181` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1041 `\QtwoReplayTopicNVMeZstdNineteenResolveMS` | `0.00061649` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1042 `\QtwoReplayTopicNVMeZstdNineteenTailMS` | `5534.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1043 `\QtwoReplayTopicNVMeZstdNineteenToFirstMS` | `30.562` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1044 `\QtwoReplayTopicNVMeZstdThreeAfterResolveMS` | `29.518` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1045 `\QtwoReplayTopicNVMeZstdThreeCpuSeconds` | `4.2853` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1046 `\QtwoReplayTopicNVMeZstdThreeMaxMS` | `16193` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1047 `\QtwoReplayTopicNVMeZstdThreeMaxRSSMiB` | `1186` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1048 `\QtwoReplayTopicNVMeZstdThreeMedianRSSMiB` | `1091.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1049 `\QtwoReplayTopicNVMeZstdThreeOpenMS` | `0.12322` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1050 `\QtwoReplayTopicNVMeZstdThreePfiftyMS` | `4792.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1051 `\QtwoReplayTopicNVMeZstdThreePhysicalMB` | `1508.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1052 `\QtwoReplayTopicNVMeZstdThreePninetyfiveMS` | `12948` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1053 `\QtwoReplayTopicNVMeZstdThreeResolveMS` | `0.0006175` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1054 `\QtwoReplayTopicNVMeZstdThreeTailMS` | `4764.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1055 `\QtwoReplayTopicNVMeZstdThreeToFirstMS` | `29.518` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1056 `\QtwoReplayWholeHDDBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1057 `\QtwoReplayWholeHDDBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1058 `\QtwoReplayWholeHDDBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1059 `\QtwoReplayWholeHDDBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1060 `\QtwoReplayWholeHDDBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1061 `\QtwoReplayWholeHDDBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1062 `\QtwoReplayWholeHDDBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1063 `\QtwoReplayWholeHDDBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1064 `\QtwoReplayWholeHDDBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1065 `\QtwoReplayWholeHDDDreamAfterResolveMS` | `1204` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1066 `\QtwoReplayWholeHDDDreamCpuSeconds` | `10.04` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1067 `\QtwoReplayWholeHDDDreamMaxMS` | `105760` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1068 `\QtwoReplayWholeHDDDreamMaxRSSMiB` | `1363.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1069 `\QtwoReplayWholeHDDDreamMedianRSSMiB` | `1176` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1070 `\QtwoReplayWholeHDDDreamOpenMS` | `16.418` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1071 `\QtwoReplayWholeHDDDreamPfiftyMS` | `14611` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1072 `\QtwoReplayWholeHDDDreamPhysicalMB` | `1187.4` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1073 `\QtwoReplayWholeHDDDreamPninetyfiveMS` | `81156` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1074 `\QtwoReplayWholeHDDDreamResolveMS` | `0.0017125` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1075 `\QtwoReplayWholeHDDDreamTailMS` | `13890` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1076 `\QtwoReplayWholeHDDDreamToFirstMS` | `1204` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1077 `\QtwoReplayWholeHDDFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1078 `\QtwoReplayWholeHDDFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1079 `\QtwoReplayWholeHDDFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1080 `\QtwoReplayWholeHDDFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1081 `\QtwoReplayWholeHDDFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1082 `\QtwoReplayWholeHDDFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1083 `\QtwoReplayWholeHDDFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1084 `\QtwoReplayWholeHDDFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1085 `\QtwoReplayWholeHDDFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1086 `\QtwoReplayWholeHDDLzFourAfterResolveMS` | `85.541` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1087 `\QtwoReplayWholeHDDLzFourCpuSeconds` | `9.6702` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1088 `\QtwoReplayWholeHDDLzFourMaxMS` | `198760` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1089 `\QtwoReplayWholeHDDLzFourMaxRSSMiB` | `1266.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1090 `\QtwoReplayWholeHDDLzFourMedianRSSMiB` | `1114.5` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1091 `\QtwoReplayWholeHDDLzFourOpenMS` | `15.567` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1092 `\QtwoReplayWholeHDDLzFourPfiftyMS` | `24273` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1093 `\QtwoReplayWholeHDDLzFourPhysicalMB` | `2383.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1094 `\QtwoReplayWholeHDDLzFourPninetyfiveMS` | `178780` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1095 `\QtwoReplayWholeHDDLzFourResolveMS` | `0.003358` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1096 `\QtwoReplayWholeHDDLzFourTailMS` | `24153` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1097 `\QtwoReplayWholeHDDLzFourToFirstMS` | `85.545` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1098 `\QtwoReplayWholeHDDParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1099 `\QtwoReplayWholeHDDParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1100 `\QtwoReplayWholeHDDParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1101 `\QtwoReplayWholeHDDParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1102 `\QtwoReplayWholeHDDParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1103 `\QtwoReplayWholeHDDParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1104 `\QtwoReplayWholeHDDParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1105 `\QtwoReplayWholeHDDParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1106 `\QtwoReplayWholeHDDParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1107 `\QtwoReplayWholeHDDStockAfterResolveMS` | `84.338` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1108 `\QtwoReplayWholeHDDStockCpuSeconds` | `9.3566` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1109 `\QtwoReplayWholeHDDStockMaxMS` | `160350` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1110 `\QtwoReplayWholeHDDStockMaxRSSMiB` | `1266.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1111 `\QtwoReplayWholeHDDStockMedianRSSMiB` | `1085.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1112 `\QtwoReplayWholeHDDStockOpenMS` | `17.777` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1113 `\QtwoReplayWholeHDDStockPfiftyMS` | `22137` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1114 `\QtwoReplayWholeHDDStockPhysicalMB` | `1642.8` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1115 `\QtwoReplayWholeHDDStockPninetyfiveMS` | `138460` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1116 `\QtwoReplayWholeHDDStockResolveMS` | `0.0029915` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1117 `\QtwoReplayWholeHDDStockTailMS` | `22043` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1118 `\QtwoReplayWholeHDDStockToFirstMS` | `84.34` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1119 `\QtwoReplayWholeHDDZstdNineteenAfterResolveMS` | `69.089` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1120 `\QtwoReplayWholeHDDZstdNineteenCpuSeconds` | `7.8071` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1121 `\QtwoReplayWholeHDDZstdNineteenMaxMS` | `155170` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1122 `\QtwoReplayWholeHDDZstdNineteenMaxRSSMiB` | `1266.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1123 `\QtwoReplayWholeHDDZstdNineteenMedianRSSMiB` | `1105.5` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1124 `\QtwoReplayWholeHDDZstdNineteenOpenMS` | `17.545` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1125 `\QtwoReplayWholeHDDZstdNineteenPfiftyMS` | `16748` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1126 `\QtwoReplayWholeHDDZstdNineteenPhysicalMB` | `1418.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1127 `\QtwoReplayWholeHDDZstdNineteenPninetyfiveMS` | `131870` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1128 `\QtwoReplayWholeHDDZstdNineteenResolveMS` | `0.002782` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1129 `\QtwoReplayWholeHDDZstdNineteenTailMS` | `16656` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1130 `\QtwoReplayWholeHDDZstdNineteenToFirstMS` | `69.093` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1131 `\QtwoReplayWholeHDDZstdThreeAfterResolveMS` | `84.338` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1132 `\QtwoReplayWholeHDDZstdThreeCpuSeconds` | `9.3566` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1133 `\QtwoReplayWholeHDDZstdThreeMaxMS` | `160350` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1134 `\QtwoReplayWholeHDDZstdThreeMaxRSSMiB` | `1266.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1135 `\QtwoReplayWholeHDDZstdThreeMedianRSSMiB` | `1085.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1136 `\QtwoReplayWholeHDDZstdThreeOpenMS` | `17.777` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1137 `\QtwoReplayWholeHDDZstdThreePfiftyMS` | `22137` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1138 `\QtwoReplayWholeHDDZstdThreePhysicalMB` | `1642.8` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1139 `\QtwoReplayWholeHDDZstdThreePninetyfiveMS` | `138460` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1140 `\QtwoReplayWholeHDDZstdThreeResolveMS` | `0.0029915` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1141 `\QtwoReplayWholeHDDZstdThreeTailMS` | `22043` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1142 `\QtwoReplayWholeHDDZstdThreeToFirstMS` | `84.34` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1143 `\QtwoReplayWholeNVMeBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1144 `\QtwoReplayWholeNVMeBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1145 `\QtwoReplayWholeNVMeBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1146 `\QtwoReplayWholeNVMeBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1147 `\QtwoReplayWholeNVMeBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1148 `\QtwoReplayWholeNVMeBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1149 `\QtwoReplayWholeNVMeBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1150 `\QtwoReplayWholeNVMeBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1151 `\QtwoReplayWholeNVMeBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1152 `\QtwoReplayWholeNVMeDreamAfterResolveMS` | `94.81` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1153 `\QtwoReplayWholeNVMeDreamCpuSeconds` | `8.9259` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1154 `\QtwoReplayWholeNVMeDreamMaxMS` | `17352` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1155 `\QtwoReplayWholeNVMeDreamMaxRSSMiB` | `1351` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1156 `\QtwoReplayWholeNVMeDreamMedianRSSMiB` | `1174.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1157 `\QtwoReplayWholeNVMeDreamOpenMS` | `1.2466` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1158 `\QtwoReplayWholeNVMeDreamPfiftyMS` | `2695` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1159 `\QtwoReplayWholeNVMeDreamPhysicalMB` | `1187.4` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1160 `\QtwoReplayWholeNVMeDreamPninetyfiveMS` | `14375` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1161 `\QtwoReplayWholeNVMeDreamResolveMS` | `0.00067601` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1162 `\QtwoReplayWholeNVMeDreamTailMS` | `2254.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1163 `\QtwoReplayWholeNVMeDreamToFirstMS` | `94.81` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1164 `\QtwoReplayWholeNVMeFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1165 `\QtwoReplayWholeNVMeFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1166 `\QtwoReplayWholeNVMeFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1167 `\QtwoReplayWholeNVMeFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1168 `\QtwoReplayWholeNVMeFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1169 `\QtwoReplayWholeNVMeFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1170 `\QtwoReplayWholeNVMeFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1171 `\QtwoReplayWholeNVMeFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1172 `\QtwoReplayWholeNVMeFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1173 `\QtwoReplayWholeNVMeLzFourAfterResolveMS` | `11.998` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1174 `\QtwoReplayWholeNVMeLzFourCpuSeconds` | `3.7519` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1175 `\QtwoReplayWholeNVMeLzFourMaxMS` | `28092` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1176 `\QtwoReplayWholeNVMeLzFourMaxRSSMiB` | `1254.7` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1177 `\QtwoReplayWholeNVMeLzFourMedianRSSMiB` | `1106.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1178 `\QtwoReplayWholeNVMeLzFourOpenMS` | `0.20667` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1179 `\QtwoReplayWholeNVMeLzFourPfiftyMS` | `4477.1` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1180 `\QtwoReplayWholeNVMeLzFourPhysicalMB` | `2383.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1181 `\QtwoReplayWholeNVMeLzFourPninetyfiveMS` | `26435` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1182 `\QtwoReplayWholeNVMeLzFourResolveMS` | `0.00057601` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1183 `\QtwoReplayWholeNVMeLzFourTailMS` | `4461` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1184 `\QtwoReplayWholeNVMeLzFourToFirstMS` | `11.999` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1185 `\QtwoReplayWholeNVMeParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1186 `\QtwoReplayWholeNVMeParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1187 `\QtwoReplayWholeNVMeParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1188 `\QtwoReplayWholeNVMeParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1189 `\QtwoReplayWholeNVMeParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1190 `\QtwoReplayWholeNVMeParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1191 `\QtwoReplayWholeNVMeParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1192 `\QtwoReplayWholeNVMeParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1193 `\QtwoReplayWholeNVMeParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1194 `\QtwoReplayWholeNVMeStockAfterResolveMS` | `12.452` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1195 `\QtwoReplayWholeNVMeStockCpuSeconds` | `5.1526` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1196 `\QtwoReplayWholeNVMeStockMaxMS` | `37297` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1197 `\QtwoReplayWholeNVMeStockMaxRSSMiB` | `1118.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1198 `\QtwoReplayWholeNVMeStockMedianRSSMiB` | `990.83` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1199 `\QtwoReplayWholeNVMeStockOpenMS` | `0.16569` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1200 `\QtwoReplayWholeNVMeStockPfiftyMS` | `5695` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1201 `\QtwoReplayWholeNVMeStockPhysicalMB` | `1642.8` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1202 `\QtwoReplayWholeNVMeStockPninetyfiveMS` | `34057` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1203 `\QtwoReplayWholeNVMeStockResolveMS` | `0.00080551` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1204 `\QtwoReplayWholeNVMeStockTailMS` | `5681.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1205 `\QtwoReplayWholeNVMeStockToFirstMS` | `12.452` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1206 `\QtwoReplayWholeNVMeZstdNineteenAfterResolveMS` | `14.542` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1207 `\QtwoReplayWholeNVMeZstdNineteenCpuSeconds` | `5.5709` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1208 `\QtwoReplayWholeNVMeZstdNineteenMaxMS` | `42798` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1209 `\QtwoReplayWholeNVMeZstdNineteenMaxRSSMiB` | `1185` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1210 `\QtwoReplayWholeNVMeZstdNineteenMedianRSSMiB` | `1103` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1211 `\QtwoReplayWholeNVMeZstdNineteenOpenMS` | `0.16621` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1212 `\QtwoReplayWholeNVMeZstdNineteenPfiftyMS` | `5852.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1213 `\QtwoReplayWholeNVMeZstdNineteenPhysicalMB` | `1418.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1214 `\QtwoReplayWholeNVMeZstdNineteenPninetyfiveMS` | `38915` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1215 `\QtwoReplayWholeNVMeZstdNineteenResolveMS` | `0.00058599` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1216 `\QtwoReplayWholeNVMeZstdNineteenTailMS` | `5836.4` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1217 `\QtwoReplayWholeNVMeZstdNineteenToFirstMS` | `14.542` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1218 `\QtwoReplayWholeNVMeZstdThreeAfterResolveMS` | `12.452` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1219 `\QtwoReplayWholeNVMeZstdThreeCpuSeconds` | `5.1526` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1220 `\QtwoReplayWholeNVMeZstdThreeMaxMS` | `37297` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1221 `\QtwoReplayWholeNVMeZstdThreeMaxRSSMiB` | `1118.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1222 `\QtwoReplayWholeNVMeZstdThreeMedianRSSMiB` | `990.83` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1223 `\QtwoReplayWholeNVMeZstdThreeOpenMS` | `0.16569` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1224 `\QtwoReplayWholeNVMeZstdThreePfiftyMS` | `5695` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1225 `\QtwoReplayWholeNVMeZstdThreePhysicalMB` | `1642.8` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1226 `\QtwoReplayWholeNVMeZstdThreePninetyfiveMS` | `34057` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1227 `\QtwoReplayWholeNVMeZstdThreeResolveMS` | `0.00080551` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1228 `\QtwoReplayWholeNVMeZstdThreeTailMS` | `5681.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1229 `\QtwoReplayWholeNVMeZstdThreeToFirstMS` | `12.452` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1230 `\QtwoStageRows` | `W1 & HDD & 17.60 & 181.40 & 81.59 & 18.88 & 18.35 & 94.59 & 400.81 & 35.81\\ W1 & NVMe & 2.09 & 21.46 & 28.87 & 18.80 & 0.12 & 18.05 & 71.83 & 29.39\\ W3 & HDD & 24.11 & 52.76 & 32.54 & 1.53 & 29.05 & 100.67 & 85.43 & 6.02\\ W3 & NVMe & 2.10 & 1.89 & 6.82 & 1.61 & 0.34 & 11.53 & 13.97 & 4.96\\ W4 & HDD & 24.39 & 41.54 & 50.59 & 3.07 & 31.11 & 98.38 & 110.53 & 7.31\\ W4 & NVMe & 2.10 & 2.21 & 8.07 & 3.04 & 0.34 & 12.10 & 22.44 & 6.46\\` | value ← measurements.json q2.selective, readers | timed | read_values.selective | `make check-paper` |
| fig/raw/data/q2-values.tex L1237 `\QtwoTopicCitrusDepthHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1238 `\QtwoTopicCitrusDepthHDDBoundFraction` | `0.083536` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1239 `\QtwoTopicCitrusDepthHDDBytesRatio` | `0.71252` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1240 `\QtwoTopicCitrusDepthHDDDream` | `6.5171` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1241 `\QtwoTopicCitrusDepthHDDDreamFractionMemory` | `0.08718` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1242 `\QtwoTopicCitrusDepthHDDDreamMBps` | `70.698` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1243 `\QtwoTopicCitrusDepthHDDDreamMemoryRate` | `74.755` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1244 `\QtwoTopicCitrusDepthHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1245 `\QtwoTopicCitrusDepthHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1246 `\QtwoTopicCitrusDepthHDDLzFour` | `6.1827` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1247 `\QtwoTopicCitrusDepthHDDLzFourBytesRatio` | `0.59419` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1248 `\QtwoTopicCitrusDepthHDDLzFourFractionMemory` | `0.18818` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1249 `\QtwoTopicCitrusDepthHDDLzFourMBps` | `112.88` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1250 `\QtwoTopicCitrusDepthHDDLzFourMemoryRate` | `32.855` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1251 `\QtwoTopicCitrusDepthHDDLzFourRatio` | `1.0541` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1252 `\QtwoTopicCitrusDepthHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1253 `\QtwoTopicCitrusDepthHDDRatio` | `1.1333` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1254 `\QtwoTopicCitrusDepthHDDStock` | `5.7506` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1255 `\QtwoTopicCitrusDepthHDDZstdNineteen` | `5.9746` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1256 `\QtwoTopicCitrusDepthHDDZstdNineteenBytesRatio` | `0.73351` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1257 `\QtwoTopicCitrusDepthHDDZstdNineteenFractionMemory` | `0.26412` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1258 `\QtwoTopicCitrusDepthHDDZstdNineteenMBps` | `88.359` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1259 `\QtwoTopicCitrusDepthHDDZstdNineteenMemoryRate` | `22.621` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1260 `\QtwoTopicCitrusDepthHDDZstdNineteenRatio` | `1.0908` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1261 `\QtwoTopicCitrusDepthHDDZstdThree` | `5.7506` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1262 `\QtwoTopicCitrusDepthHDDZstdThreeBytesRatio` | `0.71252` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1263 `\QtwoTopicCitrusDepthHDDZstdThreeFractionMemory` | `0.22351` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1264 `\QtwoTopicCitrusDepthHDDZstdThreeMBps` | `87.553` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1265 `\QtwoTopicCitrusDepthHDDZstdThreeMemoryRate` | `25.729` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1266 `\QtwoTopicCitrusDepthHDDZstdThreeRatio` | `1.1333` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1267 `\QtwoTopicCitrusDepthNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1268 `\QtwoTopicCitrusDepthNVMeBoundFraction` | `0.94691` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1269 `\QtwoTopicCitrusDepthNVMeBytesRatio` | `0.74171` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1270 `\QtwoTopicCitrusDepthNVMeDream` | `73.874` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1271 `\QtwoTopicCitrusDepthNVMeDreamFractionMemory` | `0.98822` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1272 `\QtwoTopicCitrusDepthNVMeDreamMBps` | `801.39` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1273 `\QtwoTopicCitrusDepthNVMeDreamMemoryRate` | `74.755` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1274 `\QtwoTopicCitrusDepthNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1275 `\QtwoTopicCitrusDepthNVMeLzFour` | `27.306` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1276 `\QtwoTopicCitrusDepthNVMeLzFourBytesRatio` | `0.61246` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1277 `\QtwoTopicCitrusDepthNVMeLzFourFractionMemory` | `0.83112` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1278 `\QtwoTopicCitrusDepthNVMeLzFourMBps` | `483.65` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1279 `\QtwoTopicCitrusDepthNVMeLzFourMemoryRate` | `32.855` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1280 `\QtwoTopicCitrusDepthNVMeLzFourRatio` | `2.7054` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1281 `\QtwoTopicCitrusDepthNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1282 `\QtwoTopicCitrusDepthNVMeRatio` | `3.2541` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1283 `\QtwoTopicCitrusDepthNVMeStock` | `22.702` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1284 `\QtwoTopicCitrusDepthNVMeZstdNineteen` | `20.416` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1285 `\QtwoTopicCitrusDepthNVMeZstdNineteenBytesRatio` | `0.76694` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1286 `\QtwoTopicCitrusDepthNVMeZstdNineteenFractionMemory` | `0.90254` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1287 `\QtwoTopicCitrusDepthNVMeZstdNineteenMBps` | `288.78` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1288 `\QtwoTopicCitrusDepthNVMeZstdNineteenMemoryRate` | `22.621` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1289 `\QtwoTopicCitrusDepthNVMeZstdNineteenRatio` | `3.6185` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1290 `\QtwoTopicCitrusDepthNVMeZstdThree` | `22.702` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1291 `\QtwoTopicCitrusDepthNVMeZstdThreeBytesRatio` | `0.74171` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1292 `\QtwoTopicCitrusDepthNVMeZstdThreeFractionMemory` | `0.88234` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1293 `\QtwoTopicCitrusDepthNVMeZstdThreeMBps` | `332.03` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1294 `\QtwoTopicCitrusDepthNVMeZstdThreeMemoryRate` | `25.729` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1295 `\QtwoTopicCitrusDepthNVMeZstdThreeRatio` | `3.2541` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1296 `\QtwoTopicConfidenceHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1297 `\QtwoTopicConfidenceHDDBoundFraction` | `0.047673` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1298 `\QtwoTopicConfidenceHDDBytesRatio` | `0.78115` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1299 `\QtwoTopicConfidenceHDDDream` | `3.2177` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1300 `\QtwoTopicConfidenceHDDDreamFractionMemory` | `0.048655` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1301 `\QtwoTopicConfidenceHDDDreamMBps` | `83.572` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1302 `\QtwoTopicConfidenceHDDDreamMemoryRate` | `66.134` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1303 `\QtwoTopicConfidenceHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1304 `\QtwoTopicConfidenceHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1305 `\QtwoTopicConfidenceHDDLzFour` | `3.1625` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1306 `\QtwoTopicConfidenceHDDLzFourBytesRatio` | `0.69747` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1307 `\QtwoTopicConfidenceHDDLzFourFractionMemory` | `0.094928` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1308 `\QtwoTopicConfidenceHDDLzFourMBps` | `117.77` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1309 `\QtwoTopicConfidenceHDDLzFourMemoryRate` | `33.315` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1310 `\QtwoTopicConfidenceHDDLzFourRatio` | `1.0174` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1311 `\QtwoTopicConfidenceHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1312 `\QtwoTopicConfidenceHDDRatio` | `1.1868` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1313 `\QtwoTopicConfidenceHDDStock` | `2.7113` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1314 `\QtwoTopicConfidenceHDDZstdNineteen` | `2.7424` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1315 `\QtwoTopicConfidenceHDDZstdNineteenBytesRatio` | `0.78208` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1316 `\QtwoTopicConfidenceHDDZstdNineteenFractionMemory` | `0.15258` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1317 `\QtwoTopicConfidenceHDDZstdNineteenMBps` | `91.073` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1318 `\QtwoTopicConfidenceHDDZstdNineteenMemoryRate` | `17.974` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1319 `\QtwoTopicConfidenceHDDZstdNineteenRatio` | `1.1733` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1320 `\QtwoTopicConfidenceHDDZstdThree` | `2.7113` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1321 `\QtwoTopicConfidenceHDDZstdThreeBytesRatio` | `0.78115` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1322 `\QtwoTopicConfidenceHDDZstdThreeFractionMemory` | `0.12895` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1323 `\QtwoTopicConfidenceHDDZstdThreeMBps` | `90.15` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1324 `\QtwoTopicConfidenceHDDZstdThreeMemoryRate` | `21.027` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1325 `\QtwoTopicConfidenceHDDZstdThreeRatio` | `1.1868` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1326 `\QtwoTopicConfidenceNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1327 `\QtwoTopicConfidenceNVMeBoundFraction` | `0.91004` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1328 `\QtwoTopicConfidenceNVMeBytesRatio` | `0.79496` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1329 `\QtwoTopicConfidenceNVMeDream` | `61.423` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1330 `\QtwoTopicConfidenceNVMeDreamFractionMemory` | `0.92877` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1331 `\QtwoTopicConfidenceNVMeDreamMBps` | `1595.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1332 `\QtwoTopicConfidenceNVMeDreamMemoryRate` | `66.134` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1333 `\QtwoTopicConfidenceNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1334 `\QtwoTopicConfidenceNVMeLzFour` | `24.227` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1335 `\QtwoTopicConfidenceNVMeLzFourBytesRatio` | `0.70952` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1336 `\QtwoTopicConfidenceNVMeLzFourFractionMemory` | `0.72721` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1337 `\QtwoTopicConfidenceNVMeLzFourMBps` | `886.86` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1338 `\QtwoTopicConfidenceNVMeLzFourMemoryRate` | `33.315` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1339 `\QtwoTopicConfidenceNVMeLzFourRatio` | `2.5353` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1340 `\QtwoTopicConfidenceNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1341 `\QtwoTopicConfidenceNVMeRatio` | `3.4055` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1342 `\QtwoTopicConfidenceNVMeStock` | `18.036` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1343 `\QtwoTopicConfidenceNVMeZstdNineteen` | `15.149` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1344 `\QtwoTopicConfidenceNVMeZstdNineteenBytesRatio` | `0.79715` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1345 `\QtwoTopicConfidenceNVMeZstdNineteenFractionMemory` | `0.84285` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1346 `\QtwoTopicConfidenceNVMeZstdNineteenMBps` | `493.59` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1347 `\QtwoTopicConfidenceNVMeZstdNineteenMemoryRate` | `17.974` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1348 `\QtwoTopicConfidenceNVMeZstdNineteenRatio` | `4.0546` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1349 `\QtwoTopicConfidenceNVMeZstdThree` | `18.036` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1350 `\QtwoTopicConfidenceNVMeZstdThreeBytesRatio` | `0.79496` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1351 `\QtwoTopicConfidenceNVMeZstdThreeFractionMemory` | `0.85778` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1352 `\QtwoTopicConfidenceNVMeZstdThreeMBps` | `589.28` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1353 `\QtwoTopicConfidenceNVMeZstdThreeMemoryRate` | `21.027` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1354 `\QtwoTopicConfidenceNVMeZstdThreeRatio` | `3.4055` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1355 `\QtwoTopicFreiburgHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1356 `\QtwoTopicFreiburgHDDBoundFraction` | `0.43418` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1357 `\QtwoTopicFreiburgHDDBytesRatio` | `0.46747` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1358 `\QtwoTopicFreiburgHDDDream` | `64.792` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1359 `\QtwoTopicFreiburgHDDDreamFractionMemory` | `0.46689` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1360 `\QtwoTopicFreiburgHDDDreamMBps` | `70.726` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1361 `\QtwoTopicFreiburgHDDDreamMemoryRate` | `138.77` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1362 `\QtwoTopicFreiburgHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1363 `\QtwoTopicFreiburgHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1364 `\QtwoTopicFreiburgHDDLzFour` | `18.58` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1365 `\QtwoTopicFreiburgHDDLzFourBytesRatio` | `0.20218` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1366 `\QtwoTopicFreiburgHDDLzFourFractionMemory` | `0.58161` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1367 `\QtwoTopicFreiburgHDDLzFourMBps` | `100.32` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1368 `\QtwoTopicFreiburgHDDLzFourMemoryRate` | `31.946` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1369 `\QtwoTopicFreiburgHDDLzFourRatio` | `3.4872` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1370 `\QtwoTopicFreiburgHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1371 `\QtwoTopicFreiburgHDDRatio` | `3.5063` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1372 `\QtwoTopicFreiburgHDDStock` | `18.479` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1373 `\QtwoTopicFreiburgHDDZstdNineteen` | `23.4` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1374 `\QtwoTopicFreiburgHDDZstdNineteenBytesRatio` | `0.91044` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1375 `\QtwoTopicFreiburgHDDZstdNineteenFractionMemory` | `0.69621` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1376 `\QtwoTopicFreiburgHDDZstdNineteenMBps` | `28.056` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1377 `\QtwoTopicFreiburgHDDZstdNineteenMemoryRate` | `33.611` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1378 `\QtwoTopicFreiburgHDDZstdNineteenRatio` | `2.7689` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1379 `\QtwoTopicFreiburgHDDZstdThree` | `18.479` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1380 `\QtwoTopicFreiburgHDDZstdThreeBytesRatio` | `0.46747` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1381 `\QtwoTopicFreiburgHDDZstdThreeFractionMemory` | `0.70288` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1382 `\QtwoTopicFreiburgHDDZstdThreeMBps` | `43.149` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1383 `\QtwoTopicFreiburgHDDZstdThreeMemoryRate` | `26.29` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1384 `\QtwoTopicFreiburgHDDZstdThreeRatio` | `3.5063` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1385 `\QtwoTopicFreiburgNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1386 `\QtwoTopicFreiburgNVMeBoundFraction` | `0.92595` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1387 `\QtwoTopicFreiburgNVMeBytesRatio` | `0.5095` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1388 `\QtwoTopicFreiburgNVMeDream` | `138.18` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1389 `\QtwoTopicFreiburgNVMeDreamFractionMemory` | `0.99571` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1390 `\QtwoTopicFreiburgNVMeDreamMBps` | `150.87` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1391 `\QtwoTopicFreiburgNVMeDreamMemoryRate` | `138.77` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1392 `\QtwoTopicFreiburgNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1393 `\QtwoTopicFreiburgNVMeLzFour` | `29.054` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1394 `\QtwoTopicFreiburgNVMeLzFourBytesRatio` | `0.22308` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1395 `\QtwoTopicFreiburgNVMeLzFourFractionMemory` | `0.90946` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1396 `\QtwoTopicFreiburgNVMeLzFourMBps` | `142.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1397 `\QtwoTopicFreiburgNVMeLzFourMemoryRate` | `31.946` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1398 `\QtwoTopicFreiburgNVMeLzFourRatio` | `4.756` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1399 `\QtwoTopicFreiburgNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1400 `\QtwoTopicFreiburgNVMeRatio` | `5.4867` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1401 `\QtwoTopicFreiburgNVMeStock` | `25.184` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1402 `\QtwoTopicFreiburgNVMeZstdNineteen` | `32.866` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1403 `\QtwoTopicFreiburgNVMeZstdNineteenBytesRatio` | `0.91395` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1404 `\QtwoTopicFreiburgNVMeZstdNineteenFractionMemory` | `0.97784` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1405 `\QtwoTopicFreiburgNVMeZstdNineteenMBps` | `39.263` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1406 `\QtwoTopicFreiburgNVMeZstdNineteenMemoryRate` | `33.611` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1407 `\QtwoTopicFreiburgNVMeZstdNineteenRatio` | `4.2043` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1408 `\QtwoTopicFreiburgNVMeZstdThree` | `25.184` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1409 `\QtwoTopicFreiburgNVMeZstdThreeBytesRatio` | `0.5095` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1410 `\QtwoTopicFreiburgNVMeZstdThreeFractionMemory` | `0.95794` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1411 `\QtwoTopicFreiburgNVMeZstdThreeMBps` | `53.968` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1412 `\QtwoTopicFreiburgNVMeZstdThreeMemoryRate` | `26.29` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1413 `\QtwoTopicFreiburgNVMeZstdThreeRatio` | `5.4867` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1414 `\QtwoTopicGeodeHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1415 `\QtwoTopicGeodeHDDBoundFraction` | `0.2153` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1416 `\QtwoTopicGeodeHDDBytesRatio` | `0.50792` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1417 `\QtwoTopicGeodeHDDDream` | `15.568` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1418 `\QtwoTopicGeodeHDDDreamFractionMemory` | `0.21724` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1419 `\QtwoTopicGeodeHDDDreamMBps` | `78.265` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1420 `\QtwoTopicGeodeHDDDreamMemoryRate` | `71.663` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1421 `\QtwoTopicGeodeHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1422 `\QtwoTopicGeodeHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1423 `\QtwoTopicGeodeHDDLzFour` | `8.085` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1424 `\QtwoTopicGeodeHDDLzFourBytesRatio` | `0.37695` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1425 `\QtwoTopicGeodeHDDLzFourFractionMemory` | `0.20678` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1426 `\QtwoTopicGeodeHDDLzFourMBps` | `107.83` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1427 `\QtwoTopicGeodeHDDLzFourMemoryRate` | `39.1` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1428 `\QtwoTopicGeodeHDDLzFourRatio` | `1.9255` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1429 `\QtwoTopicGeodeHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1430 `\QtwoTopicGeodeHDDRatio` | `2.2144` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1431 `\QtwoTopicGeodeHDDStock` | `7.0305` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1432 `\QtwoTopicGeodeHDDZstdNineteen` | `10.968` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1433 `\QtwoTopicGeodeHDDZstdNineteenBytesRatio` | `0.63234` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1434 `\QtwoTopicGeodeHDDZstdNineteenFractionMemory` | `0.42202` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1435 `\QtwoTopicGeodeHDDZstdNineteenMBps` | `87.197` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1436 `\QtwoTopicGeodeHDDZstdNineteenMemoryRate` | `25.989` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1437 `\QtwoTopicGeodeHDDZstdNineteenRatio` | `1.4194` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1438 `\QtwoTopicGeodeHDDZstdThree` | `7.0305` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1439 `\QtwoTopicGeodeHDDZstdThreeBytesRatio` | `0.50792` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1440 `\QtwoTopicGeodeHDDZstdThreeFractionMemory` | `0.25008` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1441 `\QtwoTopicGeodeHDDZstdThreeMBps` | `69.587` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1442 `\QtwoTopicGeodeHDDZstdThreeMemoryRate` | `28.113` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1443 `\QtwoTopicGeodeHDDZstdThreeRatio` | `2.2144` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1444 `\QtwoTopicGeodeNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1445 `\QtwoTopicGeodeNVMeBoundFraction` | `0.96093` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1446 `\QtwoTopicGeodeNVMeBytesRatio` | `0.53803` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1447 `\QtwoTopicGeodeNVMeDream` | `69.482` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1448 `\QtwoTopicGeodeNVMeDreamFractionMemory` | `0.96957` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1449 `\QtwoTopicGeodeNVMeDreamMBps` | `349.31` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1450 `\QtwoTopicGeodeNVMeDreamMemoryRate` | `71.663` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1451 `\QtwoTopicGeodeNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1452 `\QtwoTopicGeodeNVMeLzFour` | `34.001` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1453 `\QtwoTopicGeodeNVMeLzFourBytesRatio` | `0.39448` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1454 `\QtwoTopicGeodeNVMeLzFourFractionMemory` | `0.8696` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1455 `\QtwoTopicGeodeNVMeLzFourMBps` | `433.32` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1456 `\QtwoTopicGeodeNVMeLzFourMemoryRate` | `39.1` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1457 `\QtwoTopicGeodeNVMeLzFourRatio` | `2.0435` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1458 `\QtwoTopicGeodeNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1459 `\QtwoTopicGeodeNVMeRatio` | `2.6627` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1460 `\QtwoTopicGeodeNVMeStock` | `26.094` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1461 `\QtwoTopicGeodeNVMeZstdNineteen` | `24.312` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1462 `\QtwoTopicGeodeNVMeZstdNineteenBytesRatio` | `0.68705` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1463 `\QtwoTopicGeodeNVMeZstdNineteenFractionMemory` | `0.93548` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1464 `\QtwoTopicGeodeNVMeZstdNineteenMBps` | `177.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1465 `\QtwoTopicGeodeNVMeZstdNineteenMemoryRate` | `25.989` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1466 `\QtwoTopicGeodeNVMeZstdNineteenRatio` | `2.8579` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1467 `\QtwoTopicGeodeNVMeZstdThree` | `26.094` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1468 `\QtwoTopicGeodeNVMeZstdThreeBytesRatio` | `0.53803` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1469 `\QtwoTopicGeodeNVMeZstdThreeFractionMemory` | `0.92818` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1470 `\QtwoTopicGeodeNVMeZstdThreeMBps` | `243.82` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1471 `\QtwoTopicGeodeNVMeZstdThreeMemoryRate` | `28.113` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1472 `\QtwoTopicGeodeNVMeZstdThreeRatio` | `2.6627` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1473 `\QtwoTopicHDDAllMBpsHigh` | `114.79` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1474 `\QtwoTopicHDDAllMBpsLow` | `43.149` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1475 `\QtwoTopicHDDBestMin` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1476 `\QtwoTopicHDDFasterCount` | `10` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1477 `\QtwoTopicHDDGeom` | `2.5064` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1478 `\QtwoTopicHDDLongMBpsHigh` | `114.79` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1479 `\QtwoTopicHDDLongMBpsLow` | `43.149` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1480 `\QtwoTopicHDDLzFourFasterCount` | `10` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1481 `\QtwoTopicHDDLzFourGeom` | `3.013` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1482 `\QtwoTopicHDDLzFourZedHigh` | `5.2235` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1483 `\QtwoTopicHDDLzFourZedLow` | `5.0065` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1484 `\QtwoTopicHDDMinRate` | `3.2177` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1485 `\QtwoTopicHDDSlowTopic` | `CitrusFarm confidence` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1486 `\QtwoTopicHDDZedHigh` | `2.661` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1487 `\QtwoTopicHDDZedLow` | `2.6173` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1488 `\QtwoTopicHDDZstdNineteenFasterCount` | `10` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1489 `\QtwoTopicHDDZstdNineteenGeom` | `2.1353` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1490 `\QtwoTopicHDDZstdNineteenZedHigh` | `2.2653` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1491 `\QtwoTopicHDDZstdNineteenZedLow` | `2.2553` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1492 `\QtwoTopicHDDZstdThreeFasterCount` | `10` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1493 `\QtwoTopicHDDZstdThreeGeom` | `2.5064` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1494 `\QtwoTopicHDDZstdThreeZedHigh` | `2.661` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1495 `\QtwoTopicHDDZstdThreeZedLow` | `2.6173` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1496 `\QtwoTopicNVMeAllBoundFractionHigh` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1497 `\QtwoTopicNVMeAllBoundFractionLow` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1498 `\QtwoTopicNVMeBestMin` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1499 `\QtwoTopicNVMeFasterCount` | `10` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1500 `\QtwoTopicNVMeGeom` | `2.4264` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1501 `\QtwoTopicNVMeLongBoundFractionHigh` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1502 `\QtwoTopicNVMeLongBoundFractionLow` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1503 `\QtwoTopicNVMeLzFourFasterCount` | `10` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1504 `\QtwoTopicNVMeLzFourGeom` | `1.9108` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1505 `\QtwoTopicNVMeLzFourZedHigh` | `1.1486` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1506 `\QtwoTopicNVMeLzFourZedLow` | `1.1195` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1507 `\QtwoTopicNVMeMinRate` | `39.268` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1508 `\QtwoTopicNVMeSlowTopic` | `RELLIS points` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1509 `\QtwoTopicNVMeZedHigh` | `1.387` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1510 `\QtwoTopicNVMeZedLow` | `1.3649` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1511 `\QtwoTopicNVMeZstdNineteenFasterCount` | `10` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1512 `\QtwoTopicNVMeZstdNineteenGeom` | `2.6809` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1513 `\QtwoTopicNVMeZstdNineteenZedHigh` | `1.5965` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1514 `\QtwoTopicNVMeZstdNineteenZedLow` | `1.5658` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1515 `\QtwoTopicNVMeZstdThreeFasterCount` | `10` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1516 `\QtwoTopicNVMeZstdThreeGeom` | `2.4264` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1517 `\QtwoTopicNVMeZstdThreeZedHigh` | `1.387` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1518 `\QtwoTopicNVMeZstdThreeZedLow` | `1.3649` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1519 `\QtwoTopicNarrowWideHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1520 `\QtwoTopicNarrowWideHDDBoundFraction` | `0.27603` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1521 `\QtwoTopicNarrowWideHDDBytesRatio` | `0.3892` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1522 `\QtwoTopicNarrowWideHDDDream` | `79.576` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1523 `\QtwoTopicNarrowWideHDDDreamFractionMemory` | `0.29161` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1524 `\QtwoTopicNarrowWideHDDDreamMBps` | `114.79` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1525 `\QtwoTopicNarrowWideHDDDreamMemoryRate` | `272.89` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1526 `\QtwoTopicNarrowWideHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1527 `\QtwoTopicNarrowWideHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1528 `\QtwoTopicNarrowWideHDDLzFour` | `20.008` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1529 `\QtwoTopicNarrowWideHDDLzFourBytesRatio` | `0.33812` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1530 `\QtwoTopicNarrowWideHDDLzFourFractionMemory` | `0.07898` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1531 `\QtwoTopicNarrowWideHDDLzFourMBps` | `85.362` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1532 `\QtwoTopicNarrowWideHDDLzFourMemoryRate` | `253.33` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1533 `\QtwoTopicNarrowWideHDDLzFourRatio` | `3.9772` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1534 `\QtwoTopicNarrowWideHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1535 `\QtwoTopicNarrowWideHDDRatio` | `4.2871` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1536 `\QtwoTopicNarrowWideHDDStock` | `18.562` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1537 `\QtwoTopicNarrowWideHDDZstdNineteen` | `26.547` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1538 `\QtwoTopicNarrowWideHDDZstdNineteenBytesRatio` | `0.43007` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1539 `\QtwoTopicNarrowWideHDDZstdNineteenFractionMemory` | `0.20081` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1540 `\QtwoTopicNarrowWideHDDZstdNineteenMBps` | `89.044` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1541 `\QtwoTopicNarrowWideHDDZstdNineteenMemoryRate` | `132.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1542 `\QtwoTopicNarrowWideHDDZstdNineteenRatio` | `2.9975` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1543 `\QtwoTopicNarrowWideHDDZstdThree` | `18.562` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1544 `\QtwoTopicNarrowWideHDDZstdThreeBytesRatio` | `0.3892` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1545 `\QtwoTopicNarrowWideHDDZstdThreeFractionMemory` | `0.11234` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1546 `\QtwoTopicNarrowWideHDDZstdThreeMBps` | `68.798` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1547 `\QtwoTopicNarrowWideHDDZstdThreeMemoryRate` | `165.23` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1548 `\QtwoTopicNarrowWideHDDZstdThreeRatio` | `4.2871` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1549 `\QtwoTopicNarrowWideNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1550 `\QtwoTopicNarrowWideNVMeBoundFraction` | `0.93377` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1551 `\QtwoTopicNarrowWideNVMeBytesRatio` | `0.44718` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1552 `\QtwoTopicNarrowWideNVMeDream` | `269.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1553 `\QtwoTopicNarrowWideNVMeDreamFractionMemory` | `0.98649` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1554 `\QtwoTopicNarrowWideNVMeDreamMBps` | `388.28` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1555 `\QtwoTopicNarrowWideNVMeDreamMemoryRate` | `272.89` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1556 `\QtwoTopicNarrowWideNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1557 `\QtwoTopicNarrowWideNVMeLzFour` | `186.01` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1558 `\QtwoTopicNarrowWideNVMeLzFourBytesRatio` | `0.37989` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1559 `\QtwoTopicNarrowWideNVMeLzFourFractionMemory` | `0.73427` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1560 `\QtwoTopicNarrowWideNVMeLzFourMBps` | `706.24` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1561 `\QtwoTopicNarrowWideNVMeLzFourMemoryRate` | `253.33` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1562 `\QtwoTopicNarrowWideNVMeLzFourRatio` | `1.4472` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1563 `\QtwoTopicNarrowWideNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1564 `\QtwoTopicNarrowWideNVMeRatio` | `1.9386` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1565 `\QtwoTopicNarrowWideNVMeStock` | `138.86` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1566 `\QtwoTopicNarrowWideNVMeZstdNineteen` | `113.75` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1567 `\QtwoTopicNarrowWideNVMeZstdNineteenBytesRatio` | `0.49799` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1568 `\QtwoTopicNarrowWideNVMeZstdNineteenFractionMemory` | `0.86044` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1569 `\QtwoTopicNarrowWideNVMeZstdNineteenMBps` | `329.47` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1570 `\QtwoTopicNarrowWideNVMeZstdNineteenMemoryRate` | `132.2` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1571 `\QtwoTopicNarrowWideNVMeZstdNineteenRatio` | `2.3665` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1572 `\QtwoTopicNarrowWideNVMeZstdThree` | `138.86` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1573 `\QtwoTopicNarrowWideNVMeZstdThreeBytesRatio` | `0.44718` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1574 `\QtwoTopicNarrowWideNVMeZstdThreeFractionMemory` | `0.84043` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1575 `\QtwoTopicNarrowWideNVMeZstdThreeMBps` | `447.89` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1576 `\QtwoTopicNarrowWideNVMeZstdThreeMemoryRate` | `165.23` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1577 `\QtwoTopicNarrowWideNVMeZstdThreeRatio` | `1.9386` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1578 `\QtwoTopicRellisHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1579 `\QtwoTopicRellisHDDBoundFraction` | `0.41148` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1580 `\QtwoTopicRellisHDDBytesRatio` | `0.27355` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1581 `\QtwoTopicRellisHDDDream` | `16.509` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1582 `\QtwoTopicRellisHDDDreamFractionMemory` | `0.41401` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1583 `\QtwoTopicRellisHDDDreamMBps` | `94.835` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1584 `\QtwoTopicRellisHDDDreamMemoryRate` | `39.876` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1585 `\QtwoTopicRellisHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1586 `\QtwoTopicRellisHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1587 `\QtwoTopicRellisHDDLzFour` | `4.3811` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1588 `\QtwoTopicRellisHDDLzFourBytesRatio` | `0.20874` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1589 `\QtwoTopicRellisHDDLzFourFractionMemory` | `0.23356` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1590 `\QtwoTopicRellisHDDLzFourMBps` | `120.56` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1591 `\QtwoTopicRellisHDDLzFourMemoryRate` | `18.758` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1592 `\QtwoTopicRellisHDDLzFourRatio` | `3.7682` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1593 `\QtwoTopicRellisHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1594 `\QtwoTopicRellisHDDRatio` | `3.803` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1595 `\QtwoTopicRellisHDDStock` | `4.3411` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1596 `\QtwoTopicRellisHDDZstdNineteen` | `4.9634` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1597 `\QtwoTopicRellisHDDZstdNineteenBytesRatio` | `0.32686` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1598 `\QtwoTopicRellisHDDZstdNineteenFractionMemory` | `0.42472` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1599 `\QtwoTopicRellisHDDZstdNineteenMBps` | `87.23` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1600 `\QtwoTopicRellisHDDZstdNineteenMemoryRate` | `11.686` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1601 `\QtwoTopicRellisHDDZstdNineteenRatio` | `3.3261` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1602 `\QtwoTopicRellisHDDZstdThree` | `4.3411` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1603 `\QtwoTopicRellisHDDZstdThreeBytesRatio` | `0.27355` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1604 `\QtwoTopicRellisHDDZstdThreeFractionMemory` | `0.31617` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1605 `\QtwoTopicRellisHDDZstdThreeMBps` | `91.162` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1606 `\QtwoTopicRellisHDDZstdThreeMemoryRate` | `13.73` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1607 `\QtwoTopicRellisHDDZstdThreeRatio` | `3.803` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1608 `\QtwoTopicRellisNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1609 `\QtwoTopicRellisNVMeBoundFraction` | `0.97874` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1610 `\QtwoTopicRellisNVMeBytesRatio` | `0.28171` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1611 `\QtwoTopicRellisNVMeDream` | `39.268` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1612 `\QtwoTopicRellisNVMeDreamFractionMemory` | `0.98475` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1613 `\QtwoTopicRellisNVMeDreamMBps` | `225.51` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1614 `\QtwoTopicRellisNVMeDreamMemoryRate` | `39.876` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1615 `\QtwoTopicRellisNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1616 `\QtwoTopicRellisNVMeLzFour` | `16.504` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1617 `\QtwoTopicRellisNVMeLzFourBytesRatio` | `0.21308` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1618 `\QtwoTopicRellisNVMeLzFourFractionMemory` | `0.87986` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1619 `\QtwoTopicRellisNVMeLzFourMBps` | `444.83` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1620 `\QtwoTopicRellisNVMeLzFourMemoryRate` | `18.758` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1621 `\QtwoTopicRellisNVMeLzFourRatio` | `2.3792` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1622 `\QtwoTopicRellisNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1623 `\QtwoTopicRellisNVMeRatio` | `3.0838` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1624 `\QtwoTopicRellisNVMeStock` | `12.733` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1625 `\QtwoTopicRellisNVMeZstdNineteen` | `11.039` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1626 `\QtwoTopicRellisNVMeZstdNineteenBytesRatio` | `0.33768` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1627 `\QtwoTopicRellisNVMeZstdNineteenFractionMemory` | `0.9446` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1628 `\QtwoTopicRellisNVMeZstdNineteenMBps` | `187.74` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1629 `\QtwoTopicRellisNVMeZstdNineteenMemoryRate` | `11.686` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1630 `\QtwoTopicRellisNVMeZstdNineteenRatio` | `3.5572` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1631 `\QtwoTopicRellisNVMeZstdThree` | `12.733` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1632 `\QtwoTopicRellisNVMeZstdThreeBytesRatio` | `0.28171` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1633 `\QtwoTopicRellisNVMeZstdThreeFractionMemory` | `0.9274` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1634 `\QtwoTopicRellisNVMeZstdThreeMBps` | `259.59` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1635 `\QtwoTopicRellisNVMeZstdThreeMemoryRate` | `13.73` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1636 `\QtwoTopicRellisNVMeZstdThreeRatio` | `3.0838` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1637 `\QtwoTopicUrbanMainHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1638 `\QtwoTopicUrbanMainHDDBoundFraction` | `0.27593` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1639 `\QtwoTopicUrbanMainHDDBytesRatio` | `0.45006` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1640 `\QtwoTopicUrbanMainHDDDream` | `25.645` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1641 `\QtwoTopicUrbanMainHDDDreamFractionMemory` | `0.28605` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1642 `\QtwoTopicUrbanMainHDDDreamMBps` | `114.45` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1643 `\QtwoTopicUrbanMainHDDDreamMemoryRate` | `89.654` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1644 `\QtwoTopicUrbanMainHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1645 `\QtwoTopicUrbanMainHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1646 `\QtwoTopicUrbanMainHDDLzFour` | `5.849` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1647 `\QtwoTopicUrbanMainHDDLzFourBytesRatio` | `0.37517` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1648 `\QtwoTopicUrbanMainHDDLzFourFractionMemory` | `0.073815` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1649 `\QtwoTopicUrbanMainHDDLzFourMBps` | `69.573` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1650 `\QtwoTopicUrbanMainHDDLzFourMemoryRate` | `79.238` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1651 `\QtwoTopicUrbanMainHDDLzFourRatio` | `4.3846` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1652 `\QtwoTopicUrbanMainHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1653 `\QtwoTopicUrbanMainHDDRatio` | `2.3494` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1654 `\QtwoTopicUrbanMainHDDStock` | `10.916` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1655 `\QtwoTopicUrbanMainHDDZstdNineteen` | `11.71` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1656 `\QtwoTopicUrbanMainHDDZstdNineteenBytesRatio` | `0.49897` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1657 `\QtwoTopicUrbanMainHDDZstdNineteenFractionMemory` | `0.28496` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1658 `\QtwoTopicUrbanMainHDDZstdNineteenMBps` | `104.73` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1659 `\QtwoTopicUrbanMainHDDZstdNineteenMemoryRate` | `41.095` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1660 `\QtwoTopicUrbanMainHDDZstdNineteenRatio` | `2.19` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1661 `\QtwoTopicUrbanMainHDDZstdThree` | `10.916` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1662 `\QtwoTopicUrbanMainHDDZstdThreeBytesRatio` | `0.45006` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1663 `\QtwoTopicUrbanMainHDDZstdThreeFractionMemory` | `0.20769` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1664 `\QtwoTopicUrbanMainHDDZstdThreeMBps` | `108.23` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1665 `\QtwoTopicUrbanMainHDDZstdThreeMemoryRate` | `52.556` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1666 `\QtwoTopicUrbanMainHDDZstdThreeRatio` | `2.3494` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1667 `\QtwoTopicUrbanMainNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1668 `\QtwoTopicUrbanMainNVMeBoundFraction` | `0.96036` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1669 `\QtwoTopicUrbanMainNVMeBytesRatio` | `0.47889` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1670 `\QtwoTopicUrbanMainNVMeDream` | `89.257` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1671 `\QtwoTopicUrbanMainNVMeDreamFractionMemory` | `0.99558` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1672 `\QtwoTopicUrbanMainNVMeDreamMBps` | `398.27` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1673 `\QtwoTopicUrbanMainNVMeDreamMemoryRate` | `89.654` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1674 `\QtwoTopicUrbanMainNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1675 `\QtwoTopicUrbanMainNVMeLzFour` | `60.909` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1676 `\QtwoTopicUrbanMainNVMeLzFourBytesRatio` | `0.39294` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1677 `\QtwoTopicUrbanMainNVMeLzFourFractionMemory` | `0.76868` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1678 `\QtwoTopicUrbanMainNVMeLzFourMBps` | `691.67` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1679 `\QtwoTopicUrbanMainNVMeLzFourMemoryRate` | `79.238` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1680 `\QtwoTopicUrbanMainNVMeLzFourRatio` | `1.4654` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1681 `\QtwoTopicUrbanMainNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1682 `\QtwoTopicUrbanMainNVMeRatio` | `2.0112` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1683 `\QtwoTopicUrbanMainNVMeStock` | `44.381` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1684 `\QtwoTopicUrbanMainNVMeZstdNineteen` | `36.55` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1685 `\QtwoTopicUrbanMainNVMeZstdNineteenBytesRatio` | `0.53616` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1686 `\QtwoTopicUrbanMainNVMeZstdNineteenFractionMemory` | `0.88942` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1687 `\QtwoTopicUrbanMainNVMeZstdNineteenMBps` | `304.18` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1688 `\QtwoTopicUrbanMainNVMeZstdNineteenMemoryRate` | `41.095` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1689 `\QtwoTopicUrbanMainNVMeZstdNineteenRatio` | `2.442` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1690 `\QtwoTopicUrbanMainNVMeZstdThree` | `44.381` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1691 `\QtwoTopicUrbanMainNVMeZstdThreeBytesRatio` | `0.47889` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1692 `\QtwoTopicUrbanMainNVMeZstdThreeFractionMemory` | `0.84445` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1693 `\QtwoTopicUrbanMainNVMeZstdThreeMBps` | `413.52` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1694 `\QtwoTopicUrbanMainNVMeZstdThreeMemoryRate` | `52.556` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1695 `\QtwoTopicUrbanMainNVMeZstdThreeRatio` | `2.0112` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1696 `\QtwoTopicUrbanRightHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1697 `\QtwoTopicUrbanRightHDDBoundFraction` | `0.23489` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1698 `\QtwoTopicUrbanRightHDDBytesRatio` | `0.42549` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1699 `\QtwoTopicUrbanRightHDDDream` | `107` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1700 `\QtwoTopicUrbanRightHDDDreamFractionMemory` | `0.25694` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1701 `\QtwoTopicUrbanRightHDDDreamMBps` | `110.59` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1702 `\QtwoTopicUrbanRightHDDDreamMemoryRate` | `416.45` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1703 `\QtwoTopicUrbanRightHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1704 `\QtwoTopicUrbanRightHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1705 `\QtwoTopicUrbanRightHDDLzFour` | `21.478` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1706 `\QtwoTopicUrbanRightHDDLzFourBytesRatio` | `0.37053` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1707 `\QtwoTopicUrbanRightHDDLzFourFractionMemory` | `0.050357` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1708 `\QtwoTopicUrbanRightHDDLzFourMBps` | `59.911` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1709 `\QtwoTopicUrbanRightHDDLzFourMemoryRate` | `426.51` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1710 `\QtwoTopicUrbanRightHDDLzFourRatio` | `4.982` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1711 `\QtwoTopicUrbanRightHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1712 `\QtwoTopicUrbanRightHDDRatio` | `3.5115` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1713 `\QtwoTopicUrbanRightHDDStock` | `30.472` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1714 `\QtwoTopicUrbanRightHDDZstdNineteen` | `30.466` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1715 `\QtwoTopicUrbanRightHDDZstdNineteenBytesRatio` | `0.45985` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1716 `\QtwoTopicUrbanRightHDDZstdNineteenFractionMemory` | `0.12447` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1717 `\QtwoTopicUrbanRightHDDZstdNineteenMBps` | `68.474` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1718 `\QtwoTopicUrbanRightHDDZstdNineteenMemoryRate` | `244.77` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1719 `\QtwoTopicUrbanRightHDDZstdNineteenRatio` | `3.5123` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1720 `\QtwoTopicUrbanRightHDDZstdThree` | `30.472` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1721 `\QtwoTopicUrbanRightHDDZstdThreeBytesRatio` | `0.42549` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1722 `\QtwoTopicUrbanRightHDDZstdThreeFractionMemory` | `0.1074` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1723 `\QtwoTopicUrbanRightHDDZstdThreeMBps` | `74.02` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1724 `\QtwoTopicUrbanRightHDDZstdThreeMemoryRate` | `283.74` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1725 `\QtwoTopicUrbanRightHDDZstdThreeRatio` | `3.5115` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1726 `\QtwoTopicUrbanRightNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1727 `\QtwoTopicUrbanRightNVMeBoundFraction` | `0.88722` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1728 `\QtwoTopicUrbanRightNVMeBytesRatio` | `0.55024` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1729 `\QtwoTopicUrbanRightNVMeDream` | `404.17` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1730 `\QtwoTopicUrbanRightNVMeDreamFractionMemory` | `0.9705` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1731 `\QtwoTopicUrbanRightNVMeDreamMBps` | `417.73` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1732 `\QtwoTopicUrbanRightNVMeDreamMemoryRate` | `416.45` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1733 `\QtwoTopicUrbanRightNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1734 `\QtwoTopicUrbanRightNVMeLzFour` | `269.39` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1735 `\QtwoTopicUrbanRightNVMeLzFourBytesRatio` | `0.46059` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1736 `\QtwoTopicUrbanRightNVMeLzFourFractionMemory` | `0.63161` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1737 `\QtwoTopicUrbanRightNVMeLzFourMBps` | `604.5` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1738 `\QtwoTopicUrbanRightNVMeLzFourMemoryRate` | `426.51` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1739 `\QtwoTopicUrbanRightNVMeLzFourRatio` | `1.5003` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1740 `\QtwoTopicUrbanRightNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1741 `\QtwoTopicUrbanRightNVMeRatio` | `1.9191` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1742 `\QtwoTopicUrbanRightNVMeStock` | `210.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1743 `\QtwoTopicUrbanRightNVMeZstdNineteen` | `190.88` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1744 `\QtwoTopicUrbanRightNVMeZstdNineteenBytesRatio` | `0.60026` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1745 `\QtwoTopicUrbanRightNVMeZstdNineteenFractionMemory` | `0.77983` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1746 `\QtwoTopicUrbanRightNVMeZstdNineteenMBps` | `328.66` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1747 `\QtwoTopicUrbanRightNVMeZstdNineteenMemoryRate` | `244.77` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1748 `\QtwoTopicUrbanRightNVMeZstdNineteenRatio` | `2.1174` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1749 `\QtwoTopicUrbanRightNVMeZstdThree` | `210.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1750 `\QtwoTopicUrbanRightNVMeZstdThreeBytesRatio` | `0.55024` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1751 `\QtwoTopicUrbanRightNVMeZstdThreeFractionMemory` | `0.74224` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1752 `\QtwoTopicUrbanRightNVMeZstdThreeMBps` | `395.58` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1753 `\QtwoTopicUrbanRightNVMeZstdThreeMemoryRate` | `283.74` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1754 `\QtwoTopicUrbanRightNVMeZstdThreeRatio` | `1.9191` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1755 `\QtwoTopicZedLeftHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1756 `\QtwoTopicZedLeftHDDBoundFraction` | `0.52502` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1757 `\QtwoTopicZedLeftHDDBytesRatio` | `0.41757` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1758 `\QtwoTopicZedLeftHDDDream` | `45.064` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1759 `\QtwoTopicZedLeftHDDDreamFractionMemory` | `0.53359` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1760 `\QtwoTopicZedLeftHDDDreamMBps` | `111.23` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1761 `\QtwoTopicZedLeftHDDDreamMemoryRate` | `84.454` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1762 `\QtwoTopicZedLeftHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1763 `\QtwoTopicZedLeftHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1764 `\QtwoTopicZedLeftHDDLzFour` | `9.001` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1765 `\QtwoTopicZedLeftHDDLzFourBytesRatio` | `0.3282` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1766 `\QtwoTopicZedLeftHDDLzFourFractionMemory` | `0.10036` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1767 `\QtwoTopicZedLeftHDDLzFourMBps` | `67.695` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1768 `\QtwoTopicZedLeftHDDLzFourMemoryRate` | `89.683` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1769 `\QtwoTopicZedLeftHDDLzFourRatio` | `5.0065` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1770 `\QtwoTopicZedLeftHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1771 `\QtwoTopicZedLeftHDDRatio` | `2.6173` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1772 `\QtwoTopicZedLeftHDDStock` | `17.218` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1773 `\QtwoTopicZedLeftHDDZstdNineteen` | `19.981` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1774 `\QtwoTopicZedLeftHDDZstdNineteenBytesRatio` | `0.53939` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1775 `\QtwoTopicZedLeftHDDZstdNineteenFractionMemory` | `0.34692` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1776 `\QtwoTopicZedLeftHDDZstdNineteenMBps` | `91.437` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1777 `\QtwoTopicZedLeftHDDZstdNineteenMemoryRate` | `57.596` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1778 `\QtwoTopicZedLeftHDDZstdNineteenRatio` | `2.2553` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1779 `\QtwoTopicZedLeftHDDZstdThree` | `17.218` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1780 `\QtwoTopicZedLeftHDDZstdThreeBytesRatio` | `0.41757` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1781 `\QtwoTopicZedLeftHDDZstdThreeFractionMemory` | `0.24923` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1782 `\QtwoTopicZedLeftHDDZstdThreeMBps` | `101.78` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1783 `\QtwoTopicZedLeftHDDZstdThreeMemoryRate` | `69.086` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1784 `\QtwoTopicZedLeftHDDZstdThreeRatio` | `2.6173` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1785 `\QtwoTopicZedLeftNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1786 `\QtwoTopicZedLeftNVMeBoundFraction` | `0.96376` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1787 `\QtwoTopicZedLeftNVMeBytesRatio` | `0.46295` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1788 `\QtwoTopicZedLeftNVMeDream` | `82.723` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1789 `\QtwoTopicZedLeftNVMeDreamFractionMemory` | `0.9795` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1790 `\QtwoTopicZedLeftNVMeDreamMBps` | `204.16` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1791 `\QtwoTopicZedLeftNVMeDreamMemoryRate` | `84.454` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1792 `\QtwoTopicZedLeftNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1793 `\QtwoTopicZedLeftNVMeLzFour` | `72.019` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1794 `\QtwoTopicZedLeftNVMeLzFourBytesRatio` | `0.3551` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1795 `\QtwoTopicZedLeftNVMeLzFourFractionMemory` | `0.80304` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1796 `\QtwoTopicZedLeftNVMeLzFourMBps` | `500.53` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1797 `\QtwoTopicZedLeftNVMeLzFourMemoryRate` | `89.683` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1798 `\QtwoTopicZedLeftNVMeLzFourRatio` | `1.1486` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1799 `\QtwoTopicZedLeftNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1800 `\QtwoTopicZedLeftNVMeRatio` | `1.387` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1801 `\QtwoTopicZedLeftNVMeStock` | `59.641` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1802 `\QtwoTopicZedLeftNVMeZstdNineteen` | `51.816` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1803 `\QtwoTopicZedLeftNVMeZstdNineteenBytesRatio` | `0.61908` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1804 `\QtwoTopicZedLeftNVMeZstdNineteenFractionMemory` | `0.89964` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1805 `\QtwoTopicZedLeftNVMeZstdNineteenMBps` | `206.57` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1806 `\QtwoTopicZedLeftNVMeZstdNineteenMemoryRate` | `57.596` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1807 `\QtwoTopicZedLeftNVMeZstdNineteenRatio` | `1.5965` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1808 `\QtwoTopicZedLeftNVMeZstdThree` | `59.641` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1809 `\QtwoTopicZedLeftNVMeZstdThreeBytesRatio` | `0.46295` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1810 `\QtwoTopicZedLeftNVMeZstdThreeFractionMemory` | `0.86329` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1811 `\QtwoTopicZedLeftNVMeZstdThreeMBps` | `317.94` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1812 `\QtwoTopicZedLeftNVMeZstdThreeMemoryRate` | `69.086` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1813 `\QtwoTopicZedLeftNVMeZstdThreeRatio` | `1.387` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1814 `\QtwoTopicZedRightHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1815 `\QtwoTopicZedRightHDDBoundFraction` | `0.53912` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1816 `\QtwoTopicZedRightHDDBytesRatio` | `0.41436` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1817 `\QtwoTopicZedRightHDDDream` | `45.756` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1818 `\QtwoTopicZedRightHDDDreamFractionMemory` | `0.55212` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1819 `\QtwoTopicZedRightHDDDreamMBps` | `111.3` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1820 `\QtwoTopicZedRightHDDDreamMemoryRate` | `82.874` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1821 `\QtwoTopicZedRightHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1822 `\QtwoTopicZedRightHDDFasterMBps` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1823 `\QtwoTopicZedRightHDDLzFour` | `8.7596` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1824 `\QtwoTopicZedRightHDDLzFourBytesRatio` | `0.32531` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1825 `\QtwoTopicZedRightHDDLzFourFractionMemory` | `0.097962` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1826 `\QtwoTopicZedRightHDDLzFourMBps` | `65.498` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1827 `\QtwoTopicZedRightHDDLzFourMemoryRate` | `89.418` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1828 `\QtwoTopicZedRightHDDLzFourRatio` | `5.2235` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1829 `\QtwoTopicZedRightHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1830 `\QtwoTopicZedRightHDDRatio` | `2.661` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1831 `\QtwoTopicZedRightHDDStock` | `17.195` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1832 `\QtwoTopicZedRightHDDZstdNineteen` | `20.199` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1833 `\QtwoTopicZedRightHDDZstdNineteenBytesRatio` | `0.53714` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1834 `\QtwoTopicZedRightHDDZstdNineteenFractionMemory` | `0.34771` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1835 `\QtwoTopicZedRightHDDZstdNineteenMBps` | `91.47` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1836 `\QtwoTopicZedRightHDDZstdNineteenMemoryRate` | `58.091` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1837 `\QtwoTopicZedRightHDDZstdNineteenRatio` | `2.2653` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1838 `\QtwoTopicZedRightHDDZstdThree` | `17.195` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1839 `\QtwoTopicZedRightHDDZstdThreeBytesRatio` | `0.41436` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1840 `\QtwoTopicZedRightHDDZstdThreeFractionMemory` | `0.24901` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1841 `\QtwoTopicZedRightHDDZstdThreeMBps` | `100.94` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1842 `\QtwoTopicZedRightHDDZstdThreeMemoryRate` | `69.055` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1843 `\QtwoTopicZedRightHDDZstdThreeRatio` | `2.661` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1844 `\QtwoTopicZedRightNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1845 `\QtwoTopicZedRightNVMeBoundFraction` | `0.95748` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1846 `\QtwoTopicZedRightNVMeBytesRatio` | `0.46116` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1847 `\QtwoTopicZedRightNVMeDream` | `81.264` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1848 `\QtwoTopicZedRightNVMeDreamFractionMemory` | `0.98056` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1849 `\QtwoTopicZedRightNVMeDreamMBps` | `197.66` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1850 `\QtwoTopicZedRightNVMeDreamMemoryRate` | `82.874` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1851 `\QtwoTopicZedRightNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1852 `\QtwoTopicZedRightNVMeLzFour` | `72.588` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1853 `\QtwoTopicZedRightNVMeLzFourBytesRatio` | `0.35285` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1854 `\QtwoTopicZedRightNVMeLzFourFractionMemory` | `0.81178` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1855 `\QtwoTopicZedRightNVMeLzFourMBps` | `500.37` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1856 `\QtwoTopicZedRightNVMeLzFourMemoryRate` | `89.418` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1857 `\QtwoTopicZedRightNVMeLzFourRatio` | `1.1195` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1858 `\QtwoTopicZedRightNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1859 `\QtwoTopicZedRightNVMeRatio` | `1.3649` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1860 `\QtwoTopicZedRightNVMeStock` | `59.536` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1861 `\QtwoTopicZedRightNVMeZstdNineteen` | `51.9` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1862 `\QtwoTopicZedRightNVMeZstdNineteenBytesRatio` | `0.6159` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1863 `\QtwoTopicZedRightNVMeZstdNineteenFractionMemory` | `0.89343` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1864 `\QtwoTopicZedRightNVMeZstdNineteenMBps` | `204.96` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1865 `\QtwoTopicZedRightNVMeZstdNineteenMemoryRate` | `58.091` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1866 `\QtwoTopicZedRightNVMeZstdNineteenRatio` | `1.5658` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1867 `\QtwoTopicZedRightNVMeZstdThree` | `59.536` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1868 `\QtwoTopicZedRightNVMeZstdThreeBytesRatio` | `0.46116` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1869 `\QtwoTopicZedRightNVMeZstdThreeFractionMemory` | `0.86215` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1870 `\QtwoTopicZedRightNVMeZstdThreeMBps` | `314.01` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1871 `\QtwoTopicZedRightNVMeZstdThreeMemoryRate` | `69.055` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1872 `\QtwoTopicZedRightNVMeZstdThreeRatio` | `1.3649` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L1873 `\QtwoWFourHDDBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1874 `\QtwoWFourHDDBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1875 `\QtwoWFourHDDBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1876 `\QtwoWFourHDDBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1877 `\QtwoWFourHDDBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1878 `\QtwoWFourHDDBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1879 `\QtwoWFourHDDBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1880 `\QtwoWFourHDDBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1881 `\QtwoWFourHDDBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1882 `\QtwoWFourHDDCMHTPairedPfiftySpeedup` | `1.3228` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1883 `\QtwoWFourHDDCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1884 `\QtwoWFourHDDDreamAfterResolveMS` | `23.636` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1885 `\QtwoWFourHDDDreamCpuSeconds` | `0.06493` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1886 `\QtwoWFourHDDDreamMaxMS` | `317.16` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1887 `\QtwoWFourHDDDreamMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1888 `\QtwoWFourHDDDreamMedianRSSMiB` | `1082.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1889 `\QtwoWFourHDDDreamOpenMS` | `24.394` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1890 `\QtwoWFourHDDDreamPfiftyMS` | `134.06` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1891 `\QtwoWFourHDDDreamPhysicalMB` | `3.0679` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1892 `\QtwoWFourHDDDreamPninetyfiveMS` | `259.03` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1893 `\QtwoWFourHDDDreamResolveMS` | `22.467` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1894 `\QtwoWFourHDDDreamTailMS` | `50.587` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1895 `\QtwoWFourHDDDreamToFirstMS` | `41.537` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1896 `\QtwoWFourHDDFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1897 `\QtwoWFourHDDFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1898 `\QtwoWFourHDDFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1899 `\QtwoWFourHDDFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1900 `\QtwoWFourHDDFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1901 `\QtwoWFourHDDFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1902 `\QtwoWFourHDDFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1903 `\QtwoWFourHDDFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1904 `\QtwoWFourHDDFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1905 `\QtwoWFourHDDGeodePairedPfiftySpeedup` | `1.9201` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1906 `\QtwoWFourHDDLzFourAfterResolveMS` | `74.046` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1907 `\QtwoWFourHDDLzFourCMHTPairedPfiftySpeedup` | `1.6738` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1908 `\QtwoWFourHDDLzFourCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1909 `\QtwoWFourHDDLzFourCpuSeconds` | `0.067553` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1910 `\QtwoWFourHDDLzFourGeodePairedPfiftySpeedup` | `1.8315` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1911 `\QtwoWFourHDDLzFourMaxMS` | `469.63` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1912 `\QtwoWFourHDDLzFourMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1913 `\QtwoWFourHDDLzFourMaxRecordingMedianSpeedup` | `2.7712` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1914 `\QtwoWFourHDDLzFourMedianRSSMiB` | `1081.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1915 `\QtwoWFourHDDLzFourMinRecordingMedianSpeedup` | `1.0463` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1916 `\QtwoWFourHDDLzFourNarrowWidePairedPfiftySpeedup` | `2.7712` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1917 `\QtwoWFourHDDLzFourNoSlower` | `453` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1918 `\QtwoWFourHDDLzFourOpenMS` | `30.085` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1919 `\QtwoWFourHDDLzFourPairedMaxSpeedup` | `6.8701` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1920 `\QtwoWFourHDDLzFourPairedPfiftySpeedup` | `1.9294` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1921 `\QtwoWFourHDDLzFourPairedPninetyfiveSpeedup` | `3.4388` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1922 `\QtwoWFourHDDLzFourPfiftyMS` | `248.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1923 `\QtwoWFourHDDLzFourPfiftySpeedup` | `1.9294` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1924 `\QtwoWFourHDDLzFourPhysicalMB` | `9.1587` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1925 `\QtwoWFourHDDLzFourPninetyfiveMS` | `406.76` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1926 `\QtwoWFourHDDLzFourPninetyfiveSpeedup` | `3.4388` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1927 `\QtwoWFourHDDLzFourRellisPairedPfiftySpeedup` | `2.2787` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1928 `\QtwoWFourHDDLzFourResolveMS` | `29.717` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1929 `\QtwoWFourHDDLzFourTailMS` | `123.25` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1930 `\QtwoWFourHDDLzFourToFirstMS` | `104.79` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1931 `\QtwoWFourHDDLzFourUrbanNavPairedPfiftySpeedup` | `1.0463` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1932 `\QtwoWFourHDDMaxRecordingMedianSpeedup` | `2.9994` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1933 `\QtwoWFourHDDMinRecordingMedianSpeedup` | `0.83427` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1934 `\QtwoWFourHDDNarrowWidePairedPfiftySpeedup` | `2.9994` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1935 `\QtwoWFourHDDNoSlower` | `401` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1936 `\QtwoWFourHDDNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1937 `\QtwoWFourHDDPairedMaxSpeedup` | `7.7814` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1938 `\QtwoWFourHDDPairedPfiftySpeedup` | `1.9165` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1939 `\QtwoWFourHDDPairedPninetyfiveSpeedup` | `3.6239` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1940 `\QtwoWFourHDDParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1941 `\QtwoWFourHDDParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1942 `\QtwoWFourHDDParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1943 `\QtwoWFourHDDParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1944 `\QtwoWFourHDDParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1945 `\QtwoWFourHDDParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1946 `\QtwoWFourHDDParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1947 `\QtwoWFourHDDParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1948 `\QtwoWFourHDDParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L1949 `\QtwoWFourHDDPfiftySpeedup` | `1.9165` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1950 `\QtwoWFourHDDPninetyfiveSpeedup` | `3.6239` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1951 `\QtwoWFourHDDRellisPairedPfiftySpeedup` | `2.3962` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1952 `\QtwoWFourHDDStockAfterResolveMS` | `68.574` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1953 `\QtwoWFourHDDStockCpuSeconds` | `0.068006` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1954 `\QtwoWFourHDDStockMaxMS` | `490` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1955 `\QtwoWFourHDDStockMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1956 `\QtwoWFourHDDStockMedianRSSMiB` | `1082.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1957 `\QtwoWFourHDDStockOpenMS` | `31.113` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1958 `\QtwoWFourHDDStockPfiftyMS` | `230.22` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1959 `\QtwoWFourHDDStockPhysicalMB` | `7.3093` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1960 `\QtwoWFourHDDStockPninetyfiveMS` | `427.88` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1961 `\QtwoWFourHDDStockResolveMS` | `27.663` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1962 `\QtwoWFourHDDStockTailMS` | `110.53` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1963 `\QtwoWFourHDDStockToFirstMS` | `98.382` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1964 `\QtwoWFourHDDUrbanNavPairedPfiftySpeedup` | `0.83427` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1965 `\QtwoWFourHDDZstdNineteenAfterResolveMS` | `54.504` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1966 `\QtwoWFourHDDZstdNineteenCMHTPairedPfiftySpeedup` | `1.2155` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1967 `\QtwoWFourHDDZstdNineteenCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1968 `\QtwoWFourHDDZstdNineteenCpuSeconds` | `0.06775` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1969 `\QtwoWFourHDDZstdNineteenGeodePairedPfiftySpeedup` | `1.3999` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1970 `\QtwoWFourHDDZstdNineteenMaxMS` | `456.12` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1971 `\QtwoWFourHDDZstdNineteenMaxRSSMiB` | `1549.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1972 `\QtwoWFourHDDZstdNineteenMaxRecordingMedianSpeedup` | `2.5367` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1973 `\QtwoWFourHDDZstdNineteenMedianRSSMiB` | `1079.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1974 `\QtwoWFourHDDZstdNineteenMinRecordingMedianSpeedup` | `0.84389` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1975 `\QtwoWFourHDDZstdNineteenNarrowWidePairedPfiftySpeedup` | `2.5367` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1976 `\QtwoWFourHDDZstdNineteenNoSlower` | `404` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1977 `\QtwoWFourHDDZstdNineteenOpenMS` | `24.526` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1978 `\QtwoWFourHDDZstdNineteenPairedMaxSpeedup` | `5.7432` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1979 `\QtwoWFourHDDZstdNineteenPairedPfiftySpeedup` | `1.4998` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1980 `\QtwoWFourHDDZstdNineteenPairedPninetyfiveSpeedup` | `3.0093` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1981 `\QtwoWFourHDDZstdNineteenPfiftyMS` | `201.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1982 `\QtwoWFourHDDZstdNineteenPfiftySpeedup` | `1.4998` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1983 `\QtwoWFourHDDZstdNineteenPhysicalMB` | `6.7236` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1984 `\QtwoWFourHDDZstdNineteenPninetyfiveMS` | `357.86` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1985 `\QtwoWFourHDDZstdNineteenPninetyfiveSpeedup` | `3.0093` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1986 `\QtwoWFourHDDZstdNineteenRellisPairedPfiftySpeedup` | `2.0567` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1987 `\QtwoWFourHDDZstdNineteenResolveMS` | `28.144` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1988 `\QtwoWFourHDDZstdNineteenTailMS` | `94.195` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1989 `\QtwoWFourHDDZstdNineteenToFirstMS` | `83.419` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1990 `\QtwoWFourHDDZstdNineteenUrbanNavPairedPfiftySpeedup` | `0.84389` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1991 `\QtwoWFourHDDZstdThreeAfterResolveMS` | `68.574` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1992 `\QtwoWFourHDDZstdThreeCMHTPairedPfiftySpeedup` | `1.3228` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1993 `\QtwoWFourHDDZstdThreeCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1994 `\QtwoWFourHDDZstdThreeCpuSeconds` | `0.068006` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1995 `\QtwoWFourHDDZstdThreeGeodePairedPfiftySpeedup` | `1.9201` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1996 `\QtwoWFourHDDZstdThreeMaxMS` | `490` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1997 `\QtwoWFourHDDZstdThreeMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1998 `\QtwoWFourHDDZstdThreeMaxRecordingMedianSpeedup` | `2.9994` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L1999 `\QtwoWFourHDDZstdThreeMedianRSSMiB` | `1082.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2000 `\QtwoWFourHDDZstdThreeMinRecordingMedianSpeedup` | `0.83427` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2001 `\QtwoWFourHDDZstdThreeNarrowWidePairedPfiftySpeedup` | `2.9994` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2002 `\QtwoWFourHDDZstdThreeNoSlower` | `401` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2003 `\QtwoWFourHDDZstdThreeOpenMS` | `31.113` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2004 `\QtwoWFourHDDZstdThreePairedMaxSpeedup` | `7.7814` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2005 `\QtwoWFourHDDZstdThreePairedPfiftySpeedup` | `1.9165` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2006 `\QtwoWFourHDDZstdThreePairedPninetyfiveSpeedup` | `3.6239` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2007 `\QtwoWFourHDDZstdThreePfiftyMS` | `230.22` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2008 `\QtwoWFourHDDZstdThreePfiftySpeedup` | `1.9165` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2009 `\QtwoWFourHDDZstdThreePhysicalMB` | `7.3093` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2010 `\QtwoWFourHDDZstdThreePninetyfiveMS` | `427.88` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2011 `\QtwoWFourHDDZstdThreePninetyfiveSpeedup` | `3.6239` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2012 `\QtwoWFourHDDZstdThreeRellisPairedPfiftySpeedup` | `2.3962` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2013 `\QtwoWFourHDDZstdThreeResolveMS` | `27.663` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2014 `\QtwoWFourHDDZstdThreeTailMS` | `110.53` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2015 `\QtwoWFourHDDZstdThreeToFirstMS` | `98.382` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2016 `\QtwoWFourHDDZstdThreeUrbanNavPairedPfiftySpeedup` | `0.83427` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2017 `\QtwoWFourNVMeBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2018 `\QtwoWFourNVMeBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2019 `\QtwoWFourNVMeBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2020 `\QtwoWFourNVMeBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2021 `\QtwoWFourNVMeBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2022 `\QtwoWFourNVMeBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2023 `\QtwoWFourNVMeBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2024 `\QtwoWFourNVMeBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2025 `\QtwoWFourNVMeBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2026 `\QtwoWFourNVMeCMHTPairedPfiftySpeedup` | `2.1797` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2027 `\QtwoWFourNVMeCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2028 `\QtwoWFourNVMeDreamAfterResolveMS` | `1.1712` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2029 `\QtwoWFourNVMeDreamCpuSeconds` | `0.023157` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2030 `\QtwoWFourNVMeDreamMaxMS` | `45.661` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2031 `\QtwoWFourNVMeDreamMaxRSSMiB` | `1289.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2032 `\QtwoWFourNVMeDreamMedianRSSMiB` | `1065.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2033 `\QtwoWFourNVMeDreamOpenMS` | `2.1027` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2034 `\QtwoWFourNVMeDreamPfiftyMS` | `22.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2035 `\QtwoWFourNVMeDreamPhysicalMB` | `3.0351` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2036 `\QtwoWFourNVMeDreamPninetyfiveMS` | `41.011` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2037 `\QtwoWFourNVMeDreamResolveMS` | `1.0091` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2038 `\QtwoWFourNVMeDreamTailMS` | `8.0693` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2039 `\QtwoWFourNVMeDreamToFirstMS` | `2.205` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2040 `\QtwoWFourNVMeFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2041 `\QtwoWFourNVMeFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2042 `\QtwoWFourNVMeFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2043 `\QtwoWFourNVMeFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2044 `\QtwoWFourNVMeFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2045 `\QtwoWFourNVMeFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2046 `\QtwoWFourNVMeFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2047 `\QtwoWFourNVMeFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2048 `\QtwoWFourNVMeFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2049 `\QtwoWFourNVMeGeodePairedPfiftySpeedup` | `2.1721` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2050 `\QtwoWFourNVMeLzFourAfterResolveMS` | `10.714` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2051 `\QtwoWFourNVMeLzFourCMHTPairedPfiftySpeedup` | `1.8074` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2052 `\QtwoWFourNVMeLzFourCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2053 `\QtwoWFourNVMeLzFourCpuSeconds` | `0.037786` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2054 `\QtwoWFourNVMeLzFourGeodePairedPfiftySpeedup` | `1.8117` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2055 `\QtwoWFourNVMeLzFourMaxMS` | `123.57` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2056 `\QtwoWFourNVMeLzFourMaxRSSMiB` | `1298` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2057 `\QtwoWFourNVMeLzFourMaxRecordingMedianSpeedup` | `2.7947` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2058 `\QtwoWFourNVMeLzFourMedianRSSMiB` | `1079.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2059 `\QtwoWFourNVMeLzFourMinRecordingMedianSpeedup` | `1.8074` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2060 `\QtwoWFourNVMeLzFourNarrowWidePairedPfiftySpeedup` | `2.7947` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2061 `\QtwoWFourNVMeLzFourNoSlower` | `495` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2062 `\QtwoWFourNVMeLzFourOpenMS` | `0.33227` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2063 `\QtwoWFourNVMeLzFourPairedMaxSpeedup` | `5.835` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2064 `\QtwoWFourNVMeLzFourPairedPfiftySpeedup` | `2.1427` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2065 `\QtwoWFourNVMeLzFourPairedPninetyfiveSpeedup` | `3.4779` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2066 `\QtwoWFourNVMeLzFourPfiftyMS` | `40.977` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2067 `\QtwoWFourNVMeLzFourPfiftySpeedup` | `2.1427` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2068 `\QtwoWFourNVMeLzFourPhysicalMB` | `8.2104` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2069 `\QtwoWFourNVMeLzFourPninetyfiveMS` | `101.01` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2070 `\QtwoWFourNVMeLzFourPninetyfiveSpeedup` | `3.4779` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2071 `\QtwoWFourNVMeLzFourRellisPairedPfiftySpeedup` | `2.5771` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2072 `\QtwoWFourNVMeLzFourResolveMS` | `1.3064` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2073 `\QtwoWFourNVMeLzFourTailMS` | `17.198` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2074 `\QtwoWFourNVMeLzFourToFirstMS` | `12.052` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2075 `\QtwoWFourNVMeLzFourUrbanNavPairedPfiftySpeedup` | `2.0744` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2076 `\QtwoWFourNVMeMaxRecordingMedianSpeedup` | `3.2153` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2077 `\QtwoWFourNVMeMinRecordingMedianSpeedup` | `2.1251` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2078 `\QtwoWFourNVMeNarrowWidePairedPfiftySpeedup` | `3.2153` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2079 `\QtwoWFourNVMeNoSlower` | `498` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2080 `\QtwoWFourNVMeNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2081 `\QtwoWFourNVMePairedMaxSpeedup` | `6.2554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2082 `\QtwoWFourNVMePairedPfiftySpeedup` | `2.4164` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2083 `\QtwoWFourNVMePairedPninetyfiveSpeedup` | `3.7065` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2084 `\QtwoWFourNVMeParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2085 `\QtwoWFourNVMeParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2086 `\QtwoWFourNVMeParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2087 `\QtwoWFourNVMeParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2088 `\QtwoWFourNVMeParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2089 `\QtwoWFourNVMeParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2090 `\QtwoWFourNVMeParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2091 `\QtwoWFourNVMeParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2092 `\QtwoWFourNVMeParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2093 `\QtwoWFourNVMePfiftySpeedup` | `2.4164` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2094 `\QtwoWFourNVMePninetyfiveSpeedup` | `3.7065` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2095 `\QtwoWFourNVMeRellisPairedPfiftySpeedup` | `2.9676` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2096 `\QtwoWFourNVMeStockAfterResolveMS` | `10.737` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2097 `\QtwoWFourNVMeStockCpuSeconds` | `0.039487` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2098 `\QtwoWFourNVMeStockMaxMS` | `143.13` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2099 `\QtwoWFourNVMeStockMaxRSSMiB` | `1289.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2100 `\QtwoWFourNVMeStockMedianRSSMiB` | `1065.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2101 `\QtwoWFourNVMeStockOpenMS` | `0.3398` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2102 `\QtwoWFourNVMeStockPfiftyMS` | `42.308` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2103 `\QtwoWFourNVMeStockPhysicalMB` | `6.4614` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2104 `\QtwoWFourNVMeStockPninetyfiveMS` | `117.94` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2105 `\QtwoWFourNVMeStockResolveMS` | `1.2837` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2106 `\QtwoWFourNVMeStockTailMS` | `22.44` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2107 `\QtwoWFourNVMeStockToFirstMS` | `12.095` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2108 `\QtwoWFourNVMeUrbanNavPairedPfiftySpeedup` | `2.1251` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2109 `\QtwoWFourNVMeZstdNineteenAfterResolveMS` | `10.673` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2110 `\QtwoWFourNVMeZstdNineteenCMHTPairedPfiftySpeedup` | `2.1648` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2111 `\QtwoWFourNVMeZstdNineteenCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2112 `\QtwoWFourNVMeZstdNineteenCpuSeconds` | `0.040168` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2113 `\QtwoWFourNVMeZstdNineteenGeodePairedPfiftySpeedup` | `2.2549` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2114 `\QtwoWFourNVMeZstdNineteenMaxMS` | `151.14` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2115 `\QtwoWFourNVMeZstdNineteenMaxRSSMiB` | `1298` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2116 `\QtwoWFourNVMeZstdNineteenMaxRecordingMedianSpeedup` | `3.5287` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2117 `\QtwoWFourNVMeZstdNineteenMedianRSSMiB` | `1054.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2118 `\QtwoWFourNVMeZstdNineteenMinRecordingMedianSpeedup` | `2.1648` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2119 `\QtwoWFourNVMeZstdNineteenNarrowWidePairedPfiftySpeedup` | `3.5287` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2120 `\QtwoWFourNVMeZstdNineteenNoSlower` | `498` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2121 `\QtwoWFourNVMeZstdNineteenOpenMS` | `0.32553` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2122 `\QtwoWFourNVMeZstdNineteenPairedMaxSpeedup` | `6.8752` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2123 `\QtwoWFourNVMeZstdNineteenPairedPfiftySpeedup` | `2.4872` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2124 `\QtwoWFourNVMeZstdNineteenPairedPninetyfiveSpeedup` | `4.128` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2125 `\QtwoWFourNVMeZstdNineteenPfiftyMS` | `43.305` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2126 `\QtwoWFourNVMeZstdNineteenPfiftySpeedup` | `2.4872` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2127 `\QtwoWFourNVMeZstdNineteenPhysicalMB` | `5.9372` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2128 `\QtwoWFourNVMeZstdNineteenPninetyfiveMS` | `131.07` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2129 `\QtwoWFourNVMeZstdNineteenPninetyfiveSpeedup` | `4.128` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2130 `\QtwoWFourNVMeZstdNineteenRellisPairedPfiftySpeedup` | `3.239` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2131 `\QtwoWFourNVMeZstdNineteenResolveMS` | `1.275` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2132 `\QtwoWFourNVMeZstdNineteenTailMS` | `22.494` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2133 `\QtwoWFourNVMeZstdNineteenToFirstMS` | `11.966` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2134 `\QtwoWFourNVMeZstdNineteenUrbanNavPairedPfiftySpeedup` | `2.2032` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2135 `\QtwoWFourNVMeZstdThreeAfterResolveMS` | `10.737` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2136 `\QtwoWFourNVMeZstdThreeCMHTPairedPfiftySpeedup` | `2.1797` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2137 `\QtwoWFourNVMeZstdThreeCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2138 `\QtwoWFourNVMeZstdThreeCpuSeconds` | `0.039487` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2139 `\QtwoWFourNVMeZstdThreeGeodePairedPfiftySpeedup` | `2.1721` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2140 `\QtwoWFourNVMeZstdThreeMaxMS` | `143.13` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2141 `\QtwoWFourNVMeZstdThreeMaxRSSMiB` | `1289.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2142 `\QtwoWFourNVMeZstdThreeMaxRecordingMedianSpeedup` | `3.2153` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2143 `\QtwoWFourNVMeZstdThreeMedianRSSMiB` | `1065.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2144 `\QtwoWFourNVMeZstdThreeMinRecordingMedianSpeedup` | `2.1251` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2145 `\QtwoWFourNVMeZstdThreeNarrowWidePairedPfiftySpeedup` | `3.2153` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2146 `\QtwoWFourNVMeZstdThreeNoSlower` | `498` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2147 `\QtwoWFourNVMeZstdThreeOpenMS` | `0.3398` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2148 `\QtwoWFourNVMeZstdThreePairedMaxSpeedup` | `6.2554` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2149 `\QtwoWFourNVMeZstdThreePairedPfiftySpeedup` | `2.4164` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2150 `\QtwoWFourNVMeZstdThreePairedPninetyfiveSpeedup` | `3.7065` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2151 `\QtwoWFourNVMeZstdThreePfiftyMS` | `42.308` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2152 `\QtwoWFourNVMeZstdThreePfiftySpeedup` | `2.4164` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2153 `\QtwoWFourNVMeZstdThreePhysicalMB` | `6.4614` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2154 `\QtwoWFourNVMeZstdThreePninetyfiveMS` | `117.94` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2155 `\QtwoWFourNVMeZstdThreePninetyfiveSpeedup` | `3.7065` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2156 `\QtwoWFourNVMeZstdThreeRellisPairedPfiftySpeedup` | `2.9676` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2157 `\QtwoWFourNVMeZstdThreeResolveMS` | `1.2837` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2158 `\QtwoWFourNVMeZstdThreeTailMS` | `22.44` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2159 `\QtwoWFourNVMeZstdThreeToFirstMS` | `12.095` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2160 `\QtwoWFourNVMeZstdThreeUrbanNavPairedPfiftySpeedup` | `2.1251` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2161 `\QtwoWFourPooledBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2162 `\QtwoWFourPooledBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2163 `\QtwoWFourPooledBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2164 `\QtwoWFourPooledBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2165 `\QtwoWFourPooledBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2166 `\QtwoWFourPooledBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2167 `\QtwoWFourPooledBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2168 `\QtwoWFourPooledBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2169 `\QtwoWFourPooledBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2170 `\QtwoWFourPooledCMHTPairedPfiftySpeedup` | `1.7964` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2171 `\QtwoWFourPooledCount` | `1,000` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2172 `\QtwoWFourPooledDreamAfterResolveMS` | `2.16` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2173 `\QtwoWFourPooledDreamCpuSeconds` | `0.047176` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2174 `\QtwoWFourPooledDreamMaxMS` | `317.16` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2175 `\QtwoWFourPooledDreamMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2176 `\QtwoWFourPooledDreamMedianRSSMiB` | `1076.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2177 `\QtwoWFourPooledDreamOpenMS` | `6.5382` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2178 `\QtwoWFourPooledDreamPfiftyMS` | `44.221` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2179 `\QtwoWFourPooledDreamPhysicalMB` | `3.0474` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2180 `\QtwoWFourPooledDreamPninetyfiveMS` | `240.81` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2181 `\QtwoWFourPooledDreamResolveMS` | `1.4743` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2182 `\QtwoWFourPooledDreamTailMS` | `24.536` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2183 `\QtwoWFourPooledDreamToFirstMS` | `4.0775` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2184 `\QtwoWFourPooledFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2185 `\QtwoWFourPooledFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2186 `\QtwoWFourPooledFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2187 `\QtwoWFourPooledFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2188 `\QtwoWFourPooledFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2189 `\QtwoWFourPooledFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2190 `\QtwoWFourPooledFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2191 `\QtwoWFourPooledFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2192 `\QtwoWFourPooledFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2193 `\QtwoWFourPooledGeodePairedPfiftySpeedup` | `2.0622` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2194 `\QtwoWFourPooledLzFourAfterResolveMS` | `36.306` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2195 `\QtwoWFourPooledLzFourCMHTPairedPfiftySpeedup` | `1.7381` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2196 `\QtwoWFourPooledLzFourCount` | `1,000` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2197 `\QtwoWFourPooledLzFourCpuSeconds` | `0.053141` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2198 `\QtwoWFourPooledLzFourGeodePairedPfiftySpeedup` | `1.817` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2199 `\QtwoWFourPooledLzFourMaxMS` | `469.63` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2200 `\QtwoWFourPooledLzFourMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2201 `\QtwoWFourPooledLzFourMaxRecordingMedianSpeedup` | `2.7889` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2202 `\QtwoWFourPooledLzFourMedianRSSMiB` | `1080.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2203 `\QtwoWFourPooledLzFourMinRecordingMedianSpeedup` | `1.727` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2204 `\QtwoWFourPooledLzFourNarrowWidePairedPfiftySpeedup` | `2.7889` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2205 `\QtwoWFourPooledLzFourNoSlower` | `948` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2206 `\QtwoWFourPooledLzFourOpenMS` | `0.72888` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2207 `\QtwoWFourPooledLzFourPairedMaxSpeedup` | `6.8701` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2208 `\QtwoWFourPooledLzFourPairedPfiftySpeedup` | `2.0361` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2209 `\QtwoWFourPooledLzFourPairedPninetyfiveSpeedup` | `3.4771` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2210 `\QtwoWFourPooledLzFourPfiftyMS` | `120.91` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2211 `\QtwoWFourPooledLzFourPfiftySpeedup` | `2.0361` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2212 `\QtwoWFourPooledLzFourPhysicalMB` | `8.6364` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2213 `\QtwoWFourPooledLzFourPninetyfiveMS` | `347.26` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2214 `\QtwoWFourPooledLzFourPninetyfiveSpeedup` | `3.4771` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2215 `\QtwoWFourPooledLzFourRellisPairedPfiftySpeedup` | `2.5144` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2216 `\QtwoWFourPooledLzFourResolveMS` | `2.077` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2217 `\QtwoWFourPooledLzFourTailMS` | `59.959` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2218 `\QtwoWFourPooledLzFourToFirstMS` | `39.149` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2219 `\QtwoWFourPooledLzFourUrbanNavPairedPfiftySpeedup` | `1.727` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2220 `\QtwoWFourPooledMaxRecordingMedianSpeedup` | `3.1082` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2221 `\QtwoWFourPooledMinRecordingMedianSpeedup` | `1.4789` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2222 `\QtwoWFourPooledNarrowWidePairedPfiftySpeedup` | `3.1082` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2223 `\QtwoWFourPooledNoSlower` | `899` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2224 `\QtwoWFourPooledNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2225 `\QtwoWFourPooledPairedMaxSpeedup` | `7.7814` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2226 `\QtwoWFourPooledPairedPfiftySpeedup` | `2.2292` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2227 `\QtwoWFourPooledPairedPninetyfiveSpeedup` | `3.6996` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2228 `\QtwoWFourPooledParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2229 `\QtwoWFourPooledParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2230 `\QtwoWFourPooledParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2231 `\QtwoWFourPooledParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2232 `\QtwoWFourPooledParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2233 `\QtwoWFourPooledParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2234 `\QtwoWFourPooledParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2235 `\QtwoWFourPooledParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2236 `\QtwoWFourPooledParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2237 `\QtwoWFourPooledPfiftySpeedup` | `2.2292` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2238 `\QtwoWFourPooledPninetyfiveSpeedup` | `3.6996` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2239 `\QtwoWFourPooledRellisPairedPfiftySpeedup` | `2.8669` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2240 `\QtwoWFourPooledStockAfterResolveMS` | `37.748` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2241 `\QtwoWFourPooledStockCpuSeconds` | `0.054928` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2242 `\QtwoWFourPooledStockMaxMS` | `490` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2243 `\QtwoWFourPooledStockMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2244 `\QtwoWFourPooledStockMedianRSSMiB` | `1079.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2245 `\QtwoWFourPooledStockOpenMS` | `0.75012` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2246 `\QtwoWFourPooledStockPfiftyMS` | `121.41` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2247 `\QtwoWFourPooledStockPhysicalMB` | `7.0615` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2248 `\QtwoWFourPooledStockPninetyfiveMS` | `357.46` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2249 `\QtwoWFourPooledStockResolveMS` | `2.0708` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2250 `\QtwoWFourPooledStockTailMS` | `57.744` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2251 `\QtwoWFourPooledStockToFirstMS` | `45.989` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2252 `\QtwoWFourPooledUrbanNavPairedPfiftySpeedup` | `1.4789` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2253 `\QtwoWFourPooledZstdNineteenAfterResolveMS` | `38.41` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2254 `\QtwoWFourPooledZstdNineteenCMHTPairedPfiftySpeedup` | `1.6002` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2255 `\QtwoWFourPooledZstdNineteenCount` | `1,000` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2256 `\QtwoWFourPooledZstdNineteenCpuSeconds` | `0.055251` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2257 `\QtwoWFourPooledZstdNineteenGeodePairedPfiftySpeedup` | `1.9756` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2258 `\QtwoWFourPooledZstdNineteenMaxMS` | `456.12` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2259 `\QtwoWFourPooledZstdNineteenMaxRSSMiB` | `1549.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2260 `\QtwoWFourPooledZstdNineteenMaxRecordingMedianSpeedup` | `3.1203` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2261 `\QtwoWFourPooledZstdNineteenMedianRSSMiB` | `1065.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2262 `\QtwoWFourPooledZstdNineteenMinRecordingMedianSpeedup` | `1.6002` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2263 `\QtwoWFourPooledZstdNineteenNarrowWidePairedPfiftySpeedup` | `3.1203` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2264 `\QtwoWFourPooledZstdNineteenNoSlower` | `902` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2265 `\QtwoWFourPooledZstdNineteenOpenMS` | `0.746` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2266 `\QtwoWFourPooledZstdNineteenPairedMaxSpeedup` | `6.8752` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2267 `\QtwoWFourPooledZstdNineteenPairedPfiftySpeedup` | `2.1626` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2268 `\QtwoWFourPooledZstdNineteenPairedPninetyfiveSpeedup` | `3.7194` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2269 `\QtwoWFourPooledZstdNineteenPfiftyMS` | `129.26` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2270 `\QtwoWFourPooledZstdNineteenPfiftySpeedup` | `2.1626` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2271 `\QtwoWFourPooledZstdNineteenPhysicalMB` | `6.484` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2272 `\QtwoWFourPooledZstdNineteenPninetyfiveMS` | `307.65` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2273 `\QtwoWFourPooledZstdNineteenPninetyfiveSpeedup` | `3.7194` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2274 `\QtwoWFourPooledZstdNineteenRellisPairedPfiftySpeedup` | `2.8971` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2275 `\QtwoWFourPooledZstdNineteenResolveMS` | `1.9428` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2276 `\QtwoWFourPooledZstdNineteenTailMS` | `50.342` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2277 `\QtwoWFourPooledZstdNineteenToFirstMS` | `49.075` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2278 `\QtwoWFourPooledZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.6203` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2279 `\QtwoWFourPooledZstdThreeAfterResolveMS` | `37.748` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2280 `\QtwoWFourPooledZstdThreeCMHTPairedPfiftySpeedup` | `1.7964` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2281 `\QtwoWFourPooledZstdThreeCount` | `1,000` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2282 `\QtwoWFourPooledZstdThreeCpuSeconds` | `0.054928` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2283 `\QtwoWFourPooledZstdThreeGeodePairedPfiftySpeedup` | `2.0622` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2284 `\QtwoWFourPooledZstdThreeMaxMS` | `490` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2285 `\QtwoWFourPooledZstdThreeMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2286 `\QtwoWFourPooledZstdThreeMaxRecordingMedianSpeedup` | `3.1082` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2287 `\QtwoWFourPooledZstdThreeMedianRSSMiB` | `1079.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2288 `\QtwoWFourPooledZstdThreeMinRecordingMedianSpeedup` | `1.4789` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2289 `\QtwoWFourPooledZstdThreeNarrowWidePairedPfiftySpeedup` | `3.1082` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2290 `\QtwoWFourPooledZstdThreeNoSlower` | `899` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2291 `\QtwoWFourPooledZstdThreeOpenMS` | `0.75012` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2292 `\QtwoWFourPooledZstdThreePairedMaxSpeedup` | `7.7814` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2293 `\QtwoWFourPooledZstdThreePairedPfiftySpeedup` | `2.2292` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2294 `\QtwoWFourPooledZstdThreePairedPninetyfiveSpeedup` | `3.6996` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2295 `\QtwoWFourPooledZstdThreePfiftyMS` | `121.41` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2296 `\QtwoWFourPooledZstdThreePfiftySpeedup` | `2.2292` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2297 `\QtwoWFourPooledZstdThreePhysicalMB` | `7.0615` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2298 `\QtwoWFourPooledZstdThreePninetyfiveMS` | `357.46` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2299 `\QtwoWFourPooledZstdThreePninetyfiveSpeedup` | `3.6996` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2300 `\QtwoWFourPooledZstdThreeRellisPairedPfiftySpeedup` | `2.8669` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2301 `\QtwoWFourPooledZstdThreeResolveMS` | `2.0708` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2302 `\QtwoWFourPooledZstdThreeTailMS` | `57.744` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2303 `\QtwoWFourPooledZstdThreeToFirstMS` | `45.989` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2304 `\QtwoWFourPooledZstdThreeUrbanNavPairedPfiftySpeedup` | `1.4789` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2305 `\QtwoWOneHDDBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2306 `\QtwoWOneHDDBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2307 `\QtwoWOneHDDBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2308 `\QtwoWOneHDDBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2309 `\QtwoWOneHDDBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2310 `\QtwoWOneHDDBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2311 `\QtwoWOneHDDBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2312 `\QtwoWOneHDDBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2313 `\QtwoWOneHDDBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2314 `\QtwoWOneHDDCMHTPairedPfiftySpeedup` | `1.166` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2315 `\QtwoWOneHDDCount` | `30` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2316 `\QtwoWOneHDDDreamAfterResolveMS` | `155.58` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2317 `\QtwoWOneHDDDreamCpuSeconds` | `0.14472` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2318 `\QtwoWOneHDDDreamMaxMS` | `3654.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2319 `\QtwoWOneHDDDreamMaxRSSMiB` | `2961.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2320 `\QtwoWOneHDDDreamMedianRSSMiB` | `1120.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2321 `\QtwoWOneHDDDreamOpenMS` | `17.603` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2322 `\QtwoWOneHDDDreamPfiftyMS` | `388.57` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2323 `\QtwoWOneHDDDreamPhysicalMB` | `18.876` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2324 `\QtwoWOneHDDDreamPninetyfiveMS` | `2454.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2325 `\QtwoWOneHDDDreamResolveMS` | `16.736` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2326 `\QtwoWOneHDDDreamTailMS` | `81.586` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2327 `\QtwoWOneHDDDreamToFirstMS` | `181.4` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2328 `\QtwoWOneHDDFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2329 `\QtwoWOneHDDFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2330 `\QtwoWOneHDDFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2331 `\QtwoWOneHDDFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2332 `\QtwoWOneHDDFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2333 `\QtwoWOneHDDFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2334 `\QtwoWOneHDDFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2335 `\QtwoWOneHDDFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2336 `\QtwoWOneHDDFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2337 `\QtwoWOneHDDGeodePairedPfiftySpeedup` | `1.8394` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2338 `\QtwoWOneHDDLzFourAfterResolveMS` | `98.645` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2339 `\QtwoWOneHDDLzFourCMHTPairedPfiftySpeedup` | `2.0204` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2340 `\QtwoWOneHDDLzFourCount` | `30` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2341 `\QtwoWOneHDDLzFourCpuSeconds` | `0.19945` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2342 `\QtwoWOneHDDLzFourGeodePairedPfiftySpeedup` | `1.3735` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2343 `\QtwoWOneHDDLzFourMaxMS` | `7638.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2344 `\QtwoWOneHDDLzFourMaxRSSMiB` | `1611.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2345 `\QtwoWOneHDDLzFourMaxRecordingMedianSpeedup` | `2.7331` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2346 `\QtwoWOneHDDLzFourMedianRSSMiB` | `1066.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2347 `\QtwoWOneHDDLzFourMinRecordingMedianSpeedup` | `1.3735` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2348 `\QtwoWOneHDDLzFourNarrowWidePairedPfiftySpeedup` | `2.7331` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2349 `\QtwoWOneHDDLzFourNoSlower` | `29` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2350 `\QtwoWOneHDDLzFourOpenMS` | `16.09` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2351 `\QtwoWOneHDDLzFourPairedMaxSpeedup` | `3.8083` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2352 `\QtwoWOneHDDLzFourPairedPfiftySpeedup` | `2.0204` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2353 `\QtwoWOneHDDLzFourPairedPninetyfiveSpeedup` | `3.5739` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2354 `\QtwoWOneHDDLzFourPfiftyMS` | `652.29` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2355 `\QtwoWOneHDDLzFourPfiftySpeedup` | `2.0204` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2356 `\QtwoWOneHDDLzFourPhysicalMB` | `43.057` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2357 `\QtwoWOneHDDLzFourPninetyfiveMS` | `4938.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2358 `\QtwoWOneHDDLzFourPninetyfiveSpeedup` | `3.5739` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2359 `\QtwoWOneHDDLzFourRellisPairedPfiftySpeedup` | `2.4997` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2360 `\QtwoWOneHDDLzFourResolveMS` | `0.0028835` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2361 `\QtwoWOneHDDLzFourTailMS` | `532.94` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2362 `\QtwoWOneHDDLzFourToFirstMS` | `98.649` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2363 `\QtwoWOneHDDLzFourUrbanNavPairedPfiftySpeedup` | `1.6026` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2364 `\QtwoWOneHDDMaxRecordingMedianSpeedup` | `3.0133` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2365 `\QtwoWOneHDDMinRecordingMedianSpeedup` | `1.166` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2366 `\QtwoWOneHDDNarrowWidePairedPfiftySpeedup` | `3.0133` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2367 `\QtwoWOneHDDNoSlower` | `28` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2368 `\QtwoWOneHDDNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2369 `\QtwoWOneHDDPairedMaxSpeedup` | `4.4714` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2370 `\QtwoWOneHDDPairedPfiftySpeedup` | `1.8129` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2371 `\QtwoWOneHDDPairedPninetyfiveSpeedup` | `3.588` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2372 `\QtwoWOneHDDParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2373 `\QtwoWOneHDDParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2374 `\QtwoWOneHDDParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2375 `\QtwoWOneHDDParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2376 `\QtwoWOneHDDParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2377 `\QtwoWOneHDDParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2378 `\QtwoWOneHDDParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2379 `\QtwoWOneHDDParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2380 `\QtwoWOneHDDParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2381 `\QtwoWOneHDDPfiftySpeedup` | `1.8129` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2382 `\QtwoWOneHDDPninetyfiveSpeedup` | `3.588` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2383 `\QtwoWOneHDDRellisPairedPfiftySpeedup` | `2.2857` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2384 `\QtwoWOneHDDStockAfterResolveMS` | `94.586` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2385 `\QtwoWOneHDDStockCpuSeconds` | `0.16794` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2386 `\QtwoWOneHDDStockMaxMS` | `7884.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2387 `\QtwoWOneHDDStockMaxRSSMiB` | `1229.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2388 `\QtwoWOneHDDStockMedianRSSMiB` | `1088.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2389 `\QtwoWOneHDDStockOpenMS` | `18.35` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2390 `\QtwoWOneHDDStockPfiftyMS` | `488.59` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2391 `\QtwoWOneHDDStockPhysicalMB` | `35.805` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2392 `\QtwoWOneHDDStockPninetyfiveMS` | `4418.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2393 `\QtwoWOneHDDStockResolveMS` | `0.0026675` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2394 `\QtwoWOneHDDStockTailMS` | `400.81` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2395 `\QtwoWOneHDDStockToFirstMS` | `94.59` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2396 `\QtwoWOneHDDUrbanNavPairedPfiftySpeedup` | `1.2299` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2397 `\QtwoWOneHDDZstdNineteenAfterResolveMS` | `65.983` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2398 `\QtwoWOneHDDZstdNineteenCMHTPairedPfiftySpeedup` | `1.0185` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2399 `\QtwoWOneHDDZstdNineteenCount` | `30` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2400 `\QtwoWOneHDDZstdNineteenCpuSeconds` | `0.16378` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2401 `\QtwoWOneHDDZstdNineteenGeodePairedPfiftySpeedup` | `1.2505` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2402 `\QtwoWOneHDDZstdNineteenMaxMS` | `7035.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2403 `\QtwoWOneHDDZstdNineteenMaxRSSMiB` | `1233.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2404 `\QtwoWOneHDDZstdNineteenMaxRecordingMedianSpeedup` | `2.4391` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2405 `\QtwoWOneHDDZstdNineteenMedianRSSMiB` | `1079.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2406 `\QtwoWOneHDDZstdNineteenMinRecordingMedianSpeedup` | `1.0185` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2407 `\QtwoWOneHDDZstdNineteenNarrowWidePairedPfiftySpeedup` | `2.3412` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2408 `\QtwoWOneHDDZstdNineteenNoSlower` | `23` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2409 `\QtwoWOneHDDZstdNineteenOpenMS` | `13.665` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2410 `\QtwoWOneHDDZstdNineteenPairedMaxSpeedup` | `3.8695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2411 `\QtwoWOneHDDZstdNineteenPairedPfiftySpeedup` | `1.3335` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2412 `\QtwoWOneHDDZstdNineteenPairedPninetyfiveSpeedup` | `3.1833` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2413 `\QtwoWOneHDDZstdNineteenPfiftyMS` | `408.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2414 `\QtwoWOneHDDZstdNineteenPfiftySpeedup` | `1.3335` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2415 `\QtwoWOneHDDZstdNineteenPhysicalMB` | `30.82` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2416 `\QtwoWOneHDDZstdNineteenPninetyfiveMS` | `3612.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2417 `\QtwoWOneHDDZstdNineteenPninetyfiveSpeedup` | `3.1833` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2418 `\QtwoWOneHDDZstdNineteenRellisPairedPfiftySpeedup` | `2.4391` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2419 `\QtwoWOneHDDZstdNineteenResolveMS` | `0.003286` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2420 `\QtwoWOneHDDZstdNineteenTailMS` | `331.65` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2421 `\QtwoWOneHDDZstdNineteenToFirstMS` | `65.988` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2422 `\QtwoWOneHDDZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.0587` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2423 `\QtwoWOneHDDZstdThreeAfterResolveMS` | `94.586` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2424 `\QtwoWOneHDDZstdThreeCMHTPairedPfiftySpeedup` | `1.166` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2425 `\QtwoWOneHDDZstdThreeCount` | `30` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2426 `\QtwoWOneHDDZstdThreeCpuSeconds` | `0.16794` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2427 `\QtwoWOneHDDZstdThreeGeodePairedPfiftySpeedup` | `1.8394` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2428 `\QtwoWOneHDDZstdThreeMaxMS` | `7884.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2429 `\QtwoWOneHDDZstdThreeMaxRSSMiB` | `1229.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2430 `\QtwoWOneHDDZstdThreeMaxRecordingMedianSpeedup` | `3.0133` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2431 `\QtwoWOneHDDZstdThreeMedianRSSMiB` | `1088.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2432 `\QtwoWOneHDDZstdThreeMinRecordingMedianSpeedup` | `1.166` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2433 `\QtwoWOneHDDZstdThreeNarrowWidePairedPfiftySpeedup` | `3.0133` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2434 `\QtwoWOneHDDZstdThreeNoSlower` | `28` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2435 `\QtwoWOneHDDZstdThreeOpenMS` | `18.35` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2436 `\QtwoWOneHDDZstdThreePairedMaxSpeedup` | `4.4714` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2437 `\QtwoWOneHDDZstdThreePairedPfiftySpeedup` | `1.8129` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2438 `\QtwoWOneHDDZstdThreePairedPninetyfiveSpeedup` | `3.588` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2439 `\QtwoWOneHDDZstdThreePfiftyMS` | `488.59` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2440 `\QtwoWOneHDDZstdThreePfiftySpeedup` | `1.8129` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2441 `\QtwoWOneHDDZstdThreePhysicalMB` | `35.805` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2442 `\QtwoWOneHDDZstdThreePninetyfiveMS` | `4418.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2443 `\QtwoWOneHDDZstdThreePninetyfiveSpeedup` | `3.588` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2444 `\QtwoWOneHDDZstdThreeRellisPairedPfiftySpeedup` | `2.2857` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2445 `\QtwoWOneHDDZstdThreeResolveMS` | `0.0026675` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2446 `\QtwoWOneHDDZstdThreeTailMS` | `400.81` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2447 `\QtwoWOneHDDZstdThreeToFirstMS` | `94.59` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2448 `\QtwoWOneHDDZstdThreeUrbanNavPairedPfiftySpeedup` | `1.2299` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2449 `\QtwoWOneNVMeBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2450 `\QtwoWOneNVMeBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2451 `\QtwoWOneNVMeBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2452 `\QtwoWOneNVMeBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2453 `\QtwoWOneNVMeBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2454 `\QtwoWOneNVMeBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2455 `\QtwoWOneNVMeBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2456 `\QtwoWOneNVMeBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2457 `\QtwoWOneNVMeBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2458 `\QtwoWOneNVMeCMHTPairedPfiftySpeedup` | `2.7944` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2459 `\QtwoWOneNVMeCount` | `30` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2460 `\QtwoWOneNVMeDreamAfterResolveMS` | `21.081` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2461 `\QtwoWOneNVMeDreamCpuSeconds` | `0.085827` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2462 `\QtwoWOneNVMeDreamMaxMS` | `825.14` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2463 `\QtwoWOneNVMeDreamMaxRSSMiB` | `1888.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2464 `\QtwoWOneNVMeDreamMedianRSSMiB` | `1100.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2465 `\QtwoWOneNVMeDreamOpenMS` | `2.0919` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2466 `\QtwoWOneNVMeDreamPfiftyMS` | `63.643` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2467 `\QtwoWOneNVMeDreamPhysicalMB` | `18.797` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2468 `\QtwoWOneNVMeDreamPninetyfiveMS` | `433.95` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2469 `\QtwoWOneNVMeDreamResolveMS` | `0.38592` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2470 `\QtwoWOneNVMeDreamTailMS` | `28.866` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2471 `\QtwoWOneNVMeDreamToFirstMS` | `21.463` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2472 `\QtwoWOneNVMeFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2473 `\QtwoWOneNVMeFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2474 `\QtwoWOneNVMeFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2475 `\QtwoWOneNVMeFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2476 `\QtwoWOneNVMeFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2477 `\QtwoWOneNVMeFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2478 `\QtwoWOneNVMeFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2479 `\QtwoWOneNVMeFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2480 `\QtwoWOneNVMeFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2481 `\QtwoWOneNVMeGeodePairedPfiftySpeedup` | `1.8613` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2482 `\QtwoWOneNVMeLzFourAfterResolveMS` | `15.567` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2483 `\QtwoWOneNVMeLzFourCMHTPairedPfiftySpeedup` | `2.3816` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2484 `\QtwoWOneNVMeLzFourCount` | `30` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2485 `\QtwoWOneNVMeLzFourCpuSeconds` | `0.085733` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2486 `\QtwoWOneNVMeLzFourGeodePairedPfiftySpeedup` | `1.6343` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2487 `\QtwoWOneNVMeLzFourMaxMS` | `1913.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2488 `\QtwoWOneNVMeLzFourMaxRSSMiB` | `1185.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2489 `\QtwoWOneNVMeLzFourMaxRecordingMedianSpeedup` | `2.3816` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2490 `\QtwoWOneNVMeLzFourMedianRSSMiB` | `1059.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2491 `\QtwoWOneNVMeLzFourMinRecordingMedianSpeedup` | `1.1899` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2492 `\QtwoWOneNVMeLzFourNarrowWidePairedPfiftySpeedup` | `1.3891` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2493 `\QtwoWOneNVMeLzFourNoSlower` | `24` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2494 `\QtwoWOneNVMeLzFourOpenMS` | `0.12049` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2495 `\QtwoWOneNVMeLzFourPairedMaxSpeedup` | `5.5005` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2496 `\QtwoWOneNVMeLzFourPairedPfiftySpeedup` | `1.5769` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2497 `\QtwoWOneNVMeLzFourPairedPninetyfiveSpeedup` | `2.734` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2498 `\QtwoWOneNVMeLzFourPfiftyMS` | `95.767` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2499 `\QtwoWOneNVMeLzFourPfiftySpeedup` | `1.5769` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2500 `\QtwoWOneNVMeLzFourPhysicalMB` | `33.841` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2501 `\QtwoWOneNVMeLzFourPninetyfiveMS` | `964.15` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2502 `\QtwoWOneNVMeLzFourPninetyfiveSpeedup` | `2.734` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2503 `\QtwoWOneNVMeLzFourRellisPairedPfiftySpeedup` | `2.2412` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2504 `\QtwoWOneNVMeLzFourResolveMS` | `0.00076201` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2505 `\QtwoWOneNVMeLzFourTailMS` | `66.687` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2506 `\QtwoWOneNVMeLzFourToFirstMS` | `15.568` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2507 `\QtwoWOneNVMeLzFourUrbanNavPairedPfiftySpeedup` | `1.1899` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2508 `\QtwoWOneNVMeMaxRecordingMedianSpeedup` | `2.7944` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2509 `\QtwoWOneNVMeMinRecordingMedianSpeedup` | `1.3632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2510 `\QtwoWOneNVMeNarrowWidePairedPfiftySpeedup` | `1.391` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2511 `\QtwoWOneNVMeNoSlower` | `25` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2512 `\QtwoWOneNVMeNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2513 `\QtwoWOneNVMePairedMaxSpeedup` | `5.5476` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2514 `\QtwoWOneNVMePairedPfiftySpeedup` | `1.8851` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2515 `\QtwoWOneNVMePairedPninetyfiveSpeedup` | `3.27` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2516 `\QtwoWOneNVMeParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2517 `\QtwoWOneNVMeParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2518 `\QtwoWOneNVMeParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2519 `\QtwoWOneNVMeParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2520 `\QtwoWOneNVMeParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2521 `\QtwoWOneNVMeParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2522 `\QtwoWOneNVMeParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2523 `\QtwoWOneNVMeParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2524 `\QtwoWOneNVMeParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2525 `\QtwoWOneNVMePfiftySpeedup` | `1.8851` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2526 `\QtwoWOneNVMePninetyfiveSpeedup` | `3.27` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2527 `\QtwoWOneNVMeRellisPairedPfiftySpeedup` | `2.6188` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2528 `\QtwoWOneNVMeStockAfterResolveMS` | `18.0495` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2529 `\QtwoWOneNVMeStockCpuSeconds` | `0.10062` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2530 `\QtwoWOneNVMeStockMaxMS` | `2522.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2531 `\QtwoWOneNVMeStockMaxRSSMiB` | `1162.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2532 `\QtwoWOneNVMeStockMedianRSSMiB` | `1054.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2533 `\QtwoWOneNVMeStockOpenMS` | `0.12415` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2534 `\QtwoWOneNVMeStockPfiftyMS` | `107.89` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2535 `\QtwoWOneNVMeStockPhysicalMB` | `29.389` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2536 `\QtwoWOneNVMeStockPninetyfiveMS` | `1169` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2537 `\QtwoWOneNVMeStockResolveMS` | `0.00070849` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2538 `\QtwoWOneNVMeStockTailMS` | `71.826` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2539 `\QtwoWOneNVMeStockToFirstMS` | `18.0495` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2540 `\QtwoWOneNVMeUrbanNavPairedPfiftySpeedup` | `1.3632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2541 `\QtwoWOneNVMeZstdNineteenAfterResolveMS` | `18.319` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2542 `\QtwoWOneNVMeZstdNineteenCMHTPairedPfiftySpeedup` | `2.8349` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2543 `\QtwoWOneNVMeZstdNineteenCount` | `30` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2544 `\QtwoWOneNVMeZstdNineteenCpuSeconds` | `0.1175` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2545 `\QtwoWOneNVMeZstdNineteenGeodePairedPfiftySpeedup` | `1.8331` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2546 `\QtwoWOneNVMeZstdNineteenMaxMS` | `2882.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2547 `\QtwoWOneNVMeZstdNineteenMaxRSSMiB` | `1163.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2548 `\QtwoWOneNVMeZstdNineteenMaxRecordingMedianSpeedup` | `3.0837` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2549 `\QtwoWOneNVMeZstdNineteenMedianRSSMiB` | `1039.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2550 `\QtwoWOneNVMeZstdNineteenMinRecordingMedianSpeedup` | `1.5213` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2551 `\QtwoWOneNVMeZstdNineteenNarrowWidePairedPfiftySpeedup` | `1.6145` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2552 `\QtwoWOneNVMeZstdNineteenNoSlower` | `25` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2553 `\QtwoWOneNVMeZstdNineteenOpenMS` | `0.1255` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2554 `\QtwoWOneNVMeZstdNineteenPairedMaxSpeedup` | `5.6836` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2555 `\QtwoWOneNVMeZstdNineteenPairedPfiftySpeedup` | `2.0694` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2556 `\QtwoWOneNVMeZstdNineteenPairedPninetyfiveSpeedup` | `3.5189` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2557 `\QtwoWOneNVMeZstdNineteenPfiftyMS` | `125.59` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2558 `\QtwoWOneNVMeZstdNineteenPfiftySpeedup` | `2.0694` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2559 `\QtwoWOneNVMeZstdNineteenPhysicalMB` | `25.915` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2560 `\QtwoWOneNVMeZstdNineteenPninetyfiveMS` | `1249.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2561 `\QtwoWOneNVMeZstdNineteenPninetyfiveSpeedup` | `3.5189` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2562 `\QtwoWOneNVMeZstdNineteenRellisPairedPfiftySpeedup` | `3.0837` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2563 `\QtwoWOneNVMeZstdNineteenResolveMS` | `0.00069951` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2564 `\QtwoWOneNVMeZstdNineteenTailMS` | `79.989` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2565 `\QtwoWOneNVMeZstdNineteenToFirstMS` | `18.319` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2566 `\QtwoWOneNVMeZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.5213` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2567 `\QtwoWOneNVMeZstdThreeAfterResolveMS` | `18.0495` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2568 `\QtwoWOneNVMeZstdThreeCMHTPairedPfiftySpeedup` | `2.7944` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2569 `\QtwoWOneNVMeZstdThreeCount` | `30` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2570 `\QtwoWOneNVMeZstdThreeCpuSeconds` | `0.10062` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2571 `\QtwoWOneNVMeZstdThreeGeodePairedPfiftySpeedup` | `1.8613` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2572 `\QtwoWOneNVMeZstdThreeMaxMS` | `2522.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2573 `\QtwoWOneNVMeZstdThreeMaxRSSMiB` | `1162.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2574 `\QtwoWOneNVMeZstdThreeMaxRecordingMedianSpeedup` | `2.7944` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2575 `\QtwoWOneNVMeZstdThreeMedianRSSMiB` | `1054.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2576 `\QtwoWOneNVMeZstdThreeMinRecordingMedianSpeedup` | `1.3632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2577 `\QtwoWOneNVMeZstdThreeNarrowWidePairedPfiftySpeedup` | `1.391` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2578 `\QtwoWOneNVMeZstdThreeNoSlower` | `25` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2579 `\QtwoWOneNVMeZstdThreeOpenMS` | `0.12415` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2580 `\QtwoWOneNVMeZstdThreePairedMaxSpeedup` | `5.5476` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2581 `\QtwoWOneNVMeZstdThreePairedPfiftySpeedup` | `1.8851` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2582 `\QtwoWOneNVMeZstdThreePairedPninetyfiveSpeedup` | `3.27` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2583 `\QtwoWOneNVMeZstdThreePfiftyMS` | `107.89` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2584 `\QtwoWOneNVMeZstdThreePfiftySpeedup` | `1.8851` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2585 `\QtwoWOneNVMeZstdThreePhysicalMB` | `29.389` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2586 `\QtwoWOneNVMeZstdThreePninetyfiveMS` | `1169` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2587 `\QtwoWOneNVMeZstdThreePninetyfiveSpeedup` | `3.27` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2588 `\QtwoWOneNVMeZstdThreeRellisPairedPfiftySpeedup` | `2.6188` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2589 `\QtwoWOneNVMeZstdThreeResolveMS` | `0.00070849` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2590 `\QtwoWOneNVMeZstdThreeTailMS` | `71.826` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2591 `\QtwoWOneNVMeZstdThreeToFirstMS` | `18.0495` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2592 `\QtwoWOneNVMeZstdThreeUrbanNavPairedPfiftySpeedup` | `1.3632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2593 `\QtwoWOnePooledBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2594 `\QtwoWOnePooledBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2595 `\QtwoWOnePooledBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2596 `\QtwoWOnePooledBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2597 `\QtwoWOnePooledBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2598 `\QtwoWOnePooledBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2599 `\QtwoWOnePooledBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2600 `\QtwoWOnePooledBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2601 `\QtwoWOnePooledBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2602 `\QtwoWOnePooledCMHTPairedPfiftySpeedup` | `1.1938` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2603 `\QtwoWOnePooledCount` | `60` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2604 `\QtwoWOnePooledDreamAfterResolveMS` | `41.089` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2605 `\QtwoWOnePooledDreamCpuSeconds` | `0.13936` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2606 `\QtwoWOnePooledDreamMaxMS` | `3654.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2607 `\QtwoWOnePooledDreamMaxRSSMiB` | `2961.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2608 `\QtwoWOnePooledDreamMedianRSSMiB` | `1119` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2609 `\QtwoWOnePooledDreamOpenMS` | `6.4439` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2610 `\QtwoWOnePooledDreamPfiftyMS` | `137.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2611 `\QtwoWOnePooledDreamPhysicalMB` | `18.876` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2612 `\QtwoWOnePooledDreamPninetyfiveMS` | `2174.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2613 `\QtwoWOnePooledDreamResolveMS` | `1.0946` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2614 `\QtwoWOnePooledDreamTailMS` | `39.23` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2615 `\QtwoWOnePooledDreamToFirstMS` | `51.177` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2616 `\QtwoWOnePooledFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2617 `\QtwoWOnePooledFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2618 `\QtwoWOnePooledFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2619 `\QtwoWOnePooledFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2620 `\QtwoWOnePooledFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2621 `\QtwoWOnePooledFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2622 `\QtwoWOnePooledFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2623 `\QtwoWOnePooledFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2624 `\QtwoWOnePooledFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2625 `\QtwoWOnePooledGeodePairedPfiftySpeedup` | `1.8394` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2626 `\QtwoWOnePooledLzFourAfterResolveMS` | `48.644` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2627 `\QtwoWOnePooledLzFourCMHTPairedPfiftySpeedup` | `2.1128` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2628 `\QtwoWOnePooledLzFourCount` | `60` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2629 `\QtwoWOnePooledLzFourCpuSeconds` | `0.12449` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2630 `\QtwoWOnePooledLzFourGeodePairedPfiftySpeedup` | `1.5437` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2631 `\QtwoWOnePooledLzFourMaxMS` | `7638.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2632 `\QtwoWOnePooledLzFourMaxRSSMiB` | `1611.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2633 `\QtwoWOnePooledLzFourMaxRecordingMedianSpeedup` | `2.2888` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2634 `\QtwoWOnePooledLzFourMedianRSSMiB` | `1066.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2635 `\QtwoWOnePooledLzFourMinRecordingMedianSpeedup` | `1.369` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2636 `\QtwoWOnePooledLzFourNarrowWidePairedPfiftySpeedup` | `1.9479` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2637 `\QtwoWOnePooledLzFourNoSlower` | `53` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2638 `\QtwoWOnePooledLzFourOpenMS` | `0.2979` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2639 `\QtwoWOnePooledLzFourPairedMaxSpeedup` | `5.5005` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2640 `\QtwoWOnePooledLzFourPairedPfiftySpeedup` | `1.7471` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2641 `\QtwoWOnePooledLzFourPairedPninetyfiveSpeedup` | `3.5195` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2642 `\QtwoWOnePooledLzFourPfiftyMS` | `315.99` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2643 `\QtwoWOnePooledLzFourPfiftySpeedup` | `1.7471` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2644 `\QtwoWOnePooledLzFourPhysicalMB` | `36.786` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2645 `\QtwoWOnePooledLzFourPninetyfiveMS` | `3839.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2646 `\QtwoWOnePooledLzFourPninetyfiveSpeedup` | `3.5195` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2647 `\QtwoWOnePooledLzFourRellisPairedPfiftySpeedup` | `2.2888` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2648 `\QtwoWOnePooledLzFourResolveMS` | `0.001317` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2649 `\QtwoWOnePooledLzFourTailMS` | `236.78` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2650 `\QtwoWOnePooledLzFourToFirstMS` | `48.647` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2651 `\QtwoWOnePooledLzFourUrbanNavPairedPfiftySpeedup` | `1.369` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2652 `\QtwoWOnePooledMaxRecordingMedianSpeedup` | `2.5759` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2653 `\QtwoWOnePooledMinRecordingMedianSpeedup` | `1.1938` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2654 `\QtwoWOnePooledNarrowWidePairedPfiftySpeedup` | `2.1` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2655 `\QtwoWOnePooledNoSlower` | `53` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2656 `\QtwoWOnePooledNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2657 `\QtwoWOnePooledPairedMaxSpeedup` | `5.5476` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2658 `\QtwoWOnePooledPairedPfiftySpeedup` | `1.8144` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2659 `\QtwoWOnePooledPairedPninetyfiveSpeedup` | `3.5443` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2660 `\QtwoWOnePooledParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2661 `\QtwoWOnePooledParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2662 `\QtwoWOnePooledParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2663 `\QtwoWOnePooledParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2664 `\QtwoWOnePooledParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2665 `\QtwoWOnePooledParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2666 `\QtwoWOnePooledParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2667 `\QtwoWOnePooledParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2668 `\QtwoWOnePooledParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2669 `\QtwoWOnePooledPfiftySpeedup` | `1.8144` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2670 `\QtwoWOnePooledPninetyfiveSpeedup` | `3.5443` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2671 `\QtwoWOnePooledRellisPairedPfiftySpeedup` | `2.5759` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2672 `\QtwoWOnePooledStockAfterResolveMS` | `47.031` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2673 `\QtwoWOnePooledStockCpuSeconds` | `0.13627` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2674 `\QtwoWOnePooledStockMaxMS` | `7884.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2675 `\QtwoWOnePooledStockMaxRSSMiB` | `1229.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2676 `\QtwoWOnePooledStockMedianRSSMiB` | `1085.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2677 `\QtwoWOnePooledStockOpenMS` | `0.28704` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2678 `\QtwoWOnePooledStockPfiftyMS` | `306.73` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2679 `\QtwoWOnePooledStockPhysicalMB` | `31.158` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2680 `\QtwoWOnePooledStockPninetyfiveMS` | `3216.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2681 `\QtwoWOnePooledStockResolveMS` | `0.001519` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2682 `\QtwoWOnePooledStockTailMS` | `225.08` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2683 `\QtwoWOnePooledStockToFirstMS` | `47.032` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2684 `\QtwoWOnePooledUrbanNavPairedPfiftySpeedup` | `1.3632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2685 `\QtwoWOnePooledZstdNineteenAfterResolveMS` | `45.003` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2686 `\QtwoWOnePooledZstdNineteenCMHTPairedPfiftySpeedup` | `1.2291` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2687 `\QtwoWOnePooledZstdNineteenCount` | `60` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2688 `\QtwoWOnePooledZstdNineteenCpuSeconds` | `0.13712` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2689 `\QtwoWOnePooledZstdNineteenGeodePairedPfiftySpeedup` | `1.3077` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2690 `\QtwoWOnePooledZstdNineteenMaxMS` | `7035.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2691 `\QtwoWOnePooledZstdNineteenMaxRSSMiB` | `1233.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2692 `\QtwoWOnePooledZstdNineteenMaxRecordingMedianSpeedup` | `2.7868` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2693 `\QtwoWOnePooledZstdNineteenMedianRSSMiB` | `1057` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2694 `\QtwoWOnePooledZstdNineteenMinRecordingMedianSpeedup` | `1.2291` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2695 `\QtwoWOnePooledZstdNineteenNarrowWidePairedPfiftySpeedup` | `2.0652` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2696 `\QtwoWOnePooledZstdNineteenNoSlower` | `48` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2697 `\QtwoWOnePooledZstdNineteenOpenMS` | `0.3097` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2698 `\QtwoWOnePooledZstdNineteenPairedMaxSpeedup` | `5.6836` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2699 `\QtwoWOnePooledZstdNineteenPairedPfiftySpeedup` | `1.6582` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2700 `\QtwoWOnePooledZstdNineteenPairedPninetyfiveSpeedup` | `3.496` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2701 `\QtwoWOnePooledZstdNineteenPfiftyMS` | `268.08` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2702 `\QtwoWOnePooledZstdNineteenPfiftySpeedup` | `1.6582` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2703 `\QtwoWOnePooledZstdNineteenPhysicalMB` | `27.619` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2704 `\QtwoWOnePooledZstdNineteenPninetyfiveMS` | `2731.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2705 `\QtwoWOnePooledZstdNineteenPninetyfiveSpeedup` | `3.496` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2706 `\QtwoWOnePooledZstdNineteenRellisPairedPfiftySpeedup` | `2.7868` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2707 `\QtwoWOnePooledZstdNineteenResolveMS` | `0.001404` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2708 `\QtwoWOnePooledZstdNineteenTailMS` | `198.46` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2709 `\QtwoWOnePooledZstdNineteenToFirstMS` | `45.004` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2710 `\QtwoWOnePooledZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.3413` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2711 `\QtwoWOnePooledZstdThreeAfterResolveMS` | `47.031` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2712 `\QtwoWOnePooledZstdThreeCMHTPairedPfiftySpeedup` | `1.1938` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2713 `\QtwoWOnePooledZstdThreeCount` | `60` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2714 `\QtwoWOnePooledZstdThreeCpuSeconds` | `0.13627` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2715 `\QtwoWOnePooledZstdThreeGeodePairedPfiftySpeedup` | `1.8394` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2716 `\QtwoWOnePooledZstdThreeMaxMS` | `7884.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2717 `\QtwoWOnePooledZstdThreeMaxRSSMiB` | `1229.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2718 `\QtwoWOnePooledZstdThreeMaxRecordingMedianSpeedup` | `2.5759` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2719 `\QtwoWOnePooledZstdThreeMedianRSSMiB` | `1085.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2720 `\QtwoWOnePooledZstdThreeMinRecordingMedianSpeedup` | `1.1938` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2721 `\QtwoWOnePooledZstdThreeNarrowWidePairedPfiftySpeedup` | `2.1` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2722 `\QtwoWOnePooledZstdThreeNoSlower` | `53` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2723 `\QtwoWOnePooledZstdThreeOpenMS` | `0.28704` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2724 `\QtwoWOnePooledZstdThreePairedMaxSpeedup` | `5.5476` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2725 `\QtwoWOnePooledZstdThreePairedPfiftySpeedup` | `1.8144` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2726 `\QtwoWOnePooledZstdThreePairedPninetyfiveSpeedup` | `3.5443` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2727 `\QtwoWOnePooledZstdThreePfiftyMS` | `306.73` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2728 `\QtwoWOnePooledZstdThreePfiftySpeedup` | `1.8144` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2729 `\QtwoWOnePooledZstdThreePhysicalMB` | `31.158` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2730 `\QtwoWOnePooledZstdThreePninetyfiveMS` | `3216.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2731 `\QtwoWOnePooledZstdThreePninetyfiveSpeedup` | `3.5443` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2732 `\QtwoWOnePooledZstdThreeRellisPairedPfiftySpeedup` | `2.5759` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2733 `\QtwoWOnePooledZstdThreeResolveMS` | `0.001519` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2734 `\QtwoWOnePooledZstdThreeTailMS` | `225.08` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2735 `\QtwoWOnePooledZstdThreeToFirstMS` | `47.032` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2736 `\QtwoWOnePooledZstdThreeUrbanNavPairedPfiftySpeedup` | `1.3632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2737 `\QtwoWThreeHDDBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2738 `\QtwoWThreeHDDBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2739 `\QtwoWThreeHDDBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2740 `\QtwoWThreeHDDBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2741 `\QtwoWThreeHDDBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2742 `\QtwoWThreeHDDBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2743 `\QtwoWThreeHDDBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2744 `\QtwoWThreeHDDBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2745 `\QtwoWThreeHDDBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2746 `\QtwoWThreeHDDCMHTPairedPfiftySpeedup` | `1.3623` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2747 `\QtwoWThreeHDDCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2748 `\QtwoWThreeHDDDreamAfterResolveMS` | `23.168` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2749 `\QtwoWThreeHDDDreamCpuSeconds` | `0.031748` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2750 `\QtwoWThreeHDDDreamMaxMS` | `3352.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2751 `\QtwoWThreeHDDDreamMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2752 `\QtwoWThreeHDDDreamMedianRSSMiB` | `1075.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2753 `\QtwoWThreeHDDDreamOpenMS` | `24.107` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2754 `\QtwoWThreeHDDDreamPfiftyMS` | `113.85` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2755 `\QtwoWThreeHDDDreamPhysicalMB` | `1.534` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2756 `\QtwoWThreeHDDDreamPninetyfiveMS` | `1409.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2757 `\QtwoWThreeHDDDreamResolveMS` | `30.758` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2758 `\QtwoWThreeHDDDreamTailMS` | `32.539` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2759 `\QtwoWThreeHDDDreamToFirstMS` | `52.76` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2760 `\QtwoWThreeHDDFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2761 `\QtwoWThreeHDDFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2762 `\QtwoWThreeHDDFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2763 `\QtwoWThreeHDDFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2764 `\QtwoWThreeHDDFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2765 `\QtwoWThreeHDDFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2766 `\QtwoWThreeHDDFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2767 `\QtwoWThreeHDDFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2768 `\QtwoWThreeHDDFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2769 `\QtwoWThreeHDDGeodePairedPfiftySpeedup` | `2.223` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2770 `\QtwoWThreeHDDLzFourAfterResolveMS` | `73.989` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2771 `\QtwoWThreeHDDLzFourCMHTPairedPfiftySpeedup` | `1.6793` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2772 `\QtwoWThreeHDDLzFourCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2773 `\QtwoWThreeHDDLzFourCpuSeconds` | `0.050744` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2774 `\QtwoWThreeHDDLzFourGeodePairedPfiftySpeedup` | `2.1531` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2775 `\QtwoWThreeHDDLzFourMaxMS` | `3178.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2776 `\QtwoWThreeHDDLzFourMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2777 `\QtwoWThreeHDDLzFourMaxRecordingMedianSpeedup` | `2.6189` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2778 `\QtwoWThreeHDDLzFourMedianRSSMiB` | `1079.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2779 `\QtwoWThreeHDDLzFourMinRecordingMedianSpeedup` | `1.0559` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2780 `\QtwoWThreeHDDLzFourNarrowWidePairedPfiftySpeedup` | `2.6189` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2781 `\QtwoWThreeHDDLzFourNoSlower` | `432` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2782 `\QtwoWThreeHDDLzFourOpenMS` | `31.366` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2783 `\QtwoWThreeHDDLzFourPairedMaxSpeedup` | `6.8295` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2784 `\QtwoWThreeHDDLzFourPairedPfiftySpeedup` | `1.7727` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2785 `\QtwoWThreeHDDLzFourPairedPninetyfiveSpeedup` | `3.1617` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2786 `\QtwoWThreeHDDLzFourPfiftyMS` | `214.53` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2787 `\QtwoWThreeHDDLzFourPfiftySpeedup` | `1.7727` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2788 `\QtwoWThreeHDDLzFourPhysicalMB` | `7.5858` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2789 `\QtwoWThreeHDDLzFourPninetyfiveMS` | `1385.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2790 `\QtwoWThreeHDDLzFourPninetyfiveSpeedup` | `3.1617` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2791 `\QtwoWThreeHDDLzFourRellisPairedPfiftySpeedup` | `1.3328` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2792 `\QtwoWThreeHDDLzFourResolveMS` | `33.186` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2793 `\QtwoWThreeHDDLzFourTailMS` | `94.954` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2794 `\QtwoWThreeHDDLzFourToFirstMS` | `106.74` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2795 `\QtwoWThreeHDDLzFourUrbanNavPairedPfiftySpeedup` | `1.0559` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2796 `\QtwoWThreeHDDMaxRecordingMedianSpeedup` | `2.7916` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2797 `\QtwoWThreeHDDMinRecordingMedianSpeedup` | `0.95719` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2798 `\QtwoWThreeHDDNarrowWidePairedPfiftySpeedup` | `2.7916` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2799 `\QtwoWThreeHDDNoSlower` | `410` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2800 `\QtwoWThreeHDDNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2801 `\QtwoWThreeHDDPairedMaxSpeedup` | `6.4025` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2802 `\QtwoWThreeHDDPairedPfiftySpeedup` | `1.6811` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2803 `\QtwoWThreeHDDPairedPninetyfiveSpeedup` | `3.3736` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2804 `\QtwoWThreeHDDParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2805 `\QtwoWThreeHDDParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2806 `\QtwoWThreeHDDParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2807 `\QtwoWThreeHDDParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2808 `\QtwoWThreeHDDParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2809 `\QtwoWThreeHDDParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2810 `\QtwoWThreeHDDParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2811 `\QtwoWThreeHDDParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2812 `\QtwoWThreeHDDParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2813 `\QtwoWThreeHDDPfiftySpeedup` | `1.6811` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2814 `\QtwoWThreeHDDPninetyfiveSpeedup` | `3.3736` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2815 `\QtwoWThreeHDDRellisPairedPfiftySpeedup` | `1.3203` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2816 `\QtwoWThreeHDDStockAfterResolveMS` | `70.958` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2817 `\QtwoWThreeHDDStockCpuSeconds` | `0.053253` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2818 `\QtwoWThreeHDDStockMaxMS` | `2650.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2819 `\QtwoWThreeHDDStockMaxRSSMiB` | `1485.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2820 `\QtwoWThreeHDDStockMedianRSSMiB` | `1077.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2821 `\QtwoWThreeHDDStockOpenMS` | `29.045` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2822 `\QtwoWThreeHDDStockPfiftyMS` | `219.03` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2823 `\QtwoWThreeHDDStockPhysicalMB` | `6.017` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2824 `\QtwoWThreeHDDStockPninetyfiveMS` | `1310` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2825 `\QtwoWThreeHDDStockResolveMS` | `31.585` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2826 `\QtwoWThreeHDDStockTailMS` | `85.428` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2827 `\QtwoWThreeHDDStockToFirstMS` | `100.67` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2828 `\QtwoWThreeHDDUrbanNavPairedPfiftySpeedup` | `0.95719` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2829 `\QtwoWThreeHDDZstdNineteenAfterResolveMS` | `54.033` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2830 `\QtwoWThreeHDDZstdNineteenCMHTPairedPfiftySpeedup` | `1.2974` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2831 `\QtwoWThreeHDDZstdNineteenCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2832 `\QtwoWThreeHDDZstdNineteenCpuSeconds` | `0.052757` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2833 `\QtwoWThreeHDDZstdNineteenGeodePairedPfiftySpeedup` | `1.7974` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2834 `\QtwoWThreeHDDZstdNineteenMaxMS` | `2919.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2835 `\QtwoWThreeHDDZstdNineteenMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2836 `\QtwoWThreeHDDZstdNineteenMaxRecordingMedianSpeedup` | `2.321` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2837 `\QtwoWThreeHDDZstdNineteenMedianRSSMiB` | `1082.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2838 `\QtwoWThreeHDDZstdNineteenMinRecordingMedianSpeedup` | `0.96899` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2839 `\QtwoWThreeHDDZstdNineteenNarrowWidePairedPfiftySpeedup` | `2.321` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2840 `\QtwoWThreeHDDZstdNineteenNoSlower` | `403` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2841 `\QtwoWThreeHDDZstdNineteenOpenMS` | `23.948` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2842 `\QtwoWThreeHDDZstdNineteenPairedMaxSpeedup` | `6.4423` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2843 `\QtwoWThreeHDDZstdNineteenPairedPfiftySpeedup` | `1.4927` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2844 `\QtwoWThreeHDDZstdNineteenPairedPninetyfiveSpeedup` | `2.8688` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2845 `\QtwoWThreeHDDZstdNineteenPfiftyMS` | `182.81` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2846 `\QtwoWThreeHDDZstdNineteenPfiftySpeedup` | `1.4927` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2847 `\QtwoWThreeHDDZstdNineteenPhysicalMB` | `5.4927` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2848 `\QtwoWThreeHDDZstdNineteenPninetyfiveMS` | `1298.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2849 `\QtwoWThreeHDDZstdNineteenPninetyfiveSpeedup` | `2.8688` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2850 `\QtwoWThreeHDDZstdNineteenRellisPairedPfiftySpeedup` | `1.2871` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2851 `\QtwoWThreeHDDZstdNineteenResolveMS` | `30.39` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2852 `\QtwoWThreeHDDZstdNineteenTailMS` | `74.622` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2853 `\QtwoWThreeHDDZstdNineteenToFirstMS` | `81.87` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2854 `\QtwoWThreeHDDZstdNineteenUrbanNavPairedPfiftySpeedup` | `0.96899` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2855 `\QtwoWThreeHDDZstdThreeAfterResolveMS` | `70.958` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2856 `\QtwoWThreeHDDZstdThreeCMHTPairedPfiftySpeedup` | `1.3623` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2857 `\QtwoWThreeHDDZstdThreeCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2858 `\QtwoWThreeHDDZstdThreeCpuSeconds` | `0.053253` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2859 `\QtwoWThreeHDDZstdThreeGeodePairedPfiftySpeedup` | `2.223` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2860 `\QtwoWThreeHDDZstdThreeMaxMS` | `2650.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2861 `\QtwoWThreeHDDZstdThreeMaxRSSMiB` | `1485.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2862 `\QtwoWThreeHDDZstdThreeMaxRecordingMedianSpeedup` | `2.7916` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2863 `\QtwoWThreeHDDZstdThreeMedianRSSMiB` | `1077.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2864 `\QtwoWThreeHDDZstdThreeMinRecordingMedianSpeedup` | `0.95719` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2865 `\QtwoWThreeHDDZstdThreeNarrowWidePairedPfiftySpeedup` | `2.7916` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2866 `\QtwoWThreeHDDZstdThreeNoSlower` | `410` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2867 `\QtwoWThreeHDDZstdThreeOpenMS` | `29.045` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2868 `\QtwoWThreeHDDZstdThreePairedMaxSpeedup` | `6.4025` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2869 `\QtwoWThreeHDDZstdThreePairedPfiftySpeedup` | `1.6811` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2870 `\QtwoWThreeHDDZstdThreePairedPninetyfiveSpeedup` | `3.3736` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2871 `\QtwoWThreeHDDZstdThreePfiftyMS` | `219.03` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2872 `\QtwoWThreeHDDZstdThreePfiftySpeedup` | `1.6811` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2873 `\QtwoWThreeHDDZstdThreePhysicalMB` | `6.017` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2874 `\QtwoWThreeHDDZstdThreePninetyfiveMS` | `1310` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2875 `\QtwoWThreeHDDZstdThreePninetyfiveSpeedup` | `3.3736` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2876 `\QtwoWThreeHDDZstdThreeRellisPairedPfiftySpeedup` | `1.3203` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2877 `\QtwoWThreeHDDZstdThreeResolveMS` | `31.585` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2878 `\QtwoWThreeHDDZstdThreeTailMS` | `85.428` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2879 `\QtwoWThreeHDDZstdThreeToFirstMS` | `100.67` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2880 `\QtwoWThreeHDDZstdThreeUrbanNavPairedPfiftySpeedup` | `0.95719` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2881 `\QtwoWThreeNVMeBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2882 `\QtwoWThreeNVMeBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2883 `\QtwoWThreeNVMeBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2884 `\QtwoWThreeNVMeBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2885 `\QtwoWThreeNVMeBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2886 `\QtwoWThreeNVMeBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2887 `\QtwoWThreeNVMeBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2888 `\QtwoWThreeNVMeBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2889 `\QtwoWThreeNVMeBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2890 `\QtwoWThreeNVMeCMHTPairedPfiftySpeedup` | `2.2354` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2891 `\QtwoWThreeNVMeCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2892 `\QtwoWThreeNVMeDreamAfterResolveMS` | `1.122` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2893 `\QtwoWThreeNVMeDreamCpuSeconds` | `0.00971` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2894 `\QtwoWThreeNVMeDreamMaxMS` | `514.73` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2895 `\QtwoWThreeNVMeDreamMaxRSSMiB` | `1298` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2896 `\QtwoWThreeNVMeDreamMedianRSSMiB` | `1065.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2897 `\QtwoWThreeNVMeDreamOpenMS` | `2.1001` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2898 `\QtwoWThreeNVMeDreamPfiftyMS` | `10.034` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2899 `\QtwoWThreeNVMeDreamPhysicalMB` | `1.6077` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2900 `\QtwoWThreeNVMeDreamPninetyfiveMS` | `384.64` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2901 `\QtwoWThreeNVMeDreamResolveMS` | `0.7468` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2902 `\QtwoWThreeNVMeDreamTailMS` | `6.8179` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2903 `\QtwoWThreeNVMeDreamToFirstMS` | `1.8904` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2904 `\QtwoWThreeNVMeFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2905 `\QtwoWThreeNVMeFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2906 `\QtwoWThreeNVMeFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2907 `\QtwoWThreeNVMeFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2908 `\QtwoWThreeNVMeFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2909 `\QtwoWThreeNVMeFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2910 `\QtwoWThreeNVMeFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2911 `\QtwoWThreeNVMeFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2912 `\QtwoWThreeNVMeFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2913 `\QtwoWThreeNVMeGeodePairedPfiftySpeedup` | `2.3083` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2914 `\QtwoWThreeNVMeLzFourAfterResolveMS` | `10.712` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2915 `\QtwoWThreeNVMeLzFourCMHTPairedPfiftySpeedup` | `1.9245` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2916 `\QtwoWThreeNVMeLzFourCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2917 `\QtwoWThreeNVMeLzFourCpuSeconds` | `0.017637` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2918 `\QtwoWThreeNVMeLzFourGeodePairedPfiftySpeedup` | `2.1579` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2919 `\QtwoWThreeNVMeLzFourMaxMS` | `554.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2920 `\QtwoWThreeNVMeLzFourMaxRSSMiB` | `1298` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2921 `\QtwoWThreeNVMeLzFourMaxRecordingMedianSpeedup` | `4.3646` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2922 `\QtwoWThreeNVMeLzFourMedianRSSMiB` | `1071` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2923 `\QtwoWThreeNVMeLzFourMinRecordingMedianSpeedup` | `1.1275` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2924 `\QtwoWThreeNVMeLzFourNarrowWidePairedPfiftySpeedup` | `4.3646` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2925 `\QtwoWThreeNVMeLzFourNoSlower` | `495` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2926 `\QtwoWThreeNVMeLzFourOpenMS` | `0.34009` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2927 `\QtwoWThreeNVMeLzFourPairedMaxSpeedup` | `9.3191` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2928 `\QtwoWThreeNVMeLzFourPairedPfiftySpeedup` | `2.001` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2929 `\QtwoWThreeNVMeLzFourPairedPninetyfiveSpeedup` | `4.6532` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2930 `\QtwoWThreeNVMeLzFourPfiftyMS` | `21.03` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2931 `\QtwoWThreeNVMeLzFourPfiftySpeedup` | `2.001` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2932 `\QtwoWThreeNVMeLzFourPhysicalMB` | `6.2751` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2933 `\QtwoWThreeNVMeLzFourPninetyfiveMS` | `415.35` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2934 `\QtwoWThreeNVMeLzFourPninetyfiveSpeedup` | `4.6532` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2935 `\QtwoWThreeNVMeLzFourRellisPairedPfiftySpeedup` | `1.4021` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2936 `\QtwoWThreeNVMeLzFourResolveMS` | `0.9285` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2937 `\QtwoWThreeNVMeLzFourTailMS` | `11.572` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2938 `\QtwoWThreeNVMeLzFourToFirstMS` | `11.567` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2939 `\QtwoWThreeNVMeLzFourUrbanNavPairedPfiftySpeedup` | `1.1275` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2940 `\QtwoWThreeNVMeMaxRecordingMedianSpeedup` | `4.8602` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2941 `\QtwoWThreeNVMeMinRecordingMedianSpeedup` | `1.141` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2942 `\QtwoWThreeNVMeNarrowWidePairedPfiftySpeedup` | `4.8602` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2943 `\QtwoWThreeNVMeNoSlower` | `497` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2944 `\QtwoWThreeNVMeNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2945 `\QtwoWThreeNVMePairedMaxSpeedup` | `9.3327` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2946 `\QtwoWThreeNVMePairedPfiftySpeedup` | `2.2196` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2947 `\QtwoWThreeNVMePairedPninetyfiveSpeedup` | `5.186` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2948 `\QtwoWThreeNVMeParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2949 `\QtwoWThreeNVMeParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2950 `\QtwoWThreeNVMeParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2951 `\QtwoWThreeNVMeParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2952 `\QtwoWThreeNVMeParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2953 `\QtwoWThreeNVMeParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2954 `\QtwoWThreeNVMeParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2955 `\QtwoWThreeNVMeParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2956 `\QtwoWThreeNVMeParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L2957 `\QtwoWThreeNVMePfiftySpeedup` | `2.2196` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2958 `\QtwoWThreeNVMePninetyfiveSpeedup` | `5.186` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2959 `\QtwoWThreeNVMeRellisPairedPfiftySpeedup` | `1.3686` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2960 `\QtwoWThreeNVMeStockAfterResolveMS` | `10.698` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2961 `\QtwoWThreeNVMeStockCpuSeconds` | `0.019569` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2962 `\QtwoWThreeNVMeStockMaxMS` | `543.79` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2963 `\QtwoWThreeNVMeStockMaxRSSMiB` | `1289.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2964 `\QtwoWThreeNVMeStockMedianRSSMiB` | `1071` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2965 `\QtwoWThreeNVMeStockOpenMS` | `0.34283` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2966 `\QtwoWThreeNVMeStockPfiftyMS` | `22.802` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2967 `\QtwoWThreeNVMeStockPhysicalMB` | `4.9644` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2968 `\QtwoWThreeNVMeStockPninetyfiveMS` | `418.12` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2969 `\QtwoWThreeNVMeStockResolveMS` | `0.9291` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2970 `\QtwoWThreeNVMeStockTailMS` | `13.972` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2971 `\QtwoWThreeNVMeStockToFirstMS` | `11.53` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2972 `\QtwoWThreeNVMeUrbanNavPairedPfiftySpeedup` | `1.141` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2973 `\QtwoWThreeNVMeZstdNineteenAfterResolveMS` | `10.692` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2974 `\QtwoWThreeNVMeZstdNineteenCMHTPairedPfiftySpeedup` | `2.2894` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2975 `\QtwoWThreeNVMeZstdNineteenCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2976 `\QtwoWThreeNVMeZstdNineteenCpuSeconds` | `0.020511` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2977 `\QtwoWThreeNVMeZstdNineteenGeodePairedPfiftySpeedup` | `2.371` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2978 `\QtwoWThreeNVMeZstdNineteenMaxMS` | `556.54` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2979 `\QtwoWThreeNVMeZstdNineteenMaxRSSMiB` | `1289.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2980 `\QtwoWThreeNVMeZstdNineteenMaxRecordingMedianSpeedup` | `5.156` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2981 `\QtwoWThreeNVMeZstdNineteenMedianRSSMiB` | `1071` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2982 `\QtwoWThreeNVMeZstdNineteenMinRecordingMedianSpeedup` | `1.1386` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2983 `\QtwoWThreeNVMeZstdNineteenNarrowWidePairedPfiftySpeedup` | `5.156` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2984 `\QtwoWThreeNVMeZstdNineteenNoSlower` | `496` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2985 `\QtwoWThreeNVMeZstdNineteenOpenMS` | `0.3301` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2986 `\QtwoWThreeNVMeZstdNineteenPairedMaxSpeedup` | `9.2912` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2987 `\QtwoWThreeNVMeZstdNineteenPairedPfiftySpeedup` | `2.2828` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2988 `\QtwoWThreeNVMeZstdNineteenPairedPninetyfiveSpeedup` | `5.57` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2989 `\QtwoWThreeNVMeZstdNineteenPfiftyMS` | `23.479` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2990 `\QtwoWThreeNVMeZstdNineteenPfiftySpeedup` | `2.2828` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2991 `\QtwoWThreeNVMeZstdNineteenPhysicalMB` | `4.3868` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2992 `\QtwoWThreeNVMeZstdNineteenPninetyfiveMS` | `413.78` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2993 `\QtwoWThreeNVMeZstdNineteenPninetyfiveSpeedup` | `5.57` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2994 `\QtwoWThreeNVMeZstdNineteenRellisPairedPfiftySpeedup` | `1.4384` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2995 `\QtwoWThreeNVMeZstdNineteenResolveMS` | `0.93355` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2996 `\QtwoWThreeNVMeZstdNineteenTailMS` | `15.101` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2997 `\QtwoWThreeNVMeZstdNineteenToFirstMS` | `11.531` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2998 `\QtwoWThreeNVMeZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.1386` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L2999 `\QtwoWThreeNVMeZstdThreeAfterResolveMS` | `10.698` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3000 `\QtwoWThreeNVMeZstdThreeCMHTPairedPfiftySpeedup` | `2.2354` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3001 `\QtwoWThreeNVMeZstdThreeCount` | `500` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3002 `\QtwoWThreeNVMeZstdThreeCpuSeconds` | `0.019569` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3003 `\QtwoWThreeNVMeZstdThreeGeodePairedPfiftySpeedup` | `2.3083` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3004 `\QtwoWThreeNVMeZstdThreeMaxMS` | `543.79` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3005 `\QtwoWThreeNVMeZstdThreeMaxRSSMiB` | `1289.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3006 `\QtwoWThreeNVMeZstdThreeMaxRecordingMedianSpeedup` | `4.8602` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3007 `\QtwoWThreeNVMeZstdThreeMedianRSSMiB` | `1071` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3008 `\QtwoWThreeNVMeZstdThreeMinRecordingMedianSpeedup` | `1.141` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3009 `\QtwoWThreeNVMeZstdThreeNarrowWidePairedPfiftySpeedup` | `4.8602` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3010 `\QtwoWThreeNVMeZstdThreeNoSlower` | `497` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3011 `\QtwoWThreeNVMeZstdThreeOpenMS` | `0.34283` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3012 `\QtwoWThreeNVMeZstdThreePairedMaxSpeedup` | `9.3327` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3013 `\QtwoWThreeNVMeZstdThreePairedPfiftySpeedup` | `2.2196` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3014 `\QtwoWThreeNVMeZstdThreePairedPninetyfiveSpeedup` | `5.186` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3015 `\QtwoWThreeNVMeZstdThreePfiftyMS` | `22.802` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3016 `\QtwoWThreeNVMeZstdThreePfiftySpeedup` | `2.2196` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3017 `\QtwoWThreeNVMeZstdThreePhysicalMB` | `4.9644` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3018 `\QtwoWThreeNVMeZstdThreePninetyfiveMS` | `418.12` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3019 `\QtwoWThreeNVMeZstdThreePninetyfiveSpeedup` | `5.186` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3020 `\QtwoWThreeNVMeZstdThreeRellisPairedPfiftySpeedup` | `1.3686` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3021 `\QtwoWThreeNVMeZstdThreeResolveMS` | `0.9291` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3022 `\QtwoWThreeNVMeZstdThreeTailMS` | `13.972` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3023 `\QtwoWThreeNVMeZstdThreeToFirstMS` | `11.53` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3024 `\QtwoWThreeNVMeZstdThreeUrbanNavPairedPfiftySpeedup` | `1.141` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3025 `\QtwoWThreePooledBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3026 `\QtwoWThreePooledBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3027 `\QtwoWThreePooledBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3028 `\QtwoWThreePooledBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3029 `\QtwoWThreePooledBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3030 `\QtwoWThreePooledBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3031 `\QtwoWThreePooledBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3032 `\QtwoWThreePooledBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3033 `\QtwoWThreePooledBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3034 `\QtwoWThreePooledCMHTPairedPfiftySpeedup` | `1.8004` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3035 `\QtwoWThreePooledCount` | `1,000` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3036 `\QtwoWThreePooledDreamAfterResolveMS` | `4.0192` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3037 `\QtwoWThreePooledDreamCpuSeconds` | `0.025439` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3038 `\QtwoWThreePooledDreamMaxMS` | `3352.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3039 `\QtwoWThreePooledDreamMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3040 `\QtwoWThreePooledDreamMedianRSSMiB` | `1069.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3041 `\QtwoWThreePooledDreamOpenMS` | `6.4716` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3042 `\QtwoWThreePooledDreamPfiftyMS` | `90.191` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3043 `\QtwoWThreePooledDreamPhysicalMB` | `1.5606` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3044 `\QtwoWThreePooledDreamPninetyfiveMS` | `1089` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3045 `\QtwoWThreePooledDreamResolveMS` | `22.409` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3046 `\QtwoWThreePooledDreamTailMS` | `10.948` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3047 `\QtwoWThreePooledDreamToFirstMS` | `41.555` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3048 `\QtwoWThreePooledFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3049 `\QtwoWThreePooledFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3050 `\QtwoWThreePooledFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3051 `\QtwoWThreePooledFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3052 `\QtwoWThreePooledFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3053 `\QtwoWThreePooledFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3054 `\QtwoWThreePooledFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3055 `\QtwoWThreePooledFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3056 `\QtwoWThreePooledFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3057 `\QtwoWThreePooledGeodePairedPfiftySpeedup` | `2.2951` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3058 `\QtwoWThreePooledLzFourAfterResolveMS` | `45.455` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3059 `\QtwoWThreePooledLzFourCMHTPairedPfiftySpeedup` | `1.8518` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3060 `\QtwoWThreePooledLzFourCount` | `1,000` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3061 `\QtwoWThreePooledLzFourCpuSeconds` | `0.044776` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3062 `\QtwoWThreePooledLzFourGeodePairedPfiftySpeedup` | `2.157` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3063 `\QtwoWThreePooledLzFourMaxMS` | `3178.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3064 `\QtwoWThreePooledLzFourMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3065 `\QtwoWThreePooledLzFourMaxRecordingMedianSpeedup` | `3.665` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3066 `\QtwoWThreePooledLzFourMedianRSSMiB` | `1077.1` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3067 `\QtwoWThreePooledLzFourMinRecordingMedianSpeedup` | `1.1008` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3068 `\QtwoWThreePooledLzFourNarrowWidePairedPfiftySpeedup` | `3.665` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3069 `\QtwoWThreePooledLzFourNoSlower` | `927` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3070 `\QtwoWThreePooledLzFourOpenMS` | `0.75462` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3071 `\QtwoWThreePooledLzFourPairedMaxSpeedup` | `9.3191` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3072 `\QtwoWThreePooledLzFourPairedPfiftySpeedup` | `1.8934` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3073 `\QtwoWThreePooledLzFourPairedPninetyfiveSpeedup` | `4.4291` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3074 `\QtwoWThreePooledLzFourPfiftyMS` | `189.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3075 `\QtwoWThreePooledLzFourPfiftySpeedup` | `1.8934` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3076 `\QtwoWThreePooledLzFourPhysicalMB` | `6.6724` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3077 `\QtwoWThreePooledLzFourPninetyfiveMS` | `1109.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3078 `\QtwoWThreePooledLzFourPninetyfiveSpeedup` | `4.4291` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3079 `\QtwoWThreePooledLzFourRellisPairedPfiftySpeedup` | `1.3791` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3080 `\QtwoWThreePooledLzFourResolveMS` | `24.779` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3081 `\QtwoWThreePooledLzFourTailMS` | `17.529` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3082 `\QtwoWThreePooledLzFourToFirstMS` | `83.702` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3083 `\QtwoWThreePooledLzFourUrbanNavPairedPfiftySpeedup` | `1.1008` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3084 `\QtwoWThreePooledMaxRecordingMedianSpeedup` | `4.1436` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3085 `\QtwoWThreePooledMinRecordingMedianSpeedup` | `1.0872` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3086 `\QtwoWThreePooledNarrowWidePairedPfiftySpeedup` | `4.1436` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3087 `\QtwoWThreePooledNoSlower` | `907` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3088 `\QtwoWThreePooledNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3089 `\QtwoWThreePooledPairedMaxSpeedup` | `9.3327` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3090 `\QtwoWThreePooledPairedPfiftySpeedup` | `1.9911` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3091 `\QtwoWThreePooledPairedPninetyfiveSpeedup` | `4.8901` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3092 `\QtwoWThreePooledParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3093 `\QtwoWThreePooledParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3094 `\QtwoWThreePooledParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3095 `\QtwoWThreePooledParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3096 `\QtwoWThreePooledParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3097 `\QtwoWThreePooledParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3098 `\QtwoWThreePooledParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3099 `\QtwoWThreePooledParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3100 `\QtwoWThreePooledParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3101 `\QtwoWThreePooledPfiftySpeedup` | `1.9911` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3102 `\QtwoWThreePooledPninetyfiveSpeedup` | `4.8901` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3103 `\QtwoWThreePooledRellisPairedPfiftySpeedup` | `1.361` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3104 `\QtwoWThreePooledStockAfterResolveMS` | `45.817` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3105 `\QtwoWThreePooledStockCpuSeconds` | `0.047101` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3106 `\QtwoWThreePooledStockMaxMS` | `2650.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3107 `\QtwoWThreePooledStockMaxRSSMiB` | `1485.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3108 `\QtwoWThreePooledStockMedianRSSMiB` | `1076.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3109 `\QtwoWThreePooledStockOpenMS` | `0.74704` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3110 `\QtwoWThreePooledStockPfiftyMS` | `178.12` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3111 `\QtwoWThreePooledStockPhysicalMB` | `5.4927` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3112 `\QtwoWThreePooledStockPninetyfiveMS` | `1079.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3113 `\QtwoWThreePooledStockResolveMS` | `23.552` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3114 `\QtwoWThreePooledStockTailMS` | `20.07` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3115 `\QtwoWThreePooledStockToFirstMS` | `84.807` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3116 `\QtwoWThreePooledUrbanNavPairedPfiftySpeedup` | `1.0872` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3117 `\QtwoWThreePooledZstdNineteenAfterResolveMS` | `45.345` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3118 `\QtwoWThreePooledZstdNineteenCMHTPairedPfiftySpeedup` | `1.785` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3119 `\QtwoWThreePooledZstdNineteenCount` | `1,000` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3120 `\QtwoWThreePooledZstdNineteenCpuSeconds` | `0.049566` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3121 `\QtwoWThreePooledZstdNineteenGeodePairedPfiftySpeedup` | `2.2382` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3122 `\QtwoWThreePooledZstdNineteenMaxMS` | `2919.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3123 `\QtwoWThreePooledZstdNineteenMaxRSSMiB` | `1611.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3124 `\QtwoWThreePooledZstdNineteenMaxRecordingMedianSpeedup` | `3.5661` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3125 `\QtwoWThreePooledZstdNineteenMedianRSSMiB` | `1082.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3126 `\QtwoWThreePooledZstdNineteenMinRecordingMedianSpeedup` | `1.1022` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3127 `\QtwoWThreePooledZstdNineteenNarrowWidePairedPfiftySpeedup` | `3.5661` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3128 `\QtwoWThreePooledZstdNineteenNoSlower` | `899` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3129 `\QtwoWThreePooledZstdNineteenOpenMS` | `0.75836` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3130 `\QtwoWThreePooledZstdNineteenPairedMaxSpeedup` | `9.2912` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3131 `\QtwoWThreePooledZstdNineteenPairedPfiftySpeedup` | `1.7709` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3132 `\QtwoWThreePooledZstdNineteenPairedPninetyfiveSpeedup` | `5.1689` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3133 `\QtwoWThreePooledZstdNineteenPfiftyMS` | `155.45` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3134 `\QtwoWThreePooledZstdNineteenPfiftySpeedup` | `1.7709` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3135 `\QtwoWThreePooledZstdNineteenPhysicalMB` | `5.0422` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3136 `\QtwoWThreePooledZstdNineteenPninetyfiveMS` | `1024.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3137 `\QtwoWThreePooledZstdNineteenPninetyfiveSpeedup` | `5.1689` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3138 `\QtwoWThreePooledZstdNineteenRellisPairedPfiftySpeedup` | `1.3823` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3139 `\QtwoWThreePooledZstdNineteenResolveMS` | `22.469` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3140 `\QtwoWThreePooledZstdNineteenTailMS` | `21.695` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3141 `\QtwoWThreePooledZstdNineteenToFirstMS` | `69.554` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3142 `\QtwoWThreePooledZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.1022` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3143 `\QtwoWThreePooledZstdThreeAfterResolveMS` | `45.817` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3144 `\QtwoWThreePooledZstdThreeCMHTPairedPfiftySpeedup` | `1.8004` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3145 `\QtwoWThreePooledZstdThreeCount` | `1,000` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3146 `\QtwoWThreePooledZstdThreeCpuSeconds` | `0.047101` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3147 `\QtwoWThreePooledZstdThreeGeodePairedPfiftySpeedup` | `2.2951` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3148 `\QtwoWThreePooledZstdThreeMaxMS` | `2650.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3149 `\QtwoWThreePooledZstdThreeMaxRSSMiB` | `1485.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3150 `\QtwoWThreePooledZstdThreeMaxRecordingMedianSpeedup` | `4.1436` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3151 `\QtwoWThreePooledZstdThreeMedianRSSMiB` | `1076.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3152 `\QtwoWThreePooledZstdThreeMinRecordingMedianSpeedup` | `1.0872` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3153 `\QtwoWThreePooledZstdThreeNarrowWidePairedPfiftySpeedup` | `4.1436` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3154 `\QtwoWThreePooledZstdThreeNoSlower` | `907` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3155 `\QtwoWThreePooledZstdThreeOpenMS` | `0.74704` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3156 `\QtwoWThreePooledZstdThreePairedMaxSpeedup` | `9.3327` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3157 `\QtwoWThreePooledZstdThreePairedPfiftySpeedup` | `1.9911` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3158 `\QtwoWThreePooledZstdThreePairedPninetyfiveSpeedup` | `4.8901` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3159 `\QtwoWThreePooledZstdThreePfiftyMS` | `178.12` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3160 `\QtwoWThreePooledZstdThreePfiftySpeedup` | `1.9911` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3161 `\QtwoWThreePooledZstdThreePhysicalMB` | `5.4927` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3162 `\QtwoWThreePooledZstdThreePninetyfiveMS` | `1079.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3163 `\QtwoWThreePooledZstdThreePninetyfiveSpeedup` | `4.8901` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3164 `\QtwoWThreePooledZstdThreeRellisPairedPfiftySpeedup` | `1.361` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3165 `\QtwoWThreePooledZstdThreeResolveMS` | `23.552` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3166 `\QtwoWThreePooledZstdThreeTailMS` | `20.07` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3167 `\QtwoWThreePooledZstdThreeToFirstMS` | `84.807` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3168 `\QtwoWThreePooledZstdThreeUrbanNavPairedPfiftySpeedup` | `1.0872` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3169 `\QtwoWTwoHDDBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3170 `\QtwoWTwoHDDBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3171 `\QtwoWTwoHDDBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3172 `\QtwoWTwoHDDBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3173 `\QtwoWTwoHDDBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3174 `\QtwoWTwoHDDBestPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3175 `\QtwoWTwoHDDBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3176 `\QtwoWTwoHDDBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3177 `\QtwoWTwoHDDBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3178 `\QtwoWTwoHDDBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3179 `\QtwoWTwoHDDCMHTPairedPfiftySpeedup` | `0.96712` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3180 `\QtwoWTwoHDDCount` | `5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3181 `\QtwoWTwoHDDDreamAfterResolveMS` | `1015.9` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3182 `\QtwoWTwoHDDDreamCpuSeconds` | `7.0695` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3183 `\QtwoWTwoHDDDreamMaxMS` | `54535` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3184 `\QtwoWTwoHDDDreamMaxRSSMiB` | `1304.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3185 `\QtwoWTwoHDDDreamMedianRSSMiB` | `1152.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3186 `\QtwoWTwoHDDDreamOpenMS` | `13.849` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3187 `\QtwoWTwoHDDDreamPfiftyMS` | `12567` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3188 `\QtwoWTwoHDDDreamPfiftySeconds` | `12.567` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3189 `\QtwoWTwoHDDDreamPhysicalMB` | `792.28` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3190 `\QtwoWTwoHDDDreamPninetyfiveMS` | `48868` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3191 `\QtwoWTwoHDDDreamResolveMS` | `184.57` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3192 `\QtwoWTwoHDDDreamTailMS` | `11417` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3193 `\QtwoWTwoHDDDreamToFirstMS` | `1200.5` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3194 `\QtwoWTwoHDDFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3195 `\QtwoWTwoHDDFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3196 `\QtwoWTwoHDDFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3197 `\QtwoWTwoHDDFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3198 `\QtwoWTwoHDDFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3199 `\QtwoWTwoHDDFasterPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3200 `\QtwoWTwoHDDFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3201 `\QtwoWTwoHDDFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3202 `\QtwoWTwoHDDFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3203 `\QtwoWTwoHDDFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3204 `\QtwoWTwoHDDGeodePairedPfiftySpeedup` | `1.5275` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3205 `\QtwoWTwoHDDLzFourAfterResolveMS` | `168.24` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3206 `\QtwoWTwoHDDLzFourCMHTPairedPfiftySpeedup` | `1.6469` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3207 `\QtwoWTwoHDDLzFourCount` | `5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3208 `\QtwoWTwoHDDLzFourCpuSeconds` | `6.8067` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3209 `\QtwoWTwoHDDLzFourGeodePairedPfiftySpeedup` | `1.2791` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3210 `\QtwoWTwoHDDLzFourMaxMS` | `101760` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3211 `\QtwoWTwoHDDLzFourMaxRSSMiB` | `1165.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3212 `\QtwoWTwoHDDLzFourMaxRecordingMedianSpeedup` | `3.8837` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3213 `\QtwoWTwoHDDLzFourMedianRSSMiB` | `1087.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3214 `\QtwoWTwoHDDLzFourMinRecordingMedianSpeedup` | `1.2791` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3215 `\QtwoWTwoHDDLzFourNarrowWidePairedPfiftySpeedup` | `1.6155` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3216 `\QtwoWTwoHDDLzFourNoSlower` | `5` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3217 `\QtwoWTwoHDDLzFourOpenMS` | `33.165` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3218 `\QtwoWTwoHDDLzFourPairedMaxSpeedup` | `3.8837` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3219 `\QtwoWTwoHDDLzFourPairedPfiftySpeedup` | `1.6155` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3220 `\QtwoWTwoHDDLzFourPairedPninetyfiveSpeedup` | `3.4363` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3221 `\QtwoWTwoHDDLzFourPfiftyMS` | `16074` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3222 `\QtwoWTwoHDDLzFourPfiftySeconds` | `16.074` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3223 `\QtwoWTwoHDDLzFourPfiftySpeedup` | `1.6155` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3224 `\QtwoWTwoHDDLzFourPhysicalMB` | `1532.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3225 `\QtwoWTwoHDDLzFourPninetyfiveMS` | `97065` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3226 `\QtwoWTwoHDDLzFourPninetyfiveSpeedup` | `3.4363` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3227 `\QtwoWTwoHDDLzFourRellisPairedPfiftySpeedup` | `1.4354` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3228 `\QtwoWTwoHDDLzFourResolveMS` | `223.55` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3229 `\QtwoWTwoHDDLzFourTailMS` | `15762` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3230 `\QtwoWTwoHDDLzFourToFirstMS` | `363.24` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3231 `\QtwoWTwoHDDLzFourUrbanNavPairedPfiftySpeedup` | `3.8837` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3232 `\QtwoWTwoHDDMaxRecordingMedianSpeedup` | `2.1653` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3233 `\QtwoWTwoHDDMinRecordingMedianSpeedup` | `0.96712` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3234 `\QtwoWTwoHDDNarrowWidePairedPfiftySpeedup` | `1.9123` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3235 `\QtwoWTwoHDDNoSlower` | `4` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3236 `\QtwoWTwoHDDNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3237 `\QtwoWTwoHDDPairedMaxSpeedup` | `2.1653` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3238 `\QtwoWTwoHDDPairedPfiftySpeedup` | `1.5275` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3239 `\QtwoWTwoHDDPairedPninetyfiveSpeedup` | `2.1147` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3240 `\QtwoWTwoHDDParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3241 `\QtwoWTwoHDDParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3242 `\QtwoWTwoHDDParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3243 `\QtwoWTwoHDDParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3244 `\QtwoWTwoHDDParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3245 `\QtwoWTwoHDDParallelPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3246 `\QtwoWTwoHDDParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3247 `\QtwoWTwoHDDParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3248 `\QtwoWTwoHDDParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3249 `\QtwoWTwoHDDParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3250 `\QtwoWTwoHDDPfiftySpeedup` | `1.5275` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3251 `\QtwoWTwoHDDPninetyfiveSpeedup` | `2.1147` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3252 `\QtwoWTwoHDDRellisPairedPfiftySpeedup` | `1.4984` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3253 `\QtwoWTwoHDDStockAfterResolveMS` | `152.97` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3254 `\QtwoWTwoHDDStockCpuSeconds` | `7.7428` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3255 `\QtwoWTwoHDDStockMaxMS` | `81717` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3256 `\QtwoWTwoHDDStockMaxRSSMiB` | `1222.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3257 `\QtwoWTwoHDDStockMedianRSSMiB` | `1090` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3258 `\QtwoWTwoHDDStockOpenMS` | `28.569` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3259 `\QtwoWTwoHDDStockPfiftyMS` | `19196` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3260 `\QtwoWTwoHDDStockPfiftySeconds` | `19.196` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3261 `\QtwoWTwoHDDStockPhysicalMB` | `1189.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3262 `\QtwoWTwoHDDStockPninetyfiveMS` | `76721` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3263 `\QtwoWTwoHDDStockResolveMS` | `184.36` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3264 `\QtwoWTwoHDDStockTailMS` | `18910` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3265 `\QtwoWTwoHDDStockToFirstMS` | `355.84` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3266 `\QtwoWTwoHDDUrbanNavPairedPfiftySpeedup` | `2.1653` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3267 `\QtwoWTwoHDDZstdNineteenAfterResolveMS` | `145.64` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3268 `\QtwoWTwoHDDZstdNineteenCMHTPairedPfiftySpeedup` | `0.86427` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3269 `\QtwoWTwoHDDZstdNineteenCount` | `5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3270 `\QtwoWTwoHDDZstdNineteenCpuSeconds` | `6.3192` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3271 `\QtwoWTwoHDDZstdNineteenGeodePairedPfiftySpeedup` | `1.049` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3272 `\QtwoWTwoHDDZstdNineteenMaxMS` | `79121` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3273 `\QtwoWTwoHDDZstdNineteenMaxRSSMiB` | `1140.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3274 `\QtwoWTwoHDDZstdNineteenMaxRecordingMedianSpeedup` | `2.0179` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3275 `\QtwoWTwoHDDZstdNineteenMedianRSSMiB` | `1119.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3276 `\QtwoWTwoHDDZstdNineteenMinRecordingMedianSpeedup` | `0.86427` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3277 `\QtwoWTwoHDDZstdNineteenNarrowWidePairedPfiftySpeedup` | `1.3364` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3278 `\QtwoWTwoHDDZstdNineteenNoSlower` | `4` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3279 `\QtwoWTwoHDDZstdNineteenOpenMS` | `18.304` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3280 `\QtwoWTwoHDDZstdNineteenPairedMaxSpeedup` | `2.0179` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3281 `\QtwoWTwoHDDZstdNineteenPairedPfiftySpeedup` | `1.3364` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3282 `\QtwoWTwoHDDZstdNineteenPairedPninetyfiveSpeedup` | `1.9045` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3283 `\QtwoWTwoHDDZstdNineteenPfiftyMS` | `13183` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3284 `\QtwoWTwoHDDZstdNineteenPfiftySeconds` | `13.183` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3285 `\QtwoWTwoHDDZstdNineteenPfiftySpeedup` | `1.3364` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3286 `\QtwoWTwoHDDZstdNineteenPhysicalMB` | `985.64` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3287 `\QtwoWTwoHDDZstdNineteenPninetyfiveMS` | `73871` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3288 `\QtwoWTwoHDDZstdNineteenPninetyfiveSpeedup` | `1.9045` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3289 `\QtwoWTwoHDDZstdNineteenRellisPairedPfiftySpeedup` | `1.4508` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3290 `\QtwoWTwoHDDZstdNineteenResolveMS` | `175` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3291 `\QtwoWTwoHDDZstdNineteenTailMS` | `12965` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3292 `\QtwoWTwoHDDZstdNineteenToFirstMS` | `320.65` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3293 `\QtwoWTwoHDDZstdNineteenUrbanNavPairedPfiftySpeedup` | `2.0179` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3294 `\QtwoWTwoHDDZstdThreeAfterResolveMS` | `152.97` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3295 `\QtwoWTwoHDDZstdThreeCMHTPairedPfiftySpeedup` | `0.96712` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3296 `\QtwoWTwoHDDZstdThreeCount` | `5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3297 `\QtwoWTwoHDDZstdThreeCpuSeconds` | `7.7428` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3298 `\QtwoWTwoHDDZstdThreeGeodePairedPfiftySpeedup` | `1.5275` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3299 `\QtwoWTwoHDDZstdThreeMaxMS` | `81717` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3300 `\QtwoWTwoHDDZstdThreeMaxRSSMiB` | `1222.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3301 `\QtwoWTwoHDDZstdThreeMaxRecordingMedianSpeedup` | `2.1653` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3302 `\QtwoWTwoHDDZstdThreeMedianRSSMiB` | `1090` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3303 `\QtwoWTwoHDDZstdThreeMinRecordingMedianSpeedup` | `0.96712` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3304 `\QtwoWTwoHDDZstdThreeNarrowWidePairedPfiftySpeedup` | `1.9123` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3305 `\QtwoWTwoHDDZstdThreeNoSlower` | `4` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3306 `\QtwoWTwoHDDZstdThreeOpenMS` | `28.569` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3307 `\QtwoWTwoHDDZstdThreePairedMaxSpeedup` | `2.1653` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3308 `\QtwoWTwoHDDZstdThreePairedPfiftySpeedup` | `1.5275` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3309 `\QtwoWTwoHDDZstdThreePairedPninetyfiveSpeedup` | `2.1147` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3310 `\QtwoWTwoHDDZstdThreePfiftyMS` | `19196` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3311 `\QtwoWTwoHDDZstdThreePfiftySeconds` | `19.196` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3312 `\QtwoWTwoHDDZstdThreePfiftySpeedup` | `1.5275` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3313 `\QtwoWTwoHDDZstdThreePhysicalMB` | `1189.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3314 `\QtwoWTwoHDDZstdThreePninetyfiveMS` | `76721` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3315 `\QtwoWTwoHDDZstdThreePninetyfiveSpeedup` | `2.1147` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3316 `\QtwoWTwoHDDZstdThreeRellisPairedPfiftySpeedup` | `1.4984` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3317 `\QtwoWTwoHDDZstdThreeResolveMS` | `184.36` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3318 `\QtwoWTwoHDDZstdThreeTailMS` | `18910` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3319 `\QtwoWTwoHDDZstdThreeToFirstMS` | `355.84` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3320 `\QtwoWTwoHDDZstdThreeUrbanNavPairedPfiftySpeedup` | `2.1653` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3321 `\QtwoWTwoNVMeBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3322 `\QtwoWTwoNVMeBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3323 `\QtwoWTwoNVMeBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3324 `\QtwoWTwoNVMeBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3325 `\QtwoWTwoNVMeBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3326 `\QtwoWTwoNVMeBestPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3327 `\QtwoWTwoNVMeBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3328 `\QtwoWTwoNVMeBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3329 `\QtwoWTwoNVMeBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3330 `\QtwoWTwoNVMeBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3331 `\QtwoWTwoNVMeCMHTPairedPfiftySpeedup` | `3.6632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3332 `\QtwoWTwoNVMeCount` | `5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3333 `\QtwoWTwoNVMeDreamAfterResolveMS` | `320.62` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3334 `\QtwoWTwoNVMeDreamCpuSeconds` | `6.1853` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3335 `\QtwoWTwoNVMeDreamMaxMS` | `8651.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3336 `\QtwoWTwoNVMeDreamMaxRSSMiB` | `1361.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3337 `\QtwoWTwoNVMeDreamMedianRSSMiB` | `1160.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3338 `\QtwoWTwoNVMeDreamOpenMS` | `2.0526` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3339 `\QtwoWTwoNVMeDreamPfiftyMS` | `1702.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3340 `\QtwoWTwoNVMeDreamPfiftySeconds` | `1.7023` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3341 `\QtwoWTwoNVMeDreamPhysicalMB` | `792.27` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3342 `\QtwoWTwoNVMeDreamPninetyfiveMS` | `8041.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3343 `\QtwoWTwoNVMeDreamResolveMS` | `38.414` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3344 `\QtwoWTwoNVMeDreamTailMS` | `1531` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3345 `\QtwoWTwoNVMeDreamToFirstMS` | `369.52` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3346 `\QtwoWTwoNVMeFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3347 `\QtwoWTwoNVMeFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3348 `\QtwoWTwoNVMeFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3349 `\QtwoWTwoNVMeFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3350 `\QtwoWTwoNVMeFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3351 `\QtwoWTwoNVMeFasterPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3352 `\QtwoWTwoNVMeFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3353 `\QtwoWTwoNVMeFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3354 `\QtwoWTwoNVMeFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3355 `\QtwoWTwoNVMeFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3356 `\QtwoWTwoNVMeGeodePairedPfiftySpeedup` | `2.595` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3357 `\QtwoWTwoNVMeLzFourAfterResolveMS` | `42.648` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3358 `\QtwoWTwoNVMeLzFourCMHTPairedPfiftySpeedup` | `2.9838` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3359 `\QtwoWTwoNVMeLzFourCount` | `5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3360 `\QtwoWTwoNVMeLzFourCpuSeconds` | `3.1654` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3361 `\QtwoWTwoNVMeLzFourGeodePairedPfiftySpeedup` | `2.0662` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3362 `\QtwoWTwoNVMeLzFourMaxMS` | `14304` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3363 `\QtwoWTwoNVMeLzFourMaxRSSMiB` | `1162.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3364 `\QtwoWTwoNVMeLzFourMaxRecordingMedianSpeedup` | `2.9838` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3365 `\QtwoWTwoNVMeLzFourMedianRSSMiB` | `1091.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3366 `\QtwoWTwoNVMeLzFourMinRecordingMedianSpeedup` | `1.3114` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3367 `\QtwoWTwoNVMeLzFourNarrowWidePairedPfiftySpeedup` | `1.3114` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3368 `\QtwoWTwoNVMeLzFourNoSlower` | `5` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3369 `\QtwoWTwoNVMeLzFourOpenMS` | `0.31449` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3370 `\QtwoWTwoNVMeLzFourPairedMaxSpeedup` | `2.9838` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3371 `\QtwoWTwoNVMeLzFourPairedPfiftySpeedup` | `2.0662` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3372 `\QtwoWTwoNVMeLzFourPairedPninetyfiveSpeedup` | `2.8978` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3373 `\QtwoWTwoNVMeLzFourPfiftyMS` | `3517.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3374 `\QtwoWTwoNVMeLzFourPfiftySeconds` | `3.5174` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3375 `\QtwoWTwoNVMeLzFourPfiftySpeedup` | `2.0662` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3376 `\QtwoWTwoNVMeLzFourPhysicalMB` | `1532.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3377 `\QtwoWTwoNVMeLzFourPninetyfiveMS` | `13909` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3378 `\QtwoWTwoNVMeLzFourPninetyfiveSpeedup` | `2.8978` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3379 `\QtwoWTwoNVMeLzFourRellisPairedPfiftySpeedup` | `2.5536` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3380 `\QtwoWTwoNVMeLzFourResolveMS` | `33.85` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3381 `\QtwoWTwoNVMeLzFourTailMS` | `3493` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3382 `\QtwoWTwoNVMeLzFourToFirstMS` | `57.154` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3383 `\QtwoWTwoNVMeLzFourUrbanNavPairedPfiftySpeedup` | `1.425` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3384 `\QtwoWTwoNVMeMaxRecordingMedianSpeedup` | `3.6632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3385 `\QtwoWTwoNVMeMinRecordingMedianSpeedup` | `1.5578` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3386 `\QtwoWTwoNVMeNarrowWidePairedPfiftySpeedup` | `1.5578` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3387 `\QtwoWTwoNVMeNoSlower` | `5` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3388 `\QtwoWTwoNVMeNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3389 `\QtwoWTwoNVMePairedMaxSpeedup` | `3.6632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3390 `\QtwoWTwoNVMePairedPfiftySpeedup` | `2.595` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3391 `\QtwoWTwoNVMePairedPninetyfiveSpeedup` | `3.6014` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3392 `\QtwoWTwoNVMeParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3393 `\QtwoWTwoNVMeParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3394 `\QtwoWTwoNVMeParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3395 `\QtwoWTwoNVMeParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3396 `\QtwoWTwoNVMeParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3397 `\QtwoWTwoNVMeParallelPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3398 `\QtwoWTwoNVMeParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3399 `\QtwoWTwoNVMeParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3400 `\QtwoWTwoNVMeParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3401 `\QtwoWTwoNVMeParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3402 `\QtwoWTwoNVMePfiftySpeedup` | `2.595` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3403 `\QtwoWTwoNVMePninetyfiveSpeedup` | `3.6014` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3404 `\QtwoWTwoNVMeRellisPairedPfiftySpeedup` | `3.3545` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3405 `\QtwoWTwoNVMeStockAfterResolveMS` | `29.338` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3406 `\QtwoWTwoNVMeStockCpuSeconds` | `4.1176` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3407 `\QtwoWTwoNVMeStockMaxMS` | `18790` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3408 `\QtwoWTwoNVMeStockMaxRSSMiB` | `1152.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3409 `\QtwoWTwoNVMeStockMedianRSSMiB` | `1053.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3410 `\QtwoWTwoNVMeStockOpenMS` | `0.33637` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3411 `\QtwoWTwoNVMeStockPfiftyMS` | `4417.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3412 `\QtwoWTwoNVMeStockPfiftySeconds` | `4.4176` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3413 `\QtwoWTwoNVMeStockPhysicalMB` | `1189.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3414 `\QtwoWTwoNVMeStockPninetyfiveMS` | `18094` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3415 `\QtwoWTwoNVMeStockResolveMS` | `32.684` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3416 `\QtwoWTwoNVMeStockTailMS` | `4393` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3417 `\QtwoWTwoNVMeStockToFirstMS` | `55.982` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3418 `\QtwoWTwoNVMeUrbanNavPairedPfiftySpeedup` | `1.7695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3419 `\QtwoWTwoNVMeZstdNineteenAfterResolveMS` | `30.219` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3420 `\QtwoWTwoNVMeZstdNineteenCMHTPairedPfiftySpeedup` | `3.8601` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3421 `\QtwoWTwoNVMeZstdNineteenCount` | `5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3422 `\QtwoWTwoNVMeZstdNineteenCpuSeconds` | `4.4438` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3423 `\QtwoWTwoNVMeZstdNineteenGeodePairedPfiftySpeedup` | `2.7848` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3424 `\QtwoWTwoNVMeZstdNineteenMaxMS` | `21719` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3425 `\QtwoWTwoNVMeZstdNineteenMaxRSSMiB` | `1185` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3426 `\QtwoWTwoNVMeZstdNineteenMaxRecordingMedianSpeedup` | `3.8773` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3427 `\QtwoWTwoNVMeZstdNineteenMedianRSSMiB` | `1069.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3428 `\QtwoWTwoNVMeZstdNineteenMinRecordingMedianSpeedup` | `1.8179` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3429 `\QtwoWTwoNVMeZstdNineteenNarrowWidePairedPfiftySpeedup` | `1.8179` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3430 `\QtwoWTwoNVMeZstdNineteenNoSlower` | `5` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3431 `\QtwoWTwoNVMeZstdNineteenOpenMS` | `0.29592` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3432 `\QtwoWTwoNVMeZstdNineteenPairedMaxSpeedup` | `3.8773` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3433 `\QtwoWTwoNVMeZstdNineteenPairedPfiftySpeedup` | `2.7848` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3434 `\QtwoWTwoNVMeZstdNineteenPairedPninetyfiveSpeedup` | `3.8738` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3435 `\QtwoWTwoNVMeZstdNineteenPfiftyMS` | `4740.7` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3436 `\QtwoWTwoNVMeZstdNineteenPfiftySeconds` | `4.7407` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3437 `\QtwoWTwoNVMeZstdNineteenPfiftySpeedup` | `2.7848` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3438 `\QtwoWTwoNVMeZstdNineteenPhysicalMB` | `985.62` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3439 `\QtwoWTwoNVMeZstdNineteenPninetyfiveMS` | `20817` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3440 `\QtwoWTwoNVMeZstdNineteenPninetyfiveSpeedup` | `3.8738` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3441 `\QtwoWTwoNVMeZstdNineteenRellisPairedPfiftySpeedup` | `3.8773` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3442 `\QtwoWTwoNVMeZstdNineteenResolveMS` | `33.133` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3443 `\QtwoWTwoNVMeZstdNineteenTailMS` | `4715.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3444 `\QtwoWTwoNVMeZstdNineteenToFirstMS` | `57.124` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3445 `\QtwoWTwoNVMeZstdNineteenUrbanNavPairedPfiftySpeedup` | `1.9891` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3446 `\QtwoWTwoNVMeZstdThreeAfterResolveMS` | `29.338` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3447 `\QtwoWTwoNVMeZstdThreeCMHTPairedPfiftySpeedup` | `3.6632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3448 `\QtwoWTwoNVMeZstdThreeCount` | `5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3449 `\QtwoWTwoNVMeZstdThreeCpuSeconds` | `4.1176` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3450 `\QtwoWTwoNVMeZstdThreeGeodePairedPfiftySpeedup` | `2.595` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3451 `\QtwoWTwoNVMeZstdThreeMaxMS` | `18790` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3452 `\QtwoWTwoNVMeZstdThreeMaxRSSMiB` | `1152.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3453 `\QtwoWTwoNVMeZstdThreeMaxRecordingMedianSpeedup` | `3.6632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3454 `\QtwoWTwoNVMeZstdThreeMedianRSSMiB` | `1053.8` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3455 `\QtwoWTwoNVMeZstdThreeMinRecordingMedianSpeedup` | `1.5578` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3456 `\QtwoWTwoNVMeZstdThreeNarrowWidePairedPfiftySpeedup` | `1.5578` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3457 `\QtwoWTwoNVMeZstdThreeNoSlower` | `5` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3458 `\QtwoWTwoNVMeZstdThreeOpenMS` | `0.33637` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3459 `\QtwoWTwoNVMeZstdThreePairedMaxSpeedup` | `3.6632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3460 `\QtwoWTwoNVMeZstdThreePairedPfiftySpeedup` | `2.595` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3461 `\QtwoWTwoNVMeZstdThreePairedPninetyfiveSpeedup` | `3.6014` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3462 `\QtwoWTwoNVMeZstdThreePfiftyMS` | `4417.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3463 `\QtwoWTwoNVMeZstdThreePfiftySeconds` | `4.4176` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3464 `\QtwoWTwoNVMeZstdThreePfiftySpeedup` | `2.595` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3465 `\QtwoWTwoNVMeZstdThreePhysicalMB` | `1189.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3466 `\QtwoWTwoNVMeZstdThreePninetyfiveMS` | `18094` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3467 `\QtwoWTwoNVMeZstdThreePninetyfiveSpeedup` | `3.6014` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3468 `\QtwoWTwoNVMeZstdThreeRellisPairedPfiftySpeedup` | `3.3545` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3469 `\QtwoWTwoNVMeZstdThreeResolveMS` | `32.684` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3470 `\QtwoWTwoNVMeZstdThreeTailMS` | `4393` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3471 `\QtwoWTwoNVMeZstdThreeToFirstMS` | `55.982` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3472 `\QtwoWTwoNVMeZstdThreeUrbanNavPairedPfiftySpeedup` | `1.7695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3473 `\QtwoWTwoPooledBestMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3474 `\QtwoWTwoPooledBestMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3475 `\QtwoWTwoPooledBestMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3476 `\QtwoWTwoPooledBestOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3477 `\QtwoWTwoPooledBestPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3478 `\QtwoWTwoPooledBestPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3479 `\QtwoWTwoPooledBestPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3480 `\QtwoWTwoPooledBestPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3481 `\QtwoWTwoPooledBestTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3482 `\QtwoWTwoPooledBestToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3483 `\QtwoWTwoPooledCMHTPairedPfiftySpeedup` | `2.3152` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3484 `\QtwoWTwoPooledCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3485 `\QtwoWTwoPooledDreamAfterResolveMS` | `781.95` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3486 `\QtwoWTwoPooledDreamCpuSeconds` | `6.6274` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3487 `\QtwoWTwoPooledDreamMaxMS` | `54535` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3488 `\QtwoWTwoPooledDreamMaxRSSMiB` | `1361.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3489 `\QtwoWTwoPooledDreamMedianRSSMiB` | `1156.5` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3490 `\QtwoWTwoPooledDreamOpenMS` | `8.1404` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3491 `\QtwoWTwoPooledDreamPfiftyMS` | `6676.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3492 `\QtwoWTwoPooledDreamPfiftySeconds` | `6.6766` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3493 `\QtwoWTwoPooledDreamPhysicalMB` | `792.27` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3494 `\QtwoWTwoPooledDreamPninetyfiveMS` | `41785` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3495 `\QtwoWTwoPooledDreamResolveMS` | `50.609` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3496 `\QtwoWTwoPooledDreamTailMS` | `5761.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3497 `\QtwoWTwoPooledDreamToFirstMS` | `812.17` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3498 `\QtwoWTwoPooledFasterMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3499 `\QtwoWTwoPooledFasterMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3500 `\QtwoWTwoPooledFasterMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3501 `\QtwoWTwoPooledFasterOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3502 `\QtwoWTwoPooledFasterPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3503 `\QtwoWTwoPooledFasterPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3504 `\QtwoWTwoPooledFasterPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3505 `\QtwoWTwoPooledFasterPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3506 `\QtwoWTwoPooledFasterTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3507 `\QtwoWTwoPooledFasterToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3508 `\QtwoWTwoPooledGeodePairedPfiftySpeedup` | `2.0613` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3509 `\QtwoWTwoPooledLzFourAfterResolveMS` | `78.794` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3510 `\QtwoWTwoPooledLzFourCMHTPairedPfiftySpeedup` | `2.3153` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3511 `\QtwoWTwoPooledLzFourCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3512 `\QtwoWTwoPooledLzFourCpuSeconds` | `5.5546` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3513 `\QtwoWTwoPooledLzFourGeodePairedPfiftySpeedup` | `1.6727` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3514 `\QtwoWTwoPooledLzFourMaxMS` | `101760` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3515 `\QtwoWTwoPooledLzFourMaxRSSMiB` | `1165.2` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3516 `\QtwoWTwoPooledLzFourMaxRecordingMedianSpeedup` | `2.6543` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3517 `\QtwoWTwoPooledLzFourMedianRSSMiB` | `1089.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3518 `\QtwoWTwoPooledLzFourMinRecordingMedianSpeedup` | `1.4634` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3519 `\QtwoWTwoPooledLzFourNarrowWidePairedPfiftySpeedup` | `1.4634` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3520 `\QtwoWTwoPooledLzFourNoSlower` | `10` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3521 `\QtwoWTwoPooledLzFourOpenMS` | `13.649` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3522 `\QtwoWTwoPooledLzFourPairedMaxSpeedup` | `3.8837` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3523 `\QtwoWTwoPooledLzFourPairedPfiftySpeedup` | `1.6312` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3524 `\QtwoWTwoPooledLzFourPairedPninetyfiveSpeedup` | `3.4787` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3525 `\QtwoWTwoPooledLzFourPfiftyMS` | `12115` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3526 `\QtwoWTwoPooledLzFourPfiftySeconds` | `12.115` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3527 `\QtwoWTwoPooledLzFourPfiftySpeedup` | `1.6312` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3528 `\QtwoWTwoPooledLzFourPhysicalMB` | `1532.6` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3529 `\QtwoWTwoPooledLzFourPninetyfiveMS` | `91195` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3530 `\QtwoWTwoPooledLzFourPninetyfiveSpeedup` | `3.4787` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3531 `\QtwoWTwoPooledLzFourRellisPairedPfiftySpeedup` | `1.9945` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3532 `\QtwoWTwoPooledLzFourResolveMS` | `37.385` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3533 `\QtwoWTwoPooledLzFourTailMS` | `11928` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3534 `\QtwoWTwoPooledLzFourToFirstMS` | `175.36` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3535 `\QtwoWTwoPooledLzFourUrbanNavPairedPfiftySpeedup` | `2.6543` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3536 `\QtwoWTwoPooledMaxRecordingMedianSpeedup` | `2.4265` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3537 `\QtwoWTwoPooledMinRecordingMedianSpeedup` | `1.735` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3538 `\QtwoWTwoPooledNarrowWidePairedPfiftySpeedup` | `1.735` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3539 `\QtwoWTwoPooledNoSlower` | `9` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3540 `\QtwoWTwoPooledNoSlowerParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3541 `\QtwoWTwoPooledPairedMaxSpeedup` | `3.6632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3542 `\QtwoWTwoPooledPairedPfiftySpeedup` | `1.8409` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3543 `\QtwoWTwoPooledPairedPninetyfiveSpeedup` | `3.5243` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3544 `\QtwoWTwoPooledParallelMaxMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3545 `\QtwoWTwoPooledParallelMaxRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3546 `\QtwoWTwoPooledParallelMedianRSSMiB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3547 `\QtwoWTwoPooledParallelOpenMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3548 `\QtwoWTwoPooledParallelPfiftyMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3549 `\QtwoWTwoPooledParallelPfiftySeconds` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3550 `\QtwoWTwoPooledParallelPhysicalMB` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3551 `\QtwoWTwoPooledParallelPninetyfiveMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3552 `\QtwoWTwoPooledParallelTailMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3553 `\QtwoWTwoPooledParallelToFirstMS` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3554 `\QtwoWTwoPooledPfiftySpeedup` | `1.8409` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3555 `\QtwoWTwoPooledPninetyfiveSpeedup` | `3.5243` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3556 `\QtwoWTwoPooledRellisPairedPfiftySpeedup` | `2.4265` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3557 `\QtwoWTwoPooledStockAfterResolveMS` | `75.911` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3558 `\QtwoWTwoPooledStockCpuSeconds` | `5.9916` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3559 `\QtwoWTwoPooledStockMaxMS` | `81717` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3560 `\QtwoWTwoPooledStockMaxRSSMiB` | `1222.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3561 `\QtwoWTwoPooledStockMedianRSSMiB` | `1071.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3562 `\QtwoWTwoPooledStockOpenMS` | `0.6227` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3563 `\QtwoWTwoPooledStockPfiftyMS` | `13513` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3564 `\QtwoWTwoPooledStockPfiftySeconds` | `13.513` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3565 `\QtwoWTwoPooledStockPhysicalMB` | `1189.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3566 `\QtwoWTwoPooledStockPninetyfiveMS` | `70476` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3567 `\QtwoWTwoPooledStockResolveMS` | `34.678` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3568 `\QtwoWTwoPooledStockTailMS` | `13277` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3569 `\QtwoWTwoPooledStockToFirstMS` | `138.24` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3570 `\QtwoWTwoPooledUrbanNavPairedPfiftySpeedup` | `1.9674` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3571 `\QtwoWTwoPooledZstdNineteenAfterResolveMS` | `61.042` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3572 `\QtwoWTwoPooledZstdNineteenCMHTPairedPfiftySpeedup` | `2.3622` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3573 `\QtwoWTwoPooledZstdNineteenCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3574 `\QtwoWTwoPooledZstdNineteenCpuSeconds` | `5.3815` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3575 `\QtwoWTwoPooledZstdNineteenGeodePairedPfiftySpeedup` | `1.9169` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3576 `\QtwoWTwoPooledZstdNineteenMaxMS` | `79121` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3577 `\QtwoWTwoPooledZstdNineteenMaxRSSMiB` | `1185` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3578 `\QtwoWTwoPooledZstdNineteenMaxRecordingMedianSpeedup` | `2.6641` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3579 `\QtwoWTwoPooledZstdNineteenMedianRSSMiB` | `1116.3` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3580 `\QtwoWTwoPooledZstdNineteenMinRecordingMedianSpeedup` | `1.5772` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3581 `\QtwoWTwoPooledZstdNineteenNarrowWidePairedPfiftySpeedup` | `1.5772` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3582 `\QtwoWTwoPooledZstdNineteenNoSlower` | `9` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3583 `\QtwoWTwoPooledZstdNineteenOpenMS` | `5.3252` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3584 `\QtwoWTwoPooledZstdNineteenPairedMaxSpeedup` | `3.8773` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3585 `\QtwoWTwoPooledZstdNineteenPairedPfiftySpeedup` | `1.9035` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3586 `\QtwoWTwoPooledZstdNineteenPairedPninetyfiveSpeedup` | `3.8695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3587 `\QtwoWTwoPooledZstdNineteenPfiftyMS` | `10686` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3588 `\QtwoWTwoPooledZstdNineteenPfiftySeconds` | `10.686` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3589 `\QtwoWTwoPooledZstdNineteenPfiftySpeedup` | `1.9035` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3590 `\QtwoWTwoPooledZstdNineteenPhysicalMB` | `985.63` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3591 `\QtwoWTwoPooledZstdNineteenPninetyfiveMS` | `67309` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3592 `\QtwoWTwoPooledZstdNineteenPninetyfiveSpeedup` | `3.8695` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3593 `\QtwoWTwoPooledZstdNineteenRellisPairedPfiftySpeedup` | `2.6641` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3594 `\QtwoWTwoPooledZstdNineteenResolveMS` | `37.426` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3595 `\QtwoWTwoPooledZstdNineteenTailMS` | `10376` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3596 `\QtwoWTwoPooledZstdNineteenToFirstMS` | `147.17` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3597 `\QtwoWTwoPooledZstdNineteenUrbanNavPairedPfiftySpeedup` | `2.0035` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3598 `\QtwoWTwoPooledZstdThreeAfterResolveMS` | `75.911` | value ← measurements.json q2.selective readers, median(t_first − t_resolve) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3599 `\QtwoWTwoPooledZstdThreeCMHTPairedPfiftySpeedup` | `2.3152` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3600 `\QtwoWTwoPooledZstdThreeCount` | `10` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3601 `\QtwoWTwoPooledZstdThreeCpuSeconds` | `5.9916` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3602 `\QtwoWTwoPooledZstdThreeGeodePairedPfiftySpeedup` | `2.0613` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3603 `\QtwoWTwoPooledZstdThreeMaxMS` | `81717` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3604 `\QtwoWTwoPooledZstdThreeMaxRSSMiB` | `1222.4` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3605 `\QtwoWTwoPooledZstdThreeMaxRecordingMedianSpeedup` | `2.4265` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3606 `\QtwoWTwoPooledZstdThreeMedianRSSMiB` | `1071.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3607 `\QtwoWTwoPooledZstdThreeMinRecordingMedianSpeedup` | `1.735` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3608 `\QtwoWTwoPooledZstdThreeNarrowWidePairedPfiftySpeedup` | `1.735` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3609 `\QtwoWTwoPooledZstdThreeNoSlower` | `9` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3610 `\QtwoWTwoPooledZstdThreeOpenMS` | `0.6227` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3611 `\QtwoWTwoPooledZstdThreePairedMaxSpeedup` | `3.6632` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3612 `\QtwoWTwoPooledZstdThreePairedPfiftySpeedup` | `1.8409` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3613 `\QtwoWTwoPooledZstdThreePairedPninetyfiveSpeedup` | `3.5243` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3614 `\QtwoWTwoPooledZstdThreePfiftyMS` | `13513` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3615 `\QtwoWTwoPooledZstdThreePfiftySeconds` | `13.513` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3616 `\QtwoWTwoPooledZstdThreePfiftySpeedup` | `1.8409` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3617 `\QtwoWTwoPooledZstdThreePhysicalMB` | `1189.9` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3618 `\QtwoWTwoPooledZstdThreePninetyfiveMS` | `70476` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3619 `\QtwoWTwoPooledZstdThreePninetyfiveSpeedup` | `3.5243` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3620 `\QtwoWTwoPooledZstdThreeRellisPairedPfiftySpeedup` | `2.4265` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3621 `\QtwoWTwoPooledZstdThreeResolveMS` | `34.678` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3622 `\QtwoWTwoPooledZstdThreeTailMS` | `13277` | value ← Reader | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3623 `\QtwoWTwoPooledZstdThreeToFirstMS` | `138.24` | value ← measurements.json q2.selective readers, median(t_first − t_open) × 1000 | timed | read_values.times → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3624 `\QtwoWTwoPooledZstdThreeUrbanNavPairedPfiftySpeedup` | `1.9674` | value ← Paired | timed | read_values.selective → q2.add | `make check-paper` |
| fig/raw/data/q2-values.tex L3625 `\QtwoWholeCMHTHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3626 `\QtwoWholeCMHTHDDDream` | `4.4777` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3627 `\QtwoWholeCMHTHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3628 `\QtwoWholeCMHTHDDLzFour` | `2.733` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3629 `\QtwoWholeCMHTHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3630 `\QtwoWholeCMHTHDDStock` | `4.5811` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3631 `\QtwoWholeCMHTHDDZstdNineteen` | `5.5925` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3632 `\QtwoWholeCMHTHDDZstdThree` | `4.5811` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3633 `\QtwoWholeCMHTNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3634 `\QtwoWholeCMHTNVMeDream` | `50.091` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3635 `\QtwoWholeCMHTNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3636 `\QtwoWholeCMHTNVMeLzFour` | `16.918` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3637 `\QtwoWholeCMHTNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3638 `\QtwoWholeCMHTNVMeStock` | `13.755` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3639 `\QtwoWholeCMHTNVMeZstdNineteen` | `13.047` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3640 `\QtwoWholeCMHTNVMeZstdThree` | `13.755` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3641 `\QtwoWholeCitrusFarmHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3642 `\QtwoWholeCitrusFarmHDDDream` | `0.99486` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3643 `\QtwoWholeCitrusFarmHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3644 `\QtwoWholeCitrusFarmHDDLzFour` | `0.90699` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3645 `\QtwoWholeCitrusFarmHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3646 `\QtwoWholeCitrusFarmHDDStock` | `0.89826` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3647 `\QtwoWholeCitrusFarmHDDZstdNineteen` | `0.97581` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3648 `\QtwoWholeCitrusFarmHDDZstdThree` | `0.89826` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3649 `\QtwoWholeCitrusFarmNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3650 `\QtwoWholeCitrusFarmNVMeDream` | `9.2509` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3651 `\QtwoWholeCitrusFarmNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3652 `\QtwoWholeCitrusFarmNVMeLzFour` | `5.7922` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3653 `\QtwoWholeCitrusFarmNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3654 `\QtwoWholeCitrusFarmNVMeStock` | `4.4366` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3655 `\QtwoWholeCitrusFarmNVMeZstdNineteen` | `3.9266` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3656 `\QtwoWholeCitrusFarmNVMeZstdThree` | `4.4366` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3657 `\QtwoWholeEuRoCHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3658 `\QtwoWholeEuRoCHDDDream` | `12.561` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3659 `\QtwoWholeEuRoCHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3660 `\QtwoWholeEuRoCHDDLzFour` | `7.4321` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3661 `\QtwoWholeEuRoCHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3662 `\QtwoWholeEuRoCHDDStock` | `7.5974` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3663 `\QtwoWholeEuRoCHDDZstdNineteen` | `8.9489` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3664 `\QtwoWholeEuRoCHDDZstdThree` | `7.5974` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3665 `\QtwoWholeEuRoCNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3666 `\QtwoWholeEuRoCNVMeDream` | `53.267` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3667 `\QtwoWholeEuRoCNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3668 `\QtwoWholeEuRoCNVMeLzFour` | `55.37` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3669 `\QtwoWholeEuRoCNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3670 `\QtwoWholeEuRoCNVMeStock` | `38.833` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3671 `\QtwoWholeEuRoCNVMeZstdNineteen` | `33.742` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3672 `\QtwoWholeEuRoCNVMeZstdThree` | `38.833` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3673 `\QtwoWholeFreiburgHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3674 `\QtwoWholeFreiburgHDDDream` | `6.5709` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3675 `\QtwoWholeFreiburgHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3676 `\QtwoWholeFreiburgHDDLzFour` | `3.4124` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3677 `\QtwoWholeFreiburgHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3678 `\QtwoWholeFreiburgHDDStock` | `3.8741` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3679 `\QtwoWholeFreiburgHDDZstdNineteen` | `6.067` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3680 `\QtwoWholeFreiburgHDDZstdThree` | `3.8741` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3681 `\QtwoWholeFreiburgNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3682 `\QtwoWholeFreiburgNVMeDream` | `42.758` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3683 `\QtwoWholeFreiburgNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3684 `\QtwoWholeFreiburgNVMeLzFour` | `14.009` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3685 `\QtwoWholeFreiburgNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3686 `\QtwoWholeFreiburgNVMeStock` | `11.069` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3687 `\QtwoWholeFreiburgNVMeZstdNineteen` | `11.659` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3688 `\QtwoWholeFreiburgNVMeZstdThree` | `11.069` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3689 `\QtwoWholeGeodeHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3690 `\QtwoWholeGeodeHDDDream` | `7.869` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3691 `\QtwoWholeGeodeHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3692 `\QtwoWholeGeodeHDDLzFour` | `5.9408` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3693 `\QtwoWholeGeodeHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3694 `\QtwoWholeGeodeHDDStock` | `4.957` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3695 `\QtwoWholeGeodeHDDZstdNineteen` | `7.1146` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3696 `\QtwoWholeGeodeHDDZstdThree` | `4.957` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3697 `\QtwoWholeGeodeNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3698 `\QtwoWholeGeodeNVMeDream` | `54.055` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3699 `\QtwoWholeGeodeNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3700 `\QtwoWholeGeodeNVMeLzFour` | `26.478` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3701 `\QtwoWholeGeodeNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3702 `\QtwoWholeGeodeNVMeStock` | `21.034` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3703 `\QtwoWholeGeodeNVMeZstdNineteen` | `19.542` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3704 `\QtwoWholeGeodeNVMeZstdThree` | `21.034` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3705 `\QtwoWholeMinimalHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3706 `\QtwoWholeMinimalHDDDream` | `4.4874` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3707 `\QtwoWholeMinimalHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3708 `\QtwoWholeMinimalHDDLzFour` | `2.6625` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3709 `\QtwoWholeMinimalHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3710 `\QtwoWholeMinimalHDDStock` | `2.8591` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3711 `\QtwoWholeMinimalHDDZstdNineteen` | `3.7047` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3712 `\QtwoWholeMinimalHDDZstdThree` | `2.8591` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3713 `\QtwoWholeMinimalNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3714 `\QtwoWholeMinimalNVMeDream` | `43.238` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3715 `\QtwoWholeMinimalNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3716 `\QtwoWholeMinimalNVMeLzFour` | `10.76` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3717 `\QtwoWholeMinimalNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3718 `\QtwoWholeMinimalNVMeStock` | `9.7868` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3719 `\QtwoWholeMinimalNVMeZstdNineteen` | `9.7347` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3720 `\QtwoWholeMinimalNVMeZstdThree` | `9.7868` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3721 `\QtwoWholeNarrowWideHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3722 `\QtwoWholeNarrowWideHDDDream` | `34.879` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3723 `\QtwoWholeNarrowWideHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3724 `\QtwoWholeNarrowWideHDDLzFour` | `19.858` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3725 `\QtwoWholeNarrowWideHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3726 `\QtwoWholeNarrowWideHDDStock` | `18.363` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3727 `\QtwoWholeNarrowWideHDDZstdNineteen` | `26.462` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3728 `\QtwoWholeNarrowWideHDDZstdThree` | `18.363` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3729 `\QtwoWholeNarrowWideNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3730 `\QtwoWholeNarrowWideNVMeDream` | `151.6` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3731 `\QtwoWholeNarrowWideNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3732 `\QtwoWholeNarrowWideNVMeLzFour` | `121.22` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3733 `\QtwoWholeNarrowWideNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3734 `\QtwoWholeNarrowWideNVMeStock` | `100.32` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3735 `\QtwoWholeNarrowWideNVMeZstdNineteen` | `85.156` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3736 `\QtwoWholeNarrowWideNVMeZstdThree` | `100.32` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3737 `\QtwoWholeOpenLorisHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3738 `\QtwoWholeOpenLorisHDDDream` | `5.9966` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3739 `\QtwoWholeOpenLorisHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3740 `\QtwoWholeOpenLorisHDDLzFour` | `2.5194` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3741 `\QtwoWholeOpenLorisHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3742 `\QtwoWholeOpenLorisHDDStock` | `4.8915` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3743 `\QtwoWholeOpenLorisHDDZstdNineteen` | `5.0016` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3744 `\QtwoWholeOpenLorisHDDZstdThree` | `4.8915` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3745 `\QtwoWholeOpenLorisNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3746 `\QtwoWholeOpenLorisNVMeDream` | `55.235` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3747 `\QtwoWholeOpenLorisNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3748 `\QtwoWholeOpenLorisNVMeLzFour` | `24.149` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3749 `\QtwoWholeOpenLorisNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3750 `\QtwoWholeOpenLorisNVMeStock` | `17.504` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3751 `\QtwoWholeOpenLorisNVMeZstdNineteen` | `14.712` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3752 `\QtwoWholeOpenLorisNVMeZstdThree` | `17.504` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3753 `\QtwoWholePooledHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3754 `\QtwoWholePooledHDDDream` | `5.735` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3755 `\QtwoWholePooledHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3756 `\QtwoWholePooledHDDLzFour` | `2.9632` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3757 `\QtwoWholePooledHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3758 `\QtwoWholePooledHDDStock` | `3.5895` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3759 `\QtwoWholePooledHDDZstdNineteen` | `4.0235` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3760 `\QtwoWholePooledHDDZstdThree` | `3.5895` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3761 `\QtwoWholePooledNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3762 `\QtwoWholePooledNVMeDream` | `35.256` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3763 `\QtwoWholePooledNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3764 `\QtwoWholePooledNVMeLzFour` | `18.656` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3765 `\QtwoWholePooledNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3766 `\QtwoWholePooledNVMeStock` | `14.694` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3767 `\QtwoWholePooledNVMeZstdNineteen` | `13.086` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3768 `\QtwoWholePooledNVMeZstdThree` | `14.694` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3769 `\QtwoWholeRellisHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3770 `\QtwoWholeRellisHDDDream` | `1.9496` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3771 `\QtwoWholeRellisHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3772 `\QtwoWholeRellisHDDLzFour` | `1.3357` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3773 `\QtwoWholeRellisHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3774 `\QtwoWholeRellisHDDStock` | `1.2859` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3775 `\QtwoWholeRellisHDDZstdNineteen` | `1.3288` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3776 `\QtwoWholeRellisHDDZstdThree` | `1.2859` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3777 `\QtwoWholeRellisNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3778 `\QtwoWholeRellisNVMeDream` | `19.204` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3779 `\QtwoWholeRellisNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3780 `\QtwoWholeRellisNVMeLzFour` | `7.3396` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3781 `\QtwoWholeRellisNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3782 `\QtwoWholeRellisNVMeStock` | `5.5282` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3783 `\QtwoWholeRellisNVMeZstdNineteen` | `4.8177` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3784 `\QtwoWholeRellisNVMeZstdThree` | `5.5282` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3785 `\QtwoWholeUrbanNavHDDBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3786 `\QtwoWholeUrbanNavHDDDream` | `7.8036` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3787 `\QtwoWholeUrbanNavHDDFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3788 `\QtwoWholeUrbanNavHDDLzFour` | `2.0056` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3789 `\QtwoWholeUrbanNavHDDParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3790 `\QtwoWholeUrbanNavHDDStock` | `3.5686` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3791 `\QtwoWholeUrbanNavHDDZstdNineteen` | `3.8552` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3792 `\QtwoWholeUrbanNavHDDZstdThree` | `3.5686` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3793 `\QtwoWholeUrbanNavNVMeBest` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3794 `\QtwoWholeUrbanNavNVMeDream` | `22.973` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3795 `\QtwoWholeUrbanNavNVMeFaster` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3796 `\QtwoWholeUrbanNavNVMeLzFour` | `16.331` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3797 `\QtwoWholeUrbanNavNVMeParallel` | `\textemdash{}` | value ← inventory.json / unmeasured | No observation | read_values.reads (missing value) | `make check-paper` |
| fig/raw/data/q2-values.tex L3798 `\QtwoWholeUrbanNavNVMeStock` | `13.245` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3799 `\QtwoWholeUrbanNavNVMeZstdNineteen` | `11.666` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/q2-values.tex L3800 `\QtwoWholeUrbanNavNVMeZstdThree` | `13.245` | value ← Replay | timed | read_analysis.analyze → read_values.add_replays | `make check-paper` |
| fig/raw/data/round5-values.tex L1 `\RExactMessages` 01-introduction L46, 06-evaluation L5, 09-conclusion L2 | `466,215` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L1 `\AllFastLzFour` | `0.52` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L2 `\AllFastZstdNineteen` | `0.78` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L3 `\AllLzFour` | `43.6` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L4 `\AllZstdNineteen` | `29.1` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L5 `\AllZstdNineteenSavedGB` | `6.5` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L6 `\ComplementFastLzFour` | `0.67` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L7 `\ComplementFastZstdNineteen` | `0.99` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L8 `\ComplementLzFour` | `22.1` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L9 `\ComplementZstdNineteen` | `15.0` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L10 `\ComplementZstdNineteenSavedGB` | `0.2` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L11 `\FitFastLzFour` | `0.36` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L12 `\FitFastZstdNineteen` | `0.55` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L13 `\FitLzFour` | `21.5` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L14 `\FitZstdNineteen` | `14.1` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L15 `\FitZstdNineteenSavedGB` | `6.3` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L16 `\PlanesRatioIncludingDirect` | `0.43` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L17 `\StorageBestGB` | `21.8` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L18 `\StorageMCAPGB` | `33.8` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L19 `\StorageRawGB` 06-evaluation L5, 06-evaluation L66 | `68.8` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L20 `\ZstdNineteenFitRange` | `0.34--0.80` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L21 `\ZstdNineteenFreiburgDepth` | `1.03` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L22 `\ZstdNineteenFreiburgRatio` | `1.050` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L23 `\ZstdNineteenLargerCount` | `3` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L24 `\ZstdNineteenMaxExtraPercent` | `7` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L25 `\ZstdNineteenMinimalRatio` | `1.020` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/storage-totals.tex L26 `\ZstdNineteenOpenLorisRatio` | `1.068` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-reads-final.tex L1 `\TopicReadsFinal` | `RELLIS & 0.27 & 1.37 & \textbf{16.5} & 4.34 & 4.96 & 4.38 & \textbf{39.3} & 12.7 & 11.0 & 16.5\\ GEODE & 0.51 & 1.56 & \textbf{15.6} & 7.03 & 11.0 & 8.08 & \textbf{69.5} & 26.1 & 24.3 & 34.0\\ UrbanNav right & 0.43 & 2.49 & \textbf{107} & 30.5 & 30.5 & 21.5 & \textbf{404} & 211 & 191 & 269\\ UrbanNav main & 0.45 & 2.26 & \textbf{25.6} & 10.9 & 11.7 & 5.85 & \textbf{89.3} & 44.4 & 36.5 & 60.9\\ NarrowWide & 0.39 & 2.29 & \textbf{79.6} & 18.6 & 26.6 & 20.0 & \textbf{269} & 139 & 114 & 186\\ Citrus conf. & 0.78 & 1.25 & \textbf{3.22} & 2.71 & 2.74 & 3.16 & \textbf{61.4} & 18.0 & 15.2 & 24.2\\ Citrus depth & 0.71 & 1.32 & \textbf{6.52} & 5.75 & 5.97 & 6.18 & \textbf{73.9} & 22.7 & 20.4 & 27.3\\ Freiburg3 & 0.47 & 0.70 & \textbf{64.8} & 18.5 & 23.4 & 18.6 & \textbf{138} & 25.2 & 32.9 & 29.1\\ ZED left & 0.42 & 3.22 & \textbf{45.1} & 17.2 & 20.0 & 9.00 & \textbf{82.7} & 59.6 & 51.8 & 72.0\\ ZED right & 0.41 & 3.25 & \textbf{45.8} & 17.2 & 20.2 & 8.76 & \textbf{81.3} & 59.5 & 51.9 & 72.6\\` | value ← Replay | timed | read_analysis.analyze → read_values.topic_table | `make check-paper` |
| fig/raw/data/topic-sizes-slim.tex L1 `\TopicSizesSlim` | `RELLIS & 12,967.1 & 1,958.5 & 1,168.8 & \textbf{992.7} & 2,516.1 & 4,161.0 & LAZ\\ GEODE & 5,782.2 & 1,343.8 & 917.1 & \textbf{799.0} & 978.4 & 1,681.3 & LAZ\\ UrbanNav right & 968.9 & 539.5 & 382.3 & \textbf{358.1} & 521.3 & 673.8 & LAZ\\ UrbanNav main & 5,419.0 & 2,972.1 & 1,749.1 & \textbf{1,612.0} & 2,502.8 & 3,637.1 & Regroup\\ NarrowWide & 1,686.8 & 931.4 & 564.2 & \textbf{535.2} & 852.4 & 1,224.2 & LAZ\\ \midrule Citrus confid. & 1,069.1 & 1,069.1 & 749.8 & \textbf{670.8} & 696.9 & 938.2 & fpzip\\ Citrus depth & 1,061.7 & 1,061.7 & 313.0 & \textbf{277.5} & 377.4 & 416.5 & fpzip\\ Freiburg3 & 564.0 & 18.1 & 17.0 & \textbf{7.2} & 16.4 & 31.7 & Zstd19\\ \midrule ZED left & 4,525.7 & 3,016.9 & 954.3 & \textbf{664.8} & 937.7 & 2,045.8 & JPEG XL\\ ZED right & 4,525.7 & 3,016.9 & 940.1 & \textbf{652.1} & 936.5 & 2,023.4 & JPEG XL\\ \midrule Pooled & 38,570.3 & 15,928.0 & 7,755.8 & \textbf{6,569.4} & 10,335.9 & 16,833.0 & \\` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L1 `\BuildBestMed` 06-evaluation L156 | `0.79` | value ← series.json build + measurements.json q5 | q5/topics.csv | measurements.costs | `make check-paper` |
| fig/raw/data/topic-values.tex L2 `\BuildExtractShort` 06-evaluation L156 | `0.24` | value ← series.json build + measurements.json q5 | q5/topics.csv | measurements.costs | `make check-paper` |
| fig/raw/data/topic-values.tex L3 `\BuildTotalMed` 06-evaluation L156 | `0.49` | value ← series.json build + measurements.json q5 | q5/topics.csv | measurements.costs | `make check-paper` |
| fig/raw/data/topic-values.tex L4 `\CloudRange` | `0.28--0.57` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L5 `\ColourRange` | `0.46--0.47` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L6 `\DenseGB` 06-evaluation L86 | `32.2` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L7 `\DepthRange` | `0.53--0.80` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L8 `\FitOriginalGB` 02-background L14 | `38.6` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L9 `\FitWireShare` 02-background L14 | `56.06` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L10 `\MainPayback` | `1.0` | value ← series.json payback + measurements.json q5 | q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv | measurements.costs | `make check-paper` |
| fig/raw/data/topic-values.tex L11 `\PlanesRatio` | `0.41` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L12 `\RawTopicsGB` 02-background L14 | `68.8` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv | measurements.sizes | `make check-paper` |
| fig/raw/data/topic-values.tex L13 `\SmallWireShare` 05-access L20 | `0.20` | value ← measurements.json q1 + series.json topics | q1/{topics,recordings,default,components}.csv + q1/findings/stream-types.csv | measurements.sizes | `make check-paper` |
