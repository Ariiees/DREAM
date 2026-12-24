"""Check trial selection, device evidence, raw hashes and derived statistics."""
import gzip
import json
from hashlib import sha256
from math import isclose
from pathlib import Path

from read_analysis import DEVICES, ROOT, SELECTIVE, distribution, read_receipts, table, trace_index


def load(path):
    return json.loads(path.read_bytes())


def verify(compare):
    proof = ROOT / 'results/raw/q2'
    root = ROOT / 'results/raw/q2'
    stats = ROOT / 'results/derived'
    plan = (ROOT/'evaluation/q2_reads/registration.md').read_text()
    design = {}
    for key in ('units','schedule','seeds'):
        src = gzip.decompress((proof/'design'/(key+'.json.gz')).read_bytes())
        compare('registered SHA',key,True,sha256(src).hexdigest() in plan)
        design[key] = json.loads(src)
    schedule = design['schedule']
    units = {item['key']:item for item in design['units']}
    compare('registered units','unique',1065,len(units))
    gates = sorted(p for arm in ('default','max') for p in (ROOT/'results/raw/correctness/gates').glob('*-'+arm+'.json'))
    compare('source gates','profiles',20,len(gates))
    sources = 0
    for p in gates:
        r = load(p)
        compare('source gates',p.name,'matched',r['status'])
        compare('source gates',p.name+' verification',[r['messages']]*2,[r['write_verified'],r['replay_verified']])
        sources += r['messages']
    compare('source gates','both profiles',2*sum(int(r['messages']) for r in table(ROOT/'results/raw/q1/recordings.csv')),sources)
    for p in (ROOT/'results/raw/correctness/gates/reader.json',):
        for f,digest in load(p)['files'].items():
            data=(ROOT/f).read_bytes()
            normalized=data.replace(b'baselines.best_per_topic.prices',b'baselines.prices').replace(
                b'baselines.best_per_topic.codecs',b'baselines.codecs')
            compare('reader fingerprint',f,digest,sha256(normalized).hexdigest())
    placement = load(proof/'placement/sn810-placement.json')
    initial = load(proof/'placement/verified-pairs.json')['files']
    compare('archive files','placement',sorted(k[4:] for k in initial if k.startswith('HDD/')),sorted(z['file'] for z in placement['files']))
    for z in placement['files']:
        item = initial['HDD/'+z['file']]
        compare('archive files',z['file'],(item['size'],item['sha256']),(z['size'],z['sha256']))
    for phase in ('timed','audits'):
        hashes = load(proof/(phase+'-inventory.json'))['files']
        for name,digest in hashes.items():
            compare('archive receipt',name,digest,sha256((root/phase/name).read_bytes()).hexdigest())
    timed = root/'timed'
    complete = load(timed/'complete.json')
    used = {z['label']:z for z in complete['used']}
    compare('timing','complete',sorted(schedule),sorted(used))
    compare('timing','unique',len(used),len(complete['used']))
    latest = {z['label']:z for z in complete['attempts']}
    compare('timing','last unflagged attempt',latest,used)
    for attempt in complete['attempts']:
        label = attempt['label']
        p = timed / attempt['folder']
        raw = gzip.decompress((p/'trials.jsonl.gz').read_bytes())
        compare('timing',p.name,attempt['sha256'],sha256(raw).hexdigest())
        rows = [json.loads(s) for s in raw.splitlines()]
        compare('trial schedule',p.name,len(schedule[label]),len(rows))
        compare('trial schedule',p.name+' order',True,all(
            (row['key'],row['arm'],row['position'],row['repeat'],row['block'])==
            (task[0],task[1],i,task[2] if len(task)>2 else 1+int(label.endswith('agreement')),label)
            for i,(row,task) in enumerate(zip(rows,schedule[label]))))
        compare('trial schedule',p.name+' groups',True,all(
            row['messages']==units[row['key']].get('messages',row['messages']) and row['messages']>0
            and 0<=row['t_open']<=row['t_resolve']<=row['t_first']<=row['t_last'] for row in rows))
        compare('cache',p.name,True,all(
            row['cache']['purge_B']==(attempt['size']<<20) and row['cache']['pages']>0 and
            (row['cache']['resident']==row['cache']['pages'] and row['physical_read_B']==0
                if label=='memory' else row['cache']['resident']==0) for row in rows))
        if p.name!=used[label]['folder']:
            compare('timing',p.name+' retained',True,attempt['flagged'])
            continue
        compare('timing',p.name+' accepted',False,attempt['flagged'])
        compare('host',label+' before',True,load(p/'conditions.json')['valid'])
        compare('host',label+' after',True,load(p/'exit.json')['after']['valid'])
        if label.startswith('NVMe') or label=='memory':
            dev = load(p/'device.json')
            compare('device',label,('nvme0n1',0,[]),(dev['device'],dev['write_bytes'],dev['clearance']['changed']))
        if label=='pilot':
            for reader,value in attempt['ratios'].items():
                compare('purge pilot',reader,True,.85<=value<=1.15)
    data = read_receipts(timed)
    q = root/'audits'
    expected = {k for k,t in data['HDD'].items() if t['pattern'] in SELECTIVE}
    compare('audits','units',4180,len(expected))
    compare('audits','trace coverage',True,set(trace_index(q))==expected)
    fingerprints = {}
    for entry in load(q/'complete.json')['runs']:
        blob = (q/entry['path']/'deliveries.json').read_bytes()
        compare('audits',entry['path'],entry['deliveries.json'],sha256(blob).hexdigest())
        for row in json.loads(blob):
            key = row['key'],row['arm']
            if entry['trace']:
                compare('audit equality',str(key),True,fingerprints[key]==row)
            else:
                fingerprints[key] = row
            for dev in DEVICES:
                trial = data[dev][key]
                fields = ('messages','returned_B','tied_positions','equal_time_changes','callbacks')
                compare('measured targets',dev+str(key),True,all(trial.get(k)==row.get(k) for k in fields))
    compare('audits','source coverage',True,set(fingerprints)==expected)
    for summary in table(stats/'paired.csv'):
        tag = '/'.join(summary[k] for k in ('device','pattern','arm'))
        d = data[summary['device']]
        pat = summary['pattern']
        pairs = [d[k,summary['arm']]['t_last']/row['t_last'] for (k,arm),row in d.items()
                 if arm=='DREAM' and row['pattern']==pat]
        dist = distribution(pairs,pat)
        for k in ('n','p50','p95','maximum','upper'):
            compare('paired ratios',tag+'/'+k,dist[k],float(summary[k]))
        compare('no slower',tag,sum(r>=1 for r in pairs),int(summary['no_slower']))
    for row in table(stats/'replay.csv'):
        r = data[row['device']][row['key'],row['arm']]
        compare('replay',row['device']+'/'+row['key']+'/'+row['arm'],True,
                isclose(float(row['rate']),float(row['recorded_s'])/r['t_last'],rel_tol=1e-12))
    for label,size in [('paired',30),('absolute',40),('agreement',56),('replay',160),
                       ('agreement-1d08a18',28),('by-request',6270),('least-squares',2)]:
        compare('derived coverage',label,size,len(table(stats/(label+'.csv'))))
