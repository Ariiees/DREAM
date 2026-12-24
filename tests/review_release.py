"""Check the code and measurement release without requiring Git in the image."""
from pathlib import Path


def check():
    root = Path(__file__).resolve().parents[1]
    # Inspect the distribution, not a reviewer's local scratch files.
    extras = []
    for entry in root.iterdir():
        if entry.name.startswith('.') or entry.name in ('local', 'build', '__pycache__'):
            continue
        if entry.name in ('paper', 'PAPER_MAP.md'):
            extras.append(entry.name)
        for p in (entry.rglob('*') if entry.is_dir() else (entry,)):
            if p.suffix.lower() in {'.pdf', '.tex', '.bib', '.drawio'}:
                extras.append(str(p.relative_to(root)))
    if extras:
        raise ValueError(f'Unexpected manuscript material in release: {extras}')
    derived = root / 'results/derived'
    tables = root / 'results/plot-data'
    if len(list(tables.glob('*.csv'))) != 7 or len(list(derived.glob('*.*'))) != 22:
        raise ValueError('Missing or unexpected result files')
    if (derived / 'fig8-correction.csv').read_bytes() != (tables / 'fig8-correction.csv').read_bytes():
        raise ValueError('Drive series mismatch')
    print('PASS code and data release')


if __name__ == '__main__':
    check()
