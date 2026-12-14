"""§5.3. Resolve the registered W1–W4 support and missing inputs under both clocks."""


def resolve(db, roles, family, sid=None, begin=None, end=None, anchor=None, history=5, camera=None):
    if family == "W1":
        rows = db.execute("SELECT i FROM messages WHERE sid=? AND ts>=? AND ts<? ORDER BY ts,i",
                          (sid, begin, end))
        return [r[0] for r in rows], []
    if family == "W2":
        rows = db.execute("SELECT i FROM messages WHERE ts>=? ORDER BY i", (begin,))
        return [r[0] for r in rows], []
    if family not in ("W3", "W4") or history < 1:
        raise ValueError("Invalid workload or history size")
    root = db.execute("SELECT i,sid,ts,stamp FROM messages WHERE i=?", (anchor,)).fetchone()
    if root is None:
        raise ValueError(f"Missing anchor {anchor}")

    missing = set()
    if family == "W4":
        scans = db.execute(
            "SELECT i,stamp FROM messages WHERE sid=? AND (ts,i)<=(?,?) ORDER BY ts DESC,i DESC LIMIT ?",
            (root["sid"] if sid is None else sid, root["ts"], root["i"], history)).fetchall()
        selected = {r["i"] for r in scans}
        ticks = {r["stamp"] for r in scans}
        if len(scans) < history:
            missing.add("scan history")
    else:
        if camera is None:
            camera = next((s for s in roles.get("cameras", []) if s != root["sid"]), None)
        t = root["stamp"]
        if t is None:
            return [], ["anchor sensor time", "nearest image"]
        candidates = []
        for op, order in (("<=", "DESC"), (">=", "ASC")):
            row = db.execute(f"SELECT stamp FROM messages WHERE sid=? AND stamp{op}? "
                             f"ORDER BY stamp {order} LIMIT 1", (camera, t)).fetchone()
            if row is not None:
                candidates.append(row[0])
        if not candidates:
            return [], ["nearest image"]
        nearest = min(candidates, key=lambda k: (abs(k - t), k))
        image = db.execute("SELECT i,frame FROM messages WHERE sid=? AND stamp=? ORDER BY i LIMIT 1",
                           (camera, nearest)).fetchone()
        selected = {root["i"], image["i"]}
        ticks = {t, nearest}
        infos = roles.get("infos", [])
        cal = None
        if infos:
            params = ",".join("?" for _ in infos)
            cal = db.execute(f"SELECT i FROM messages WHERE sid IN ({params}) AND frame=? AND stamp<=? "
                             "ORDER BY stamp DESC,i DESC LIMIT 1", (*infos, image["frame"], nearest)).fetchone()
        if cal is None:
            missing.add("calibration")
        else:
            selected.add(cal[0])

    if None in ticks:
        missing.add("anchor sensor time")
        ticks.discard(None)
    poses = roles.get("pose", [])
    for t in ticks:
        for predicate, label in (("stamp<=? ORDER BY stamp DESC,i DESC", "preceding pose or IMU"),
                                 ("stamp>? ORDER BY stamp,i", "following pose or IMU")):
            row = None
            if poses:
                row = db.execute(f"SELECT i FROM messages WHERE sid=? AND {predicate} LIMIT 1",
                                 (poses[0], t)).fetchone()
            if row is None:
                missing.add(label)
            else:
                selected.add(row[0])
    return sorted(selected), sorted(missing)
