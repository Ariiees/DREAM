"""Command-line entry point for the numbered plots in paper/source/fig/raw."""
from pathlib import Path
import subprocess

if __name__ == "__main__":
    subprocess.run(["make", "displays"], cwd=Path(__file__).resolve().parents[2], check=True)
