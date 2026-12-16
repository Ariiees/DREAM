"""Figure 2: renderings leave fixed patterns (Finding 2). Black and white, Linux Libertine O.
(a) Elevation of every point in ten NarrowWide scans (16-beam Velodyne): all points fall into 16 of 321 bins of 0.1 degree, one per beam.
(b) Pramuka chroma agreement by starting pixel (host-rendered colour vs rectified).
Data: fig_patterns_data.json (LiDAR computed from the NarrowWide MCAP control copy; Pramuka from E9 F4-rendering.csv).
Run: python3 make_fig_patterns.py <output-dir>
"""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from plot_fonts import load_fonts
load_fonts()

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
D = json.loads((Path(sys.argv[2])).read_text())["patterns"]
reference = json.loads(Path(__file__).with_name("fig_patterns_data.json").read_text())
if any(v != reference[k] for k, v in D.items()):
    raise ValueError("Pattern inputs differ from the paper source")
plt.rcParams.update({"font.family": "Linux Libertine O", "font.size": 8, "xtick.labelsize": 7.5,
                     "ytick.labelsize": 7.5, "axes.linewidth": 0.7, "axes.spines.top": False,
                     "axes.spines.right": False, "pdf.fonttype": 42, "mathtext.fontset": "custom",
                     "mathtext.rm": "Linux Libertine O", "mathtext.it": "Linux Libertine O:italic"})
W, H = 3.33, 1.55
fig = plt.figure(figsize=(W, H))
a = fig.add_axes([0.36 / W, 0.36 / H, 1.62 / W, 0.95 / H])
b = fig.add_axes([2.42 / W, 0.36 / H, 0.85 / W, 0.95 / H])

L = D["lidar"]
total = L["points_range_gt_1m"]
x = L["elev_bin_centres_deg"]
y = [100 * c / total for c in L["elev_counts"]]
a.bar(x, y, width=L["bin_width_deg"] * 2, color="black", lw=0)
a.set_xlim(-16.5, 16.5)
a.set_ylim(0, 9)
a.set_yticks([0, 3, 6, 9])
a.set_xticks([-15, -10, -5, 0, 5, 10, 15])
a.set_xlabel("Elevation (degrees)", labelpad=1)
a.set_ylabel("Points (%)", labelpad=2)
a.text(0.5, 0.97, f"{L['nonzero_bins']} of {L['bins_total']} bins hold every point",
       transform=a.transAxes, fontsize=6.6, ha="center", va="top", style="italic")
a.set_title("(a) NarrowWide LiDAR elevations", fontsize=8, pad=3, loc="left")

for key, label, marker, ls in [("pramuka_colour_even_odd", "Colour", "o", "-"),
                               ("pramuka_rectified_even_odd", "Rectified", "s", "--")]:
    yy = [100 * s / e for s, e in D[key]]
    b.plot([0, 1], yy, marker=marker, ls=ls, color="black", mfc="white", ms=3, lw=0.8, label=label)
b.set_xticks([0, 1], ["Even", "Odd"])
b.set_xlim(-0.2, 1.2)
b.set_ylim(0, 105)
b.set_yticks([0, 50, 100])
b.set_xlabel("Pixel offset", labelpad=1)
b.set_ylabel("Equal pairs (%)", labelpad=1)
b.legend(loc="lower left", fontsize=6.6, frameon=False, handlelength=1.6, borderaxespad=0.1)
b.set_title("(b) Pramuka colour", fontsize=8, pad=3, loc="left")
fig.savefig(OUT / "fig_patterns.pdf")
print("wrote", OUT / "fig_patterns.pdf")
