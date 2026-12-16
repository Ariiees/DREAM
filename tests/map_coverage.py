"""An independent enumeration catches missing or duplicate command rows."""
from collections import Counter
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]


def check():
    expected=Counter()
    for path in (ROOT/"paper/source/data").glob("*.tex"):
        expected.update(re.findall(r'\\(?:new|renew|provide)command\s*\{\\([A-Za-z]+)\}',path.read_text()))
    found=Counter()
    for row in (ROOT/"PAPER_MAP.md").read_text().splitlines():
        if row.startswith("| data/"):
            found.update(re.findall(chr(96)+r'\\([A-Za-z]+)'+chr(96),row.split("|")[1]))
    if expected!=found or not expected:
        raise AssertionError(f"Missing or extra definitions {expected-found}, {found-expected}")
    print(sum(expected.values()),"definitions mapped one-to-one")


if __name__=="__main__":
    check()
