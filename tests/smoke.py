"""Tier A. Build from real TUM messages, run W1–W4, then verify against the bag."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from data.fetch import fetch

CASE = "tum-freiburg3-far"
ORDER = "ddbac0061a2e23e8d7e9b25298b67a3b7b9e426a54aa28eb8819b6a7647c5bf9"
QUERIES = [
    (["W1","--topic","1","--begin","1341840839193568453","--end","1341840839261717587"],
     3,"3d479b8a9c6c3a25b3b4a1ea8f8eb3e05cb1a8303ebfa81f73ea9a19f991df52"),
    (["W2","--begin","1341840839193463222"],
     12,"55cd684d501da1e35c8cf009faee87ff2eaffa082070380525d653556a8324e0"),
    (["W3","--anchor","14"],3,"5008ecb04c1938849007b3384be34bf1d48d4b447dd0458d3561295de58e65fc"),
    (["W4","--anchor","14","--history","3"],3,"3d479b8a9c6c3a25b3b4a1ea8f8eb3e05cb1a8303ebfa81f73ea9a19f991df52"),
]

def cli(*arguments):
    return json.loads(subprocess.check_output([sys.executable,"-m","dream.cli",*map(str,arguments)],text=True))

def smoke(source,archive):
    cli("build",CASE,source,archive,"--paper-programs","--per-topic",3)
    size=sum(p.stat().st_size for p in archive.iterdir() if p.is_file())
    if size!=1831391:
        raise ValueError(f"Smoke archive occupies {size} bytes, expected 1831391")
    for arguments,count,digest in QUERIES:
        r=cli("read",archive,*arguments)
        missing=[] if arguments[0] in ("W1","W2") else ["following pose or IMU","preceding pose or IMU"]
        if (r["messages"],r["ordered_payload_sha256"],r["missing_support"])!=(count,digest,missing):
            raise ValueError((arguments[0],r))
        print(f"{arguments[0]}  {count} messages  {digest}")
    r=cli("verify",archive,"--dataset",CASE,"--input",source,"--per-topic",3)
    if r!=dict(messages=15,ordered_sha256=ORDER):
        raise ValueError(r)
    print(f"{size} archive bytes, 15 source messages verified, ordered SHA-256 {ORDER}")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=Path("local/data"))
    p.add_argument("--work",type=Path,default=Path("local/work"))
    a=p.parse_args()
    source=fetch(CASE,a.data)
    a.work.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=a.work) as folder:
        smoke(source,Path(folder)/"archive")
