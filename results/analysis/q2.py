"""TeX labels and decimal precision for the four readers."""
from decimal import Decimal
if __package__:
    from .measurements import CASES
else:
    from measurements import CASES

PATTERNS = ('W1','W2','W3','W4','first')
PATTERN = dict(zip(PATTERNS, ('WOne', 'WTwo', 'WThree', 'WFour', 'First')))
TOPIC = ('Rellis', 'Geode', 'UrbanRight', 'UrbanMain', 'NarrowWide', 'Confidence',
         'CitrusDepth', 'Freiburg', 'ZedLeft', 'ZedRight')
CASE = dict(zip(CASES, ('Rellis', 'Geode', 'NarrowWide', 'UrbanNav', 'CitrusFarm',
                         'Freiburg', 'CMHT', 'OpenLoris', 'EuRoC', 'Minimal')))
def add(m, prefix, numbers):
    for field, value in numbers.items():
        key = 'Qtwo' + prefix + field
        if key in m or not key.isalpha():
            raise ValueError(key)
        if isinstance(value, int):
            m[key] = f'{value:,}'
        elif isinstance(value, float):
            # The paper carries six significant digits for both names of the
            # W1 NVMe MCAP-Zstd3 first-delivery fields. Preserve each time origin.
            precision = 6 if (prefix in ('WOneNVMeStock', 'WOneNVMeZstdThree')
                              and field in ('AfterResolveMS', 'ToFirstMS')) else 5
            m[key] = format(Decimal(f'{value:.{precision}g}'), 'f')
        else:
            m[key] = value
