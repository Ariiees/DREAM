"""One full randomized block. The service captures configuration outside the timed span."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import argparse
import json
import mmap
import os
import time

from environment.residency import cache_files
from evaluation.common.host import affinity
from .delivery import READERS, Oracle, read_unit
from .sources import save


def inputs(archive, arm):
    if arm == 'DREAM':
        return sorted(archive[arm].glob('*.bin')) + [archive[arm]/'catalog.sqlite']
    return [archive[arm]/'control.mcap',archive['DREAM']/'catalog.sqlite']


def residency(files, warm):
    for attempt in range(1,11):
        state = cache_files(files,'warm' if warm else 'cold')
        if state['pages'] and state['resident']==(state['pages'] if warm else 0):
            return dict(pages=state['pages'],resident=state['resident'],attempts=attempt)
        time.sleep(0.05*attempt)
    raise OSError(('Page cache check', files, state))


@contextmanager
def direct_file(root, size):
    if not size:
        yield None
        return
    if size not in (192,256,384):
        raise ValueError('Unregistered purge size')
    length = 8 << 20
    fd = os.open(root/'purge.bin', os.O_RDONLY | os.O_DIRECT)
    try:
        info = os.fstat(fd)
        if info.st_size<size << 20 or info.st_dev!=root.stat().st_dev:
            raise ValueError('Purge file missing or too short')
        with mmap.mmap(-1,length) as buffer:
            def purge():
                for offset in range(0, size<<20, length):
                    if os.preadv(fd,[buffer],offset)!=length:
                        raise OSError('Incomplete direct purge')
                return size<<20
            yield purge
    finally:
        os.close(fd)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def execute(plan, archive, output, label, size, *, dry=False, handshake=False):
    tasks = {t['key']:t for t in json.loads((plan/'units.json').read_text())}
    order = json.loads((plan/'schedule.json').read_text())[label]
    warm = label=='memory'
    hdd = label=='pilot' or label.startswith('HDD')
    if hdd!=bool(size):
        raise ValueError('Device and purge protocol disagree')
    names = {tasks[key]['name'] for key, *_ in order}
    sources = {n:Oracle(n,plan/'source'/n/'oracle.json') for n in sorted(names)}
    folders = {n:{a:archive/n/a for a in READERS} for n in names}
    if not dry:
        for name,paths in folders.items():
            for arm in READERS:
                for f in inputs(paths,arm):
                    info = f.stat()
                    if info.st_dev!=archive.stat().st_dev or (hdd and info.st_ino==(archive/'purge.bin').stat().st_ino):
                        raise ValueError(('Unexpected file placement',f))
    with affinity(4) as cpus, direct_file(archive,0 if dry else size) as purge:
        if not dry and (len(cpus)!=4 or set(os.sched_getaffinity(0))!=set(cpus)):
            raise ValueError(('Physical CPU assignment',cpus))
        save(output/'ready.json',dict(utc=timestamp(),cores=cpus,block=label,purge_MiB=size,
             mcap=version('mcap'),trials=len(order),dry=dry,governor=[
             g.read_text().strip() if g.exists() else "unavailable"
             for cpu in cpus for g in [Path(f'/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_governor')]]))
        if handshake:
            while not (output/'go').exists():
                if (output/'stop-before-start').exists():
                    raise RuntimeError('No valid host clearance')
                time.sleep(.1)
        started = timestamp()
        with (output/'trials.jsonl').open('x',buffering=1) as log:
            for position,(key,arm,*repeat) in enumerate(order):
                unit = tasks[key]
                name = unit['name']
                truth = sources[name]
                paths = folders[name]
                if dry:
                    expected = truth.ordinals(unit)
                    if not expected or unit.get('messages',len(expected))!=len(expected):
                        raise ValueError(('Unit coverage',key))
                    result = dict(key=key,arm=arm,messages=len(expected),dry=True)
                else:
                    state = residency(inputs(paths, arm),warm)
                    state['purge_B'] = purge() if purge else 0
                    result = read_unit(paths,arm,unit,truth)
                    result['cache'] = state
                result.update(position=position,block=label,repeat=repeat[0] if repeat else int(label.endswith('-agreement'))+1,
                              finished_utc=timestamp())
                print(json.dumps(result,separators=(',',':')),file=log)
                if not dry and warm and result['physical_read_B']!=0:
                    raise OSError(('Physical read during memory pass',key,arm,result['physical_read_B']))
                if not dry and warm:
                    # Release the previous resident set outside every timed span.
                    # Otherwise a full pass cycles more than twice physical RAM.
                    for archive_file in inputs(paths,arm):
                        with archive_file.open('rb') as f:
                            os.posix_fadvise(f.fileno(),0,0,os.POSIX_FADV_DONTNEED)
                if (position+1)%100==0:
                    log.flush()
                    os.fsync(log.fileno())
            os.fsync(log.fileno())
        save(output/'done.json',dict(start=started,finish=timestamp(),trials=len(order),
             sha256=sha256((output/'trials.jsonl').read_bytes()).hexdigest()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('plan','archive','output'):
        p.add_argument(key,type=Path)
    p.add_argument('label')
    p.add_argument('--purge',type=int,default=0)
    p.add_argument('--dry',action='store_true')
    p.add_argument('--handshake',action='store_true')
    args = p.parse_args()
    execute(args.plan,args.archive,args.output,args.label,args.purge,dry=args.dry,handshake=args.handshake)
