"""Exercise every workload on tiny ROS 1 image, point, calibration and inertial records."""
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from contextlib import closing
from baselines.mcap.writer import write as mcap
from baselines.mcap.reader import verify_control, open_reader, native_support
from evaluation.common.archives import oracle
from dream.reader import Reader
from dream.guards import direct_wins,needs_refit
from dream.restore import restore
from dream.build import verify
from dream.layout import materialize
from dream.message import Message, NS, ros1_layout

def ros_string(value):
    return pack("<I", len(value)) + value

def sensor_wire(sid, seq, time):
    seconds, nanos = divmod(time, NS)
    header = pack("<III", seq, seconds, nanos) + ros_string(b"cam" if sid in (1,2) else b"base")
    if sid == 0:
        field = ros_string(b"x") + pack("<IBI",0,7,1)
        return header + pack("<III",1,1,1) + field + pack("<BIIIfB",0,4,4,4,float(seq),1)
    if sid == 1:
        return header + pack("<II",1,1) + ros_string(b"mono8") + pack("<BIIB",0,1,1,seq)
    if sid == 2:
        return header + pack("<II",1,1) + ros_string(b"plumb_bob") + pack("<I",0) + bytes(8*(9+9+12)+8+17)
    return header + bytes(8*(4+9+3+9+3+9))

def check_registered_ties():
    import sqlite3
    from dream.workloads import resolve

    rows = [(4,90,""), (4,90,""), (4,110,""), (4,110,""),
            (1,90,"cam"), (1,90,"cam"), (1,110,"cam"),
            (2,90,"cam"), (3,90,"cam"), (0,90,""), (0,100,""),
            (5,99,""), (5,101,"")]
    roles = {"cameras":[1], "infos":[2,3], "pose":[4,5]}
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE messages (i INTEGER PRIMARY KEY,sid,ts,stamp,frame)")
        db.executemany("INSERT INTO messages VALUES (?,?,?,?,?)",
                       ((i,sid,i,stamp,frame) for i,(sid,stamp,frame) in enumerate(rows)))
        assert resolve(db, roles, "W3", anchor=10) == ([1,2,4,8,10], [])
        assert resolve(db, roles, "W4", anchor=10, history=2) == ([1,2,9,10], [])


def main():
    check_registered_ties()
    kinds = ["LiDAR","Camera","Other","Other"]
    schemas = ["PointCloud2","Image","CameraInfo","Imu"]
    names = ["/scan","/image","/calibration","/imu"]
    streams = [dict(name=n,sid=i,kind=kinds[i],schema=schemas[i]) for i,n in enumerate(names)]
    inventory = {n:{"type":"sensor_msgs/msg/"+s} for n,s in zip(names,schemas,strict=True)}
    msgs = []
    for i in range(12):
        for sid in (3,2,1,0):
            stamp = (i+1)*NS + (1_000_000 if sid == 1 else 0)
            ordinal = len(msgs)
            ts = (i+1)*NS + ordinal
            msgs.append(Message(ts,ts,sid,ordinal,0,sid+1,0,sensor_wire(sid,i,stamp)))
    meta = dict(start=msgs[0].ts,end=msgs[-1].ts,topics=names,kinds=kinds,inventory=inventory,support=[])
    src = SimpleNamespace(drive="fixture", profile="ros1",encoding="ros1",names=names,kinds=kinds,meta=meta,bag=SimpleNamespace(topics=inventory),refs=msgs,message=lambda r:r,message_layout=lambda m:ros1_layout(kinds[m.sid],m.data))
    roles = dict(cameras=[1],clouds=[0],infos=[2],pose=[3],sync=[0,1])
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)
        src.meta["roles"]=roles
        materialize(src,dest/"archive",dict(programs={s:dict(mode="zstd") for s in range(4)},thresholds={s:.05 for s in range(4)}))
        verify(src,dest/"archive")
        mcap(src,dest/"shared.mcap","MCAP-Zstd3")
        truth,_=oracle(src)
        result=verify_control(dest/"shared.mcap",names,[(*r[:5],r[5].hex()) for r in truth])
        assert result['verified_messages']==len(msgs) and result['validate_crcs']
        with Reader(dest/"archive") as rd,(dest/"shared.mcap").open("rb") as file:
            control=open_reader(file)
            for family,opts in (("W1",dict(sid=1,begin=NS,end=3*NS)),("W2",dict(begin=11*NS)),
                                ("W3",dict(anchor=23)),("W4",dict(anchor=43,history=3))):
                indices,missing=rd.resolve(family,**opts)
                assert indices and indices==sorted(set(indices)) and not missing
                want=[(i,msgs[i].data) for i in indices]
                assert list(rd.deliver(indices))==want
                topics={}
                for i in indices:
                    sid,ts,pub,seq,*_=truth[i]
                    topics.setdefault(sid,{})[ts,pub,seq]=i
                assert [(r[0],r[5]) for r in native_support(control,names,indices,topics)]==want
            assert rd.resolve("W4",anchor=3,history=5)[1]==["scan history"]
            from unittest.mock import patch
            import os
            topic = [i for i, row in enumerate(msgs) if row.sid == 1]
            statements = []
            rd.db.set_trace_callback(statements.append)
            with patch("dream.read_plan.os.pread", wraps=os.pread) as fetch:
                assert list(rd.deliver(iter(topic), long_read=True, topic=1)) == [(i,msgs[i].data) for i in topic]
                assert fetch.call_count == 1
            assert sum("join records" in query.lower() for query in statements) == 1
            requested = [topic[-1],topic[0],topic[0]]
            with patch("dream.read_plan.os.pread", wraps=os.pread) as fetch:
                assert list(rd.deliver(iter(requested))) == [(i,msgs[i].data) for i in requested]
                # The requested endpoints fit one selective block. The gap is never decoded.
                lo, end = rd.db.execute(
                    "select min(off), max(off+bytes) from records where sid=1").fetchone()
                fetch.assert_called_once_with(rd.fds[1], end-lo, lo)
            assert list(rd.deliver(iter(()))) == []
            repeated = [*topic, topic[0], topic[1], topic[0]]
            with patch("dream.read_plan.WINDOW_BYTES", 2 * len(msgs[topic[0]].data)):
                assert list(rd.deliver(repeated, long_read=True, topic=1)) == [
                    (i, msgs[i].data) for i in repeated]
        # Exercise zero, missing clocks and an equal-distance image tie directly in the catalog.
        import sqlite3
        db=sqlite3.connect(dest/"archive/catalog.sqlite")
        db.row_factory=sqlite3.Row
        from dream.workloads import resolve
        db.execute("update messages set stamp=null")
        assert "anchor sensor time" in resolve(db,roles,"W3",anchor=7)[1]
        db.executemany("update messages set stamp=? where i=?",[(0,7),(-1,2),(1,6)])
        tied,missing=resolve(db,roles,"W3",anchor=7)
        assert tied==[2,7] and "anchor sensor time" not in missing
        db.rollback()
        db.execute("update messages set sha=zeroblob(32) where i=0")
        db.commit()
        db.close()
        with Reader(dest/"archive", 1) as rd:
            try:
                list(rd.deliver([0]))
            except ValueError as e:
                assert "ordinal 0" in str(e)
            else:
                raise AssertionError("Worker accepted a corrupt catalog digest")
        assert not direct_wins(4,3,[b"x"]) and direct_wins(5,3,[b"x"])
        assert needs_refit(6,100,.05) and not needs_refit(5,100,.05)
        assert restore(b"a",b"\x03",b"\x01",b"z")==b"a\x02z"
        print("48 messages, four workload families, official MCAP, time ties and guards verified.")

if __name__ == "__main__":
    main()
