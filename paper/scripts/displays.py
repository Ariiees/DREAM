"""Data adapters for the paper's standalone drawings and table bodies.

All generated material lives in DREAM_OUTPUT. The article and measurement trees
are inputs only. 'released' uses no raw receipt, even for the vehicle.
"""
from bisect import bisect_left
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
import csv
import importlib.util
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from measurements import ROOT, RAW, WORK, OUT, rows, TOPICS, data
from make_values import DEST, inputs
from numbering import pinned
from read_analysis import analyze, table
from snapshot import SOURCE

FIG = SOURCE/'fig/raw'
RELEASE = ROOT/'results/derived'
SCRATCH = DEST.parent
PLOTS = WORK/'figures'
TABLES = WORK/'tables'
METHODS = ['storage', 'reads', 'replay', 'expansion', 'drive', 'cost_comparison']
CODES = ['Rellis', 'Geode', 'UrbanRight', 'UrbanMain', 'NarrowWide', 'Confidence',
         'CitrusDepth', 'Freiburg', 'ZedLeft', 'ZedRight']


def load_module(file):
    spec = importlib.util.spec_from_file_location(file.stem, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_csv(path, records):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def write_json(file, content):
    file.write_text(json.dumps(content, indent=2, allow_nan=False) + '\n')


def vehicle(scans):
    seconds = defaultdict(list)
    for r in scans:
        seconds[int(r['recorder_second'])].append(r)
    result = []
    for index, group in sorted(seconds.items()):
        correction, original = [sum(int(r[k]) for r in group) for k in ('correction_B', 'original_B')]
        result.append(dict(recorder_second=index, scans=len(group), correction_B=correction,
                           original_B=original, correction_ratio=f'{correction/original:.6f}'))
    if list(seconds) != list(range(len(seconds))):
        raise ValueError("Gap in correction series")
    write_csv(OUT/'fig8-correction.csv', result)
    # Recover the scan assigned to each simplified vertex by recorder time.
    # Invert the log-axis ticks to check the vertices against the byte series.
    source = json.loads((FIG/'evaluation/drive-paths.json').read_text())
    t = [float(r['elapsed_s']) for r in scans]
    ticks = source['log_tick_positions']
    scale = (ticks[0] - ticks[2])/2
    checks = {}
    for name, col in [('original','original_B'), ('zstd3','Zstd3_alone_B'), ('dream','F_record_B')]:
        dx = dy = 0.
        for x, y in source['paths'][name]:
            i = bisect_left(t, 600*x)
            j = min(range(max(0,i-1), min(i+1,len(t))), key=lambda j:abs(600*x-t[j]))
            dx = max(dx, abs(x-t[j]/600))
            dy = max(dy, abs(y - (ticks[1] - scale*math.log2(int(scans[j][col])/1e6))))
        checks[name] = dict(vertices=len(source['paths'][name]), max_dx=dx, max_dy=dy)
    write_json(OUT/'fig8-vertices.json', checks)
    return result


def artwork(series, facts):
    a = {}
    a['components_MB'] = {key:[s,c,round(total-s-c,1)]
                          for key, (_,s,c,total,*_) in zip(CODES,series['topics'],strict=True)}
    a['cpu_seconds_per_recorded_second'] = {
        key:line[1:] for key,line in zip(CODES,series['build'],strict=True)}
    short = {'UrbanNav-HK-Tunnel':'UrbanNav', 'Minimal-circles-02':'Minimal-circles',
             'OpenLORIS-office1-1':'OpenLORIS', 'McMaster CMHT':'CMHT'}
    ratios = sorted((int(r['ours_B'])/int(r['best_B']),r['recording'])
                    for r in rows('q1/recordings.csv'))
    a['recording_Max_over_Best'] = {short.get(name,name):round(v,3 if v<1 else 4) for v,name in ratios}
    a['controlled_saving_percent'] = round(100*(1-facts['q1']['bytes']['Fit']['Size']/facts['q3']['direct_bytes']))
    a['expansion'] = dict(lidar=[p[:2] for p in series['xy_lidar']],
                          intervals=[p[2] for p in series['xy_lidar']],
                          depth_lower_bounds=[p[0] for p in series['xy_depth']],
                          colour=series['xy_colour'], screened=facts['q3']['assessed'])
    return a


def table_inputs():
    # The acquisition predictions for the two new LiDARs are author annotations.
    # The expansion scores in axes.csv test a different prediction.
    axes=rows('q3/axes.csv')
    decisions=[]
    for name in ['Hesai','Livox']:
        r,=[x for x in axes if x['recording']==name]
        selected='Direct records' if r['internal_outcome']=='direct' else (
            'Fitted projection' if r['selected_family']=='range_geometry' else r['selected_family'])
        decisions.append(dict(subject=name,prediction='',selected=selected))
    fields={'Fit projection':('Fit projection','projection','Fitted projection'),
            'Keep delivered values':('Keep values','packed YUV permutation','Values kept, reordered into planes'),
            'Small-message chunks':('Chunk by topic','chunk','Per-topic chunks')}
    drive=rows('q5/drive.csv')[:-1]
    for key,(prediction,mode,description) in fields.items():
        selected={r['F_chosen'].split(' (')[0] for r in drive if r['expected']==key}
        decisions.append(dict(subject=mode,prediction=prediction,
                              selected=description if selected=={mode} else ', '.join(sorted(selected))))
    write_csv(OUT/'table7.csv',decisions)
    program=data('q1/programs/rellis-max.json')['programs']['0']
    ir=program['program']['ir']
    r,=[x for x in rows('q1/components.csv') if x['recording']=='RELLIS']
    price,=[x for x in axes if x['recording']=='RELLIS' and x['topic']==r['topic']]
    beams=ir['projection']['period']
    n=int(r['messages'])
    total=int(r['original_B'])/n
    mean=int(price['fitted_B'])/n
    stride=ir['layout']['stride']
    envelope=int(r['unchanged_envelope_B'])/n
    write_json(OUT/'fig3.json',dict(scans=n,beams=beams,columns=(total-envelope)/stride/beams,
                point_bytes=stride,range_unit_mm=1000*ir['projection']['quantum_m'],
                program_bytes_once=len(json.dumps(program,separators=(',',':')).encode()),
                recorded_scan_bytes=total,envelope_bytes=envelope,mean_record_bytes=round(mean),
                record_fraction_percent=round(100*mean/total,2)))


def derive():
    analyze(RAW/'q2/timed', RAW/'q2/audits', OUT)
    for path, content in inputs().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    series, facts = [json.loads((OUT/(name+'.json')).read_text()) for name in ('series','measurements')]
    write_json(OUT/'artwork.json', artwork(series,facts))
    vehicle(rows('q5/scans.csv.gz'))
    table_inputs()
    # The released source fixes extents in prepare-summary.py. Derive them
    # separately from the trace on each device and replace the two extent cells per row.
    script = FIG/'data/prepare-summary.py'
    subprocess.run([sys.executable,'-B',str(copy_script(script))], check=True)
    summary = DEST/'evaluation-summary.tex'
    stages = {(r['device'], r['pattern'], r['arm']):r for r in table(OUT/'explanation.csv')}
    lines = summary.read_text().splitlines(True)
    for i,line in enumerate(lines):
        fields = line.split(' & ')
        if len(fields)!=10:
            continue
        device = fields[0] or device
        pattern = 'first' if fields[1]=='Startup' else fields[1]
        for j,arm in [(5,'DREAM'),(9,'MCAP-Zstd3')]:
            count = Decimal(stages[device,pattern,arm]['extents']).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            fields[j] = re.sub(r'^[\d,]+',f'{count:,.0f}',fields[j])
        lines[i] = ' & '.join(fields)
    summary.write_text(''.join(lines))


def copy_script(path):
    out = SCRATCH/path.relative_to(FIG)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(path.read_text())
    return out


def populate(base):
    """Recreate the paper generator's input tree using only derived files."""
    DEST.mkdir(parents=True, exist_ok=True)
    docs = defaultdict(list)
    for row in table(base/'commands.csv'):
        body = row['value']
        if '\n' in body:
            body = '\n'+body
        docs[row['file']].append('\\newcommand{\\'+row['command']+'}{'+body+'}\n')
    for name, lines in docs.items():
        (DEST/name).write_text(''.join(lines))
    (DEST/'fig8-correction.csv').write_bytes((base/'fig8-correction.csv').read_bytes())
    target = copy_script(FIG/'evaluation/make_eval_figures.py')
    # The author drawing gives every X < 2 the same upper endpoint.
    # Use the actual measured interval for each LiDAR in the reproduction.
    code = target.read_text()
    before = """for u,v in data['lidar']:
        if u<2:c.h(x(u),x(data['range_end']),y(v),.6)"""
    after = """for (u,v),end in zip(data['lidar'],data['intervals'],strict=True):
        if end is not None:c.h(x(u),x(end),y(v),.6)"""
    if before not in code:
        raise ValueError("Review Figure 7 interval handling for this snapshot")
    target.write_text(code.replace(before,after))
    (target.parent/'evaluation-artwork.json').write_bytes((base/'artwork.json').read_bytes())
    (target.parent/'drive-paths.json').write_bytes((FIG/'evaluation/drive-paths.json').read_bytes())
    subprocess.run([sys.executable,'-B',str(copy_script(FIG/'data/prepare-summary.py'))],check=True)
    # Use the measured extent values, including when regenerating a single table.
    (DEST/'evaluation-summary.tex').write_text(''.join(docs['evaluation-summary.tex']))
    subprocess.run([sys.executable,'-B',str(copy_script(FIG/'data/export-plots.py'))],check=True)
    return load_module(target)


def floats():
    labels = pinned()
    result = {}
    for file in sorted((SOURCE/'sections').glob('*.tex')):
        text = file.read_text()
        for m in re.finditer(r'\\begin\{(figure|table)(\*?)\}.*?\\end\{\1\2\}',text,re.S):
            keys = re.findall(r'\\label\{((?:tab|fig):[^}]+)\}',m[0])
            number, = {labels[k] for k in keys}
            tag = m[1]+number
            if tag in result:
                raise ValueError('Duplicate '+tag)
            result[tag] = dict(section=file.stem, line=text[:m.start()].count('\n')+1,
                               end=text[:m.end()].count('\n')+1, body=m[0], labels=keys,
                               files=re.findall(r'\{figures/(.+?)\.pdf\}',m[0]))
    return result


def figure(number, chart):
    PLOTS.mkdir(parents=True,exist_ok=True)
    files = floats()[f'figure{number}']['files']
    if number <= 3:
        opening = load_module(FIG/'build.py')
        opening.check()
        for stem in files:
            opening.compile_tex(FIG/'opening',stem,PLOTS)
    else:
        draw = getattr(chart, METHODS[number-4])
        draw().export(PLOTS)
    return [stem+'.pdf' for stem in files]


def table_body(number, base):
    """Use the paper's tabular layout. Substitute measured cells from the ledgers."""
    TABLES.mkdir(parents=True,exist_ok=True)
    entry = floats()[f'table{number}']
    lines = entry['body'].splitlines()
    cells = defaultdict(list)
    for row in table(base/'literals.csv'):
        if row['section']==entry['section'] and entry['line']<=int(row['line'])<=entry['end']:
            if row['cell']:
                cells[int(row['line'])-entry['line']].append(row)
    for i,values in cells.items():
        for row in sorted(values,key=lambda r:int(r['column']),reverse=True):
            pos = int(row['column'])-1
            if lines[i][pos:pos+len(row['printed'])]!=row['printed']:
                raise ValueError('Table source changed')
            lines[i] = lines[i][:pos]+row['expected']+lines[i][pos+len(row['printed']):]
    if number==7:
        positions=[i for i,line in enumerate(lines) if ' & ' in line and not line.startswith(r'\textbf')]
        for i,row in zip(positions,table(base/'table7.csv'),strict=True):
            first,prediction,last=lines[i].split(' & ')
            ending=last[last.index(r'\\'):]
            lines[i]=' & '.join([first,row['prediction'] or prediction,row['selected']+ending])
    body = '\n'.join(lines)
    for row in table(base/'commands.csv'):
        macro = '\\'+row['command']
        if macro in body:
            body = re.sub(re.escape(macro)+r'(?![A-Za-z])(?:\{\})?',lambda m:row['value'],body)
    path = TABLES/f'table{number}.tex'
    path.write_text(body+'\n')
    return path
