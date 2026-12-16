# Acquisition evidence · What structure does the recording retain?

The [§2 checks](run.py) count NarrowWide elevation bins and Pramuka adjacent chroma codes, enumerate ambiguity in OpenLORIS pixels and replay the RELLIS packet stream through the sensor driver. [Fetch the inputs](../../REPRODUCE.md) and run `make findings RECORDING=narrowwide` or `make findings RECORDING=rellis`. The example inputs use 2.14 and 19.22 GB respectively. Allow minutes for the bin counts, up to several hours and tens of GB of scratch for packet replay.

The output JSON contains bin or pair counts, selection details and payload comparisons for the corresponding recording. Compare with the [recorded evidence](../../results/raw/q1/findings/) and the plotted series in [Figure 2](../../paper/source/figures/fig_patterns.pdf).
