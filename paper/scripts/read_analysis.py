"""Compute the registered estimands directly from the complete block and audit receipts."""
import csv
import gzip
import json
from collections import defaultdict
from hashlib import sha256
from math import log
from pathlib import Path
from statistics import median, quantiles, geometric_mean
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if not __package__:
    sys.path.insert(0,str(ROOT))
from evaluation.common.recordings import CASES

BASE = ROOT/'results/raw/q2/reference-1d08a18'
DATA = ROOT/'results/raw'
PUBLIC = {slug:case for case,slug in CASES.items()}
READERS = ('DREAM','MCAP-Zstd3','MCAP-Zstd19','MCAP-LZ4')
DEVICES = ('HDD','NVMe')
SELECTIVE = ('W1','W2','W3','W4','first')
PATTERNS = (*SELECTIVE,'topic','whole')
TRACE = ('files','opens','calls','extents','requested_B','jump_B')
METRICS = ('open_s','resolve_s','to_first_s','tail_s','cpu_s','physical_read_B',*TRACE,'trace_returned_B','peak_rss_B')


def load(p):
    return json.loads(p.read_bytes())


def table(path):
    with (gzip.open(path,'rt',newline='') if path.suffix=='.gz' else path.open(newline='')) as src:
        return list(csv.DictReader(src))


def write(p, rows):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='') as dst:
        w = csv.DictWriter(dst,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def read_receipts(folder):
    complete = load(folder/'complete.json')
    results = {}
    for r in complete['used']:
        if r['flagged'] or complete['dry']:
            raise ValueError('A valid measured replacement is required')
        if r['label']=='pilot':
            continue
        file = folder/r['folder']/'trials.jsonl'
        raw = gzip.decompress(file.with_suffix('.jsonl.gz').read_bytes()) if not file.exists() else file.read_bytes()
        if sha256(raw).hexdigest()!=r['sha256']:
            raise ValueError(file)
        data = [json.loads(line) for line in raw.splitlines()]
        idx = {(q['key'],q['arm']):q for q in data}
        assert len(idx)==r['trials']==len(data)
        results[r['label']] = idx
    return results


def trace_index(c6):
    results = {}
    for group in load(c6/'complete.json')['runs']:
        if group['trace']:
            path = c6/group['path']/'summary.json'
            assert sha256(path.read_bytes()).hexdigest()==group['summary.json']
            for q in load(path):
                assert (q['key'],q['arm']) not in results
                results[q['key'],q['arm']] = q
    return results


def p95(x):
    return quantiles(x,n=100,method='inclusive')[94] if len(x)>1 else x[0]


def distribution(vals, pattern):
    stat = max if pattern in ('W2','first') else p95
    return dict(n=len(vals),p50=median(vals),p95=p95(vals),maximum=max(vals),
                tail='maximum' if stat==max else 'p95',upper=stat(vals))


def group(items, field):
    groups = defaultdict(list)
    for item in items:
        groups[item[field]].append(item)
    return groups


def summary_by_case(samples, pattern):
    parts = group(samples,'name')
    return {n:distribution([r['value'] for r in rows],pattern) for n,rows in parts.items()}


def selective(data, trace, out):
    summary, absolute, explain, ratios, cases, residuals, coefficients = [],[],[],[],[],[],[]
    for device in DEVICES:
        allrows = []
        for pattern in SELECTIVE:
            by_arm = {a:[r for r in data[device].values() if r['arm']==a and r['pattern']==pattern] for a in READERS}
            for arm, group_rows in by_arm.items():
                common = dict(device=device,pattern=pattern,arm=arm)
                absolute.append(dict(**common,**distribution([r['t_last'] for r in group_rows],pattern)))
                for r in group_rows:
                    x = trace[r['key'],arm]
                    r.update(open_s=r['t_open'],resolve_s=r['t_resolve']-r['t_open'],
                             to_first_s=r['t_first']-r['t_resolve'],tail_s=r['t_last']-r['t_first'],
                             # Compressed syscall bytes and delivered wire bytes differ.
                             trace_returned_B=x['returned_B'],**{k:x[k] for k in TRACE})
                    if pattern!='first':
                        allrows.append(r)
                explain.append(dict(**common,n=len(group_rows),**{k:median(r[k] for r in group_rows) for k in METRICS}))
                if arm==READERS[0]:
                    continue
                sample = []
                for r in group_rows:
                    dream = data[device][r['key'],READERS[0]]
                    assert dream['messages']==r['messages'] and dream['returned_B']==r['returned_B']
                    v = r['t_last']/dream['t_last']
                    sample.append(dict(**common,name=r['name'],key=r['key'],dream_s=dream['t_last'],
                                       control_s=r['t_last'],value=v,no_slower=int(v>=1)))
                ratios += sample
                sub = summary_by_case(sample,pattern)
                for name,stats in sub.items():
                    chosen = [v for v in sample if v['name']==name]
                    cases.append(dict(**common,name=name,**stats,no_slower=sum(r['no_slower'] for r in chosen)))
                summary.append(dict(**common,**distribution([r['value'] for r in sample],pattern),
                                    min_case=min(r['p50'] for r in sub.values()),max_case=max(r['p50'] for r in sub.values()),
                                    no_slower=sum(r['no_slower'] for r in sample)))
        x = np.asarray([[1.,r['extents'],r['physical_read_B']/1e6,r['cpu_s']] for r in allrows])
        y = np.asarray([r['t_last'] for r in allrows])
        beta,_,rank,_ = np.linalg.lstsq(x,y,rcond=None)
        assert rank==4 and len(y)==4*(30+5+500+500)
        errors = y-x@beta
        r2 = 1.-float(errors@errors)/float(np.sum((y-y.mean())**2))
        coefficients.append(dict(device=device,n=len(y),intercept_s=beta[0],seconds_per_extent=beta[1],
                                 seconds_per_MB=beta[2],seconds_per_CPU_s=beta[3],R_squared=r2))
        for pattern in SELECTIVE[:-1]:
            for arm in READERS:
                vals = [abs(float(e)) for e,r in zip(errors,allrows,strict=True) if r['pattern']==pattern and r['arm']==arm]
                residuals.append(dict(device=device,pattern=pattern,arm=arm,n=len(vals),median_absolute_residual_s=median(vals)))
    for name,rows in (('paired',summary),('absolute',absolute),('explanation',explain),('by-request',ratios),
                      ('by-recording',cases),('residuals',residuals),('least-squares',coefficients)):
        write(out/(name+'.csv'),rows)


def replay(data, out):
    topics = table(DATA/'q1/topics.csv')
    topic_rows = {(CASES[r['recording']],int(r['sid'])):r for r in topics}
    lengths = {CASES[r['recording']]:float(r['recorded_s']) for r in topics}
    charges = dict(zip(READERS,('F_B','MCAP_Zstd3_B','MCAP_Zstd19_B','MCAP_LZ4_B'),strict=True))
    baseline = {}
    for f in ('topic-replay.csv','whole-replay.csv'):
        for r in table(BASE/f):
            if r['arm']=='DREAM' and r['condition']=='cold' and r['device'] in DEVICES:
                baseline[r['device'],CASES[r['recording']],r['topic']] = float(r['recorded_s_per_wall_s_median'])
    rates, comparisons, means, reruns = [], [], [], []
    for device in DEVICES:
        for (key,arm),r in data[device].items():
            family = r['pattern']
            if family not in ('topic','whole'):
                continue
            name = r['name']
            seconds = lengths[name]
            rows = [t for t in topics if CASES[t['recording']]==name]
            if family=='topic':
                rows = [topic_rows[name,int(key.split('/')[-1])]]
            topic = rows[0]['topic'] if family=='topic' else ''
            stored = sum(int(t[charges[arm]]) for t in rows)
            assert sum(int(t['wire_B']) for t in rows)==r['returned_B']
            memory = data['memory'].get((key,arm))
            assert bool(memory)==(family=='topic')
            if memory:
                assert memory['physical_read_B']==0 and memory['messages']==r['messages']
            rate = seconds/r['t_last']
            common = dict(device=device,pattern=family,name=name,topic=topic,key=key,arm=arm)
            rates.append(dict(**common,recorded_s=seconds,wall_s=r['t_last'],rate=rate,
                         wire_MB_s=r['returned_B']/1e6/r['t_last'],stored_B=stored,read_B=r['physical_read_B'],
                         cpu_s=r['cpu_s'],peak_rss_B=r['peak_rss_B'],
                         W=memory['cpu_s']/seconds if memory else '',memory_rate=seconds/memory['t_last'] if memory else '',
                         fraction_memory=memory['t_last']/r['t_last'] if memory else ''))
            if name not in ('cmht','urbannav') and arm=='DREAM':
                ref = baseline[device,name,topic]
                reruns.append(dict(**common,rate_1d08a18=ref,rate=rate,factor=rate/ref))
            if arm!='DREAM':
                dream = data[device][key,'DREAM']
                paired = dict(rate_ratio=r['t_last']/dream['t_last'],
                              stored_ratio=sum(int(t['F_B']) for t in rows)/stored,
                              physical_ratio=dream['physical_read_B']/r['physical_read_B'])
                comparisons.append(dict(**common,**paired))
    for dev in DEVICES:
        matched = [r for r in reruns if r['device']==dev]
        assert {r['name'] for r in matched if r['pattern']=='whole'}==set(PUBLIC)-{'cmht','urbannav'}
        assert len(matched)==sum(d==dev and n not in ('cmht','urbannav') for d,n,t in baseline)
        for pat in ('topic','whole'):
            for arm in READERS[1:]:
                g = [r for r in comparisons if (r['device'],r['pattern'],r['arm'])==(dev,pat,arm)]
                means.append(dict(device=dev,pattern=pat,arm=arm,n=len(g),
                      **{k:geometric_mean(r[k] for r in g) for k in ('rate_ratio','stored_ratio','physical_ratio')}))
    for name,rows in (('replay',rates),('relative',comparisons),('geomeans',means),('agreement-1d08a18',reruns)):
        write(out/(name+'.csv'),rows)


def agreement(data, out):
    result = []
    for device in DEVICES:
        repeats = data[device+'-agreement']
        assert set(repeats)<=set(data[device])
        for pattern in PATTERNS:
            for a in READERS:
                values = [abs(log(t['t_last']/data[device][pair]['t_last'])) for pair,t in repeats.items()
                          if t['pattern']==pattern and t['arm']==a]
                result.append(dict(device=device,pattern=pattern,arm=a,n=len(values),
                                   median_abs_log=median(values) if values else '',p95_abs_log=p95(values) if values else ''))
    write(out/'agreement.csv',result)


def analyze(folder, c6, out):
    data = read_receipts(folder)
    traces = trace_index(c6)
    expected = set(data['HDD'])
    assert expected==set(data['NVMe'])
    assert len(expected)==4*len({p[0] for p in expected})
    assert set(traces)=={pair for pair,r in data['HDD'].items() if r['pattern'] in SELECTIVE}
    assert set(data['memory'])=={pair for pair,r in data['HDD'].items() if r['pattern']=='topic'}
    for dev in DEVICES:
        assert set(data[dev+'-agreement'])<=expected and len(data[dev+'-agreement'])==(len(expected)+5)//10
    for pair in expected:
        assert data['HDD'][pair]['messages']==data['NVMe'][pair]['messages']
    checks = {}
    for g in load(c6/'complete.json')['runs']:
        p = c6/g['path']/'deliveries.json'
        assert sha256(p.read_bytes()).hexdigest()==g['deliveries.json']
        for r in load(p):
            pair = r['key'],r['arm']
            if g['trace']:
                assert checks[pair]==r
            else:
                assert pair not in checks
                checks[pair] = r
            for dev in DEVICES:
                actual = data[dev][pair]
                for k in ('messages','returned_B','tied_positions','equal_time_changes','callbacks'):
                    assert actual.get(k)==r.get(k), (dev,pair,k)
    assert set(checks)==set(traces)
    write(out/'trace.csv',list(traces.values()))
    totals = []
    for label,sample in data.items():
        for arm in READERS:
            records = [r for r in sample.values() if r['arm']==arm]
            totals.append(dict(block=label,arm=arm,trials=len(records),messages=sum(r['messages'] for r in records),
                               affected=sum(r['tied_positions']>0 for r in records),
                               tied_positions=sum(r['tied_positions'] for r in records)))
    write(out/'order.csv',totals)
    selective(data,traces,out)
    replay(data,out)
    agreement(data,out)


if __name__=='__main__':
    analyze(*(Path(a) for a in sys.argv[1:]))
