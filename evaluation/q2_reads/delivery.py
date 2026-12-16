"""Open through last delivery. Only the untimed oracle pass hashes each returned wire."""
from collections import defaultdict
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
from resource import RUSAGE_SELF, RUSAGE_CHILDREN, getrusage
import sqlite3
from time import perf_counter

from baselines.mcap.reader import open_reader, native_support, native_stream
from dream.inputs import definition
from dream.reader import Reader
from dream.workloads import resolve
from evaluation.correctness.anchors import resolve_query
from evaluation.common.callbacks import Callbacks
from evaluation.common.host import io_counts

READERS = ('DREAM','MCAP-Zstd3','MCAP-Zstd19','MCAP-LZ4')
PATTERNS = ('W1','W2','W3','W4','first','topic','whole')


class Oracle:
    """The harness uses the source only to check identities and assign native ordinals."""
    def __init__(self, name, path):
        data = json.loads(path.read_bytes())
        self.names = data['topics']
        self.roles = definition(name).get('roles', {})
        self.rows = [tuple(row) for row in data['rows']]
        self.by_key = {row[:4]: i for i,row in enumerate(self.rows)}
        if len(self.by_key) != len(self.rows):
            raise ValueError('Source envelopes are not unique')
        self.topics = defaultdict(list)
        for i,row in enumerate(self.rows):
            self.topics[row[0]].append(i)

    def ordinals(self, unit):
        family = unit['pattern']
        if family == 'first':
            return (0,)
        if family == 'topic':
            return self.topics[unit['sid']]
        if family == 'whole':
            return range(len(self.rows))
        return unit['indices']


def shared(path):
    db = sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
    db.row_factory = sqlite3.Row
    return db


def support(db, roles, q):
    ids, _ = resolve(db, roles, q['family'], sid=q['sid'], anchor=q['anchor'],
                     camera=q['camera'], history=q['n'])
    if not ids:
        return ids, {}
    cols = ','.join('?' for _ in ids)
    topics = defaultdict(dict)
    for row in db.execute(f'SELECT i,sid,ts,pub,seq FROM messages WHERE i IN ({cols}) ORDER BY i', ids):
        i, sid, ts, pub, seq = row
        topics[sid][ts,pub,seq] = i
    if sum(map(len,topics.values()))!=len(ids):
        raise ValueError('Selected native identifiers are not unique')
    return ids, topics


class ObservedReader(Reader):
    """Expose the envelope already fetched by replay, without another catalog lookup."""
    def deliver_checked(self, *args, **kwargs):
        for row, wire in super().deliver_checked(*args, **kwargs):
            self.envelope = row
            yield row, wire


def dream_stream(reader, family, unit, ids):
    if family in ('first','whole','topic'):
        for i, wire in reader.replay(unit.get('sid') if family=='topic' else None):
            row = reader.envelope
            yield i, row['sid'], row['ts'], row['pub'], row['seq'], wire, row['stamp']
    else:
        for row, wire in reader.deliver_checked(ids, long_read=family=='W2'):
            yield row['i'], row['sid'], row['ts'], row['pub'], row['seq'], wire, row['stamp']


def synchronize(stack, db, sides, begin, first, native):
    sync = stack.enter_context(closing(Callbacks(sides, first)))
    if len(sides)!=2:
        return sync, {}
    sql = 'SELECT i,sid,stamp FROM messages WHERE sid IN (?,?) AND ts'
    params = (*sides,begin)
    for row in db.execute(sql+'<? ORDER BY i', params):
        sync.feed(*row)
    stamps = {}
    if native:
        stamps = {i:stamp for i,sid,stamp in db.execute(sql+'>=? ORDER BY i', params)}
    return sync, stamps


def counters():
    user = getrusage(RUSAGE_SELF)
    child = getrusage(RUSAGE_CHILDREN)
    logical, physical, overhead = io_counts()
    return user.ru_utime+child.ru_utime, user.ru_stime+child.ru_stime, logical, physical, overhead


def read_unit(paths, arm, unit, truth, *, verify=False, reader_class=ObservedReader):
    """Use the same reader calls in the timed, SHA and syscall passes."""
    family = unit['pattern']
    q = unit.get('query')
    expected = truth.ordinals(unit)
    native = arm!='DREAM'
    if not expected:
        raise ValueError('Empty delivery target')
    ties, digest = [], sha256() if verify else None
    total = 0
    root = paths[arm]
    catalog = paths['DREAM']/'catalog.sqlite'
    sync, stamps = None, None
    with ExitStack() as stack:
        if not verify:
            Path('/proc/self/clear_refs').write_text('5')
            cpu0, sys0, logical0, physical0, counter_bytes = counters()
        start = perf_counter()
        if native:
            file = stack.enter_context((root/'control.mcap').open('rb'))
            reader = open_reader(file)
            if family in ('W2','W3','W4'):
                db = stack.enter_context(closing(shared(catalog)))
        else:
            reader = stack.enter_context(reader_class(root,4))
            db = reader.db
        opened = perf_counter()
        ids = None
        if native and family in ('W3','W4'):
            ids, topics = support(db, truth.roles, q)
            stream = native_support(reader, truth.names, ids, topics)
        elif native:
            stream = native_stream(reader, truth.names, family, unit)
        else:
            if q:
                ids, _ = resolve_query(reader, q)
            stream = dream_stream(reader, family, unit, ids)
        if family=='W2':
            sync, stamps = synchronize(stack, db, truth.roles['sync'], q['begin'], expected[0], native)
        resolved = perf_counter()
        stack.callback(stream.close)
        for position, want in enumerate(expected):
            i, sid, ts, pub, seq, wire, stamp = next(stream)
            envelope = sid,ts,pub,seq
            if i is None:
                i = truth.by_key[envelope]
            if i!=want:
                if not native or ts!=truth.rows[want][1]:
                    raise ValueError(('Order mismatch', unit['key'], position, want, i))
                ties.append((position,want,i))
            row = truth.rows[i]
            if row[:4]!=envelope or len(wire)!=row[4]:
                raise ValueError(('Message mismatch',unit['key'],i))
            if verify:
                actual = sha256(wire).digest()
                if actual.hex()!=row[5]:
                    raise ValueError(('SHA mismatch',unit['key'],i))
                digest.update(i.to_bytes(8,'little')+actual)
            if sync:
                sync.feed(i,sid,stamps.get(i) if native else stamp)
            total += len(wire)
            if not position:
                first = perf_counter()
        if sync:
            sync.flush()
        last = perf_counter()
        if not verify:
            cpu1, sys1, logical1, physical1, _ = counters()
            with open('/proc/self/status') as status:
                peak = next(int(line.split()[1])*1024 for line in status if line.startswith('VmHWM:'))
        if family!='first' and next(stream, None) is not None:
            raise ValueError(('Extra delivery',unit['key']))
        if ties and sorted(t[1] for t in ties)!=sorted(t[2] for t in ties):
            raise ValueError(('Invalid permutation within timestamp',unit['key']))
        if sync and sync.result()!=unit['callbacks']:
            raise ValueError(('W2 callback mismatch', unit['key'], sync.result(), unit['callbacks']))
    out = dict(key=unit['key'], name=unit['name'], pattern=family, arm=arm, messages=len(expected),
               returned_B=total, tied_positions=len(ties), equal_time_changes=ties)
    if sync:
        out['callbacks']=unit['callbacks']
    if verify:
        out['arrival_sha256']=digest.hexdigest()
        if q and not ties and out['arrival_sha256']!=unit['SHA256']:
            raise ValueError(('Ordered membership differs', unit['key']))
    else:
        out.update(t_open=opened-start,t_resolve=resolved-start,t_first=first-start,t_last=last-start,
                   user_s=cpu1-cpu0,system_s=sys1-sys0,cpu_s=cpu1-cpu0+sys1-sys0,
                   physical_read_B=physical1-physical0,read_B=logical1-logical0-counter_bytes,
                   peak_rss_B=peak)
    return out
