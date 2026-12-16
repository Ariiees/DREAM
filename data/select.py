"""Select the registered streams, recorder interval and optional smoke excerpt."""
from collections import Counter
from dream.message import NS


def select(source, recipe, per_topic=None):
    start = recipe.get("start_ns", source.refs[0].ts)
    end = recipe.get("end_ns", source.refs[-1].ts) + 1
    if "seconds" in recipe:
        end = min(end, start + recipe["seconds"] * NS)
    seen = Counter()
    keep = []
    for ref in source.refs:
        if start <= ref.ts < end and (per_topic is None or seen[ref.sid] < per_topic):
            seen[ref.sid] += 1
            keep.append(ref)
    if not keep:
        raise ValueError("Selection contains no messages")
    if any(key in recipe for key in ("seconds", "start_ns", "end_ns")):
        for sid, name in enumerate(source.names):
            source.bag.topics[name]["count"] = seen[sid]
    source.refs = keep
    source.meta.update(start=keep[0].ts, end=keep[-1].ts)
    return source
