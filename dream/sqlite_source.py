"""§6.1. Read selected serialized messages from a single ROS 2 SQLite object."""
from types import SimpleNamespace
from dream.bag import connect
from dream.message import Message, NS, Ref, kind
from dream.ros2 import Source


class SQLiteSource:
    encoding = "cdr"
    profile = "ros2"
    adapt = Source.adapt
    message_layout = Source.message_layout

    def __init__(self, recipe, path):
        self.db = connect(path)
        self.names = recipe["topics"]
        self.drive = recipe["name"]
        declared = [dict(id=cid, name=name, type=typ) for cid, name, typ in
                    self.db.execute("SELECT id,name,type FROM topics")]
        channels = {t["name"]: (t["id"], t["type"]) for t in declared}
        origin = self.db.execute("SELECT min(timestamp) FROM messages").fetchone()[0]
        if origin is None:
            raise ValueError("Empty SQLite recording")
        limit = origin + recipe["seconds"] * NS if "seconds" in recipe else None
        self.kinds = [kind(channels[n][1]) for n in self.names]
        inventory = {n:dict(type=channels[n][1],count=0) for n in self.names}
        self.bag = SimpleNamespace(topics=inventory)
        remap = {channels[n][0]: i for i,n in enumerate(self.names)}
        self.refs = []
        for i,c,t,n in self.db.execute("SELECT id,topic_id,timestamp,length(data) FROM messages ORDER BY timestamp,id"):
            if c in remap and (limit is None or origin <= t < limit):
                sid = remap[c]
                self.refs.append(Ref(t,t,sid,i,0,c,0,n))
                inventory[self.names[sid]]["count"] += 1
        if not self.refs:
            raise ValueError("No selected SQLite messages")
        support = [dict(shard=path.name, topics=declared)]
        metadata = dict(recording_start_ns=origin, registered_stop_ns=limit) if limit is not None else {}
        self.meta = dict(start=self.refs[0].ts,end=self.refs[-1].ts,topics=self.names,
                         kinds=self.kinds,inventory=inventory,support=support,metadata=metadata,shards=[path.name])

    def message(self, ref):
        wire = self.db.execute("SELECT data FROM messages WHERE id=?", (ref.key,)).fetchone()[0]
        return Message(*ref[:-1], wire)

    def close(self):
        self.db.close()
