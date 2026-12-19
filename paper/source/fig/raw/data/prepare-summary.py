"""Generate the printed read metrics from the 16 December measurements (Python 3)."""
from pathlib import Path
import csv
import re
from decimal import Decimal, ROUND_HALF_UP

root = Path(__file__).resolve().parent
raw = (root/'q2-values.tex').read_text()
data = dict(re.findall(r'\\newcommand\{\\Qtwo(\w+)\}\{([0-9.,]+)\}', raw))

def value(k):
    return Decimal(data[k].replace(',', ''))

def rounded(k, digits=2, divisor=1):
    return format((value(k)/divisor).quantize(Decimal(1).scaleb(-digits),
                                             rounding=ROUND_HALF_UP), ','+f'.{digits}f')

def macro(name, body):
    return '\\newcommand{\\'+name+'}{'+body+'}\n'

def mark_minimum(fields, left, right, a, b):
    # Use the matched, unrounded costs. Equal costs receive the same treatment.
    for column, cost in ((left, a), (right, b)):
        if cost == min(a, b):
            fields[column] = r'\textbf{' + fields[column] + '}'

out = '% Derived from q2-values.tex by prepare-summary.py.\n'
for d, suffix in [('HDD','Disk'),('NVMe','Flash')]:
    assert sum(value(w+d+'Count') for w in ['WOne','WTwo','WThree','WFour']) == value('Anchors'+d+'Count') == 1035
    for name, key in [('ScanSpeed', 'WThree'+d+'PairedPfiftySpeedup'),
                      ('HistorySpeed','WFour'+d+'PairedPfiftySpeedup'),
                      ('TopicMean','Topic'+d+'Geom')]:
        out += macro(name+suffix,rounded(key))
    assert all(value('Topic'+d+c+'FasterCount') == 10 for c in ['ZstdThree','ZstdNineteen','LzFour'])
assert value('AnchorsHDDNoSlower') + value('AnchorsNVMeNoSlower') == value('AnchorsPooledNoSlower')
out += macro('ReadMedian', rounded('AnchorsPooledPairedPfiftySpeedup'))
# Per-request extent counts are printed in the final report of 16 December,
# Table tab:stages. This set of counts is the same on both devices.
cases = [('WOne','W1',71,21),('WTwo','W2',2092,1979),('WThree','W3',25,17),
         ('WFour','W4',26,22),('First','Startup',135,4)]
lines=[]
for dev in ['HDD','NVMe']:
    if lines: lines.append(r'\midrule')
    for i,(case,tag,dr,mc) in enumerate(cases):
        fields=[dev if i==0 else '',tag]
        for reader,ext in [('Dream',dr),('Stock',mc)]:
            base=case+dev+reader
            for met in ['AfterResolveMS','TailMS','PhysicalMB']:
                if case=='First' and met=='TailMS':
                    fields.append('--')
                else:
                    k=base+met
                    digits=1 if (met=='PhysicalMB' and value(k)<100) or (dev=='NVMe' and value(k)<25) else 0
                    fields.append(rounded(k,digits))
            fields.append(f'{ext:,}')
        # Ranges describe layout. Compare time and bytes within one request and device.
        for j, metric in enumerate(('AfterResolveMS','TailMS','PhysicalMB')):
            if case=='First' and metric=='TailMS': continue
            mark_minimum(fields, 2+j, 6+j, value(case+dev+'Dream'+metric),
                         value(case+dev+'Stock'+metric))
        lines.append(' & '.join(fields)+r'\\')
out += macro('ReadStages','\n'+'\n'.join(lines))
# For one recorded second, k / W is the CPU-limited replay rate.
# Check the calculated rates against both the published reader rows and
# the measured fractions of the CPU limit in the measurement export.
topics = ['Rellis','Geode','UrbanRight','UrbanMain','NarrowWide','Confidence',
          'CitrusDepth','Freiburg','ZedLeft','ZedRight']
rows = (root/'topic-reads-final.tex').read_text().splitlines()[1:]
assert len(rows) == len(topics)
workers = Decimal(4)
relative = {'HDD': [], 'NVMe': []}
report=[['topic','storage','CPU_estimate_4_over_W','DREAM_over_estimate','DREAM_rate','MCAP_Zstd3_rate','MCAP_Zstd19_rate','MCAP_LZ4_rate','DREAM_over_MCAP_Zstd3_HDD_bytes','DREAM_over_MCAP_Zstd3_CPU']]
for code, row in zip(topics, rows):
    name, size, cpu, *rates = row.split(' & ')
    assert abs(Decimal(size) - value('Topic'+code+'HDDBytesRatio')) <= Decimal('0.0051')
    assert abs(Decimal(cpu) - value('Cpu'+code+'Ratio')) <= Decimal('0.0051')
    w = value('Cpu'+code+'Dream')
    limit = workers/w
    for idx, dev in enumerate(relative):
        key = 'Topic'+code+dev
        rate = value(key+'Dream')
        delta = rate/limit
        assert abs(value(key+'BoundFraction')-delta) < Decimal('0.0002')
        relative[dev].append(delta)
        for j, reader in enumerate(('Dream','ZstdThree','ZstdNineteen','LzFour')):
            printed = re.search(r'\d+(?:\.\d+)?',rates[4*idx+j])[0]
            unit = Decimal(1).scaleb(Decimal(printed).as_tuple().exponent)
            # Some published cells were rounded twice. Use the full-precision
            # macro directly and flag discrepancies beyond a unit in the last place.
            reading=value(key+reader)
            assert abs(Decimal(printed)-reading) < unit
        report.append([name,dev,f'{limit:.6f}',f'{delta:.6f}']+
                      [str(value(key+r)) for r in ('Dream','ZstdThree','ZstdNineteen','LzFour')]+
                      [str(value('Topic'+code+'HDDBytesRatio')) if dev=='HDD' else '',str(value('Cpu'+code+'Ratio'))])
with (root/'replay-rates.csv').open('w',newline='') as f:
    csv.writer(f,lineterminator='\n').writerows(report)
for dev, name in [('HDD','Disk'), ('NVMe','Flash')]:
    ratios=relative[dev]
    out += macro('Fraction'+name, f'{min(ratios)*100:.0f}--{max(ratios)*100:.0f}\\%')

# Use the source's pooled totals. Adding individually rounded cells can
# introduce a one-digit difference. Keep the raw and uncoded columns in
# topic-sizes-slim.tex for reference, separate from the encoded sizes.
storage=[]
groups={'RELLIS':r'LiDAR points','Citrus confidence':r'Depth and confidence','ZED left':r'Colour images (UrbanNav)'}
for row in (root/'topic-sizes-slim.tex').read_text().splitlines():
    if ' & ' not in row: continue
    row = re.sub(r'\\midrule |\\textbf|[{}\\]','',row)
    name,raw_bytes,uncoded,dream,mx,best,z3,codec=row.split(' & ')
    if name=='Citrus confid.': name='Citrus confidence'
    fields=[name,z3,dream,best,mx,'Zstd 19' if codec=='Zstd19' else codec]
    # Every pair favours DREAM, so the caption states it and no cell is bold.
    for left,right in ((1,2),(3,4)):
        assert Decimal(fields[right].replace(',', '')) < Decimal(fields[left].replace(',', ''))
    if name in groups:
        storage.append(r'\multicolumn{6}{@{}l}{\emph{'+groups[name]+r'}}\\')
    if name=='Pooled':
        storage.append(r'\midrule')
        fields[0]=r'\textbf{Ten topics}'
    storage.append(' & '.join(fields)+r'\\')
assert len(storage)==15
out += macro('ArchivePairs','\n'+'\n'.join(storage))
# Absolute times complement Figure 5. The two short samples use maxima.
with (root/'matched-reads.csv').open('w',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(['request','device','n','reader','median_ms','upper_statistic','upper_ms','paired_median_reader_time_over_DREAM_time'])
    for case,label,_,_ in cases:
        for dev in ['HDD','NVMe']:
            count=int(value(case+dev+'Count'))
            upper='Max' if count<=10 else 'Pninetyfive'
            for key,reader in [('Dream','DREAM'),('ZstdThree','MCAP-Zstd3'),('ZstdNineteen','MCAP-Zstd19'),('LzFour','MCAP-LZ4')]:
                ident=case+dev+key
                ratio=value(ident+'PairedPfiftySpeedup') if key!='Dream' else 1
                writer.writerow([label,dev,count,reader,value(ident+'PfiftyMS'),'max' if count<=10 else 'p95',value(ident+upper+'MS'),ratio])
(root/'evaluation-summary.tex').write_text(out)
