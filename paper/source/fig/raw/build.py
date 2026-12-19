"""Build the ten standalone PDFs used for Figures 1-9 with pdfLaTeX.

From the project root: python3 fig/raw/build.py preview
The output goes into a separate directory unless you request 'figures'.
Use --stored-tex to compile the editable evaluation sources as saved.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parent
opening=root/'opening'
assets=opening/'assets'
ev=root/'evaluation'
data=root/'data'
names=('fig1-flow','fig1-widths','fig2-patterns','fig3-architecture')

def check():
    widths=(opening/'fig1-widths.tex').read_text()
    for row in csv.DictReader((assets/'fig1-widths.csv').read_text().splitlines()):
        a,b=int(row['input_bits']),int(row['output_bits'])
        assert b/a==float(row['nominal_ratio'])
        for n in (a,b): assert str(n)+' bits' in widths
    points=json.loads((assets/'fig_patterns_data.json').read_text())
    plot=(opening/'fig2-patterns.tex').read_text()
    laser=points['lidar']
    assert sum(laser['elev_counts'])==laser['points_range_gt_1m']
    for centre,count in zip(laser['elev_bin_centres_deg'],laser['elev_counts']):
        assert r'\elevationbin{%.1f}{%d}'%(70+3.2*centre,count) in plot
    for key in ('pramuka_colour_even_odd','pramuka_rectified_even_odd'):
        for a,b in points[key]:
            value=100*a/b
            assert f'{value:.2f}' in plot and f'{150+2.05*(value-60):.3f}' in plot
    r=json.loads((assets/'fig3-rellis.json').read_text())
    assert r['recorded_scan_bytes']==r['beams']*r['columns']*r['point_bytes']+r['envelope_bytes']
    assert r['mean_record_bytes']==r['mean_state_and_side_bytes']+r['mean_XOR_bytes']+r['envelope_bytes']
    assert round(100*r['mean_record_bytes']/r['recorded_scan_bytes'],2)==r['record_fraction_percent']
    diagram=(opening/'fig3-architecture.tex').read_text().replace('{,}',',')
    for key in ('program_bytes_once','recorded_scan_bytes','scans','envelope_bytes','mean_state_and_side_bytes','mean_XOR_bytes','mean_record_bytes'):
        assert format(r[key],',') in diagram
    assert [int(u) for u in re.findall(r'\\drfield\{(\d+)\}',diagram)]==list(r['point_offsets_bytes'].values())
    print('Checked nominal widths, scan counts, chroma percentages and RELLIS byte accounting.',flush=True)

def compile_tex(directory,name,out):
    with TemporaryDirectory() as tmp:
        cmd=['pdflatex','-interaction=nonstopmode','-halt-on-error','-output-directory='+tmp,name+'.tex']
        r=subprocess.run(cmd,cwd=directory,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if r.returncode: raise RuntimeError(r.stdout[-2400:].decode(errors='replace'))
        shutil.copyfile(Path(tmp)/(name+'.pdf'),out/(name+'.pdf'))
        print('Built',name,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path,nargs='?',default=Path('preview'))
    p.add_argument('--stored-tex',action='store_true')
    args=p.parse_args()
    target=args.output.resolve()
    target.mkdir(parents=True,exist_ok=True)
    check()
    for name in names: compile_tex(opening,name,target)
    if args.stored_tex:
        for i in range(4,10): compile_tex(ev,'fig'+str(i),target)
    else:
        subprocess.run([sys.executable,str(ev/'make_eval_figures.py'),str(target)],check=True)

if __name__=='__main__': main()
