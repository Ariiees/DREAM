"""Verify archived measurements and reproduce the numerical release offline."""
import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path

from evaluation.q4_vehicle import aggregates
from measurements import ROOT, RAW, WORK, OUT, compute, data, rows
from read_analysis import analyze, read_receipts, READERS, DEVICES
import receipt_checks
from vehicle_series import trace_digest
from exports import export_plots

RELEASE = ROOT / 'results/derived'
PLOT_DATA = ROOT / 'results/plot-data'
CODES = ['Rellis', 'Geode', 'UrbanRight', 'UrbanMain', 'NarrowWide', 'Confidence',
         'CitrusDepth', 'Freiburg', 'ZedLeft', 'ZedRight']


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def integrity():
    from tests.receipt_inventory import check as check_inventory
    check_inventory()
    index=ROOT/'results/evidence/checksums.sha256'
    if index.read_text().strip()!=digest(index.parent/'rellis-clocks.csv')+'  results/evidence/rellis-clocks.csv':
        raise ValueError('RELLIS clock extract hash differs')
    n=0
    for q in ('q1','q2','q3','q4','q5','correctness'):
        root=RAW/q
        index=root/'checksums.sha256'
        keys=set()
        for line in index.read_text().splitlines():
            sha,name=line.split('  ',1)
            p=root/name
            if not p.resolve().is_relative_to(root) or p in keys or digest(p)!=sha:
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


def write_csv(path, records):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def write_json(file, content):
    file.write_text(json.dumps(content, indent=2, allow_nan=False) + '\n')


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
    a['expansion'] = dict(lidar=[p[:2] if p[2] is None else p for p in series['xy_lidar']],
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
    decisions.extend(aggregates.decisions(rows('q4/drive.csv')[:-1]))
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


def metrics():
    """Compare per-request repeat variation and the shift in median latency."""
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


def reproduce():
    OUT.mkdir(parents=True,exist_ok=True)
    analyze(RAW/'q2/timed', RAW/'q2/audits', OUT)
    values,series,facts = compute()
    write_json(OUT/'series.json', series)
    write_json(OUT/'measurements.json', facts)
    write_json(OUT/'vehicle-series.json', trace_digest(RAW/'q4/scans.csv.gz'))
    summary = artwork(series,facts)
    write_json(OUT/'artwork.json', summary)
    write_csv(OUT/'fig8-correction.csv', aggregates.timeline(rows('q4/scans.csv.gz')))
    table_inputs()
    metrics()
    export_plots(values, series, summary, WORK/'results/plot-data', OUT/'fig8-correction.csv')


def compare(root):
    target = WORK/'results'/root.name
    names = {p.name for p in root.iterdir() if p.is_file()}
    changed = [name for name in sorted(names) if not (target/name).is_file()
               or digest(target/name)!=digest(root/name)]
    if changed:
        raise ValueError(f'{root.name} differs from the release: {changed}')
    print(f'PASS {len(names)} {root.name} files reproduced byte for byte')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--summary',action='store_true',help='read the public numerical summaries only')
    args = parser.parse_args()
    if not args.summary:
        integrity()
        reproduce()
        compare(RELEASE)
        compare(PLOT_DATA)
    facts = json.loads((RELEASE/'measurements.json').read_text())
    series = json.loads((RELEASE/'series.json').read_text())
    print('Verified public messages:', facts['q1']['public_messages'])
    print('Space saved against MCAP-Zstd3: {:.2f}%'.format(series['size_labels']['default_saved']))
    for device in DEVICES:
        ratio = series['requests'][device]['W3']['ratios']['MCAP-Zstd3']['PairedPfiftySpeedup']
        print(f'W3 paired median on {device}: {ratio:.2f}x')
    print('Drive scans:',facts['q4']['scans'],'refits:',facts['q4']['refits'])
    print('Known choices and shared search payback in months:',series['payback'])
