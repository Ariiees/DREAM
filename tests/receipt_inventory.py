"""Verify every release path, including the per-question checksum manifests."""
import csv
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check():
    receipt_root = ROOT / 'results/raw'
    records = (ROOT / 'results/receipts.sha256').read_text().splitlines()
    inventory = {}
    for line in records:
        digest, path = line.split('  ', 1)
        p = ROOT / path
        if (p in inventory or not p.resolve().is_relative_to(receipt_root)
                or sha256(p.read_bytes()).hexdigest() != digest):
            raise ValueError('Receipt path or digest differs for ' + path)
        inventory[p] = digest
    actual = {p for p in receipt_root.rglob('*') if p.is_file()}
    if actual != set(inventory) or len(inventory) != 575:
        raise ValueError(('Release inventory differs', actual.symmetric_difference(inventory)))
    with (ROOT / 'results/provenance.csv').open(newline='') as stream:
        index = list(csv.DictReader(stream))
    if sorted(r['question'] for r in index) != sorted(p.name for p in receipt_root.iterdir() if p.is_dir()):
        raise ValueError('Question directories differ from provenance index')
    makefile = (ROOT / 'Makefile').read_text().splitlines()
    for row in index:
        q = row['question']
        directory = receipt_root / q
        runner = ROOT / row['runner']
        if (ROOT / row['source'] != directory / 'provenance.json' or
                ROOT / row['checksums'] != directory / 'checksums.sha256' or
                row['command'].split()[:2] != ['make', q] or
                f'{q}_dir = {runner.name}' not in makefile or
                json.loads((runner / 'config.yaml').read_text())['question'] != q or
                not (runner / 'run.py').is_file()):
            raise ValueError('Runner or provenance mismatch for ' + q)
    for q, role, file in [('q4', 'vehicle', 'drive.csv'), ('q5', 'cost', 'topics.csv')]:
        if (receipt_root / q / file not in inventory or
                f'{q}_dir = {q}_{role}' not in makefile):
            raise ValueError('Paper numbering mismatch for ' + q)
    print(f'PASS {len(inventory)} receipt files and all provenance paths')
    return len(inventory)


if __name__ == '__main__':
    check()
