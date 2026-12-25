# What structure survives in a recording?

The [§2 checks](run.py) count elevation bins in NarrowWide, compare adjacent chroma codes in Pramuka, measure ambiguity in OpenLORIS pixels and replay RELLIS packets through the sensor driver.

After [Docker setup](../../REPRODUCE.md#docker-environment), choose an example.

| Input | Command | Time |
|---|---|---|
| [NarrowWide](../../data/narrowwide/README.md) · 2.14 GB | `make findings RECORDING=narrowwide` | Minutes |
| [RELLIS](../../data/rellis/README.md) · 19.22 GB | `make findings RECORDING=rellis` | Up to several hours and tens of GB of scratch space |

Compare the JSON counts and payload checks with the [recorded evidence](../../results/raw/q1/findings/) and the `patterns` section of [series.json](../../results/derived/series.json).
