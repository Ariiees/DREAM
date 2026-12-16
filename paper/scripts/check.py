"""Compare independently generated files, verify receipt integrity and audit the text."""
import argparse
import csv
import difflib
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageChops
from measurements import ROOT, OUT, RAW, WORK
from receipt_checks import verify
from tests.map_coverage import check as coverage


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def render(path,dest):
    subprocess.run(["pdftoppm","-r","144","-singlefile","-png",str(path),str(dest)],check=True)
    return dest.with_suffix(".png")


def check(strict=False):
    coverage()
    comparisons=0
    differences=[]
    def compare(category,key,expected,computed):
        nonlocal comparisons
        comparisons+=1
        if expected!=computed:
            differences.append(f"{category} {key} | committed {expected!s} | regenerated {computed!s}")

    def sealed(folder,index,exact=False):
        paths=set()
        for line in index.read_text().splitlines():
            h,name=line.split("  ",1)
            p=folder/name
            if p in paths or not p.resolve().is_relative_to(folder):
                raise ValueError(f"Invalid index entry {name}")
            paths.add(p)
            compare("SHA-256",p.relative_to(ROOT),h,digest(p) if p.is_file() else "absent")
        if exact:
            compare("Unlisted files",folder.name,[],sorted(str(p) for p in folder.rglob("*")
                                                         if p.is_file() and p not in paths and p!=index))
        return len(paths)
    n=sealed(ROOT/"paper/source",ROOT/"paper/author.sha256")
    print(n,"author fingerprints checked")
    count=0
    for q in ("q1","q2","q3","q4","q5","correctness"):
        count+=sealed(RAW/q,RAW/q/"checksums.sha256",True)
    print(count,"sealed result files checked")
    verify(compare)
    todo=[Path("PAPER_MAP.md")]
    for name in ("paper/source/data","results/derived"):
        files={p.relative_to(base) for base in (ROOT,WORK) for p in (base/name).rglob("*") if p.is_file()}
        todo.extend(sorted(files))
    for rel in todo:
        a,b=ROOT/rel,WORK/rel
        compare("File",rel,digest(a) if a.is_file() else "absent",digest(b) if b.is_file() else "absent")
        if a.is_file() and b.is_file() and digest(a)!=digest(b):
            print("".join(difflib.unified_diff(a.read_text().splitlines(True),b.read_text().splitlines(True),
                                           str(a),str(b),n=1)))
    print(len(todo),"derived files, TeX inputs and map compared by bytes, including all series")
    with tempfile.TemporaryDirectory(dir=WORK) as folder:
        for fig in ["fig4","fig5","fig6","fig7","fig8","fig_patterns"]:
            path=Path("paper/source/figures")/(fig+".pdf")
            a=render(ROOT/path,Path(folder)/"author")
            b=render(WORK/path,Path(folder)/"calculated")
            with Image.open(a) as im,Image.open(b) as calc:
                compare("Image dimensions",fig,im.size,calc.size)
                if im.size==calc.size:
                    delta=ImageChops.difference(im.convert("RGB"),calc.convert("RGB"))
                    compare("Changed pixel bounds",fig,None,delta.getbbox())
                    if delta.getbbox():
                        delta.save(WORK/(fig+"-difference.png"))
                print(fig,"144 dpi PNG",digest(a),digest(b))
    with (OUT/"literals.csv").open() as f:
        records=list(csv.DictReader(f))
    discrepancies=[r for r in records if r["status"]!="match"]
    print(len(records),"text, table and protocol comparisons,",len(discrepancies),"paper discrepancies")
    for r in discrepancies:
        print("PAPER DIFFERENCE",r["section"],"line",r["line"],r["quantity"],
              "| printed",r["printed"],"| calculated",r["unrounded"],"| expected",r["expected"])
    for item in differences:print("REPRODUCTION DIFFERENCE",item)
    print(comparisons,"reproduction checks,",len(differences),"reproduction differences")
    if differences or strict and discrepancies:
        raise SystemExit(1)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict",action="store_true",help="also fail for disagreements with author text")
    check(parser.parse_args().strict)
