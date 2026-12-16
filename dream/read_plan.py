"""§5.3–5.5. Resolve catalog ranges and overlap bounded file reads with ordered reconstruction."""
from collections import defaultdict
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from threading import Lock
import json
import os

BLOCK_BYTES = 16 << 20
SELECTIVE_GAP = 256 << 10
WINDOW_BYTES = 128 << 20
MAX_JOBS = 4096
DECODE_BATCH_BYTES = 8 << 20
DECODE_BATCH_RECORDS = 32
QUERY_GAP = 8

JOIN = """select m.*,r.sid as record_sid,r.off as file_off,r.bytes as stored_bytes,
                 r.mode,r.pre,r.post,r.sizes from messages m join records r on r.id=m.rec
                 where m.i between ? and ?"""
RANGE = JOIN + " order by m.i"
TOPIC_RANGE = JOIN + " and m.sid=? order by m.i"


@dataclass(frozen=True, slots=True)
class Extent:
    id: int
    sid: int
    off: int
    size: int
    mode: str
    pre: int
    post: int
    parts: tuple


@dataclass(slots=True)
class Entry:
    row: object
    record: Extent
    deps: tuple


def ranges(indices, long_read):
    ordered = sorted(indices)
    if not ordered:
        return
    first = last = ordered[0]
    for i in ordered[1:]:
        if not long_read and i - last > QUERY_GAP:
            yield first, last
            first = i
        last = i
    yield first, last


def catalog(db, targets, long_read, topic):
    entries, records = {}, {}

    def load(wanted, first_pass=False):
        for lo, hi in ranges(wanted, long_read and first_pass):
            if first_pass and topic is not None:
                cursor = db.execute(TOPIC_RANGE, (lo, hi, topic))
            else:
                cursor = db.execute(RANGE, (lo, hi))
            for row in cursor:
                i = row["i"]
                if i not in wanted:
                    continue
                rid = row["rec"]
                if rid not in records:
                    sizes = tuple(tuple(part) for part in json.loads(row["sizes"]))
                    rec = Extent(rid, row["record_sid"], row["file_off"], row["stored_bytes"],
                                 row["mode"], row["pre"], row["post"], sizes)
                    if min(rec.off, rec.size, rec.pre, rec.post) < 0 or any(n < 0 for g in sizes for n in g):
                        raise ValueError(f"Invalid record extent {rid}")
                    if rec.pre + rec.post + sum(map(sum, sizes)) != rec.size:
                        raise ValueError(f"Incorrect section lengths in record {rid}")
                    records[rid] = rec
                deps = tuple(tuple(edge) for edge in json.loads(row["deps"] or "[]"))
                rec = records[rid]
                if rec.sid != row["sid"] or row["n"] < 0 or any(len(e) != 4 or not 0 <= e[1] < i for e in deps):
                    raise ValueError(f"Invalid catalog entry {i}")
                entries[i] = Entry(row, rec, deps)
        missing = wanted - entries.keys()
        if missing:
            raise IndexError(f"Missing requested ordinal {min(missing)}")

    required = set(targets)
    first = True
    while required:
        load(required, first)
        first = False
        required = {edge[1] for i in required for edge in entries[i].deps if edge[1] not in entries}
    for entry in entries.values():
        for sid, dep, off, n in entry.deps:
            row = entries[dep].row
            if sid != row["sid"] or min(n, off) < 0 or off+n > row["n"]:
                raise ValueError(f"Invalid dependency slice at ordinal {row['i']}")
    return entries


def windows(targets, entries):
    members, ordered, charged = set(), [], 0
    for i in targets:
        extra = set()
        stack = [i]
        while stack:
            j = stack.pop()
            if j not in members and j not in extra:
                extra.add(j)
                stack.extend(edge[1] for edge in entries[j].deps)
        charge = sum(entries[j].row["n"] for j in extra)
        if ordered and (charged+charge > WINDOW_BYTES or len(members)+len(extra) > MAX_JOBS):
            yield ordered, members, charged
            members, ordered = set(), []
            # A predecessor in the preceding window can be needed again.
            stack = [i]
            while stack:
                j = stack.pop()
                if j not in members:
                    members.add(j)
                    stack.extend(edge[1] for edge in entries[j].deps)
            charged = sum(entries[j].row["n"] for j in members)
        else:
            members.update(extra)
            charged += charge
        ordered.append(i)
    if ordered:
        yield ordered, members, charged


def read_extent(fd, off, size):
    first = os.pread(fd, size, off)
    if len(first) == size:
        return first
    parts = bytearray(first)
    while len(parts) < size:
        more = os.pread(fd, size-len(parts), off+len(parts))
        if not more:
            raise EOFError("Truncated topic file")
        parts.extend(more)
    return bytes(parts)


def blocks(records, sequential):
    segment = []
    max_gap = 0 if sequential else SELECTIVE_GAP
    for rec in sorted(records, key=lambda r: r.off):
        if segment and (not 0 <= rec.off - (segment[-1].off + segment[-1].size) <= max_gap
                        or rec.off+rec.size-segment[0].off > BLOCK_BYTES):
            yield segment
            segment = []
        segment.append(rec)
    if segment:
        yield segment


def decode_when_ready(pool, decode, rec, group, data, dependencies):
    """Dispatch from the last completed prerequisite without blocking a decode worker."""
    waiting = [f for f in (data, *dependencies.values()) if not f.done()]
    if not waiting:
        return pool.submit(decode, rec, group, data, dependencies)

    result = Future()
    remaining = len(waiting)
    lock = Lock()

    def run():
        try:
            result.set_result(decode(rec, group, data, dependencies))
        except BaseException as exc:
            result.set_exception(exc)

    def available(_):
        nonlocal remaining, job
        with lock:
            remaining -= 1
            if remaining:
                return
            # Release the callback's references to buffers and dependencies.
            launch, job = job, None
        try:
            pool.submit(launch)
        except BaseException as exc:
            result.set_exception(exc)

    job = run
    for future in waiting:
        future.add_done_callback(available)
    return result


class Pipeline:
    def __init__(self, files, cores, decode):
        self.files = files
        self.cores = cores
        self.workers = ThreadPoolExecutor(cores, thread_name_prefix="dream-decode")
        self.readers = {}
        self.decode = decode
        self.bytes = 0

    def prefetch(self, records, sequential):
        ready = {r.id: Future() for r in records}
        by_file = defaultdict(list)
        for rec in records:
            by_file[rec.sid].append(rec)

        def feed(sid, extents):
            try:
                fd = self.files[sid]
                hint = os.POSIX_FADV_SEQUENTIAL if sequential else os.POSIX_FADV_RANDOM
                os.posix_fadvise(fd, 0, 0, hint)
                for group in blocks(extents, sequential):
                    off = group[0].off
                    size = group[-1].off+group[-1].size-off
                    data = memoryview(read_extent(fd, off, size))
                    self.bytes += size
                    for r in group:
                        first = r.off-off
                        ready[r.id].set_result(data[first:first+r.size])
            except BaseException as exc:
                for r in extents:
                    if not ready[r.id].done():
                        ready[r.id].set_exception(exc)

        for sid, extents in by_file.items():
            if sid not in self.readers:
                self.readers[sid] = ThreadPoolExecutor(1, thread_name_prefix=f"dream-io-{sid}")
            self.readers[sid].submit(feed, sid, extents)
        return ready

    def submit(self, members, entries, ready, tasks, sequential):
        groups = defaultdict(list)
        for i in sorted(members):
            groups[entries[i].record].append(entries[i])

        if not sequential:
            for rec, group in groups.items():
                deps = {dep: tasks[dep] for entry in group for _, dep, _, _ in entry.deps}
                task = decode_when_ready(self.workers, self.decode, rec, group, ready[rec.id], deps)
                for entry in group:
                    tasks[entry.row["i"]] = task
            return tasks

        def decode_batch(batch):
            decoded = {}
            for rec, group, dependencies in batch:
                decoded.update(self.decode(rec, group, ready[rec.id], dependencies))
            return decoded

        def dispatch(batch):
            future = self.workers.submit(decode_batch, batch)
            for _, group, _ in batch:
                for entry in group:
                    tasks[entry.row["i"]] = future

        limit = min(DECODE_BATCH_RECORDS, max(1, len(groups) // self.cores))
        pending, size = [], 0
        for rec, group in groups.items():
            refs = {dep for entry in group for _, dep, _, _ in entry.deps}
            charge = sum(entry.row["n"] for entry in group)
            if pending and (refs or len(pending) >= limit or size + charge > DECODE_BATCH_BYTES):
                dispatch(pending)
                pending, size = [], 0
            pending.append((rec, group, {dep: tasks[dep] for dep in refs}))
            size += charge
        if pending:
            dispatch(pending)
        return tasks

    def deliver(self, targets, entries, sequential):
        if not targets:
            return
        selected = None
        if not sequential:
            selected = self.prefetch({v.record for v in entries.values()}, False)

        def carry(previous, i):
            # Keep just this verified predecessor when the record held several wires.
            result = Future()
            def extract(task):
                try:
                    result.set_result({i:task.result()[i]})
                except BaseException as exc:
                    result.set_exception(exc)
            previous.add_done_callback(extract)
            return result

        def schedule(batch, prior_tasks, prior_reads):
            order, members, charge = batch
            tasks = {i:carry(prior_tasks[i],i) for i in members if i in prior_tasks}
            new_members = members - tasks.keys()
            if selected is None:
                records = {entries[i].record for i in new_members}
                ready = {r.id:prior_reads[r.id] for r in records if r.id in prior_reads}
                ready.update(self.prefetch([r for r in records if r.id not in ready], True))
            else:
                ready = selected
            return order, self.submit(new_members, entries, ready, tasks, sequential), ready, charge

        batches = iter(windows(targets, entries))
        current = schedule(next(batches), {}, {})
        waiting = next(batches, None)
        while current is not None:
            order, tasks, ready, charge = current
            ahead = None
            if waiting is not None and charge+waiting[2] <= 2*WINDOW_BYTES:
                ahead = schedule(waiting, tasks, ready)
                waiting = None
            last_use = {i: position for position, i in enumerate(order)}
            keep = waiting[1] if waiting is not None else ()
            for position, i in enumerate(order):
                # Dependents already hold their future. Retain an output for an
                # unscheduled next window or another delivery of this ordinal.
                task = tasks.pop(i) if position == last_use[i] and i not in keep else tasks[i]
                yield entries[i].row, task.result()[i]
            del task
            if ahead is not None:
                current = ahead
                waiting = next(batches, None)
            elif waiting is not None:
                current = schedule(waiting, tasks, ready)
                waiting = next(batches, None)
            else:
                current = None
            del tasks, ready, order

    def close(self):
        for reader in self.readers.values():
            reader.shutdown(wait=True)
        self.workers.shutdown(wait=True)
