"""Offline paper reproduction. Deviation from the snapshot is a result of the audit."""
import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
from itertools import zip_longest
import json
import math
import re
import subprocess

from PIL import Image, ImageChops

import claims
import displays
import make_map
import receipt_checks
import snapshot
from displays import (FIG, DEST, PLOTS, RELEASE, SOURCE, floats, table, write_csv)
from make_map import commands, grid
from measurements import ROOT, OUT, RAW, WORK, TOPICS, CASES, rows, sumint
from read_analysis import READERS, DEVICES, read_receipts


def integrity():
    snapshot.verify()
    from tests.receipt_inventory import check as check_inventory
    check_inventory()
    index=ROOT/'paper/evidence/checksums.sha256'
    if index.read_text().strip()!=snapshot.digest(index.parent/'rellis-clocks.csv')+'  paper/evidence/rellis-clocks.csv':
        raise ValueError('RELLIS clock extract hash differs')
    n=0
    for q in ('q1','q2','q3','q4','q5','correctness'):
        root=RAW/q
        index=root/'checksums.sha256'
        keys=set()
        for line in index.read_text().splitlines():
            sha,name=line.split('  ',1)
            p=root/name
            if not p.resolve().is_relative_to(root) or p in keys or snapshot.digest(p)!=sha:
                raise ValueError('Receipt hash mismatch '+name)
            keys.add(p)
        actual={p for p in root.rglob('*') if p.is_file() and p!=index}
        if keys!=actual:
            raise ValueError('Receipt manifest differs '+str(keys^actual))
        n+=len(keys)
    checks=0
    def compare(category,name,expected,actual):
        nonlocal checks
        checks+=1
        if expected!=actual:
            raise ValueError(f'{category} {name}: {expected!s} vs {actual!s}')
    receipt_checks.verify(compare)
    print(n,'sealed receipts and',checks,'integrity checks passed')
    return n,checks


def render(file,tag):
    dest=WORK/'comparison'/(file.stem+'-'+tag)
    dest.parent.mkdir(exist_ok=True)
    subprocess.run(['pdftoppm','-r','144','-singlefile','-png',file,dest],check=True)
    text=subprocess.check_output(['pdftotext','-layout',file,'-']).decode()
    with Image.open(dest.with_suffix('.png')) as image:
        pixels=image.convert('RGB')
    return pixels,text


def pdf_checks(files):
    result=[]
    tokens=r'\d+(?:,\d{3})*(?:\.\d+)?'
    for name in files:
        paper,txt=render(SOURCE/'figures'/name,'paper')
        built,other=render(PLOTS/name,'rebuilt')
        numbers=re.findall(tokens,txt)
        actual=re.findall(tokens,other)
        difference='dimensions differ'
        if paper.size==built.size:
            delta=ImageChops.difference(paper,built)
            difference=sum(pixel!=(0,0,0) for pixel in delta.getdata())
        result.append([name,len(numbers),len(actual),
                       'match' if numbers==actual else 'mismatch',difference,
                       'same' if txt.split()==other.split() else 'different'])
        print('PDF',name,'numeric tokens',len(numbers),result[-1][3],'changed pixels',difference)
        if numbers!=actual:
            print('PDF differences',[(x,y) for x,y in zip_longest(numbers,actual) if x!=y])
    return result


def same(a,b):
    try:
        return Decimal(a)==Decimal(b)
    except (InvalidOperation,ValueError,TypeError):
        return a==b


def values(base):
    """All CSV cells and all calibrated drawing coordinates, with their primary keys."""
    records=[]
    def cell(place,key,field,reference,value,ok=None):
        if ok is None:
            ok=same(str(reference),str(value))
        records.append(dict(location=place,key=key,field=field,printed=reference,
                            calculated=value,status='match' if ok else 'mismatch'))
    for src in sorted((FIG/'data').glob('*.csv')):
        paper,built=table(src),table(DEST/src.name)
        if not paper or not built or paper[0].keys()!=built[0].keys():
            raise ValueError(src.name+' column mismatch')
        for i,(a,b) in enumerate(zip_longest(paper,built,fillvalue={}),2):
            for k in paper[0]:
                cell(src.name,'L'+str(i),k,a.get(k),b.get(k))
    def walk(place,keys,a,b):
        if isinstance(b,dict):
            for name,v in b.items():
                walk(place,keys+[name],a[name],v)
        elif isinstance(b,list):
            for i,(x,y) in enumerate(zip_longest(a,b)):
                walk(place,keys+[str(i)],x,y)
        elif isinstance(b,(int,float)):
            cell(place,'/'.join(keys[:-1]),keys[-1],a,b,
                 isinstance(a,(int,float)) and math.isclose(a,b,rel_tol=0,abs_tol=1e-12))
    a=json.loads((FIG/'evaluation/evaluation-artwork.json').read_text())
    b=json.loads((base/'artwork.json').read_text())
    for k in ('components_MB','recording_Max_over_Best','controlled_saving_percent','cpu_seconds_per_recorded_second'):
        walk('evaluation-artwork.json',[k],a[k],b[k])
    ax,bx=a['expansion'],b['expansion']
    for k,labels in [('lidar',['RELLIS','GEODE','UrbanNav main','UrbanNav right','NarrowWide']),
                     ('colour',['ZED left','ZED right'])]:
        for i,label in enumerate(labels):
            for j,field in enumerate(('X','Y')):
                cell('Figure 7',label,field,ax[k][i][j],bx[k][i][j])
            if k=='lidar':
                cell('Figure 7',label,'upper endpoint',*(row[2] if len(row)==3 else 'point' for row in (ax[k][i],bx[k][i])))
    walk('Figure 7',['depth_lower_bounds'],ax['depth_lower_bounds'],bx['depth_lower_bounds'])
    cell('Figure 7','screened','count',ax['screened'],bx['screened'])
    walk('Figure 3',[],json.loads((FIG/'opening/assets/fig3-rellis.json').read_text()),
         json.loads((base/'fig3.json').read_text()))
    patterns=json.loads((base/'series.json').read_text())['patterns']
    walk('Figure 2',[],json.loads((FIG/'opening/assets/fig_patterns_data.json').read_text()),patterns)
    for name,v in json.loads((base/'fig8-vertices.json').read_text()).items():
        for key in ['max_dx','max_dy']:
            cell('Figure 8a',name,key,'≤ 0.00005',v[key],v[key]<=.00005)
    summary=table(base/'fig8-correction.csv')
    p=sumint(summary[:2],'correction_B')/sumint(summary[:2],'original_B')
    threshold=100*max(.05,2*p)
    ref=re.search(r'=\s*([\d.]+)%',next(line for line in (FIG/'README.md').read_text().splitlines()
                                      if 'refit threshold is' in line))[1]
    cell('Figure 8b','fig/raw/README.md','threshold %',ref,threshold,claims.rounded(threshold,ref)==ref)
    for line in table(base/'commands.csv'):
        if line['command']=='ReadStages':
            stages=table(base/'explanation.csv')
            for cells in (l.split(' & ') for l in line['printed'].splitlines()):
                if len(cells)!=10:
                    continue
                dev=cells[0] or dev
                pat='first' if cells[1]=='Startup' else cells[1]
                for j,arm in enumerate(READERS[:2]):
                    stage,=[r for r in stages if (r['device'],r['pattern'],r['arm'])==(dev,pat,arm)]
                    for i,(field,scale) in enumerate([('to_first_s',1000),('tail_s',1000),
                                                       ('physical_read_B',1e-6),('extents',1)]):
                        if i==1 and pat=='first':
                            continue
                        number=re.search(r'[\d.,]+',cells[2+4*j+i])[0]
                        amount=float(stage[field])*scale
                        cell('Table 6',dev+' '+pat+' '+arm,field,number,amount,
                             claims.rounded(amount,number)==number)
        if line['command']=='TopicReadsFinal':
            # Independently round the full rates once to three significant digits.
            rr=table(base/'replay.csv')
            for (case,topic,label,_),row,rebuilt in zip(TOPICS,line['printed'].splitlines(),
                                                         line['value'].splitlines(),strict=True):
                rates=rebuilt.rstrip('\\').split(' & ')[3:]
                cells=row.rstrip('\\').split(' & ')[3:]
                for i,dev in enumerate(DEVICES):
                    for j,arm in enumerate(READERS):
                        rate,=[float(r['rate']) for r in rr if (r['name'],r['topic'],r['device'],r['arm'])==
                               (CASES[case],topic,dev,arm)]
                        shown=re.search(r'[\d.]+',cells[4*i+j])[0]
                        generated=re.search(r'[\d.]+',rates[4*i+j])[0]
                        expected=claims.rounded(rate,shown)
                        if generated!=expected:
                            raise ValueError(('Single rounding differs',label,dev,arm,expected,generated))
                        cell('topic-reads-final.tex',label,dev+' '+arm,shown,generated)
    return records


def tables(base,selected):
    refs={k:v for k,_,_,v in commands(FIG/'data')}
    result=[]
    for n in selected:
        ref=floats()['table'+str(n)]['body']
        ref=re.sub(r'\\([A-Za-z]+)(?:\{\})?',lambda m:refs.get(m[1],m[0]),ref)
        generated=displays.table_body(n,base).read_text()
        result.append([n,'match' if ref.split()==generated.split() else 'mismatch'])
        print('Expanded Table',n,result[-1][1])
    return result


def metrics():
    """Side-by-side interpretations for prose where the statistic matters."""
    blocks=read_receipts(RAW/'q2/timed')
    from statistics import median
    repeat=[]
    for device in DEVICES:
        original=blocks[device]
        for pattern in ('W3','W4'):
            for arm in READERS:
                repeat_set={k:r for k,r in blocks[device+'-agreement'].items()
                            if r['pattern']==pattern and r['arm']==arm}
                first=[original[k]['t_last'] for k in repeat_set]
                second=[r['t_last'] for r in repeat_set.values()]
                log=median(abs(math.log(b/a)) for a,b in zip(first,second))
                repeat.append(dict(device=device,pattern=pattern,arm=arm,n=len(first),
                                   multiplicative_pct=100*math.expm1(log),
                                   median_shift_pct=100*(median(second)/median(first)-1)))
    write_csv(OUT/'repeat-metrics.csv',repeat)
    return repeat


def compare_release():
    from tests.map_coverage import check as coverage
    coverage()
    files={p.relative_to(base) for base in (OUT,RELEASE) for p in base.rglob('*') if p.is_file()}
    diff=[]
    for file in sorted(files):
        actual,reference=OUT/file,RELEASE/file
        if not (actual.is_file() and reference.is_file()):
            diff.append(str(file))
        elif snapshot.digest(actual)!=snapshot.digest(reference):
            diff.append(str(file))
    if (ROOT/'PAPER_MAP.md').read_bytes()!=(WORK/'PAPER_MAP.md').read_bytes():
        diff.append('PAPER_MAP.md')
    if diff:
        raise ValueError('Reproduction differs from the release '+str(diff))
    print(len(files),'derived files and PAPER_MAP.md reproduced byte for byte')


def report(seals, pdf, tab, cells, repeat):
    literal=table(OUT/'literals.csv')
    macros=table(OUT/'commands.csv')
    miss=[r for r in literal if r['status']=='mismatch']
    gaps=[r for r in literal if r['status']=='untraceable']
    fail=[r for r in macros if r['status']=='mismatch']
    differences=[r for r in cells if r['status']=='mismatch']
    # Keep the strict audit of every input. Separately report comparisons
    # that affect the article or its displayed tables, figures and plot data.
    cited=[r for r in gaps if r['source'] in ('alp','citation')]
    active_errors=(miss or [r for r in gaps if r not in cited] or [r for r in fail if r['uses']]
                   or [r for r in differences if r['location']!='topic-reads-final.tex']
                   or any(r[3]!='match' for r in pdf) or any(r[1]!='match' for r in tab))
    counts=Counter(r['status'] for r in literal)
    status=Counter(r['status'] for r in macros)
    lines=['# DREAM paper audit','',
           'Run `make check-paper` from the repository root. [Map](../PAPER_MAP.md) · [Reproduction](../REPRODUCE.md) · [Literal ledger](../results/derived/literals.csv) · [Commands](../results/derived/commands.csv) · [Display cells](../results/derived/display-values.csv)','',
           f'Snapshot manifest SHA-256 `{snapshot.digest(snapshot.INDEX)}`. The check verified {len(snapshot.entries())} snapshot files, 575 receipt files ({seals[0]:,} results and six inventories) and {seals[1]:,} receipt consistency checks. No benchmark is executed.','',
           '## Coverage','',
           ('**Typeset comparisons differ.**' if active_errors else '**All measured quantities in the typeset paper match.**'),
           'The strict audit also covers unused macro bodies and numbers attributed to external sources. The explicit dashes are reserved fields with no measurements.','',
           f'- {len(literal)} literal occurrences, including captions and descriptions. {counts["match"]} numeric matches, {len(miss)} mismatches, {len(gaps)} untraceable occurrences, {counts["definition"]} definitions and {counts["identifier"]} names or identifiers.',
           f'- {len(macros):,} macro bodies. {status["match"]:,} calculated matches, {status["no observation"]} explicit dashes and {len(fail)} mismatches. The command ledger lists each by name. {sum(bool(r["uses"]) for r in macros)} macros have direct section uses.',
           f'- {len(cells):,} data and drawing checks, including every plot CSV cell. {len(differences)} differences are listed below.',
           f'- {sum(x[3]=="match" for x in pdf)} of {len(pdf)} PDF number sequences and {sum(x[1]=="match" for x in tab)} of {len(tab)} complete table bodies match. Figure 1 has two PDFs.','',
           '### Numerical conventions','',
           'For literal values, round decimal inputs once to the printed places, half up. Apply strict inequalities before rounding. “About half” uses 0.4–0.6 and the other “about” comparisons use 10% relative tolerance. These are audit conventions. The ledger shows each exact rule. Spelled-out counts have integer precision. A third denotes 1/3. Configuration names, mathematical constants and design examples are indexed separately from observations.','',
           'Macro bodies are compared exactly after trimming outer whitespace. The generators use their published formatting, normally five significant figures for Q2, six for the four W1 NVMe MCAP-Zstd3 first-delivery fields, and decimal half-up for the summary. Table 6 rounds median trace extents half up. CSV numbers are compared as decimals and categorical cells as strings. Drawing coordinates use the indicated displayed precision, with 1e−12 tolerance for binary conversion. Figure 8a retains the author’s vector simplification. Each vertex is checked against the nearest scan time and the logarithmic byte scale to 0.00005 of each axis.','',
           '## Differences in the text','']
    def loc(r):
        return f"{r['section']} L{r['line']} C{r['column']}"
    if miss:
        lines+=grid(['Location','Quantity','Printed','Unrounded','Expected or bound'],
                    [[loc(r),r['quantity'],r['printed'],r['unrounded'],r['expected']] for r in miss])
    if not miss:
        lines+=['Every measured text literal agrees at the stated precision.','']
    lines+=['### Measurement definitions and scope','',
            '1. **§6.1 L52, repeats.** The registered statistic is 100 × expm1(median(abs(log(repeat / primary)))). A change between two medians on the repeated subset is a different statistic. The [repeat ledger](../results/derived/repeat-metrics.csv) shows both by reader and pattern.','']
    lines+=grid(['Device','Largest registered W3/W4 change','Largest absolute shift of medians'],
                [[d]+[f"{max(abs(r[k]) for r in repeat if r['device']==d):.4f}%" for k in ('multiplicative_pct','median_shift_pct')] for d in DEVICES])
    lines+=['The 5% NVMe bound holds for the registered paired statistic. Read literally as a change of medians, L52 would be too strong. On the repeated NVMe subset DREAM shifts by 15.6276% for W3 and 13.0202% for W4. The corresponding median per-request changes are 4.1818% and 3.4977%.','',
            '2. **§6.1 L5 and L48, order.** The registered MCAP controls allow permutations of messages tied in recorder time. Each of the three MCAP readers on each device changes 71 positions in three primary requests, RELLIS whole (2), GEODE W2 (21) and GEODE whole (48). DREAM changes none. The audit verifies identities and payload hashes. The qualification in L48 agrees with [the order ledger](../results/derived/order.csv). See `evaluation/q2_reads/delivery.py`.',
            '3. **§6.1 L34, chunk size and layout.** The writer passes a 4 MiB chunk target and flushes at topic/second boundaries. One RELLIS message is 6,291,671 bytes, so 4 MiB cannot be a hard maximum. [Layout measurements](../results/raw/q1/controls/layout.csv) cover eight recordings for MCAP-Zstd19 and MCAP-LZ4. The pooled comparison is within 0.3%. The file does not establish this for all recordings individually or MCAP-Zstd3. GEODE alone exceeds 0.3% with Zstd19.',
            '4. **§4.4 L97 and §6.3 L150, refitting.** The sector encoder sums compressed correction lengths in `dream/families/firing_groups.py`. `dream/layout.py` accumulates a topic total per recorder second and tracks a single crossing flag per topic. Only stored `projection` mode consumes the queued refit. The scan series verifies the plotted aggregate. No drive scan triggered a refit, so the drive does not test recovery from drift.',
            '5. **Code cross-references.** Some module docstrings retain different equation and section numbers, including `dream/select.py`, `dream/guards.py` and `dream/equations.py`. Follow [main.aux counters](numbering.json) and the [implementation map](../README.md#paper-terms--code). The [provenance index](../results/provenance.csv) pairs sealed measurement commands with current targets.','',
            '## Untraceable and partially supported quantities','']
    lines+=grid(['Location','Printed','Quantity','Available evidence'],[[loc(r),r['printed'],r['quantity'],r['unrounded']] for r in gaps])
    lines+=['- The cited 14 TB per vehicle per day in §1 and the ALP vector length in §8 are external citations. They have no independent measurement in this release.',
            '- Figure 3b supplies 395,672 state and side bytes and 85,609 XOR bytes in `fig/raw/opening/assets/fig3-rellis.json`. Together with the 215-byte envelope these sum to 481,496 bytes. Only the total is independently derived for DREAM-Max. The released stream breakdown is for DREAM. The 16-bit range width and nominal expansions are design inputs.',
            '- §5.2 L25 uses global ordinals. [The clock extract](evidence/rellis-clocks.csv) comes from the hashed RELLIS catalog. All 2,231 left-camera stamps identify image 113 as the nearest to scan 123. It leads by 9.279128 ms in sensor time and 17.628630 ms in recorder time.',
            '- The Freiburg3 coder stage costs 9.3 CPU-s/s in §6.4 L156. The timings do not split the stage further by frame.',
            '- Figure 4a and §6.2 use the sum of the ten direct prices from `q3/axes.csv` as the fitting-disabled comparator. This checks the reported percentage. A separately sealed fitting-disabled archive size is unavailable. Figure 4b “Direct” includes the shared and residual bytes after subtracting displayed state and XOR.',
            '- Table 7 decisions can be checked against `q3/axes.csv` and `q4/drive.csv`. The displayed sensor predictions are distinct from the expansion hypothesis. The receipts alone cannot establish when an author made a prediction. Private vehicle payloads are unavailable.','',
            '## Macro and display differences','']
    first=next(r for r in cells if r['location']=='Table 6' and r['key']=='NVMe W1 MCAP-Zstd3'
               and r['field']=='to_first_s')
    lines+=[f"**Table 6, §6.2** · `fig/raw/data/evaluation-summary.tex` L16 reports {first['printed']} ms for NVMe W1 MCAP-Zstd3 First. The median measured from resolution is {float(first['calculated']):.10f} ms. The two `AfterResolveMS` macros retain six significant digits before the table rounds to a tenth of a millisecond.",'']
    if fail:
        lines+=['### Macro comparisons','',
                'The two `ToFirstMS` macros measure from the end of opening (`t_first − t_open`), including resolution. The source gives them the `AfterResolveMS` value (`t_first − t_resolve`). Table 6 uses `AfterResolveMS`. Neither `ToFirstMS` alias nor `TopicReadsFinal` contributes to the typeset results.','']
        lines+=grid(['Source','Macro','Direct section uses','Snapshot','Recomputed'],
                    [[r['file']+' L'+r['line'],r['command'],r['uses'] or 'None',
                      r['printed'] if '\n' not in r['printed'] else 'See cells below',
                      r['value'] if '\n' not in r['value'] else 'See cells below'] for r in fail])
    if differences:
        lines+=grid(['File or figure','Series','Field','Snapshot','Recomputed'],
                    [[r[k] for k in ('location','key','field','printed','calculated')] for r in differences])
    lines+=['**Auxiliary rates** · `fig/raw/data/topic-reads-final.tex` L5–7. The snapshot formats replay rates to two decimal places before applying display precision. The artifact now formats all 80 rates directly from `replay.csv`. The source remains pinned. The independent check recomputes every rate at the printed precision.','',
            '### PDF comparison','',
            'Numeric tokens follow Poppler reading order. The raster check compares RGB pixels at 144 dpi. TeX and Poppler versions can change glyph placement. See [verification](VERIFICATION.md) for the host and container comparison.','']
    lines+=grid(['PDF','Source numbers','Rebuilt numbers','Numbers','Changed pixels','Text ignoring spaces'],pdf)
    lines+=grid(['Table','Expanded body'],tab)
    csvs=sorted((FIG/'data').glob('*.csv'))
    lines+=grid(['Plot data','Cells checked','Differences','Byte identical'],
                [[p.name,sum(x['location']==p.name for x in cells),sum(x['location']==p.name for x in differences),
                  'yes' if p.read_bytes()==(DEST/p.name).read_bytes() else 'no'] for p in csvs])
    lines+=['## Key recalculations','',
            'The checks below come from the raw receipts via `claims.collect`, `make_values.expansion_counts` and `read_values.selective`. W3 uses the median of matched time ratios per device. Startup has a separate population. The model uses CPU and storage prices in `q5/prices.json`.','']
    wanted={'PricedTopics','FittedWins','ResolvedWins','ExpansionWins','ExpansionLosses','ScanSpeedDisk','ScanSpeedFlash',
            'BuildSearchCPU','BuildSearchPerSecond','BuildExtractShort','BuildMCAPPerSecond',
            'MainPayback','BuildFullPayback','BuildSharedPayback'}
    lines+=grid(['Macro','Calculated','Function'],[[r['command'],r['value'],r['calculation']] for r in macros if r['command'] in wanted])
    lines+=grid(['Source','Quantity','Printed','Recomputed'],[[loc(r),r['quantity'],r['printed'],r['unrounded']]
                for r in literal if r['status']=='match' and ((r['section']==claims.E and int(r['line']) in (68,150,156,167,177))
                or (r['section'] in (claims.A,claims.I) and r['printed']=='36'))])
    lines+=['[Figure 8b](../results/derived/fig8-correction.csv) covers all 600 seconds and 6,001 scans. Twice the unrounded ratio on the first two seconds gives 6.467053%, displayed as 6.47% in the figure notes and 6.5% in the paper.','']
    (WORK/'CHECK_PAPER.md').write_text('\n'.join(lines))
    print('Report',WORK/'CHECK_PAPER.md')
    print(('FAIL' if active_errors else 'PASS'), 'typeset measurements, figures and tables')
    print('Audit includes',len(fail),'macro differences and',len(cited),'external citation literals')
    print('Occurrences',dict(counts),'Macros',dict(status),'Display differences',len(differences))
    return bool(miss or gaps or fail or differences or any(p[3]!='match' for p in pdf) or any(t[1]!='match' for t in tab))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',choices=['check-paper','check','check-strict','paper-values','displays',
                                         *['fig'+str(i) for i in range(1,10)],*['table'+str(i) for i in range(1,8)]])
    parser.add_argument('--raw',action='store_true')
    args=parser.parse_args()
    target=args.target
    checking=target.startswith('check') or target=='paper-values'
    raw=checking or args.raw
    if raw:
        seals=integrity()
        displays.derive()
        claims.emit()
        make_map.macro_rows()
        make_map.make()
        repeat=metrics()
        if args.raw and not checking:
            # Even a single requested display checks the complete set of released inputs.
            displays.populate(OUT)
            write_csv(OUT/'display-values.csv',values(OUT))
            compare_release()
    else:
        snapshot.verify()
    base=OUT if raw else RELEASE
    if target.startswith('table'):
        tables(base,[int(target[5:])])
        return
    chart=displays.populate(base)
    selection=[int(target[3:])] if target.startswith('fig') else range(1,10)
    files=[path for n in selection for path in displays.figure(n,chart)]
    pdf=pdf_checks(files)
    cells=values(base)
    print('Compared',len(cells),'CSV, drawing and precision entries')
    if target.startswith('fig'):
        for r in cells:
            if r['status']=='mismatch' and r['location'].startswith('Figure '+target[3:]):
                print('Coordinate',r['key'],r['field'],r['printed'],'vs',r['calculated'])
        write_csv(WORK/(target+'-comparison.csv'),cells)
        return
    tab=tables(base,range(1,8))
    if checking:
        write_csv(OUT/'display-values.csv',cells)
        different=report(seals,pdf,tab,cells,repeat)
        if args.raw or target in ('check','check-strict'):
            compare_release()
        if target=='check-strict' and different:
            raise SystemExit('See CHECK_PAPER.md for paper discrepancies')
    else:
        write_csv(WORK/'display-values.csv',cells)


if __name__=='__main__':
    main()
