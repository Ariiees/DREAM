"""Figure 8. The sole data input is the scan-level deployment-timeline.csv."""
import csv
from itertools import groupby
from math import ceil, floor, log10
import os
from pathlib import Path
from shutil import which

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator


import sys
import gzip
from measurements import RAW
from plot_fonts import load_fonts
load_fonts()
HERE = Path(sys.argv[1])
STYLE = Path(__file__).with_name("vehicle.mplstyle")

def figure():
    with gzip.open(RAW / "q5/scans.csv.gz","rt",newline="") as f:
        rows = list(csv.DictReader(f))
    times = [float(r["elapsed_s"]) for r in rows]
    if times != sorted(times) or [int(r["scan"]) for r in rows] != list(range(len(rows))):
        raise ValueError("Scan order differs from the recorder timeline")
    share = {}
    for second, group in groupby(rows, key=lambda r: int(r["recorder_second"])):
        scans = list(group)
        fraction = sum(int(r["fitted"]) for r in scans) / len(scans)
        if any(float(r["fitted_share"]) != fraction for r in scans):
            raise ValueError(("Fitted share differs", second))
        share[second] = fraction
    events = [t for t, r in zip(times, rows) if int(r["refit"])]
    plt.style.use(STYLE)
    fig, (size, fitted) = plt.subplots(2, 1, sharex=True, figsize=(3.33, 1.7),
                                     gridspec_kw={"height_ratios": [1.6, 1]})
    fig.subplots_adjust(left=.176, right=.962, bottom=.202, top=.858, hspace=.27)
    series = [("original_B", "Original", (0, (5, 2))),
              ("Zstd3_alone_B", "Zstd3 alone", (0, (1, 1.4))),
              ("F_record_B", "DREAM default", "-")]
    values = []
    for column, label, style in series:
        y = [int(r[column]) for r in rows]
        values.extend(y)
        size.plot(times, y, color="black", ls=style, lw=.62, label=label)
    lower, upper = min(values) * .82, max(values) * 1.24
    size.set_yscale("log")
    size.set_ylim(lower, upper)
    ticks = [m * 10.**p for p in range(floor(log10(lower)), ceil(log10(upper)) + 1)
             for m in (1, 2, 5) if lower < m * 10.**p < upper]
    if len(ticks) > 4:
        ticks = ticks[::2]
    size.yaxis.set_major_locator(FixedLocator(ticks))
    size.yaxis.set_minor_locator(NullLocator())
    size.yaxis.set_major_formatter(FuncFormatter(lambda n, _: f"{n/1e6:g}M" if n >= 1e6 else f"{n/1e3:g}k"))
    size.set_ylabel("Bytes/scan", labelpad=2)
    size.tick_params(axis="x", bottom=False)
    size.legend(ncol=3, loc="lower center", bbox_to_anchor=(.47, 1.01), borderaxespad=0,
                frameon=False, columnspacing=.95, handletextpad=.4, handlelength=1.9)
    fitted.stairs([share.get(s, float("nan")) for s in range(600)], range(601),
                  baseline=None, lw=.72, color="black")
    fitted.set_ylim(-.09, 1.15)
    fitted.set_yticks([0, .5, 1], ["0", "0.5", "1"])
    fitted.set_ylabel("Fit share", labelpad=3)
    if events:
        fitted.vlines(events, -.06, .22, color="black", lw=.8)
    fitted.text(.98, .36, f"{len(events)} refit" + ("" if len(events) == 1 else "s"),
                transform=fitted.transAxes, fontsize=7, ha="right", va="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=.6))
    fitted.set_xlim(0, 600)
    fitted.set_xticks(range(0, 601, 100))
    fitted.set_xlabel("Recorder time (s)", labelpad=1.5)
    for axis, panel in [(size, "(a)"), (fitted, "(b)")]:
        axis.text(-.184, 1, panel, transform=axis.transAxes, fontsize=7, va="bottom", ha="center")
        axis.tick_params(pad=1.8)
    fig.align_ylabels()
    backend = "pgf" if which("pdflatex") else "pdf"
    fig.savefig(HERE / "fig8.pdf", backend=backend, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    figure()
