"""Selective Best-per-topic delivery using each stored topic index and GOP boundary."""
from bisect import bisect_right
from collections import defaultdict
from contextlib import closing
from heapq import merge
from itertools import accumulate
import json
import zstandard as zs
from baselines.best_per_topic import NATIVE,decode_packet
from baselines.codecs.sensor import decode_gop
from baselines.mcap_reader_parallel import IndexedMCAP

class BestReader:
    def __init__(self,path):
        self.path=path
        self.topics=[]
        self.location={}
        meta=json.loads(zs.decompress((path/"catalog.zst").read_bytes()))
        for sid,_ in enumerate(meta["topics"]):
            idx=json.loads(zs.decompress((path/f"{sid}.index.zst").read_bytes()))
            if sid!=idx["sid"]:
                raise ValueError("Topic index identity differs")
            for j,row in enumerate(idx["rows"]):
                self.location[row[0]]=(sid,j)
            if idx["mode"] not in NATIVE:
                idx["offsets"]=[0,*accumulate(idx["sizes"])]
                idx["ends"]=list(accumulate(idx.get("gop_lengths",[1]*len(idx["sizes"]))))
            self.topics.append(idx)

    def topic(self,sid,indices):
        idx=self.topics[sid]
        if idx["mode"] in NATIVE:
            with closing(IndexedMCAP(self.path/f"{sid}.mcap")) as rd:
                for j,m in rd.records(indices):
                    row=idx["rows"][j]
                    if (row[1],row[2],row[6])!=(m.log_time,m.publish_time,m.sequence):
                        raise ValueError("Best MCAP envelope differs")
                    yield row[0],sid,row,m.data
            return
        groups=defaultdict(set)
        for j in indices:
            groups[bisect_right(idx["ends"],j)].add(j)
        with (self.path/f"{sid}.bin").open("rb") as f:
            for group,selected in sorted(groups.items()):
                f.seek(idx["offsets"][group])
                n=idx["sizes"][group]
                blob=f.read(n)
                if len(blob)!=n:
                    raise EOFError("Short topic packet")
                begin=idx["ends"][group-1] if group else 0
                end=idx["ends"][group]
                layouts=([idx["layouts"][k] for k in idx["profiles"][begin:end]]
                         if "layouts" in idx else [None]*(end-begin))
                wires=(decode_gop(blob,layouts) if "gop_lengths" in idx else [decode_packet(idx["mode"],blob,layouts[0])])
                for j,wire in zip(range(begin,end),wires,strict=True):
                    if j in selected:
                        row=idx["rows"][j]
                        yield row[0],sid,row,wire

    def deliver(self,indices):
        groups=defaultdict(list)
        for i in indices:
            sid,j=self.location[i]
            groups[sid].append(j)
        yield from merge(*(self.topic(s,js) for s,js in groups.items()),key=lambda r:r[0])
