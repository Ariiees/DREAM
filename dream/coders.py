"""§5.5. Keep fitted geometry fixed while pricing permitted state and direct coders."""
from copy import deepcopy
from collections import defaultdict
import numpy as np
from dream.families import grid, packed, planes, depth_lookup


def configure(preparation, source, profile):
    prep = deepcopy(preparation)
    if profile == "max":
        return prep
    if profile != "default":
        raise ValueError(f"Unknown coder profile: {profile}")
    from dream.select import sample
    from dream.message import info_for
    groups = sample(source)
    for sid, wrapper in prep["programs"].items():
        if wrapper["mode"] == "ffv1":
            wrapper["mode"] = "image-zstd"
        p = wrapper.get("program", {})
        if "state_plane_coders" in p:
            from dream import state_planes
            bodies = []
            for m in groups[int(sid)]:
                info = info_for(source,m)
                body = memoryview(m.data)[info["off"]:info["off"]+info["n"]]
                bodies.append((None,None,body,None,None))
            wrapper["program"], _ = state_planes.select(p,bodies,{},("zstd3","med"))
            continue
        if not p.get("coders") or "ffv1" not in p["coders"]:
            continue
        costs = [defaultdict(int) for _ in p["coders"]]
        for m in groups[int(sid)]:
            info = info_for(source, m)
            body = memoryview(m.data)[info["off"]:info["off"]+info["n"]]
            if p["family"] == "image_state":
                tensors = depth_lookup.decompose(p, body)[0]
            elif p["family"] == "grid":
                tensors = planes.separate(p, grid.latent(p, body))
            elif p["family"] == "packed":
                tensors = packed.separate(body, p["shape"])
            else:
                raise ValueError(f"Unsupported plane family {p['family']}")
            for prices, arr in zip(costs, tensors, strict=True):
                arr = np.ascontiguousarray(arr, dtype="u1" if arr.dtype.itemsize == 1 else "<u2")
                for coder in (("zstd3","med") if arr.ndim == 2 else ("zstd3",)):
                    prices[coder] += len(planes.compress(arr, coder, 1))
        p["coders"] = [min(prices, key=prices.get) for prices in costs]
    return prep
