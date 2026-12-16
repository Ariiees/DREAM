"""Render the size, read, cost and fidelity figures from the computed series."""
import json
from plot_fonts import load_fonts
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from plot_reads import draw
load_fonts()
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
TEXTWIDTH = 7.0  # inches, acmart sigconf \textwidth

plt.rcParams.update({
    "font.family": "Linux Libertine O", "font.size": 8, "axes.labelsize": 8,
    "axes.titlesize": 8.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "axes.linewidth": 0.7, "xtick.major.width": 0.7, "ytick.major.width": 0.7,
    "xtick.direction": "out", "ytick.direction": "out", "axes.spines.top": False,
    "axes.spines.right": False, "hatch.linewidth": 0.6, "pdf.fonttype": 42,
    "legend.frameon": False, "legend.fontsize": 7.5, "axes.unicode_minus": True,
})
X = "\u00d7"


def axes_in(fig, x0, y0, w, h):
    W, H = fig.get_size_inches()
    return fig.add_axes([x0 / W, y0 / H, w / W, h / H])

DARK, MID, LIGHT, PALE = "0.25", "0.55", "0.82", "0.93"

series_path = Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parents[2] / "results/derived/series.json"
series = json.loads(series_path.read_text())
topics, pooled, recordings = (series[k] for k in ("topics", "pooled", "recordings"))


def panel_title(ax, text):
    ax.set_title(text, loc="left", pad=4)


# ---------------------------------------------------------------- Figure 4: sizes
fig = plt.figure(figsize=(TEXTWIDTH, 2.40))
BOT, AXH = 0.44, 1.42
TOP = BOT + AXH

# (a) pooled
ax = axes_in(fig, 0.80, BOT, 1.30, AXH)
ys = [4, 3, 2, 1, 0]
for y, (name, fit, comp, tot) in zip(ys, pooled):
    if name is None:
        continue
    lw = 1.1 if name.startswith("DREAM") else 0.6
    ax.barh(y, fit, color=DARK, edgecolor="black", lw=lw, height=0.66)
    ax.barh(y, comp, left=fit, color="white", edgecolor="black", lw=lw, height=0.66)
    ax.text(fit / 2, y, f"{fit:.1f}", color="white", ha="center", va="center", fontsize=6.8)
    ax.text(fit + comp / 2, y, f"{comp:.1f}", ha="center", va="center", fontsize=6.8)
    ax.text(tot + 0.5, y, f"{tot:.1f}", ha="left", va="center", fontsize=7.5,
            fontweight="bold" if name.startswith("DREAM") else "normal")
limits = series.get("size_labels",dict(default_saved=28,max_saved=13,fit_default_ratio=.44,smaller=7))
right = max(31, max(r[-1] for r in pooled)*1.32)
for y, tag in [(3,"default_saved"), (0,"max_saved")]:
    pct = limits[tag]
    ax.text(right*.99, y, f"{-pct:+.0f}%".replace("-", "−"), ha="right", va="center", fontsize=7.5, fontweight="bold")
ax.set_yticks([4, 3, 1, 0])
ax.set_yticklabels(["MCAP-Zstd3", "DREAM", "Best-per-topic", "DREAM-Max"])
ax.set_xlim(0, right)
ax.set_ylim(-0.6, 4.6)
ax.set_xlabel("Archive size (GB)")
ax.tick_params(axis="y", length=0)
ax.legend(handles=[Patch(facecolor=DARK, edgecolor="black", lw=0.6, label="De-rendered"),
                   Patch(facecolor="white", edgecolor="black", lw=0.6, label="Complement")],
          loc="lower left", bbox_to_anchor=(-0.55, 1.01), ncol=2, handlelength=1.1,
          columnspacing=0.8, handletextpad=0.3, borderaxespad=0)
fig.text(0.05 / TEXTWIDTH, 2.25 / 2.40, "(a) All 57 topics", fontsize=8.5)

# (b) per topic
ax = axes_in(fig, 3.35, BOT, 1.62, AXH)
n = len(topics)
ys = list(range(n))[::-1]
for y, (name, st, xo, dr, mx, be, z3, grp) in zip(ys, topics):
    other = max(dr - st - xo, 0.0)
    a, b, c = st / z3, xo / z3, other / z3
    ax.barh(y, a, color=DARK, edgecolor="black", lw=0.5, height=0.68)
    ax.barh(y, b, left=a, color="white", edgecolor="black", lw=0.5, height=0.68, hatch="//////")
    ax.barh(y, c, left=a + b, color=LIGHT, edgecolor="black", lw=0.5, height=0.68)
    ax.plot(be / z3, y, "o", ms=4.0, mfc="white", mec="black", mew=0.8, zorder=5)
    ax.plot(mx / z3, y, "D", ms=3.2, mfc="black", mec="black", zorder=6)
ax.axvline(1.0, color="black", lw=0.7, ls=(0, (3, 2)))
for y0 in (4.5, 1.5):
    ax.axhline(y0, color="0.65", lw=0.5)
for yy, g in ((7.0, "LiDAR"), (3.0, "Depth"), (0.5, "Colour")):
    ax.text(1.13, yy, g, rotation=90, ha="center", va="center", fontsize=7.2, style="italic")
ax.set_yticks(ys)
ax.set_yticklabels([t_[0] for t_ in topics])
ax.set_xlim(0, 1.19)
ax.set_ylim(-0.6, n - 0.4)
ax.set_xticks([0, .25, .5, .75, 1.0])
ax.set_xticklabels(["0", ".25", ".50", ".75", "1"])
ax.set_xlabel("Stored bytes / MCAP-Zstd3")
ax.tick_params(axis="y", length=0)
ax.legend(handles=[Patch(facecolor=DARK, edgecolor="black", lw=0.5, label="State"),
                   Patch(facecolor="white", edgecolor="black", lw=0.5, hatch="//////", label="XOR"),
                   Patch(facecolor=LIGHT, edgecolor="black", lw=0.5, label="Other"),
                   Line2D([], [], marker="o", ls="", mfc="white", mec="black", ms=4, label="Best"),
                   Line2D([], [], marker="D", ls="", mfc="black", mec="black", ms=3.2, label="Max")],
          loc="lower left", bbox_to_anchor=(-0.62, 1.01), ncol=5, handlelength=1.0,
          columnspacing=0.55, handletextpad=0.25, borderaxespad=0)
fig.text(2.32 / TEXTWIDTH, 2.25 / 2.40, f"(b) De-rendered topics at {limits['fit_default_ratio']:.2f}" + X + " MCAP-Zstd3", fontsize=8.5)

# (c) recordings
ax = axes_in(fig, 5.85, BOT, 1.05, AXH)
n = len(recordings)
ys = list(range(n))[::-1]
for y, (name, r) in zip(ys, recordings):
    ax.barh(y, r, color=MID if r < 1 else "white", edgecolor="black", lw=0.5, height=0.68)
    ax.text(1.04, y, f"{r * 100:.1f}%" if r < 1 else f"{r * 100:.2f}%", va="center",
            ha="left", fontsize=6.6)
ax.axvline(1.0, color="black", lw=0.7, ls=(0, (3, 2)))
ax.set_yticks(ys)
ax.set_yticklabels([r[0] for r in recordings])
ax.set_xlim(0, 1.42)
ax.set_ylim(-0.6, n - 0.4)
ax.set_xticks([0, .5, 1.0])
ax.set_xticklabels(["0", ".50", "1"])
ax.set_xlabel("Max / Best-per-topic")
ax.tick_params(axis="y", length=0)
fig.text(5.05 / TEXTWIDTH, 2.25 / 2.40, f"(c) Smaller on {limits['smaller']} of {len(recordings)} recordings", fontsize=8.5)
fig.savefig(OUT / "fig4.pdf")
plt.close(fig)

# ---------------------------------------------------------------- Figure 5: reads
if "requests" in series:
    draw(series["requests"], series["replay"], OUT / "fig5.pdf")

# ---------------------------------------------------------------- Figure 6: cost (column width)
# TopicBuild: DREAM total, Best + verify, MCAP-Zstd3 encode only (CPU-s per recorded second)
build = series["build"]
payback = [row[:2] for row in series["payback"]]
COLW = 3.33
fig = plt.figure(figsize=(COLW, 2.56))
ax = axes_in(fig, 1.12, 1.38, 2.10, 0.84)
n = len(build)
ys = list(range(n))[::-1]
for y, (name, d, b, z) in zip(ys, build):
    ax.plot([d, b], [y, y], color="0.55", lw=0.6, zorder=1)
    ax.plot(z, y, "|", ms=6, mew=1.0, color="0.45", zorder=2)
    ax.plot(b, y, "o", ms=4.2, mfc="white", mec="black", mew=0.8, zorder=3)
    ax.plot(d, y, "s", ms=3.8, mfc="black", mec="black", zorder=4)
ax.set_xscale("log")
ax.set_xlim(0.02, 20)
ax.set_ylim(-0.6, n - 0.4)
ax.set_xticks([0.03, 0.1, 0.3, 1, 3, 10])
ax.set_xticklabels(["0.03", "0.1", "0.3", "1", "3", "10"])
ax.minorticks_off()
ax.set_yticks(ys)
ax.set_yticklabels([r[0] for r in build])
ax.tick_params(axis="y", length=0)
ax.set_xlabel("Build CPU-s per recorded second (log scale)")
ax.legend(handles=[Line2D([], [], marker="s", ls="", mfc="black", mec="black", ms=3.8, label="DREAM"),
                   Line2D([], [], marker="o", ls="", mfc="white", mec="black", label="Best + verify"),
                   Line2D([], [], marker="|", ls="", color="0.45", ms=6, mew=1.0, label="Zstd3 encode")],
          loc="lower left", bbox_to_anchor=(-0.50, 1.01), ncol=3, borderaxespad=0,
          handletextpad=0.25, columnspacing=0.7)
fig.text(0.04 / COLW, 2.44 / 2.56, "(a) Build cost: below verified Best on 9 of 10", fontsize=8.5)

ax = axes_in(fig, 1.12, 0.40, 2.10, 0.44)
ys = list(range(len(payback)))[::-1]
for y, (tier, fixed) in zip(ys, payback):
    ax.plot([0, fixed], [y, y], color="0.55", lw=0.6, zorder=1)
    ax.plot(fixed, y, "o", ms=4.0, mfc="black", mec="black", zorder=4)
    ax.text(fixed, y + 0.16, f"{fixed:g}", ha="center", va="bottom", fontsize=6.6)
ax.axvline(12, color="black", lw=0.7, ls=(0, (3, 2)))
ax.text(12.2, len(payback) - 0.55, "1 year", ha="left", va="bottom", fontsize=6.8, style="italic")
ax.set_xlim(0, max(14,max(v for _,v in payback)*1.14))
ax.set_ylim(-0.6, len(payback) + 0.1)
ax.set_xticks([0, 2, 4, 6, 8, 10, 12])
ax.set_yticks(ys)
ax.set_yticklabels([p_[0] for p_ in payback])
ax.tick_params(axis="y", length=0)
ax.set_xlabel("Months to repay the build against MCAP-Zstd3")
fig.text(0.04 / COLW, 0.93 / 2.56, "(b) Payback with no reads", fontsize=8.5)
fig.savefig(OUT / "fig6.pdf")
plt.close(fig)
print("wrote", OUT / "fig6.pdf")


# ---------------------------------------------------------------- Figure 7: expansion vs fidelity
xy_lidar, xy_depth, xy_colour = (series[k] for k in ("xy_lidar", "xy_depth", "xy_colour"))
plt.rcParams.update({"mathtext.fontset": "custom", "mathtext.rm": "Linux Libertine O",
                     "mathtext.it": "Linux Libertine O:italic", "mathtext.cal": "Linux Libertine O:italic"})
fig = plt.figure(figsize=(COLW, 1.72))
ax = axes_in(fig, 0.42, 0.40, 2.80, 1.00)
ax.set_xscale("log", base=2)
ax.set_xlim(0.5, 8)
ax.set_ylim(0, 1.12)
ax.axvspan(0.5, 1.0, color=PALE, lw=0, zorder=0)
ax.axvline(1.0, color="black", lw=0.7, ls=(0, (3, 2)), zorder=1)
ax.text(0.707, 0.56, "No expansion:\nkeep the\ndelivered\nvalues", ha="center", va="center",
        fontsize=6.8, style="italic", linespacing=1.05)
for x0, y, x1 in xy_lidar:
    if x1:
        ax.plot([x0, x1], [y, y], color="black", lw=0.7, zorder=2)
    ax.plot(x0, y, "s", ms=4.0, mfc="black", mec="black", zorder=4)
for x0, y in xy_depth:
    ax.annotate("", xy=(x0 * 1.22, y), xytext=(x0, y),
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color="black", mutation_scale=6), zorder=2)
    ax.plot(x0, y, "^", ms=4.4, mfc="white", mec="black", mew=0.8, zorder=4)
for x0, y in xy_colour:
    ax.plot(x0, y, "o", ms=4.2, mfc="white", mec="black", mew=0.8, zorder=5)
ax.text(2.7, 0.30, "All ten fitted wins\nlie at $X>1$, with\nfidelity from 0.15 to 1", ha="left",
        va="center", fontsize=6.8, linespacing=1.1)
ax.set_xticks([0.5, 1, 2, 4, 8])
ax.set_xticklabels(["0.5", "1", "2", "4", "8"])
ax.minorticks_off()
ax.set_yticks([0, 0.5, 1])
ax.set_yticklabels(["0", "0.5", "1"])
ax.set_xlabel("Expansion $X$ (output bits / state bits, log scale)")
ax.set_ylabel("Fidelity $Y$")
ax.legend(handles=[Line2D([], [], marker="s", ls="", mfc="black", mec="black", ms=4, label="LiDAR"),
                   Line2D([], [], marker="^", ls="", mfc="white", mec="black", ms=4.4, label="Depth"),
                   Line2D([], [], marker="o", ls="", mfc="white", mec="black", ms=4.2, label="Colour")],
          loc="lower left", bbox_to_anchor=(0.0, 1.02), ncol=3, borderaxespad=0, handletextpad=0.25,
          columnspacing=0.9)
fig.savefig(OUT / "fig7.pdf")
plt.close(fig)
print("wrote", OUT / "fig7.pdf")
