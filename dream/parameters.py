"""§4.4. Discovery window, correction trigger, CPU limit and plane coders."""
from pathlib import Path
SAMPLE_SECONDS = 2
SECTORS = 8
SECTOR_DEGREES = 360 / SECTORS
REFIT_FLOOR = 0.05
REFIT_MULTIPLIER = 2
CODERS = ('zstd3', 'ffv1', 'med')
CORES = 4
BUILD = Path(__file__).resolve().parent / 'native'
CPU_SECONDS = 600
