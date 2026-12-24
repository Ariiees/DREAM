"""Check the §5.2 example using global source ordinals and the full left camera stream."""
import csv
import hashlib
import io
import sqlite3
import sys
from pathlib import Path

from measurements import ROOT, data, rows

EXTRACT = ROOT / 'results/evidence/rellis-clocks.csv'


def extract(catalog):
    spec = next(item for item in data('q2/placement/sn810-placement.json')['files']
                if item['file'] == 'rellis/DREAM/catalog.sqlite')
    if hashlib.sha256(catalog.read_bytes()).hexdigest() != spec['sha256']:
        raise ValueError('The RELLIS catalog differs from its placement receipt')
    db = sqlite3.connect(catalog.resolve().as_uri() + '?immutable=1&mode=ro', uri=True)
    try:
        stream = io.StringIO()
        out = csv.writer(stream, lineterminator='\n')
        out.writerow(['i', 'sid', 'ts', 'stamp'])
        out.writerows(db.execute('SELECT i,sid,ts,stamp FROM messages WHERE sid=4 OR i=123 ORDER BY i'))
        return stream.getvalue().encode()
    finally:
        db.close()


def delays():
    with EXTRACT.open() as file:
        events = [tuple(map(int, row.values())) for row in csv.DictReader(file)]
    scan, = [e for e in events if e[1] == 0]
    images = [e for e in events if e[1] == 4]
    expected = next(r for r in rows('q1/topics.csv') if r['recording'] == 'RELLIS'
                    and r['topic'] == '/nerian_left/image_color')
    if len({e[0] for e in images}) != int(expected['messages']) or len(events) != len(images)+1:
        raise ValueError('Incomplete RELLIS clock series')
    image = min(images, key=lambda e: (abs(e[3]-scan[3]), e[3], e[0]))
    return scan[0], image[0], (scan[3]-image[3])/1e6, (scan[2]-image[2])/1e6


if __name__ == '__main__':
    if len(sys.argv) == 2 and extract(Path(sys.argv[1])) != EXTRACT.read_bytes():
        raise ValueError('Clock extract differs from the verified catalog')
    print('Scan, nearest image, sensor lead (ms), recorder lead (ms)', delays())
