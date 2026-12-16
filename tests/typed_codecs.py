"""Exercise exact typed-array adapters on tiny image, depth and padded point records."""
import numpy as np
from baselines.best_per_topic.codecs import sensor

def check(wire, layout):
    for mode in sensor.options(layout):
        if sensor.base(mode) == sensor.VIDEO:
            packet = sensor.encode_gop(mode, [(wire,layout),(wire,layout)])
            assert list(sensor.decode_gop(packet, [layout,layout])) == [wire,wire], mode
        else:
            packet = sensor.encode(mode,wire,layout)
            assert sensor.decode(mode,packet,layout) == wire, mode

def main():
    for enc,typ,ch in [("rgb8","u1",3),("16UC1","<u2",1),("32FC1","<f4",1)]:
        pixels=np.arange(16*16*ch,dtype=typ).reshape(16,-1).view("u1")
        rows=np.pad(pixels,((0,0),(0,2)),constant_values=127)
        check(b"p"+rows.tobytes()+b"s",dict(off=1,n=rows.nbytes,h=16,w=16,step=rows.shape[1],enc=enc))
    xyz=np.arange(24,dtype="<f4").reshape(8,3).view("u1")
    table=np.pad(xyz,((0,0),(0,2)),constant_values=93)
    block=table.tobytes()+b"pad"
    check(b"p"+block+b"s",dict(off=1,n=len(block),h=1,w=8,step=14,row=len(block),fields={"x":[0,7],"y":[4,7],"z":[8,7]}))

if __name__=="__main__":
    main()
