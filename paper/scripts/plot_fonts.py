"""Use the manuscript typeface from the system or a supplied font directory."""
import os
from pathlib import Path
from matplotlib import font_manager


def load_fonts():
    folder=os.environ.get("DREAM_FONT_DIR")
    if folder:
        for font in Path(folder).glob("*.[ot]tf"):
            font_manager.fontManager.addfont(str(font))
