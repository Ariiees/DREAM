"""Render the six generated figures directly in the manuscript tree."""
import os
import subprocess
import sys
from pathlib import Path
from measurements import WORK, OUT


def main():
    dest = WORK / "paper/source/figures"
    dest.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, SOURCE_DATE_EPOCH="946684800", FORCE_SOURCE_DATE="1")
    for name in ("make_fig_patterns.py", "make_eval_figures.py", "plot_vehicle.py"):
        subprocess.run([sys.executable, str(Path(__file__).with_name(name)), str(dest),str(OUT/"series.json")], env=env, check=True)


if __name__=="__main__":
    main()
