"""Reader-specific macros, table bodies and figure coordinates for the registered design."""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from statistics import median, geometric_mean
import json
from pathlib import Path

if __package__:
    from .measurements import RAW, ROOT, OUT, CASES, TOPICS
    from .read_analysis import READERS, SELECTIVE, DEVICES, p95, read_receipts, table, PUBLIC
    from .q2 import add, TOPIC, CASE, PATTERN
else:
    from measurements import RAW, ROOT, OUT, CASES, TOPICS
    from read_analysis import READERS, SELECTIVE, DEVICES, p95, read_receipts, table, PUBLIC
    from q2 import add, TOPIC, CASE, PATTERN

ARM = dict(zip(READERS,('Dream','ZstdThree','ZstdNineteen','LzFour'),strict=True))
SHORT = dict(zip(READERS,('DREAM','Zstd3','Zstd19','LZ4'),strict=True))
DREAM, Z3 = READERS[:2]
DESIGN = RAW/'q2'
STATS = OUT


def times(sample):
    def mid(key):
        return median(r[key] for r in sample)
    t = [1000*r['t_last'] for r in sample]
    return dict(PfiftyMS=median(t),PninetyfiveMS=p95(t),MaxMS=max(t),PhysicalMB=mid('physical_read_B')/1e6,
                OpenMS=1000*mid('t_open'),ResolveMS=1000*median(r['t_resolve']-r['t_open'] for r in sample),
                AfterResolveMS=1000*median(r['t_first']-r['t_resolve'] for r in sample),
                ToFirstMS=1000*median(r['t_first']-r['t_open'] for r in sample),
                TailMS=1000*median(r['t_last']-r['t_first'] for r in sample),
                MedianRSSMiB=mid('peak_rss_B')/2**20,MaxRSSMiB=max(r['peak_rss_B'] for r in sample)/2**20,
                CpuSeconds=mid('cpu_s'))


def compare(data):
    by_case = defaultdict(list)
    for name,t in data:
        by_case[name].append(t)
    v = [t for name,t in data]
    group = {name:median(t) for name,t in by_case.items()}
    return dict(Count=len(v),NoSlower=sum(t>=1 for t in v),PairedPfiftySpeedup=median(v),
                PairedPninetyfiveSpeedup=p95(v),PairedMaxSpeedup=max(v),PfiftySpeedup=median(v),
                PninetyfiveSpeedup=p95(v),MinRecordingMedianSpeedup=min(group.values()),
                MaxRecordingMedianSpeedup=max(group.values())),group


def selective(m, data):
    result = {}
    for dev in (*DEVICES,'Pooled'):
        trials = [data[d] for d in DEVICES if dev in (d,'Pooled')]
        result[dev] = {}
        for pat in (*SELECTIVE,'anchors'):
            matches = SELECTIVE[:-1] if pat=='anchors' else (pat,)
            prefix = PATTERN.get(pat,'Anchors')+dev
            keys = [(block,k) for block in trials for (k,a),r in block.items() if a==DREAM and r['pattern'] in matches]
            readers, ratios = {}, {}
            for a in READERS:
                if pat!='anchors':
                    s = times([block[k,a] for block,k in keys])
                    if pat=='W2':
                        s['PfiftySeconds'] = s['PfiftyMS']/1000
                    readers[a] = s
                    add(m,prefix+ARM[a],s)
                    if a==Z3:
                        add(m,prefix+'Stock',s)
                if a!=DREAM:
                    nums, group = compare([(block[k,a]['name'],block[k,a]['t_last']/block[k,DREAM]['t_last'])
                                           for block,k in keys])
                    for word in ([prefix,prefix+ARM[a]] if a==Z3 else [prefix+ARM[a]]):
                        add(m,word,nums)
                        for n,value in group.items():
                            add(m,word+CASE[PUBLIC[n]],dict(PairedPfiftySpeedup=value))
                    ratios[a] = dict(**nums,recordings=group)
            result[dev][pat] = dict(readers=readers,ratios=ratios)
    lines = []
    for pat in ('W1','W3','W4'):
        for dev in DEVICES:
            items = result[dev][pat]['readers']
            vals = [items[a][k] for a in (DREAM,Z3) for k in ('OpenMS','ToFirstMS','TailMS','PhysicalMB')]
            lines.append(' & '.join([pat,dev,*[f'{v:.2f}' for v in vals]])+r'\\')
    m['QtwoStageRows'] = '\n'.join(lines)
    return result


def add_replays(m, data, groups):
    for dev in DEVICES:
        for pattern in ('whole','topic'):
            for arm in READERS:
                rows = [t for (k,a),t in data[dev].items() if a==arm and t['pattern']==pattern]
                info = times(rows)
                prefix = 'Replay'+pattern.title()+dev
                add(m,prefix+ARM[arm],info)
                if arm==Z3:
                    add(m,prefix+'Stock',info)
        for case in (*CASES,'Pooled'):
            prefix = 'Whole'+CASE.get(case,'Pooled')+dev
            select = [r for r in groups if r['pattern']=='whole' and r['device']==dev and
                      (case=='Pooled' or r['name']==CASES[case])]
            stats = {}
            for arm in READERS:
                r = [t for t in select if t['arm']==arm]
                stats[ARM[arm]] = sum(float(t['recorded_s']) for t in r)/sum(float(t['wall_s']) for t in r)
            stats['Stock'] = stats[ARM[Z3]]
            add(m,prefix,stats)
    for arm in READERS:
        add(m,'ReplayMemory'+ARM[arm],times([r for (_,a),r in data['memory'].items() if a==arm]))
    labels = {(CASES[c],t):tag for (c,t,_,_),tag in zip(TOPICS,TOPIC,strict=True)}
    indexed = {(labels[r['name'],r['topic']],r['device'],r['arm']):r for r in groups if r['pattern']=='topic'}
    series = []
    cpu = {}
    rows, expanded = [], []
    for tag,(_,_,long_name,short) in zip(TOPIC,TOPICS,strict=True):
        cost = {a:float(indexed[tag,'HDD',a]['W']) for a in READERS}
        cpu[tag] = cost
        add(m,'Cpu'+tag,dict(**{ARM[a]:cost[a] for a in READERS},Stock=cost[Z3],Ratio=cost[DREAM]/cost[Z3]))
        item = dict(name=long_name,devices={})
        for dev in DEVICES:
            def metric(a,k):
                return float(indexed[tag,dev,a][k])
            rates = {a:metric(a,'rate') for a in READERS}
            prefix = 'Topic'+tag+dev
            ratios = {a:rates[DREAM]/rates[a] for a in READERS[1:]}
            item['devices'][dev] = ratios
            stats = {ARM[a]:v for a,v in rates.items()}
            stats.update(Stock=rates[Z3],Ratio=ratios[Z3],BytesRatio=metric(DREAM,'read_B')/metric(Z3,'read_B'),
                         BoundFraction=rates[DREAM]*cost[DREAM]/4)
            for a in READERS:
                stats[ARM[a]+'MBps'] = metric(a,'read_B')/1e6/metric(a,'wall_s')
                stats[ARM[a]+'MemoryRate'] = metric(a,'memory_rate')
                stats[ARM[a]+'FractionMemory'] = metric(a,'fraction_memory')
                if a!=DREAM:
                    stats[ARM[a]+'Ratio'] = ratios[a]
                    stats[ARM[a]+'BytesRatio'] = metric(DREAM,'read_B')/metric(a,'read_B')
            add(m,prefix,stats)
        series.append(item)
        brief = [short, f"{float(indexed[tag,'HDD',DREAM]['read_B'])/float(indexed[tag,'HDD',Z3]['read_B']):.2f}",
                 f"{cost[DREAM]/cost[Z3]:.2f}"]
        for dev in DEVICES:
            brief += [f"{float(indexed[tag,dev,a]['rate']):.2f}" for a in (DREAM,Z3)]+[r'\textemdash{}']
        rows.append(' & '.join(brief)+r'\\')
        for a in READERS:
            h, n = (indexed[tag,d,a] for d in DEVICES)
            cells = [short if a==DREAM else '',SHORT[a],f"{int(h['stored_B'])/1e6:,.1f}",
                    f"{float(h['W']):.3f}",f"{float(h['memory_rate']):.2f}",
                    f"{float(h['rate']):.2f}",f"{float(n['rate']):.2f}"]
            expanded.append(' & '.join(cells)+r'\\')
    for dev in DEVICES:
        for a in READERS[1:]:
            v = [t['devices'][dev][a] for t in series]
            stats = dict(Geom=geometric_mean(v),FasterCount=sum(x>1 for x in v),
                         ZedLow=min(v[-2:]),ZedHigh=max(v[-2:]))
            add(m,'Topic'+dev+ARM[a],stats)
            if a==Z3:
                dr = [float(indexed[t,dev,DREAM]['rate']) for t in TOPIC]
                stats.update(MinRate=min(dr),SlowTopic=series[dr.index(min(dr))]['name'])
                if dev=='HDD':
                    for word,tags in [('All',TOPIC),('Long',[t for t in TOPIC if t!='UrbanRight'])]:
                        speeds = [float(indexed[t,dev,d]['read_B'])/1e6/float(indexed[t,dev,d]['wall_s'])
                                  for t in tags for d in (DREAM,Z3)]
                        stats[word+'MBpsLow'] = min(speeds)
                        stats[word+'MBpsHigh'] = max(speeds)
                add(m,'Topic'+dev,stats)
    ratios = [c[DREAM]/c[Z3] for c in cpu.values()]
    add(m,'Cpu',dict(RatioLow=min(ratios),RatioHigh=max(ratios)))
    weights = {t:float(indexed[t,'HDD',DREAM]['recorded_s']) for t in TOPIC}
    pooled = {a:sum(weights[t]*cpu[t][a] for t in TOPIC)/sum(weights.values()) for a in READERS}
    add(m,'CpuPooled',dict(**{ARM[a]:pooled[a] for a in READERS},Stock=pooled[Z3],Ratio=pooled[DREAM]/pooled[Z3]))
    m['TopicReadsQtwo'] = '\n'.join(rows)
    m['QtwoAllTopicRows'] = '\n'.join(expanded)
    m['TopicReadsTableQtwo'] = r"""\begin{table*}[t]
\caption{Full-topic replays on four physical cores. Bytes include each topic's share of the archive. $W$ is CPU time per recorded second with all files resident. Rates are recorded seconds per wall second.}
\label{tab:topicread}\centering\small
\begin{tabular}{llrrrrr}\toprule
Topic & Reader & Bytes (MB) & $W$ & Memory & HDD & NVMe\\
\midrule
\QtwoAllTopicRows
\bottomrule\end{tabular}\end{table*}"""
    return series


def reads(m,series,facts):
    data = read_receipts(DESIGN/'timed')
    names = ('paired','absolute','by-recording','explanation','residuals','least-squares',
             'replay','relative','geomeans','agreement','order','agreement-1d08a18')
    tables = {k:table(STATS/(k+'.csv')) for k in names}
    selective_stats = selective(m,data)
    series['requests'] = {dev:{p:selective_stats[dev][p] for p in SELECTIVE} for dev in DEVICES}
    series['replay'] = add_replays(m,data,tables['replay'])
    m['TopicReadsFinal'] = topic_table(tables["replay"])
    m['QtwoFigureDevices'] = ' and '.join(DEVICES)
    disk = json.loads((DESIGN/'host.json').read_text())['NVMe']
    placement = json.loads((DESIGN/'placement/sn810-placement.json').read_text())['files']
    recordings = {r['file'].split('/')[0] for r in placement}
    if len(recordings)!=10 or recordings!=set(CASES.values()):
        raise ValueError('Check the placement description against the recorded files')
    m['QtwoPlacement'] = rf"(all ten recordings on the {disk['model']}, {disk['capacity_GB']}\,GB)"
    stages = []
    for r in tables['explanation']:
        nums = [float(r[k])*1000 for k in ('open_s','resolve_s','to_first_s','tail_s','cpu_s')]
        nums += [float(r['physical_read_B'])/1e6]+[float(r[k]) for k in ('files','calls','extents')]
        nums += [float(r[k])/1e6 for k in ('requested_B','jump_B')]+[float(r['peak_rss_B'])/2**20]
        def display(i,v):
            if i in (6,7,8):
                return f'{v:,.1f}'.removesuffix('.0')
            digits = 5 if 0<v<.01 else 3 if v<1 else 2 if v<100 else 1
            return f'{v:,.{digits}f}'
        cells = [r['pattern'],r['device'],SHORT[r['arm']],*[display(i,v) for i,v in enumerate(nums)]]
        stages.append(' & '.join(cells)+r'\\')
    m['QtwoExplanationRows'] = '\n'.join(stages)
    # Preserve every named field, with explicit missing values for discontinued measures.
    missing = json.loads(Path(__file__).with_name("inventory.json").read_text())["unmeasured"]
    for key in missing:
        m[key] = r'\textemdash{}'
    facts['q2'] = dict(selective=selective_stats,tables=tables,unmeasured_macros=missing)


def topic_table(replay):
    """The replay data file uses cold physical HDD bytes and resident CPU time relative to Zstd3."""
    index={(r["name"],r["topic"],r["device"],r["arm"]):r for r in replay if r["pattern"]=="topic"}
    rows=[]
    def fmt(value):
        # Apply the display precision once to the rate from replay.csv.
        digits = 2 if value < 10 else 1 if value < 100 else 0
        quantum = Decimal(1).scaleb(-digits)
        return format(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP), "f")
    for case,topic,_,label in TOPICS:
        def metric(device,arm,key):
            return float(index[CASES[case],topic,device,arm][key])
        cells=[label.replace("Citrus confid.","Citrus conf.")]
        for field in ["read_B","W"]:
            cells.append(f"{metric('HDD',DREAM,field)/metric('HDD',Z3,field):.2f}")
        for device in DEVICES:
            rates=[metric(device,arm,"rate") for arm in READERS]
            cells.extend(r"\textbf{"+fmt(v)+"}" if v==max(rates) else fmt(v) for v in rates)
        rows.append(" & ".join(cells)+r"\\")
    return "\n".join(rows)
