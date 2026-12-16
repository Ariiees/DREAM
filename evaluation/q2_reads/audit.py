"""Untimed delivery, independent SHA validation and syscall accounting on the NVMe."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from .delivery import Oracle, READERS, read_unit
from .sources import save


def audit(plan, archive, output, name, arm, patterns, trace):
    units = [u for u in json.loads((plan/'units.json').read_bytes())
             if u['name']==name and u['pattern'] in patterns]
    if not units:
        raise ValueError('No units to verify')
    truth = Oracle(name,plan/'source'/name/'oracle.json')
    paths = {key:archive/name/key for key in ('DREAM',arm)}
    rows = []
    with (output/'boundaries').open('xb') as marker:
        for i,u in enumerate(units):
            if trace:
                os.lseek(marker.fileno(),2*i+1,os.SEEK_SET)
            rows.append(read_unit(paths,arm,u,truth,verify=True))
            if trace:
                os.lseek(marker.fileno(),2*i+2,os.SEEK_SET)
    save(output/'deliveries.json',rows)


def complete_calls(lines):
    """Join interleaved syscall pairs and preserve syscall issue order."""
    pending = {}
    buffered = []
    for line in lines:
        tokens = line.split(None,1)
        if len(tokens)!=2 or not tokens[0].isdigit():
            if '/archives/' in line:
                raise ValueError(line)
            continue
        tid, text = tokens[0],tokens[1].rstrip()
        if text.endswith('<unfinished ...>'):
            if tid in pending:
                raise ValueError('Nested syscall')
            pending[tid] = len(buffered)
            buffered.append(text[:-len('<unfinished ...>')])
        elif text.startswith('<... '):
            pos = pending.pop(tid)
            buffered[pos] += text.split('resumed>',1)[1]
            if not pending:
                yield from buffered
                buffered = []
        elif pending:
            buffered.append(text)
        else:
            yield text
    if pending:
        raise ValueError('Interrupted trace')


MARK = re.compile(r'lseek\(\d+</output/boundaries>, (\d+), SEEK_SET\)\s+= (\d+)')
OPEN = re.compile(r'openat\(.*\)\s+= (\d+)<(/archives/[^>]+)>')
OP = re.compile(r'(read|pread64|lseek)\((\d+)<(/archives/[^>]+)>,\s*(.*)\)\s+= (-?\d+)')
FIELDS = ('files','opens','directory_opens','calls','extents','requested_B','returned_B','jump_B')


def reduce_trace(folder,root=Path("/archives")):
    units = json.loads((folder/'deliveries.json').read_bytes())
    log = folder/'syscalls'
    pos = 0
    rows = []
    with log.open(errors='replace') as stream, (folder/'accesses.jsonl').open('x') as detail:
        def normalized():
            for line in stream:
                yield line.replace(str(folder.resolve()/"boundaries"),"/output/boundaries").replace(
                    str(root.resolve())+"/","/archives/")
        for line in complete_calls(normalized()):
            marker = MARK.match(line)
            if marker:
                pos += 1
                if pos!=int(marker[1]) or pos!=int(marker[2]):
                    raise ValueError(('Missing boundary',pos,line))
                if pos%2:
                    unit = units[pos//2]
                    current = {k:unit[k] for k in ('name','key','pattern','arm')}
                    current.update(dict.fromkeys(FIELDS,0))
                    offsets, ends = {}, {}
                    files = set()
                else:
                    current.update(files=len(files),paths=sorted(files))
                    if not files or not current['calls'] or current['returned_B']<=0:
                        raise ValueError(('Missing read',current))
                    rows.append(current)
                continue
            if not pos%2 or '/archives/' not in line:
                continue
            info = dict(key=current['key'],arm=current['arm'])
            opened = OPEN.match(line)
            if opened:
                fd, path = opened.groups()
                offsets[fd,path] = 0
                directory = 'O_DIRECTORY' in line
                if directory:
                    current['directory_opens']+=1
                else:
                    files.add(path)
                    current['opens']+=1
                info.update(file=path,op='openat',fd=int(fd),directory=directory)
            else:
                m = OP.match(line)
                if not m:
                    if line.startswith('openat(') and '= -1 ' in line:
                        continue
                    raise ValueError(('Unparsed archive call',line))
                call,fd,path,args,res = m.groups()
                result = int(res)
                if result<0 or (fd,path) not in offsets:
                    raise ValueError(('Unknown descriptor or syscall failure',line))
                if call=='lseek':
                    offsets[fd,path] = result
                    continue
                numbers = args.split(',')
                if call=='pread64':
                    offset, length = int(numbers[-1]),int(numbers[-2])
                else:
                    offset, length = offsets[fd,path],int(numbers[-1])
                    offsets[fd,path] += result
                current['calls'] += 1
                current['requested_B'] += length
                current['returned_B'] += result
                if result:
                    if path not in ends or ends[path]!=offset:
                        current['extents']+=1
                    if path in ends:
                        current['jump_B'] += abs(offset-ends[path])
                    ends[path] = offset+result
                info.update(file=path,fd=int(fd),op=call,offset=offset,requested=length,returned=result)
            print(json.dumps(info,separators=(',',':')),file=detail)
    if pos!=2*len(units) or len(rows)!=len(units):
        raise ValueError('Trace coverage differs')
    save(folder/'summary.json',rows)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--plan',type=Path,default=Path('/plan'))
    p.add_argument('--archive',type=Path,default=Path('/archives'))
    p.add_argument('--name')
    p.add_argument('--arm',choices=READERS)
    p.add_argument('--patterns',nargs='+',default=['W1','W2','W3','W4','first'])
    p.add_argument('--trace',action='store_true')
    p.add_argument('--reduce',action='store_true')
    args = p.parse_args()
    if args.reduce:
        result = reduce_trace(args.folder)
        print(len(result),{k:sum(r[k] for r in result) for k in FIELDS})
    else:
        audit(args.plan,args.archive,args.folder,args.name,args.arm,args.patterns,args.trace)


if __name__=='__main__':
    main()
