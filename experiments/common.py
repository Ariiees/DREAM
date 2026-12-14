"""Input selection, run directories and receipt serialization for the v17 experiments."""
import argparse
import csv
import gzip
import json
import os
import platform
import tempfile
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
from data.fetch import fetch,manifest
from dream.inputs import recording

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"results/raw"
PROFILES=("default","max","direct-max","Best","MCAP-Zstd3","MCAP-Zstd19","MCAP-LZ4")

def read(path):
    return json.loads(path.read_text())

def rows(name):
    p=RAW/name
    with (gzip.open(p,"rt",newline="") if p.suffix==".gz" else p.open(newline="")) as fp:
        yield from csv.DictReader(fp)

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",dir=path.parent,delete=False) as fp:
        try:
            json.dump(value,fp,indent=2,allow_nan=False)
            fp.write("\n")
        except BaseException:
            Path(fp.name).unlink(missing_ok=True)
            raise
    os.replace(fp.name,path)

def cli(script,add=None):
    cfg=read(Path(script).with_name("config.yaml"))
    p=argparse.ArgumentParser(description=cfg["description"])
    p.add_argument("--data",type=Path,default=Path("local/data"),help="root containing one folder per dataset")
    p.add_argument("--work",type=Path,default=Path("local/work"),help="materialize archives on this filesystem")
    p.add_argument("--recording",choices=cfg["recordings"],action="append",help="may be repeated")
    p.add_argument("--per-topic",type=int,help="first N selected messages on each topic, for an excerpt")
    p.add_argument("--keep",action="store_true",help="keep the physical archives after the run")
    if "profiles" in cfg:
        p.add_argument("--profiles",nargs="+",choices=PROFILES,default=cfg["profiles"])
        p.add_argument("--refit",action="store_true",help="discover new fits instead of using the recorded decisions")
    if add:
        add(p)
    args=p.parse_args()
    if args.per_topic is not None and args.per_topic<1:
        p.error("--per-topic must be positive")
    return cfg,args

def new_run(cfg,args):
    parent=RAW/"rerun"/cfg["question"]
    parent.mkdir(parents=True,exist_ok=True)
    now=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest=Path(tempfile.mkdtemp(prefix=now+"-",dir=parent))
    meta={k:(str(v) if isinstance(v,Path) else [str(x) if isinstance(x,Path) else x for x in v] if isinstance(v,list) else v) for k,v in vars(args).items()}
    write(dest/"run.json",dict(question=cfg["question"],options=meta,platform=platform.platform(),
                               affinity=sorted(os.sched_getaffinity(0)),complete=False))
    print("Results",dest,flush=True)
    return dest

@contextmanager
def working(args,name):
    args.work.mkdir(parents=True,exist_ok=True)
    if args.keep:
        path=Path(tempfile.mkdtemp(prefix=name+"-",dir=args.work))
        print("Archive directory",path,flush=True)
        yield path
    else:
        with tempfile.TemporaryDirectory(prefix=name+"-",dir=args.work) as path:
            yield Path(path)

def finish(dest,extra=None):
    meta=read(dest/"run.json")
    meta.update(complete=True,**(extra or {}))
    write(dest/"run.json",meta)

def execute(script,measure,add=None,aggregate=None):
    cfg,args=cli(script,add)
    dest=new_run(cfg,args)
    outputs={}
    for name in dict.fromkeys(args.recording or cfg["recordings"]):
        source_dir=fetch(name,args.data,os.environ.get("VEHICLE_DATA_URL"))
        src=recording(name,source_dir,per_topic=args.per_topic)
        src.drive={"tum-freiburg3-far":"Freiburg3-far","openloris-office":"OpenLORIS-office1-1",
                   "minimal-circles":"Minimal-circles-02"}.get(name,src.drive)
        try:
            with working(args,name) as folder:
                obj=measure(src,name,folder,args,dest)
                obj.update(recording=name,case=src.drive,per_topic=args.per_topic,
                           messages=len(src.refs),duration_s=(src.meta["end"]-src.meta["start"])/1e9)
                write(dest/(name+".json"),obj)
                outputs[name]=obj
                print(name,len(src.refs),"messages",flush=True)
        finally:
            src.close()
    if aggregate:
        write(dest/"summary.json",aggregate(outputs))
    finish(dest)
