# DREAM v20 r22 — figure sources

The paper numbers below match the PDF. Figure 1 has two files. All paths in the table are relative to this folder. The main document includes precompiled PDF files from the project-level figures directory. It reads its measurement macros from fig/raw/data. Select main.tex in Overleaf and use pdfLaTeX with BibTeX.

## Where each figure comes from

| Figure | Standalone source | Data, interpretation and provenance |
| --- | --- | --- |
| 1a | opening/fig1-flow.tex | Conceptual sensor, driver, recorder and archive diagram in Section 1. All labels and connections are in the source. |
| 1b | opening/fig1-widths.tex | opening/assets/fig1-widths.csv specifies the nominal field widths and expansion ratios. |
| 2 | opening/fig2-patterns.tex | opening/assets/fig_patterns_data.json contains the NarrowWide elevation histogram and Pramuka chroma counts. build.py checks counts, bin positions, paired percentages and their coordinates against the TeX. |
| 3 | opening/fig3-architecture.tex | opening/assets/fig3-rellis.json stores scan geometry and the mean fitted record with the wider codec set. fig3-ranges.png and fig3-correction.png in the same directory are the two original example images. The layout and read path are diagrams. |
| 4 | evaluation/fig4.tex | data/final-values.tex, data/topic-sizes-slim.tex, data/fig4-topics.csv and evaluation/evaluation-artwork.json. The last pair normalises to fitting disabled. Its absolute size was reported only as within 0.1% of Best-per-topic. Use 36% for the rounded controlled saving. The 54% comparison uses MCAP-Zstd3 as the baseline. Panel (a) also lists Best-per-topic (10.34 GB) and DREAM-Max (6.57 GB, 36%) for the ten topics. In panel (b) the third segment, labelled Direct, holds direct records, framing and shared costs; italic labels mark the LiDAR, depth and colour groups. Panel (c) uses the short recording names of Table 3. |
| 5 | evaluation/fig5.tex | data/q2-values.tex supplies times and rates. data/fig5-speedups.csv lists all 24 paired workload medians and all 60 per-topic ratios across three MCAP configurations and both devices. The ranges span the four workload medians or ten topic ratios, respectively. data/matched-reads.csv gives absolute times for each reader including startup, plus p95 or the maximum for short samples. |
| 6 | evaluation/fig6.tex | data/replay-rates.csv and data/q2-values.tex provide the 80 absolute rates and 20 fractions of the CPU-limited estimate. The denominator is four divided by work per recorded second. This is distinct from the measured in-memory rate. |
| 7 | evaluation/fig7.tex | evaluation/evaluation-artwork.json supplies the 10 points and bounds. data/final-values.tex provides the counts for the separate expansion check. The lower rows check expansion on the 31 topics of results/raw/q3/axes.csv whose fitted and direct prices cover every group (macros PricedTopics, FittedWins, ResolvedWins, ExpansionWins, ExpansionLosses in data/final-values.tex): fitting won on 14; 11 of the 13 winners with a resolved X_eff have X_eff > 1 (exceptions Hesai and the CMHT reordering); seven topics with X_eff > 1 still chose direct coding (four ties within 0.1%, two rectified CitrusFarm colour streams, UrbanNav left LiDAR). This follows the registered necessary condition of results/solution/E9/protocol.md (P1). DecidableTopics and CueAgreements keep the artifact's P1 tally of 18 of 20. The three low-Y LiDAR points are the two UrbanNav LiDARs and NarrowWide. |
| 8 | evaluation/fig8.tex | evaluation/drive-paths.json preserves the three paths from the original drive figure as normalised plot coordinates. data/deployment-values.tex and Section 6.3 report aggregate drive results. The curves preserve the source's vector simplification. Individual raw scans were outside the measurement package. Panel (b) plots data/fig8-correction.csv: compressed correction bytes over original bytes per recorder second, aggregated from the 6,001 rows of results/raw/q5/scans.csv.gz in the artifact. The refit threshold is max(5%, twice the ratio on the first two seconds) = 6.47%; make_eval_figures.py asserts that every second stays below it. |
| 9a | evaluation/fig9.tex | data/fig9-build.csv contains per-topic build CPU-seconds per recorded second. The coordinates in evaluation/evaluation-artwork.json were checked against the original build rows. The inset shows DREAM divided by verified Best-per-topic on a logarithmic scale. |
| 9b | evaluation/fig9.tex | data/fig9-model.csv gives sensitivity estimates for 1 to 10 comparable recordings per search. The rounded inputs are 1.0 month for known choices and 13.2 months with the full cost, from data/topic-values.tex and data/final-values.tex. The curve uses 1.0 + 12.2/r, with 2.2 months at r = 10 after rounding. Only integer counts are physical cases. This is a storage-only cost model, not an additional set of benchmark runs. |

## Reading the comparisons

- DREAM is the default configuration for all read comparisons. DREAM-Max adds specialised codec choices. MCAP-Zstd3, MCAP-Zstd19 and MCAP-LZ4 use the official MCAP library. Best-per-topic selects the smallest verified direct encoding on each topic and has no common reader. The separate Zstd level 3 curve in Figure 8 encodes each scan independently.
- Table 5 groups the topics by sensor and has no bold cells, since DREAM and DREAM-Max are smaller in every pair; data/prepare-summary.py asserts this. The pairs are DREAM against MCAP-Zstd3 and DREAM-Max against Best-per-topic. Figure 4b divides all sizes by MCAP-Zstd3 and Figure 4c divides DREAM-Max by Best-per-topic. The fitting control in Figure 4a uses DREAM-Max with fitting disabled.
- Table 6 marks smaller median times and physical byte counts within each device and request. Ranges show disjoint reads. Figure 5a includes opening and resolution in startup. Table 6 starts its first stage after resolution. Figure 5b highlights the largest rate ratio and the geometric mean per device.
- Figure 9a compares verified build times for DREAM and Best-per-topic. The smaller cost is bold. MCAP-Zstd3 measures encoding only. Figure 9b uses MCAP-Zstd3 as the reference for the retention model.
- The original measurement files retain their source identifiers. The exported CSVs use underscores between words in column names. Table formatting is generated by data/prepare-summary.py and figure labels by evaluation/make_eval_figures.py.

## How to rebuild

Run the following from the project root with Python 3.9 or newer, TeX Live or MacTeX, pdfLaTeX, standalone, TikZ, libertine and newtxmath. The Python programs use the standard library. The main paper compilation does not run any plot code.

~~~sh
python3 fig/raw/data/prepare-summary.py
python3 fig/raw/data/export-plots.py
python3 fig/raw/build.py preview
~~~

The first command regenerates data/evaluation-summary.tex and the two reader CSVs. The second exports the plot tables. The last compiles Figures 1–3, generates Figures 4–9 from evaluation/make_eval_figures.py and writes the ten PDFs to preview. New TeX and draw.io files for Figures 4–9 go to preview/src. For the editable, saved TeX versions of all figures, run the following instead.

~~~sh
python3 fig/raw/build.py preview-tex --stored-tex
~~~

After editing a single source you can also compile it with pdfLaTeX from its own directory. Copy the desired PDF into the project-level figures directory under the same name. Update the corresponding source in this directory when replacing artwork.

## Editing and scope

- opening/drawio contains four individual files and one combined diagram. evaluation contains a .drawio and .tex for each of Figures 4–9. The editable diagram labels use Times New Roman. Font substitution can change text widths. The paper uses the LaTeX-generated PDF.
- The driver diagrams, captions, fixed example labels and some plots use static input values. For Figures 1–3, keep the labels and values in sync with the checked assets. For Figures 4–9, numerical changes belong in the source measurement tables or evaluation-artwork.json. Running the generator recreates the layout and will not import hand edits to other formats.
- All experimental displays use the 16 December measurement package. It contains aggregate records and vector artwork. Figure 4b retains the segment widths to 0.1 MB from the final graphic, Figure 4c retains its displayed percentages, and the independent fitting control uses the reported rounded result. No unobserved values have been added to the scatter plot.
- Table 5 pairs the two baseline comparisons. Its pooled sizes come directly from the source totals. Table 6 uses separately computed medians, with read range counts from the final evaluation report recorded in data/prepare-summary.py. A stage sum need not be the median total. Table 7 reports predictions and decisions from the new-sensor and vehicle tests.

## Revision log

- 18 December: Figure 7 uses the measured coordinates of results/raw/q3/axes.csv: UrbanNav main and right LiDARs are points at X_eff 1.49 and 1.45 (previously drawn as the 1.2-1.5 interval), only NarrowWide keeps an interval, and the ZED match fractions are 0.9892 and 0.9914. evaluation-artwork.json stores an optional third value per LiDAR row as the interval end.
- 18 December: Figure 4a lists DREAM-Max (6.57 GB, 36%) beside Best-per-topic for the ten de-rendered topics; the control block moved down within the same panel height, and the panel (b) legend was respaced so XOR no longer touches the Direct swatch (evaluation/make_eval_figures.py). Figures 5-9 unchanged.
- 17 December: Figure 4 regenerated with evaluation/make_eval_figures.py (Best-per-topic row in panel a, Direct legend and sensor groups in panel b, short recording names in panel c via evaluation-artwork.json). Table 5 regrouped by data/prepare-summary.py. Figures 5-9 regenerate unchanged.
- 17 December: Figure 7 relabelled (low-Y LiDAR points named, misses listed). Figure 8 gained panel (b), the per-second correction share against the refit threshold, from the new data/fig8-correction.csv. Figures 4-6 and 9 regenerate unchanged.
- 17 December: Figure 7 and Section 6.3 report expansion as a necessary condition on all 31 topics priced both ways (new macros in data/final-values.tex); DecidableTopics stays 20.
