"""§§4–5. Fit once, compare exact candidates, materialize and verify before publishing."""
from collections import defaultdict
from pathlib import Path
from time import process_time
from tempfile import TemporaryDirectory
from baselines.best_per_topic.prices import measure
from baselines.best_per_topic import candidates, NATIVE
from baselines.best_per_topic.codecs import sensor
from dream.message import info_for
from dream.coders import configure
from dream.layout import materialize
from dream.select import discover
from dream.verify import verify


def build(source, destination, profile="default", fitted=None, fitting=True, deployed=None):
    start_cpu = process_time()
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if deployed is not None and fitting:
        prep = deployed.copy()
    elif fitting:
        prep = configure(fitted or discover(source), source, profile)
    else:
        sids = {r.sid for r in source.refs}
        prep = dict(programs={s:{"mode":"zstd"} for s in sids}, thresholds={s:1 for s in sids})
    groups = defaultdict(list)
    for i,r in enumerate(source.refs):
        groups[r.sid].append((i,r))
    with TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp)
        choices = {} if deployed is None else dict(deployed["direct_formats"])
        for sid, refs in (groups.items() if deployed is None else ()):

            m = source.message(refs[0][1])
            info = info_for(source,m)
            if not info:
                continue
            modes = (*candidates(source.kinds[sid]), *sensor.options(info))
            prices = {}
            for mode in modes:
                if mode in NATIVE or sensor.base(mode) == sensor.VIDEO:
                    continue
                if profile == "default" and mode not in ("transpose+Zstd3","per-message Zstd19"):
                    continue
                price = measure(source,sid,refs,mode,stage)
                if price["status"] == "verified":
                    prices[mode] = price["bytes"]
            if prices:
                choices[sid] = min(prices, key=lambda k:(prices[k],k))
        prep["direct_formats"] = choices
        prep["profile"] = profile
        archive = stage / "archive"
        stats = materialize(source, archive, prep)
        verify_start = process_time()
        result = verify(source, archive)
        stats["verify_cpu_s"] = process_time() - verify_start
        stats["complete_cpu_s"] = process_time() - start_cpu
        if stats["ordered_SHA"] != result["ordered_sha256"]:
            raise ValueError("Reopened ordered digest differs")
        archive.rename(destination)
    return stats
