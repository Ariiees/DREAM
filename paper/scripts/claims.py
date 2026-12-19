"""Claim-level checks. Positions are one-based source columns, before TeX expansion."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import gzip
import json
import math
import re
from statistics import median

from dream.parameters import SAMPLE_SECONDS, REFIT_MULTIPLIER, REFIT_FLOOR
from measurements import CASES, TOPICS, ROOT, RAW, OUT, data, rows, sumint
from read_analysis import READERS, DEVICES, table, p95
from make_values import expansion_counts
from displays import FIG, SOURCE, write_csv

A,I,B,E,C = '00-abstract','01-introduction','02-background','06-evaluation','09-conclusion'
D,Z,Z19,LZ4 = READERS
WORDS = dict(zip('zero one two three four five six seven eight nine ten'.split(), range(11)))
WORDS.update(single=1, once=1, twice=2, twofold=2, sixfold=6, half=.5, third=1/3, quarter=.25)
TOKEN = re.compile(r'\d+(?:(?:,|\{,\})\d{3})*(?:\.\d+)*|\b(?:'+'|'.join(WORDS)+r')\b',re.I)
OMIT = re.compile(r'\\(?:ref|cite|label|eqref|input|multicolumn)\{[^}]*\}|\\cmidrule(?:\([lr]+\))?\{[^}]*\}')
SKIP = ('%',r'\begin',r'\includegraphics',r'\fontsize',r'\small\setlength')
TAGS = re.compile(r'W[1-4]|Q[1-6]|(?:MCAP-)?Zstd(?:19|3)|(?:MCAP-)?LZ4|FFV1|H\.264|Freiburg3|Pandar64|'
                  r'RELLIS-3D|YUV~4:2:2|ZED~2i|SN810|i7-13700F|ROS~2|Robot Operating System~2')


def positions(text):
    """Record occurrences, including repeated values, captions and accessibility text."""
    result = {}
    for sec in sorted(text):
        for n,line in enumerate(text[sec],1):
            if line.lstrip().startswith(SKIP):
                continue
            line = OMIT.sub(lambda m:' '*len(m[0]),line)
            for m in TAGS.finditer(line):
                result[sec,n,m.start()+1] = (m[0],'identifier')
            line = TAGS.sub(lambda m:' '*len(m[0]),line)
            for m in TOKEN.finditer(line):
                result[sec,n,m.start()+1] = (m[0],'number')
    return result


def numeric(token):
    v = token.lower().replace('{,}',',').replace(',','')
    return str(WORDS.get(v,v))


def rounded(x,token):
    precision = len(numeric(token).partition('.')[2])
    amount = Decimal(str(x)).quantize(Decimal(1).scaleb(-precision),rounding=ROUND_HALF_UP)
    return format(amount,(',' if ',' in token else '')+f'.{precision}f')


def collect():
    text={p.stem:p.read_text().splitlines() for p in (SOURCE/'sections').glob('*.tex')}
    pending=positions(text)
    results=[]
    def add(n,token,value,label,src='q1',sec=E,rule='round',cell=False):
        choice=next((key for key,(word,kind) in pending.items() if key[:2]==(sec,n)
                     and word.lower().replace('{,}',',')==str(token).lower()),None)
        if choice is None:
            raise ValueError(f"Missing occurrence {sec}:{n} {token} for {label}. Remap this line.")
        printed=pending.pop(choice)[0]
        if rule in ('untraceable','definition','identifier'):
            expected='—' if rule=='untraceable' else printed
            status=rule
        elif rule=='exact':
            expected=str(value)
            status='match' if expected==printed else 'mismatch'
        elif rule=='round':
            expected=rounded(value,printed)
            status='match' if numeric(expected)==numeric(printed) else 'mismatch'
            if printed.lower() in WORDS and status=='match':
                expected=printed
        else:
            target=float(numeric(printed))
            ok={'<=':value<=target, '<':value<target, '>':value>target, '>=':value>=target,
                'about 10%':abs(value-target)<=.1*target,
                'about half':.4<=value<=.6,
                'nearest ten':rounded(value/10,'1')==str(int(target/10))}[rule]
            expected=rule+' '+str(target)
            status='match' if ok else 'mismatch'
        results.append(dict(section=sec,line=n,column=choice[2],quantity=label,printed=printed,
                            unrounded=value,expected=expected,rule=rule,source=src,
                            status=status,cell='yes' if cell else ''))
    def group(n,tokens,values,labels,src='q1',sec=E,**kw):
        for token,v,label in zip(tokens.split(),values,labels.split('|'),strict=True):
            add(n,token,v,label,src,sec,**kw)
    def subset(seq,**keys):
        return [r for r in seq if all(r[k]==v for k,v in keys.items())]
    def pick(seq,**keys):
        row,=subset(seq,**keys)
        return row
    def derived(key):
        return table(OUT/(key+'.csv'))
    def bounds(seq):
        a=list(seq)
        return min(a),max(a)
    facts=json.loads((OUT/'measurements.json').read_text())
    series=json.loads((OUT/'series.json').read_text())
    q1,q3,build,vehicle=[facts[k] for k in ('q1','q3','q5','q4')]
    totals=q1['bytes']
    cohort,allbytes=totals['Fit'],totals['All']
    topics=rows('q1/topics.csv')
    recordings=rows('q1/recordings.csv')
    fit=subset(topics,cohort='de-rendered')
    parts=rows('q1/components.csv')
    axes=rows('q3/axes.csv')
    drive=rows('q4/drive.csv')
    cameras=[r for r in drive if r['F_chosen'].startswith('packed YUV')]
    chunks=[r for r in drive if r['F_chosen'].startswith('chunk')]
    laser=next(r for r in drive if r['F_fitted_scans'])
    def row(i,source=fit):
        return pick(source,recording=TOPICS[i][0],topic=TOPICS[i][1])
    def ratio(i,k='S_B',base='Best_B'):
        return int(row(i)[k])/int(row(i)[base])
    def save(x,y):
        return 100*(1-x/y)
    public,ten=q1['recordings'],len(fit)
    other=q1['complement']
    classes=len({r['recording'] for r in fit})
    overall=save(allbytes['Fast'],allbytes['MCAP'])
    rendered=save(cohort['Fast'],cohort['MCAP'])
    against_best=save(cohort['Size'],cohort['Best'])
    controlled=save(cohort['Size'],q3['direct_bytes'])
    new=[pick(axes,recording=case) for case in ('Hesai','Livox')]
    for sec,n in [(A,2),(A,6),(I,18),(I,44),(I,46),(B,6),(C,2),(E,5),(E,8),(E,163)]:
        add(n,'ten',public,'Public recordings',sec=sec)
    for sec,n in [(A,2),(B,13)]:
        add(n,'half',q1['wire_share'],'Rendered wire share',sec=sec,rule='>')
    for sec,n in [(A,6),(I,46),(C,2),(E,61)]:
        group(n,'33 54',[overall,rendered],'DREAM vs MCAP-Zstd3, all (%)|DREAM vs MCAP-Zstd3, de-rendered (%)',sec=sec)
        if sec==A:
            add(n,'36',against_best,'DREAM-Max vs Best-per-topic (%)',sec=sec)
        elif sec==E:
            add(n,'36',controlled,'DREAM-Max vs fitting disabled (%)','control',sec)
    add(45,'36',controlled,'DREAM-Max vs fitting disabled (%)','control',I)
    add(44,'56',100*q1['wire_share'],'Rendered wire share (%)',sec=I)
    add(46,'ten',vehicle['duration']/60,'Drive minutes','q4',I)
    add(46,'two',len(new),'New LiDARs','q3',I)
    add(2,'two',len(new),'New LiDARs','q3',C)
    add(2,'ten',vehicle['duration']/60,'Drive minutes','q4',C)
    add(2,'two',SAMPLE_SECONDS,'Fitting seconds','parameters',C)
    add(2,'half',q1['wire_share'],'Rendered wire share',sec=C,rule='>')
    add(2,'ten',vehicle['duration']/60,'Drive minutes','q4')
    for sec,n in [(B,13),(B,14)]+[(E,n) for n in (32,61,61,66,68,74,76,113,133,137,138,179,181)]:
        add(n,'ten',ten,'De-rendered topics',sec=sec)
    for n in (5,66):
        add(n,'57',len(topics),'Public topics')
    for n in (66,84):
        add(n,'47',other,'Complement topics')
    for n in (32,):
        add(n,'six',classes,'Recordings with de-rendered topics')
    add(32,'four',public-classes,'Recordings with no de-rendered topic')
    add(38,'three',sum(w in text[I][37] for w in ('First,','Second,','Third,')),'Design problems','article',I)
    add(42,'three',sum(line.startswith(r'\item ') for line in text[I]),'Contribution items','article',I)
    types=rows('q1/findings/stream-types.csv')
    schema={(r['recording'],r['name']):r['schema'] for r in types}
    clouds=sum(schema[r['recording'],r['topic']]=='PointCloud2' for r in fit)
    add(14,'one',1,'Group in recorder seconds','article',B,'definition')
    group(14,'five two one two',[clouds,*[sum(k in r['topic'] for r in fit)
          for k in ('depth','confidence','image_raw')]],'Clouds|Depth|Confidence|Colour','types',B)
    widths=table(FIG/'opening/assets/fig1-widths.csv')
    bits=[int(w[k]) for w in widths for k in ('input_bits','output_bits')]
    group(12,'16 96 32 48',bits,'Range bits|XYZ bits|Pair input bits|Pair RGB bits','widths',I)
    for n,t,v in [(22,'6',bits[1]/bits[0]),(23,'6',bits[1]/bits[0]),(24,'2',32/16),
                  (25,'1.5',bits[3]/bits[2]),(27,'1',1)]:
        add(n,t,v,'Nominal output/input width','widths',I,cell=True)
    add(34,'14','Wang et al. (hot), estimate external to these recordings','TB per day','citation',I,'untraceable')
    add(34,'one','Wang et al. (hot), external vehicle','Vehicles in cited estimate','citation',I,'untraceable')
    prog=data('q1/programs/rellis-max.json')['programs']['0']
    psize=len(json.dumps(prog,separators=(',',':')).encode())
    ir=prog['program']['ir']
    fields=ir['layout']['roles']
    xyz=sum(k in fields for k in 'xyz')
    word=int(fields['x'][1][-1])
    beam=ir['projection']['period']
    count=int(row(0)['messages'])
    points=int(pick(rows('q1/findings/word-counts.csv'),recording='RELLIS',topic=TOPICS[0][1],field='x')['count'])
    group(36,'16 three 32',[bits[0],xyz,word*8],'Nominal range|XYZ fields|Float width','rellis',I)
    add(10,'three',xyz,'Coordinate fields','rellis',B)
    group(18,'three 12 48 3.24 2,061 64 2,048 32 16',
          [xyz,xyz*word,ir['layout']['stride'],xyz*word*points/1e9,count,beam,points/count/beam,
           8*int(fields['range'][1][-1]),bits[0]],
          'Fields|XYZ bytes|Stride|XYZ GB|Scans|Beams|Columns|Range field bits|Nominal range bits','rellis',B)
    patterns=series['patterns']
    elev=patterns['lidar']
    for n in (26,32):
        group(n,'16 321',[sum(v>0 for v in elev['elev_counts']),elev['bins_total']],
              'Occupied bins|Bins','elevation',B)
        add(n,'one' if n==26 else '1',int(re.search(r'gt_(\d+)m',next(k for k in elev if 'gt_' in k))[1]),
            'Lower range cutoff (m)','elevation',B)
    add(25,'one',1,'Lower range cutoff (m)','elevation',B)
    add(32,'ten',elev['scans'],'Sampled scans','elevation',B)
    add(25,'0.1',elev['bin_width_deg'],'Bin width (degrees)','elevation',B)
    group(32,'100 171,723 2',[int(re.search(r'every (\d+)',elev['source'])[1]),
          sum(elev['elev_counts']),1000*elev['range_quantum_m']],'Spacing in scans|Points|Range quantum (mm)','elevation',B)
    def chroma(name):
        return [100*a/b for a,b in patterns['pramuka_'+name+'_even_odd']]
    before,after=chroma('colour'),chroma('rectified')
    for n in (26,34):
        group(n,'99.70 63.04',before,'Even chroma (%)|Odd chroma (%)','colour',B)
    group(26,'74.85 74.38',after,'Rectified even (%)|Rectified odd (%)','colour',B)
    group(37,'36.66 0.47',[a-b for a,b in (before,after)],'Gap before (pp)|Gap after (pp)','colour',B)
    amb=rows('q1/findings/ambiguity.csv')[0]
    group(39,'20.85 73,728',[100*int(amb['multiple'])/int(amb['n']),int(amb['n'])],
          'Ambiguous pixels (%)|Sampled pixels','ambiguity',B)

    # Setup and Table 3. Duration belongs to a recording, not to each topic.
    secs=build['recorded_s']
    add(5,'25.7',secs/60,'Public minutes')
    group(5,'ten 149,942 91.2 256',[vehicle['duration']/60,vehicle['messages'],vehicle['raw_B']/1e9,
          len(drive[-1]['ordered_sha256'])*4],
          'Drive minutes|Drive messages|Drive GB|Digest bits','q4')
    order=['UrbanNav-HK-Tunnel','CMHT','RELLIS','GEODE','NarrowWide','CitrusFarm',
           'Freiburg3-far','Minimal-circles-02','OpenLORIS-office1-1','EuRoC']
    for n,case in enumerate(order+['Total'],12):
        if n==22:
            vals=secs,q1['public_messages'],q1['raw_B']/1e9
        else:
            r=pick(recordings,recording=case)
            vals=float(subset(topics,recording=case)[0]['recorded_s']),int(r['messages']),int(r['raw_B'])/1e9
        for col,val,key in zip(text[E][n-1].split('&')[2:5],vals,['seconds','messages','GB'],strict=True):
            add(n,re.search(r'[\d,.]+',col)[0],val,case+' '+key,cell=True)
    urban=order[0]
    group(12,'3 2 2',[len(subset(types,recording=urban,schema='PointCloud2')),
          *[sum(k in r['topic'] for r in subset(fit,recording=urban)) for k in ('velodyne','image_raw')]],
          'UrbanNav LiDAR|De-rendered LiDAR|De-rendered RGB','types',cell=True)
    add(22,'10',ten,'Total de-rendered',cell=True)
    add(30,'two',SAMPLE_SECONDS,'Fitting seconds','parameters')
    cmht=pick(axes,recording='CMHT',topic='/PCL')
    for n in (32,):
        add(n,'0.02',save(int(cmht['fitted_B']),int(cmht['direct_B'])),'CMHT reordering saving (%)','q3')
    host=data('q2/host.json')
    blocks=data('q2/timed/complete.json')
    units=json.loads(gzip.decompress((RAW/'q2/design/units.json.gz').read_bytes()))
    layout=rows('q1/controls/layout.csv')
    target=int(re.search(r'chunk_size=(\d+) << 20',(ROOT/'baselines/mcap/writer.py').read_text())[1])
    add(34,'4',target,'Chunk flush target MiB, see message boundary caveat','layout')
    def delta(arm):
        rr=subset(layout,codec=arm)
        return 100*abs(sumint(rr,'recorder_order_B')/sumint(rr,'grouped_B')-1)
    add(34,'0.3',max(delta(Z19),delta(LZ4)),'Largest pooled layout delta (%), eight recordings per codec','layout',rule='<=')
    add(48,'1.3.1',host['mcap'],'MCAP version','host',rule='exact')
    catalogs=[x for x in data('q2/placement/sn810-placement.json')['files'] if x['file'].endswith('catalog.sqlite')]
    add(48,'76',sum(x['size'] for x in catalogs)/1e6,'Catalog MB','placement')
    add(50,'five',len({r['name'] for r in units if r['pattern']=='W3'}),'Matched recordings','units')
    for k,field,t in [('W1','seconds','5 30'),('W4','n','5 10')]:
        group(50,t,bounds(u['query'][field] for u in subset(units,pattern=k)),k+' min '+field+'|'+k+' max '+field,'units')
    for k,t in [('W2','2,352 98,029'),('W3','3 7'),('W4','6 30')]:
        uu=subset(units,pattern=k)
        group(50,t,bounds(u['messages'] for u in uu),k+' min messages|'+k+' max messages','units')
        if k!='W2':
            anchors,=set(Counter(u['name'] for u in uu).values())
            add(50,'100',anchors,k+' anchors per recording','units')
    trials={b['label']:b['trials'] for b in blocks['used']}
    add(52,'once',trials['HDD']/len(READERS)/len(units),'Trials per request and reader','units')
    add(52,'10',100*trials['HDD-agreement']/trials['HDD'],'Repeated requests (%)','units')
    for dev,upper in zip(DEVICES,['13','5']):
        v=max(float(r['median_abs_log']) for r in derived('agreement') if r['device']==dev and r['pattern'] in ('W3','W4'))
        add(52,upper,100*math.expm1(v),dev+' maximum median multiplicative repeat difference (%)','agreement',rule='<=')
    group(54,'64 22.04 6.8 four four one',[host['ram_GB'],host['os'].split()[1],'.'.join(host['kernel'].split('.')[:2]),
          len(host['read_cores']),host['workers'],len({host['build_core']})],
          'RAM GB|Ubuntu|Kernel|Performance cores|Workers|Build cores','host')
    group(56,'5 512 192',[host['HDD']['usb_Mbps']/1000,host['NVMe']['capacity_GB'],blocks['purge_MiB']],
          'USB Gbit/s|NVMe GB|Purge MiB','host')
    # Q1
    group(68,'two 6.57 10.34',[2,cohort['Size']/1e9,cohort['Best']/1e9],
          'Paired builds|DREAM-Max GB|Best-per-topic GB','control')
    group(66,'33 22 48',[save(allbytes['Fast'],allbytes[k]) for k in ('MCAP','ZstdNineteen','LzFour')],
          'DREAM vs MCAP-Zstd3 (%)|DREAM vs MCAP-Zstd19 (%)|DREAM vs MCAP-LZ4 (%)')
    group(66,'54 9.1 11.2',[rendered,q1['saving_B']/1e9,
          q1['whole_saving_B']/1e9],'DREAM saved (%)|Cohort saved GB|All saved GB')
    comp=totals['Complement']
    add(66,'1.2',abs(save(comp['Fast'],comp['ZstdNineteen'])),'Complement vs MCAP-Zstd19 (%)',rule='<=')
    group(68,'10.34 33',[cohort['Best']/1e9,-save(cohort['Best'],cohort['Fast'])],'Best-per-topic GB|Excess over DREAM (%)')
    add(68,'0.1',100*abs(q3['fit_off_vs_best']-1),'Direct price vs Best-per-topic (%)','control',rule='<=')
    add(68,'36',controlled,'Fitting enabled vs disabled (%)','control')
    group(70,'4 61 29 18 56',[100*(1-v) for v in (ratio(5),ratio(0),q1['without_rellis'][1],ratio(1),ratio(7))],
          'Confidence saving (%)|RELLIS saving (%)|Without RELLIS (%)|GEODE saving (%)|Freiburg3 saving (%)')
    group(70,'sixfold twofold',[bits[1]/bits[0],32/16],'Nominal projection|Nominal depth','widths')
    group(84,'29 30 56',[100*(1-ratio(i)) for i in (8,9,7)],'ZED left saved (%)|ZED right saved (%)|Depth saved (%)')
    group(84,'400 459 3',[int(row(7,parts)[k]) for k in ('direct_records','messages')]+
          [100*(ratio(7,'F_B','MCAP_Zstd19_B')-1)],
          'Direct frames|All frames|Freiburg3 excess (%)')
    images=[r for r in topics if r['cohort']=='complement' and r['winner'].startswith(('JPEG-XL','H264'))]
    group(84,'3.3 3.4',[(sumint(images,'F_B')-sumint(images,'Best_B'))/1e9,(comp['Fast']-comp['Best'])/1e9],'Image codec gap GB|Complement gap GB')
    streams=[data('q1/'+CASES[c]+'-streams.json')[t] for c,t,*_ in TOPICS]
    nw=streams[4]
    group(86,'2.1 311.3 251.6 1,224.2',[sumint(streams,'correction_B')/1e9,nw['correction_B']/1e6,
          nw['state_B']/1e6,
          int(row(4)['MCAP_Zstd3_B'])/1e6],
          'Coded XOR GB|NarrowWide XOR MB|State MB|MCAP-Zstd3 MB','components')
    add(86,'half',(nw['correction_B']+nw['state_B'])/int(row(4)['MCAP_Zstd3_B']),'NarrowWide relative size',rule='<')
    group(86,'20 25',bounds(100*(1-ratio(i,'F_B','MCAP_Zstd3_B')) for i in (5,6)),'Minimum map savings (%)|Maximum map savings (%)')
    fitted_price=int(row(0,axes)['fitted_B'])
    group(86,'2,061 992.4 3,841 0.3',[count,fitted_price/1e6,psize,
          (int(row(0)['S_B'])-fitted_price)/1e6],'RELLIS scans|Records MB|Program B|Overhead MB','rellis')

    # Q2. Pair within each request before computing percentiles.
    paired,ab,bycase,trace,replay,stage=[derived(k) for k in (
        'paired','absolute','by-recording','trace','replay','explanation')]
    def pair(pat,dev,arm=Z):
        return float(pick(paired,device=dev,pattern=pat,arm=arm)['p50'])
    def metric(dev,arm,field,pat='W3'):
        return float(pick(stage,device=dev,pattern=pat,arm=arm)[field])
    def tv(i,field,arm=D,dev='HDD'):
        case,name,*_=TOPICS[i]
        return float(pick(replay,name=CASES[case],topic=name,device=dev,arm=arm)[field])
    def latency(dev,arm,pat='W3',stat='p50'):
        return float(pick(ab,device=dev,pattern=pat,arm=arm)[stat])
    matched=[r for r in derived('by-request') if r['arm']==Z and r['pattern']!='first']
    losses=subset(matched,no_slower='0')
    hdd=subset(losses,device='HDD')
    speeds=[pair(p,d) for p in ('W1','W2','W3','W4') for d in DEVICES]
    group(89,'1.53 2.60 202 192 140', [*bounds(speeds),
          len(losses),len(hdd),sum(r['name']=='urbannav' and r['pattern'] in ('W3','W4') for r in hdd)],
          'Minimum paired median|Maximum paired median|Slower|HDD slower|UrbanNav W3 and W4 slower','paired')
    ls=derived('least-squares')
    group(91,'96 90 11 2 0.30 0.11',[float(pick(ls,device=d)[field])*factor
          for field,factor in [('R_squared',100),('seconds_per_MB',1000),('seconds_per_extent',1000)] for d in DEVICES],
          'HDD R² (%)|NVMe R² (%)|HDD ms/MB|NVMe ms/MB|HDD ms/extent|NVMe ms/extent','least')
    def stages(n,p,t,metrics,arms):
        names=[(k,a) for k in metrics for a in arms]
        group(n,t,[metric('HDD',a,k,p)*(1e-6 if k=='physical_read_B' else 1000) for k,a in names],
              '|'.join('HDD '+p+' '+a+' '+k+' '+('MB' if k=='physical_read_B' else 'ms') for k,a in names),'stages')
    add(93,'quarter',metric('HDD',D,'physical_read_B')/metric('HDD',Z,'physical_read_B'),
        'W3 relative physical bytes','stages',rule='about 10%')
    add(93,'three',metric('HDD',Z,'to_first_s')/metric('HDD',D,'to_first_s'),
        'W3 first delivery ratio','stages')
    def urb(dev,key):
        return float(pick(bycase,device=dev,arm=Z,name='urbannav',pattern='W4')[key])
    def urban_median(arm,key):
        return median(int(r[key]) for r in subset(trace,arm=arm,pattern='W4',name='urbannav'))
    add(104,'half',urban_median(D,'requested_B')/urban_median(Z,'requested_B'),'UrbanNav W4 requested bytes ratio','trace',rule='about half')
    group(104,'78 26',[urban_median(a,'extents') for a in (D,Z)],'UrbanNav W4 DREAM extents|MCAP-Zstd3 extents','trace')
    group(104,'20 100 0.83 2.13',[urb('HDD',k) for k in ['no_slower','n','p50']]+[urb('NVMe','p50')],
          'UrbanNav W4 HDD no slower|Count|HDD paired p50|NVMe paired p50','paired')
    stages(106,'W1','95 156 401 82',['to_first_s','tail_s'],[Z,D])
    group(106,'56.8 135',[metric('HDD',D,'physical_read_B','first')/1e6,metric('HDD',D,'extents','first')],
          'Startup HDD DREAM MB|Startup HDD DREAM extents','stages')
    group(106,'1,159 97',[latency('HDD',a,'first')*1000 for a in (D,Z)],'Startup DREAM ms|Startup MCAP-Zstd3 ms','absolute')
    def whole(dev,arm):
        rr=subset(replay,device=dev,arm=arm,pattern='whole')
        return sum(float(r['recorded_s']) for r in rr)/sum(float(r['wall_s']) for r in rr)
    group(106,'5.7 35.3 3.0 4.0 13.1 18.7',[whole(d,D) for d in DEVICES]+
          [v for d in DEVICES for v in bounds(whole(d,a) for a in READERS[1:])],
          'DREAM HDD|DREAM NVMe|MCAP HDD min|MCAP HDD max|MCAP NVMe min|MCAP NVMe max','replay')
    k=host['workers']
    group(111,'5 54 89 98',[v for d in DEVICES for v in bounds(100*tv(i,'rate',dev=d)*tv(i,'W')/k for i in range(ten))],
          'HDD minimum (%)|HDD maximum (%)|NVMe minimum (%)|NVMe maximum (%)','replay')
    group(113,'27 3.8 71 1.13',[tv(i,key)/tv(i,key,Z)*scale for i in (0,6) for key,scale in [('read_B',100),('rate',1)]],
          'RELLIS bytes (%)|RELLIS rate ratio|Citrus depth bytes (%)|Citrus depth rate ratio','replay')
    group(113,'39.3 40.1 10.0 12.7',[tv(0,'rate',D,'NVMe'),k/tv(0,'W'),1/tv(0,'W'),tv(0,'rate',Z,'NVMe')],
          'RELLIS NVMe DREAM|Four-worker ceiling|One-worker ceiling|RELLIS NVMe MCAP-Zstd3','replay')
    for n,t in [(73,'four'),(110,'four'),(110,'4'),(113,'4'),(181,'four')]:
        add(n,t,k,'DREAM workers','host')
    for n in (74,):
        add(n,'three',len(READERS)-1,'MCAP configurations','host')
    # Q3. The end time is not determined solely by the count of recorder seconds.
    h,l=new
    for n,r in [(125,h),(126,l)]:
        add(n,r['messages'],int(r['messages']),r['recording']+' scans','q3',cell=True)
    hs=save(int(h['fitted_B']),int(h['direct_B']))
    group(117,'300 30 370.4 246.8 33 157 16',
          [int(h['messages']),int(h['total_groups']),int(h['direct_B'])/1e6,
           int(h['fitted_B'])/1e6,hs,int(l['messages']),int(l['total_groups'])],
          'Hesai scans|Hesai groups|Direct MB|Fitted MB|Hesai saved (%)|Livox scans|Livox groups','q3')
    add(117,'eight',len(drive)-1,'Vehicle predictions','q4')
    for n,t,v,k in [(127,'600',vehicle['duration'],'Duration s'),(128,'6,001',vehicle['scans'],'Hesai scans'),
                    (129,'two',len(cameras),'Cameras'),(130,'five',len(chunks),'Chunked')]:
        add(n,t,v,k,'q4',cell=True)
    group(133,'82 49 15 21',[100*float(row(i,axes)['production_Y']) for i in (0,1)]+
          list(bounds(100*float(row(i,axes)['production_Y']) for i in range(2,5))),
          'RELLIS Y (%)|GEODE Y (%)|UrbanNav and NarrowWide lower Y (%)|Upper Y (%)','q3')
    add(133,'40',min(100*(1-ratio(i,'F_B','MCAP_Zstd3_B')) for i in range(2,5)),'Minimum LiDAR savings (%)',rule='>')
    counts=expansion_counts(axes)
    add(137,'31',counts['PricedTopics'],'Priced both ways','q3')
    group(138,'31 14 13 11 seven',counts.values(),'|'.join(counts),'q3')
    group(140,'33 0.86 1',[hs,float(h['X_lower']),float(h['X_upper'])],'Hesai saved (%)|X lower|X upper','q3')
    direct=[r for r in axes if r['priced_groups']==r['total_groups'] and r['fitted_B'] and r['direct_B']
            and float(r['X_lower'] or 0)>1 and int(r['direct_B'])<int(r['fitted_B'])]
    ties=[r for r in direct if int(r['fitted_B'])/int(r['direct_B'])<=1.001]
    add(140,'0.1',max(-save(int(r['fitted_B']),int(r['direct_B'])) for r in ties),'Largest tie (%)','q3',rule='<=')
    group(140,'four three two 1',[len(ties),len(direct)-len(ties),len(subset(direct,recording='CitrusFarm')),
          100*float(pick(direct,recording=urban)['production_Y'])],
          'Direct near ties|Remaining direct|CitrusFarm rectified|UrbanNav left Y (%)','q3')
    # Q4. Form each ratio from sums, before rounding.
    corr=derived('fig8-correction')
    fractions=[100*int(r['correction_B'])/int(r['original_B']) for r in corr]
    prefix=100*sumint(corr[:SAMPLE_SECONDS],'correction_B')/sumint(corr[:SAMPLE_SECONDS],'original_B')
    threshold=max(100*REFIT_FLOOR,REFIT_MULTIPLIER*prefix)
    add(143,'ten',vehicle['duration']/60,'Vehicle minutes','q4')
    add(143,'one',vehicle['programs'],'Initial projection','q4')
    for n in (147,148):
        group(n,('single' if n==148 else 'one')+' 6,001',[vehicle['programs'],vehicle['scans']],'Programs|Scans','scans')
    for n in (148,150):
        group(n,'4.9 6.5',[max(fractions),threshold],'Correction maximum (%)|Refit threshold (%)','scans')
        add(n,'2.2',min(fractions[SAMPLE_SECONDS:]),'Correction minimum (%)','scans')
    med=vehicle['scan_medians']
    add(148,'half',med['F_record_B']/1e6,'Median record MB','scans',rule='about half')
    add(150,'two',SAMPLE_SECONDS,'Fitting interval','parameters')
    add(150,'6,001',vehicle['scans'],'Scans','scans')
    add(150,'8',100*med['F_record_B']/med['original_B'],'Median scan vs recorded (%)','scans')
    add(150,'third',med['F_record_B']/med['Zstd3_alone_B'],'Median scan vs per-scan Zstd3','scans',rule='about 10%')
    zshare=100*med['Zstd3_alone_B']/med['original_B']
    group(150,'3.2 3.5 3.4 twice 25',[prefix,median(fractions[:60]),median(fractions[-60:]),REFIT_MULTIPLIER,zshare],
          'Correction on P (%)|First minute (%)|Last minute (%)|Multiplier|Per-scan median Zstd3 share (%)','scans')
    add(150,'quarter',threshold/zshare,'Threshold relative to Zstd3','scans',rule='about 10%')

    # Q5. Verified builds use all five cost columns. MCAP times encoding alone.
    costs=rows('q5/topics.csv')
    pooled=pick(costs,recording='pooled')
    def full(i):
        return sum(float(v) for key,v in row(i,costs).items() if key.endswith('_cpu_s_per_recorded_s'))
    def best(i):
        return sum(float(row(i,costs)['Best_'+k+'_cpu_per_recorded_s']) for k in ('encode','verify'))
    group(156,'ten nine 0.005',[min(int(row(i,costs)['recorded_s']) for i in range(ten)),
          sum(full(i)<best(i) for i in range(ten)),float(pooled['fit_cpu_s_per_recorded_s'])],
          'Fixed-choice seconds|DREAM faster builds|Pooled fit CPU-s/s','q5')
    add(156,'twice',float(pooled['derender_cpu_s_per_recorded_s'])/build['pooled_mcap_cpu'],
        'Extraction vs MCAP-Zstd3 encode','q5',rule='about 10%')
    group(156,'9.3 9.4 12.4 5.6 0.75 1.03 0.072 0.254',
          [float(row(7,costs)['coder_cpu_s_per_recorded_s']),full(7),best(7),median([best(8),best(9)]),
           full(9),full(8),best(3),full(3)],'Depth coder|Depth DREAM|Depth Best-per-topic|ZED Best-per-topic mean|Right DREAM|Left DREAM|Main Best-per-topic|Main DREAM','q5')
    price=data('q5/prices.json')
    cpu=price['ec2']['on_demand_USD_per_instance_hour']
    std,ia,glacier=[price['s3'][k][0] for k in ('Standard','Standard-IA','Glacier Instant')]
    disk=price['hdd']
    owned=disk['USD']*disk['replicas']/(disk['raw_TB']*1e12/2**30*disk['lifetime_months'])
    def months(storage=std,share=0):
        return (build['extra_fixed_cpu_s']+share*build['recorded_search_cpu_s'])*cpu/3600/build['saved_GiB']/storage
    for n in (161,):
        group(n,'13.2 2.2',[months(share=1),months(share=1/public)],'Full payback|Shared payback','payback')
    group(167,'0.085 0.023 1.0 12.2',[cpu,std,months(),months(share=1)-months()],
          'USD per hour|USD per GiB-month|Fixed months|Search months','payback')
    add(167,'one',months(),'Fixed months','payback')
    group(167,'1.8 5.8 0.0125 0.004 12.6 three',[months(ia),months(glacier),ia,glacier,months(owned),disk['replicas']],
          'IA months|Glacier months|IA price|Glacier price|Disk months|Replicas','payback')
    # Q6. Camera images, LiDAR and the small-message remainder are disjoint.
    cam=sumint(cameras,'MCAP_B')
    total=int(drive[-1]['MCAP_B'])
    camratio=sumint(cameras,'F_B')/cam
    wcam,wlidar=cam/total,int(laser['MCAP_B'])/total
    group(177,'80 70 34 0.80 0.70 0.20 0.34 0.63',
          [100*wcam,100*camratio,100*vehicle['lidar_ratio'],wcam,camratio,wlidar,vehicle['lidar_ratio'],vehicle['ratio']],
          'Camera weight (%)|Camera ratio (%)|LiDAR ratio (%)|Camera weight|Camera ratio|LiDAR weight|LiDAR ratio|Full drive incl. small topics','q4')
    group(179,'56 54 27 33',[100*q1['wire_share'],rendered,100*q1['saving_B']/allbytes['MCAP'],overall],
          'Rendered wire share (%)|DREAM cohort saving (%)|Cohort contribution (pp)|All saving (%)')
    add(179,'half',q1['mcap_share'],'Cohort MCAP-Zstd3 share',rule='about half')
    def excess(case):
        r=pick(recordings,recording=case)
        return -save(int(r['ours_B']),int(r['best_B']))
    group(179,'6 29 3 0.22',[*bounds(100*(1-v) for v in q1['fit_recording_ratios']),
          -excess(order[7]),excess(order[1])],
          'Min saved (%)|Max saved (%)|Minimal-circles saving (%)|CMHT excess (%)')
    add(179,'7',100*(max(q1['default_over_zstd_nineteen'].values())-1),'Zstd19 maximum excess (%)',rule='<=')
    def work(a):
        rr=subset(replay,device='HDD',pattern='topic',arm=a)
        return sum(float(r['W'])*float(r['recorded_s']) for r in rr)/sum(float(r['recorded_s']) for r in rr)
    group(181,'nine 0.040 0.019 81.3 59.5 3.25',[sum(tv(i,'W')>tv(i,'W',Z) for i in range(ten)),work(D),work(Z),
          tv(9,'rate',D,'NVMe'),tv(9,'rate',Z,'NVMe'),tv(9,'W')/tv(9,'W',Z)],
          'More CPU topics|Pooled DREAM W|Pooled MCAP-Zstd3 W|ZED right DREAM|ZED right MCAP-Zstd3|ZED right W ratio','replay')
    # Numeric constants and worked examples have definitions rather than trials.
    for n in (13,20,29,36):
        idx=sum(line.startswith(r'\finding') for line in text[B][:n])
        add(n,str(idx),idx,'Finding number','article',B)
    for n,sec,items in [(46,I,'3'),(30,E,'3 19 3'),(34,E,'3 19'),(84,E,'19'),
                        (147,E,'3'),(150,E,'3'),(156,E,'19')]:
        for token in items.split():
            add(n,token,int(next(a.split('Zstd')[1] for a in READERS if a=='MCAP-Zstd'+token)),
                'Zstd level','layout',sec)
    for n in (52,):
        add(n,'95',95,'Percentile, inclusive interpolation','paired',rule='definition')
    add(74,'four',len({r['pattern'] for r in matched}),'Selective workloads','paired')
    add(150,'two',len(cameras),'Camera image topics','q4')
    add(161,'one',months(),'Known choices (months)','payback')
    for n,t in [(161,'ten'),(167,'ten')]:
        add(n,t,public,'Recordings sharing search','payback')
    add(140,'one',1,'Maximum extra program','q3',rule='definition')
    add(68,'twice',2,'Paired representation choices','control',rule='definition')
    for n,questions in [(43,'1 2 4 6'),(44,'1 6'),(45,'5')]:
        for num in questions.split():
            add(n,num,'Q'+num,'Comparison assignment','article',rule='definition')
    definitions={
        I:{6:'Diagram roles',10:'Pixel pair and luma indices',12:'Diagram consumers',
           36:'Per-message rendering',38:'Scan example',40:'Stored program'},
        B:{6:'Driver example',10:'Timestamp example',14:'Group in recorder seconds',
           25:'Column origin',34:'Pixel indices in the YUV example',39:'Clipping example'},
        E:{5:'One fit and one-second group',30:'FFV1 name',32:'Group in recorder seconds',34:'LZ4 name',
           36:'Single representation',54:'Machine and reader thread counts',73:'Thread count and parity',
           74:'Parity',89:'Parity',91:'Reader comparison',93:'Shared support',104:'Topic file and request',
           106:'One startup per replay',113:'One-worker comparison',117:'Recorder seconds per group',
           133:'Expansion boundary or leading bits',138:'Expansion boundary',140:'Expansion boundary',
           154:'One-time search',160:'Shared search',161:'Share per recording',165:'Search fraction numerator',170:'Cost allocation'}}
    # §§3–5. Separate executable examples from constants and cited claims.
    overview, writer, access = '03-overview','04-writer','05-access'
    group(3,'48 2,061',[ir['layout']['stride'],count],'Point bytes|Scan count','rellis',overview)
    group(52,'48 2,061 one 3,841 481,496 7.65',
          [ir['layout']['stride'],count,len([prog]),psize,fitted_price/count,100*fitted_price/int(row(0)['wire_B'])],
          'Point bytes|Scan count|Shared program|Program bytes|Mean record B|Scan size (%)','rellis',overview)
    # Both comparisons in the group example include the same envelope.
    a,b,direct,second=60,130,110,40
    cap=100
    guarded=min(a,cap)+min(b,cap)
    group(83,'two 100 60 130',[2,cap,a,b],'Scans|Independent bytes|First fit|Second fit',
          'article',writer,rule='definition')
    group(83,'60 100 160',[min(a,cap),min(b,cap),guarded],
          'First guarded|Second guarded|Guarded group','guard',writer)
    group(83,'110 40',[direct,second],'First direct|Second direct','article',writer,rule='definition')
    group(83,'150 10 100',[direct+second,guarded-direct-second,cap],
          'Direct group|Bytes saved|Cap per scan','guard',writer)
    group(18,'150 40',[direct+second,second],'Direct group|Second direct','guard',access)
    from clock_example import delays
    group(25,'123 113 9.3 17.6',delays(),'Scan ordinal|Nearest image ordinal|Sensor lead ms|Recorder lead ms',
          'clocks',access)
    add(2,'four',len({r['pattern'] for r in matched}),'Selective workloads','paired',access)
    add(20,'ten',public,'Public recordings','q1',access)
    for sec,n in [(writer,79),(writer,79),(access,34)]:
        add(n,'256',len(drive[-1]['ordered_sha256'])*4,'Digest bits','q4',sec)
    group(97,'5 twice',[100*REFIT_FLOOR,REFIT_MULTIPLIER],'Refit floor (%)|Prefix multiplier','parameters',writer)
    beam_code=(ROOT/'dream/families/beams.py').read_text()
    quantile=float(re.search(r'errors = .*?, (0\.\d+)\)\)',beam_code)[1])
    add(45,'99',quantile*100,'Range residual percentile','beams',writer)
    add(6,'1,024','ALP vector size from the cited paper','Values per vector','alp','08-related-work','untraceable')
    add(56,'two',len(DEVICES),'Storage devices','host')
    add(86,'two',len(['correction_B','state_B']),'State and correction components','components')
    definitions.update({
        overview:{9:'Shared rendering',12:'Repeated payload example',45:'Single scan',48:'Topic processing',
                  54:'Scans in Figure 3c'},
        writer:{2:'Decision stages',21:'Program storage',41:'Projection and colour examples',
                43:'Example ordinal',45:'Illustrative grid inputs in metres and mm',
                47:'Beam firing',54:'Example ordinal and YUV pair',56:'Pixel mapping',
                58:'RGB clipping limits',60:'Binary shift base',62:'Clipping limits and channel count',
                65:'Candidate comparison',67:'Candidate costs',72:'Direct description',74:'Candidate choice',
                81:'Recorder-second group'},
        access:{2:'Record and layout',9:'Topic window',11:'Scan query',12:'Shared support',
                16:'Topic window',20:'Single message retrieval',30:'Reader paths',
                32:'Catalog lookup',37:'Topic file'},
        '07-lessons':{2:'Temporal conjunction'},'08-related-work':{2:'Prior system classes'}})
    for (sec,n,col),(token,kind) in list(pending.items()):
        if kind=='identifier':
            add(n,token,token,'Workload, product or configuration name','article',sec,'identifier')
        elif n in definitions.get(sec,{}):
            add(n,token,numeric(token),definitions[sec][n],'article',sec,'definition')
        else:
            add(n,token,'No numerical derivation','Unassigned literal','article',sec,'untraceable')
    return sorted(results,key=lambda r:(r['section'],r['line'],r['column']))


def emit():
    results=collect()
    write_csv(OUT/'literals.csv',results)
    return results


if __name__=='__main__':
    for row in emit():
        if row['status'] in ('untraceable','mismatch'):
            print(row['section'][:2],row['line'],row['printed'],row['status'],row['unrounded'])
