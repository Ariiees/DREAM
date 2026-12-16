"""Reconstruct the numbers written directly into the integrated text and tables."""
import csv
import gzip
import json
import math
import re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from statistics import geometric_mean, median

from measurements import CASES, TOPICS, ROOT, RAW, OUT, data, rows
from read_analysis import READERS, DEVICES, table

SOURCE=ROOT/'paper/source'
SEC='06-evaluation'
Z3,Z19,LZ4=READERS[1:]
D=READERS[0]


def collect():
    text={p.stem:p.read_text().splitlines() for p in (SOURCE/'sections').glob('*.tex')}
    facts=json.loads((OUT/'measurements.json').read_bytes())
    plots=json.loads((OUT/'series.json').read_bytes())
    q1,q3=facts['q1'],facts['q3']
    host=data('q2/host.json')
    blocks=data('q2/timed/complete.json')
    units=json.loads(gzip.decompress((RAW/'q2/design/units.json.gz').read_bytes()))
    topics=rows('q1/topics.csv')
    fit=[r for r in topics if r['cohort']=='de-rendered']
    parts=rows('q1/components.csv')
    axes=rows('q3/axes.csv')
    drive=rows('q5/drive.csv')
    scans=rows('q5/scans.csv.gz')
    prices=data('q4/prices.json')
    def derived(k):return table(OUT/(k+'.csv'))
    paired,ab,bycase,trace,replay,rel,stage,agree=[derived(k) for k in (
        'paired','absolute','by-recording','trace','replay','relative','explanation','agreement')]
    def pick(dataset,**keys):
        match=[r for r in dataset if all(r[k]==v for k,v in keys.items())]
        if len(match)!=1:raise ValueError((keys,len(match)))
        return match[0]
    def pair(pat,dev,arm=Z3):return float(pick(paired,device=dev,pattern=pat,arm=arm)['p50'])
    def metric(dev,arm,field,pat='W3'):
        return float(pick(stage,device=dev,pattern=pat,arm=arm)[field])
    def topic_value(idx,field,arm=D,dev='HDD'):
        case,name,*_=TOPICS[idx]
        return float(pick(replay,name=CASES[case],topic=name,device=dev,arm=arm)[field])
    checks=[]
    def add(n,label,printed,value,src,*,section=SEC,rule='round',observed=None):
        line=text[section][n-1]
        ref=str(printed)
        numeric=ref.replace(',','')
        if observed is not None:
            actual=str(observed)
        else:
            m=re.search(r'(?<![\d.])'+re.escape(ref)+r'(?!\d|\.\d)',line)
            actual=ref if m else 'absent'
        if rule=='round':
            dec=len(numeric.partition('.')[2])
            expected=f"{Decimal(str(value)).quantize(Decimal(1).scaleb(-dec),rounding=ROUND_HALF_UP):.{dec}f}"
            passed=actual.replace(',','')==expected
        elif rule in ('<=','<','>='):
            expected=rule+' '+ref
            passed=actual==ref and {'<=':value<=float(numeric),'<':value<float(numeric),'>=':value>=float(numeric)}[rule]
        elif rule=='about half':
            expected='half'
            passed=actual==ref and .4<=value<=.6
        elif rule=='test':
            expected=ref
            passed=actual==ref and bool(value)
        else:
            expected=str(value)
            passed=expected==actual
        checks.append(dict(section=section,line=n,quantity=label,printed=actual,unrounded=value,
                           expected=expected,rule=rule,source=src,status='match' if passed else 'difference'))
    def group(n,src,labels,values,printed,**kw):
        for label,value,word in zip(labels,values,printed.split(),strict=True):
            add(n,label,word,value,src,**kw)
    def subset(seq,**keys):
        return [r for r in seq if all(r[k]==v for k,v in keys.items())]
    # Repeated claims. The conclusion contains the size macro and a qualitative speed claim.
    for sec,line in [('00-abstract',3),('01-introduction',32)]:
        group(line,'q2',['W3 '+d for d in DEVICES],[pair('W3',d) for d in DEVICES],'1.68 2.22',section=sec)
    for sec,line in [('00-abstract',3),('01-introduction',24),('01-introduction',32),('09-conclusion',3),(SEC,54)]:
        add(line,'Approximate rendered share','half',q1['wire_share'],'q1',section=sec,rule='about half')
    rellis=pick(parts,recording='RELLIS')
    group(24,'q1',['Mean cloud MB','Mean Max MB'],
          [int(rellis[v])/int(rellis['messages'])/1e6 for v in ('original_B','S_B')],'6.3 0.48',section='01-introduction')
    for ln in (14,28):add(ln,'RELLIS messages','2,061',int(rellis['messages']),'q1',section='01-introduction')
    add(32,'Drive scans','6,001',len(scans),'q5',section='01-introduction')
    add(17,'Public topics','57',len(topics),'q1')
    add(17,'Public recordings','ten',q1['recordings']==10,'q1',rule='test')
    group(24,'q1',['UrbanNav clouds','UrbanNav colour'],[sum(r['recording']=='UrbanNav-HK-Tunnel' and
          s in r['topic'] for r in fit) for s in ('velodyne','image_raw')],'2 2')
    group(38,'q2',['RAM GB','USB Gbit/s','NVMe GB'],[host['ram_GB'],host['HDD']['usb_Mbps']/1000,host['NVMe']['capacity_GB']],'64 5 512')
    for name,field in [('i7-13700F',host['cpu']),('22.04',host['os']),('6.8',host['kernel']),('SN810',host['NVMe']['model']),
                       ('XFS',host['HDD']['filesystem']),('ext4',host['NVMe']['filesystem'])]:
        add(38,'Host '+name,name,name in field,'q2',rule='test')
    add(40,'Purge MiB','192',blocks['purge_MiB'],'q2')
    for k in ('W3','W4'):
        counts=Counter(u['name'] for u in units if u['pattern']==k)
        assert len(counts)==5 and len(set(counts.values()))==1
        add(40,k+' anchors per recording','100',min(counts.values()),'q2')
    for dev,upper in zip(DEVICES,['13','4']):
        v=max(float(r['median_abs_log']) for r in agree if r['device']==dev and r['pattern'] in ('W3','W4'))
        add(40,dev+' agreement maximum median percent',upper,100*math.expm1(v),'q2')
        add(40,dev+' strict agreement upper bound (%)',upper,100*math.expm1(v),'q2',rule='<=')
    for tag,result in [('four',len(host['read_cores'])==host['workers']==4),('once',len(units)*4==pick(blocks['used'],label='HDD')['trials']),
                       ('tenth',all(10*pick(blocks['used'],label=d+'-agreement')['trials']==pick(blocks['used'],label=d)['trials'] for d in DEVICES))]:
        add(40,'Protocol '+tag,tag,result,'q2',rule='test')
    layout=rows('q1/controls/layout.csv')
    group(42,'q1',['Zstd compression level','Zstd compression level'],[int(a.split('Zstd')[1]) for a in (Z3,Z19)],'3 19')
    add(42,'MCAP chunk target MiB','4','chunk_size=4 << 20' in (ROOT/'baselines/mcap/writer.py').read_text(),'q1',rule='test')
    add(46,'Digest width','256',len(drive[-1]['ordered_sha256'])*4,'q5')
    for arm,digits in ((Z19,1),(LZ4,2)):
        selected=subset(layout,codec=arm)
        assert len(selected)==8
        sensitivity=100*(sum(int(r['recorder_order_B']) for r in selected)/sum(int(r['grouped_B']) for r in selected)-1)
        add(42,arm+' absolute layout change below 0.3%','0.3',abs(sensitivity),'q1',rule='<')
        add(42,arm+' signed layout change, appendix (%)',('0.3' if digits==1 else '-0.04'),sensitivity,'q1',
            observed='0.3' if digits==1 else '-0.04')
    placement=data('q2/placement/sn810-placement.json')['files']
    add(42,'DREAM catalogs MB','76',sum(x['size'] for x in placement if x['file'].endswith('catalog.sqlite'))/1e6,'q2')
    add(46,'Drive exact messages','149,942',int(drive[-1]['exact_messages']),'q5')
    add(50,'Complement topics','47',q1['complement'],'q1')
    totals=q1['bytes']['Fit']
    labels=['MCAP','Fast','ZstdNineteen','Best','Size']
    group(55,'q1',labels,[totals[k]/1e9 for k in labels],'16.8 7.8 14.1 10.3 6.6')
    add(55,'Fitting off, relative difference (%)','0.1',100*abs(q3['fit_off_vs_best']-1),'q3',rule='<=')
    group(55,'q3',['Fitted/direct minimum','Fitted/direct maximum'],q3['fit_direct_range'],'0.39 0.96')
    group(55,'q1',['Default/Zstd3 without RELLIS','Max/Best without RELLIS'],q1['without_rellis'],'0.52 0.71')
    def row(idx,seq=fit):
        case,name,*_=TOPICS[idx]
        return pick(seq,recording=case,topic=name)
    def ratio(i,a,b,seq=fit):return int(row(i,seq)[a])/int(row(i,seq)[b])
    def bounds(v):return min(v),max(v)
    z=[ratio(i,'F_B','MCAP_Zstd19_B') for i in range(10)]
    group(57,'q1',['Freiburg3/Zstd19','Other minimum','Other maximum'],[z[7],*bounds(z[:7]+z[8:])],'1.03 0.34 0.80')
    group(57,'q1',['Cloud planes minimum','Cloud planes maximum'],bounds([ratio(i,'raw_plane_B','original_B',parts) for i in range(5)]),'0.15 0.56')
    group(57,'q1',['Map bytes minimum','Map bytes maximum'],bounds([ratio(i,'F_B','MCAP_Zstd3_B') for i in [5,6]]),'0.75 0.80')
    add(57,'Map X lower bound','1.14',min(float(row(i,axes)['X_lower']) for i in [5,6]),'q3',rule='>=')
    for i,word,share in [(1,'49','0.82'),(0,'82','0.39'),(2,'15','0.69'),(3,'21','0.64')]:
        add(57,TOPICS[i][2]+' exact words (%)',word,100*float(row(i,axes)['production_Y']),'q3')
        add(57,TOPICS[i][2]+' Max/Best',share,ratio(i,'S_B','Best_B'),'q1')
    coded=sum(data('q1/'+CASES[c]+'-streams.json')[t]['correction_B'] for c,t,*_ in TOPICS)
    add(57,'Coded XOR GB','2.1',coded/1e9,'q1')
    group(65,'q1',['Direct records','Frames'],[int(row(7,parts)[k]) for k in ('direct_records','messages')],'400 459')

    allpairs=subset(derived('by-request'),arm=Z3)
    req=[r for r in allpairs if r['pattern']!='first']
    group(73,'q2',['Selective count','Pooled paired median','DREAM no slower'],
          [len(req),median(float(r['value']) for r in req),sum(int(r['no_slower']) for r in req)],'2,070 2.15 1,868')
    for k,arm,words in [('W3',Z3,'1.68 2.22'),('W3',Z19,'1.49 2.28'),('W4',Z3,'1.92 2.42'),
                        ('W1',Z3,'1.81 1.89'),('W2',Z3,'1.53 2.60')]:
        group(73,'q2',[k+' '+arm+' '+d for d in DEVICES],[pair(k,d,arm) for d in DEVICES],words)
    for dev,words in zip(DEVICES,['23 71','1.1 10.7']):
        group(73,'q2',[dev+' W3 first ms '+a for a in (D,Z3)],[metric(dev,a,'to_first_s')*1000 for a in (D,Z3)],words)
    group(73,'q2',['HDD W3 physical MB '+a for a in (D,Z3)],[metric('HDD',a,'physical_read_B')/1e6 for a in (D,Z3)],'1.5 6.0')
    group(73,'q2',['R squared '+d for d in DEVICES],[float(pick(derived('least-squares'),device=d)['R_squared']) for d in DEVICES],'0.96 0.90')
    for d,words in zip(DEVICES,['0.96 0.83','1.14 2.13']):
        group(73,'q2',['UrbanNav '+d+' '+k for k in ('W3','W4')],
              [float(pick(bycase,device=d,arm=Z3,name='urbannav',pattern=k)['p50']) for k in ('W3','W4')],words)
    group(73,'q2',['UrbanNav W4 extents '+a for a in (D,Z3)],
          [median(int(r['extents']) for r in subset(trace,arm=a,pattern='W4',name='urbannav')) for a in (D,Z3)],'78 26')
    for d,words,mult in zip(DEVICES,['1.16 0.10','108 13'],[1,1000]):
        group(75,'q2',[d+' first '+a for a in (D,Z3)],
              [mult*float(pick(ab,device=d,pattern='first',arm=a)['p50']) for a in (D,Z3)],words)
    group(75,'q2',['First requested MB '+a for a in (D,Z3)],
          [metric('HDD',a,'requested_B','first')/1e6 for a in (D,Z3)],'111 1.8')
    for d,words in zip(DEVICES,['5.7 3.6 4.0 2.9','35 15 13 19']):
        for a,word in zip(READERS,words.split()):
            rr=subset(replay,arm=a,device=d,pattern='whole')
            rate=sum(float(r['recorded_s']) for r in rr)/sum(float(r['wall_s']) for r in rr)
            add(75,d+' pooled whole rate '+a,word,rate,'q2')
    def relative(dev,field):
        return [float(r[field]) for r in subset(rel,device=dev,pattern='topic',arm=Z3)]
    group(77,'q2',['Topic geometric mean '+d for d in DEVICES],
          [geometric_mean(relative(d,'rate_ratio')) for d in DEVICES],'2.51 2.43')
    hdd=[topic_value(i,'read_B')/topic_value(i,'read_B',Z3) for i in range(10)]
    group(77,'q2',['HDD bytes geometric mean','RELLIS bytes','Citrus min bytes','Citrus max bytes','RELLIS speed'],
          [geometric_mean(hdd),hdd[0],*bounds(hdd[5:7]),topic_value(0,'rate')/topic_value(0,'rate',Z3)],'0.46 0.27 0.71 0.78 3.8')
    w=[topic_value(i,'W')/topic_value(i,'W',Z3) for i in range(10)]
    for n in (77,157):
        group(n,'q2',['Resident rate fraction min','Resident rate fraction max'],
              bounds([topic_value(i,'fraction_memory',dev='NVMe') for i in range(10)]),'0.93 1.00')
        group(n,'q2',['W ratio min above one','W ratio max'],bounds([v for v in w if v>1]),'1.25 3.25')
        add(n,'Topics with larger W','nine',sum(v>1 for v in w)==9,'q2',rule='test')
    for a,word in zip((D,Z3),('0.040','0.019')):
        rr=subset(replay,device='HDD',pattern='topic',arm=a)
        pooled=sum(float(r['W'])*float(r['recorded_s']) for r in rr)/sum(float(r['recorded_s']) for r in rr)
        add(77,'Pooled W '+a,word,pooled,'q2')
    add(77,'Freiburg W ratio','0.70',w[7],'q2')
    group(77,'q2',['Minimum topic rate '+d for d in DEVICES],
          [min(topic_value(i,'rate',dev=d) for i in range(10)) for d in DEVICES],'3.2 39')
    for base,dev in ((88,'HDD'),(94,'NVMe')):
        for off,pat in enumerate(('W1','W2','W3','W4','first')):
            n=base+off
            cells=[v.strip() for v in text[SEC][n-1].rstrip('\\').split('&')]
            assert len(cells)==10 and cells[1].lower()==pat.lower()
            for index,arm in enumerate((D,Z3)):
                for j,(field,factor) in enumerate(zip(('to_first_s','tail_s','physical_read_B','extents'),(1000,1000,1e-6,1))):
                    cell=cells[2+4*index+j]
                    val=metric(dev,arm,field,pat)*factor
                    label='Table 5 '+dev+' '+pat+' '+arm+' '+field
                    if pat=='first' and field=='tail_s':
                        add(n,label,'--',val<.01,'q2',rule='test',observed=cell)
                    else:
                        add(n,label,cell,val,'q2',observed=cell)
    lines=(SOURCE/'data/topic-reads-final.tex').read_text().splitlines()
    for i in range(10):
        cells=[s.strip() for s in lines[i+1].rstrip('}\\').split('&')]
        assert len(cells)==11
        for j,field in enumerate(['read_B','W']):
            add(112,'Table 6 '+TOPICS[i][2]+' '+field,cells[j+1],topic_value(i,field)/topic_value(i,field,Z3),'q2',observed=cells[j+1])
            checks[-1].update(section='data/topic-reads-final',line=i+2)
        for k,dev in enumerate(DEVICES):
            speeds=[topic_value(i,'rate',a,dev) for a in READERS]
            for j,(a,speed) in enumerate(zip(READERS,speeds)):
                col=3+4*k+j
                v=cells[col]
                raw=v.replace(r'\textbf{','').replace('}','')
                label='Table 6 '+TOPICS[i][2]+' '+dev+' '+a
                digits=2 if speed<10 else 1 if speed<100 else 0
                add(112,label,f"{speed:.{digits}f}",speed,'q2',observed=raw)
                checks[-1].update(section='data/topic-reads-final',line=i+2)
                add(112,label+' bold','yes' if speed==max(speeds) else 'no','yes' if speed==max(speeds) else 'no',
                    'q2',rule='format',observed='yes' if r'\textbf' in v else 'no')
                checks[-1].update(section='data/topic-reads-final',line=i+2)
    hesai=q3['hesai']
    group(119,'q3',['Hesai fitted MB','Hesai direct MB'],[int(hesai[k])/1e6 for k in ('fitted_B','direct_B')],'246.8 370.4')
    add(119,'Drive predictions','eight',len(drive)==9,'q5',rule='test')
    group(123,'q3',['Hesai X low','Hesai X high','Hesai fitted/direct'],
          [float(hesai['X_lower']),float(hesai['X_upper']),int(hesai['fitted_B'])/int(hesai['direct_B'])],'0.86 1 0.67')
    cmht=pick(axes,recording='CMHT',topic='/PCL')
    add(123,'CMHT permutation saving (%)','0.02',100*(1-int(cmht['fitted_B'])/int(cmht['direct_B'])),'q3')
    add(123,'Registered topics','60',q3['assessed'],'q3')
    add(123,'Minimum fidelity','0.15',min(float(row(i,axes)['production_Y']) for i in range(10)),'q3')
    add(123,'Maximum fidelity','1',max(float(row(i,axes)['production_Y']) for i in range(10)),'q3')
    add(134,'MCAP CPU','0.11',facts['q4']['pooled_mcap_cpu'],'q4')
    add(134,'Ten-second interval','ten',all(r['match'] and int(r['end'])-int(r['begin'])==10**10 for r in data('q1/source/intervals.json')),'q4',rule='test')
    add(140,'Core hour USD','0.085',prices['ec2']['on_demand_USD_per_instance_hour'],'q4')
    add(140,'Owned disk months','12.6',plots['payback'][-1][1],'q4')
    add(140,'S3 payback upper bound','six',max(v[1] for v in plots['payback'][:-1])<=6,'q4',rule='test')
    add(140,'Server TB','480',prices['hdd']['raw_TB'],'q4')
    add(140,'Server replicas','three',prices['hdd']['replicas']==3,'q4',rule='test')
    group(144,'q5',['Duration s','Wire GB','Drive messages'],[float(drive[-1]['duration_s']),int(drive[-1]['original_B'])/1e9,int(drive[-1]['messages'])],'600 91.2 149,942')
    lidar=next(r for r in drive if r['F_fitted_scans'])
    group(146,'q5',['Scans','Original MB','Zstd3 MB','DREAM MB','Correction MB','Drive ratio','LiDAR ratio'],
          [len(scans),*[median(int(r[f]) for r in scans)/1e6 for f in ('original_B','Zstd3_alone_B','F_record_B','correction_B')],
           *[int(r['F_B'])/int(r['MCAP_B']) for r in [drive[-1],lidar]]],'6,001 5.99 1.50 0.49 0.21 0.63 0.34')
    z19=q1['default_over_zstd_nineteen']
    add(159,'Maximum excess over Zstd19 (%)','7',100*(max(z19.values())-1),'q6',rule='<=')
    add(159,'Recordings above Zstd19','three',sum(z>1 for z in z19.values())==3,'q6',rule='test')
    group(159,'q6',['Fitted min','Fitted max','Other min','Other max'],
          [*bounds(q1['fit_recording_ratios']),*bounds(q1['other_recording_ratios'])],'0.71 0.94 0.97 1.002')
    add(159,'Rendered Zstd3 share','half',q1['mcap_share'],'q6',rule='about half')
    group(159,'q6',['Zstd3 fitted GB saved','Zstd3 whole GB saved','Zstd19 fitted GB saved','Zstd19 whole GB saved'],
          [(q1['bytes'][group][k]-q1['bytes'][group]['Fast'])/1e9 for k in ('MCAP','ZstdNineteen') for group in ('Fit','All')],'9.1 11.2 6.3 6.5')
    best=[int(r['ours_B'])/int(r['best_B']) for r in rows('q1/recordings.csv')]
    add(159,'Max smaller than Best','seven',sum(v<1 for v in best)==7,'q6',rule='test')
    add(159,'Maximum excess over Best (%)','0.3',100*(max(best)-1),'q6',rule='<=')
    add(129,'All wins have X above one','1',min(float(row(i,axes)['X_lower']) for i in range(10))>1,'q3',rule='test')
    for quantity,i in [('Year',0),('Day',2)]:
        number=int(prices['access_date'].split('-')[i])
        add(140,'S3 prices '+quantity,str(number),number,'q4')
    return checks


def emit():
    checks=collect()
    with (OUT/'literals.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=checks[0],lineterminator='\n')
        out.writeheader()
        out.writerows(checks)
    return checks


if __name__=='__main__':
    values=emit()
    print(len(values),'literal, table and protocol checks')
    for r in values:
        if r['status']!='match':print(r)
