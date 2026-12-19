"""An independent enumeration catches missing or duplicate command rows."""
from collections import Counter
import csv
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]


def check():
    expected=Counter()
    for path in (ROOT/"paper/source/fig/raw/data").glob("*.tex"):
        expected.update(re.findall(r'\\(?:new|renew|provide)command\s*\{\\([A-Za-z]+)\}',path.read_text()))
    found=Counter()
    for row in (ROOT/"PAPER_MAP.md").read_text().splitlines():
        if row.startswith("| fig/raw/data/"):
            found.update(re.findall(chr(96)+r'\\([A-Za-z]+)'+chr(96),row.split("|")[1]))
    if expected!=found or not expected:
        raise AssertionError(f"Missing or extra definitions {expected-found}, {found-expected}")
    print(sum(expected.values()),"definitions mapped one-to-one")
    source=ROOT/'paper/source'
    ledgers=ROOT/'results/derived'
    with (ledgers/'literals.csv').open(newline='') as file:
        literals=list(csv.DictReader(file))
    positions=set()
    articles={p.stem:p.read_text().splitlines() for p in (source/'sections').glob('*.tex')}
    for row in literals:
        sec,n,c=row['section'],int(row['line']),int(row['column'])
        key=(sec,n,c)
        if key in positions or not articles[sec][n-1][c-1:].startswith(row['printed']):
            raise AssertionError((key,row['printed']))
        positions.add(key)
    if {r["section"] for r in literals} != set(articles):
        raise AssertionError("A manuscript section is missing from the ledger")
    unsupported=[r for r in literals if r["quantity"] == "Unassigned literal"]
    if unsupported:
        raise AssertionError(("Review newly printed quantities",unsupported))
    labels=json.loads((ROOT/'paper/numbering.json').read_text())['labels']
    guide=(ROOT/'PAPER_MAP.md').read_text()
    for key,counter in labels.items():
        if key.startswith(("eq:","alg:")) and f"| {key} | {counter} |" not in guide:
            raise AssertionError("No implementation row for "+key)
    for prefix,target in [('fig:','fig'),('tab:','table')]:
        for number in {v for name,v in labels.items() if name.startswith(prefix)}:
            if chr(96)+'make '+target+number+chr(96) not in guide:
                raise AssertionError('No display command '+target+number)
    with (ledgers/'commands.csv').open(newline='') as file:
        mapped={r['command']:r for r in csv.DictReader(file)}
    if set(mapped)!=set(expected):
        raise AssertionError('Definition ledger differs')
    for sec,lines in articles.items():
        for i,line in enumerate(lines,1):
            for k in re.findall(r'\\([a-zA-Z]+)',line):
                if k in mapped and f'{sec} L{i}' not in mapped[k]['uses'].split(', '):
                    raise AssertionError((k,sec,i))
    print(len(positions),"literal positions, direct uses and display commands checked")


if __name__=="__main__":
    check()
