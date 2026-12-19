"""Regenerate Figures 4-9 in a separate directory (Python 3.9+, pdfLaTeX).
For example, from the Overleaf root run
    python3 fig/raw/evaluation/make_eval_figures.py preview
The PDF, editable vector drawings and independent TikZ sources use one coordinate
system. The main document only includes prebuilt PDF files.
"""
from pathlib import Path
import argparse, csv, json, math, re, subprocess, tempfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
DATA=ROOT.parent/'data'
measurements=json.loads((ROOT/'evaluation-artwork.json').read_text())
traces=json.loads((ROOT/'drive-paths.json').read_text())
names=['RELLIS','GEODE','UrbanNav right','UrbanNav main','NarrowWide',
       'Citrus confidence','Citrus depth','Freiburg3','ZED left','ZED right']
topics=['Rellis','Geode','UrbanRight','UrbanMain','NarrowWide','Confidence',
        'CitrusDepth','Freiburg','ZedLeft','ZedRight']
devs=['HDD','NVMe']
codecs=['ZstdThree','ZstdNineteen','LzFour']
markers=['open','triangle','diamond']
macros={}
for source in ['q2-values','final-values','deployment-values','topic-values','storage-totals']:
    matches=re.findall(r'\\newcommand\{\\(\w+)\}\{([0-9.,]+)\}',(DATA/(source+'.tex')).read_text())
    macros.update({k:float(v.replace(',','')) for k,v in matches})
def q(key): return macros['Qtwo'+key]
def n(key): return macros[key]
def read_sizes():
    for line in (DATA/'topic-sizes-slim.tex').read_text().splitlines():
        if ' & ' not in line: continue
        cells=re.sub(r'\\midrule |\\textbf|[{}\\,]','',line).split(' & ')
        yield tuple(float(cells[i]) for i in (3,4,5,6))
sizes=list(read_sizes())
assert len(sizes)==11 and all(abs(sum(r[j] for r in sizes[:-1])-sizes[-1][j])<.5 for j in range(4))

# All coordinates use PostScript points from the top left. Draw.io uses a
# larger SVG-like canvas to leave room for editing individual points and labels.
def xy(x,y): return f'({x:.4f},{y:.4f})'
def px(v): return f'{3*v:.4f}'
def color(k): return '#'+('%02x'%round(255*(1-k/100)))*3
def escape(t):
    return (t.replace('&',r'\&').replace('%',r'\%').replace('×',r'$\times$')
             .replace('·',r'$\cdot$').replace('–','--').replace('≥',r'$\geq$')
             .replace('≤',r'$\leq$').replace('Xeff',r'$X_{\rm eff}$')
             .replace('4/W',r'$4/W$').replace('²',r'$^2$'))
class Chart:
    def __init__(self,num,w,h):
        self.num=num
        self.lines=[r'''\documentclass[tikz,border=0pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{libertine}
\usepackage[libertine]{newtxmath}
\begin{document}
\begin{tikzpicture}[x=1bp,y=-1bp,inner sep=0pt,outer sep=0pt,line join=round]
''',r'\useasboundingbox (0,0) rectangle '+xy(w,h)+';']
        self.xml=ET.Element('mxfile',host='app.diagrams.net',compressed='false')
        page=ET.SubElement(self.xml,'diagram',name=f'Figure {num}',id=f'dream-{num}')
        model=ET.SubElement(page,'mxGraphModel',grid='0',page='1',pageScale='1',pageWidth=px(w),pageHeight=px(h),background='#ffffff')
        self.root=ET.SubElement(model,'root')
        ET.SubElement(self.root,'mxCell',id='0')
        ET.SubElement(self.root,'mxCell',id='1',parent='0')
    def obj(self,x,y,w,h,style,t=''):
        cell=ET.SubElement(self.root,'mxCell',id=str(len(self.root)),value=t,style=style,vertex='1',parent='1')
        ET.SubElement(cell,'mxGeometry',x=px(x),y=px(y),width=px(w),height=px(h),**{'as':'geometry'})
    def text(self,x,y,t,size=8,align='l',bold=False,tex=None):
        t=str(t)
        a={'l':'west','c':'center','r':'east'}[align]
        face=r'\bfseries' if bold else ''
        code=tex if tex is not None else re.sub('  +',lambda _:r'\enspace ',escape(t))
        self.lines.append(r'\node[anchor='+a+r',font=\fontsize{'+str(size)+'bp}{'+str(size+1)+'bp}'+r'\selectfont'+face+'] at '+xy(x,y)+r' {\strut '+code+'};')
        width=max(3,len(t))*size*.55
        left=x-width*dict(l=0,c=.5,r=1)[align]
        justify={'l':'left','r':'right','c':'center'}[align]
        # Use an unconstrained text box without font-dependent word wrapping.
        self.obj(left,y-size*.68,width,size*1.36,
          f'text;strokeColor=none;fillColor=none;align={justify};verticalAlign=middle;whiteSpace=nowrap;overflow=visible;html=0;spacing=0;fontFamily=Times New Roman;fontColor=#000000;fontSize={px(size)};fontStyle={int(bold)};',t)
    def path(self,pts,lw=.48,ink=100,dash=False):
        pattern=',dash pattern=on 2.3bp off 1.7bp' if dash else ''
        self.lines.append(fr'\draw[black!{ink},line width={lw}bp{pattern}] '+'--'.join(xy(x,y) for x,y in pts)+';')
        cell=ET.SubElement(self.root,'mxCell',id=str(len(self.root)),edge='1',parent='1',
            style=f'edgeStyle=none;rounded=0;startArrow=none;endArrow=none;strokeColor={color(ink)};strokeWidth={px(lw)};dashed={int(dash)};dashPattern=4 3;')
        geom=ET.SubElement(cell,'mxGeometry',relative='1',**{'as':'geometry'})
        for point,desc in [(pts[0],'sourcePoint'),(pts[-1],'targetPoint')]:
            ET.SubElement(geom,'mxPoint',x=px(point[0]),y=px(point[1]),**{'as':desc})
        if len(pts)>2:
            arr=ET.SubElement(geom,'Array',**{'as':'points'})
            for x,y in pts[1:-1]: ET.SubElement(arr,'mxPoint',x=px(x),y=px(y))
    def line(self,x,y,z,t,*args): self.path([(x,y),(z,t)],*args)
    def h(self,x,z,y,*args): self.line(x,y,z,y,*args)
    def v(self,x,y,z,*args): self.line(x,y,x,z,*args)
    def rect(self,x,y,w,h,fill=0,lw=.42):
        outline=fr'draw=black,line width={lw}bp' if lw else 'draw=none'
        self.lines.append(fr'\path[fill=black!{fill},{outline}] '+xy(x,y)+' rectangle '+xy(x+w,y+h)+';')
        self.obj(x,y,w,h,f'rounded=0;strokeColor={"#000000" if lw else "none"};strokeWidth={px(lw)};fillColor={color(fill)};')
    def hatch(self,x,y,w,h):
        if w<=.01:return
        self.rect(x,y,w,h,0,0)
        u=2
        while u<w+h:
            i=max(u-h,0);j=min(u,w)
            self.line(x+i,y+u-i,x+j,y+u-j,.43)
            u+=3.25
    def mark(self,x,y,shape='open',s=2):
        fill=100 if shape in ['solid','triangle','square','max'] else 0
        style=f'strokeColor=#000000;strokeWidth={px(.68)};fillColor={color(fill)};'
        if shape in ['open','solid']:
            self.lines.append(fr'\draw[fill=black!{fill},line width=.68bp] '+xy(x,y)+f' circle[radius={s}bp];')
            self.obj(x-s,y-s,2*s,2*s,'ellipse;'+style)
        elif shape=='square':self.rect(x-s,y-s,2*s,2*s,100,.44)
        else:
            if shape in ['triangle','delta']:
                pts=[(x,y-s),(x-s,y+s*.8),(x+s,y+s*.8)];kind='triangle;direction=north;'
            else:
                pts=[(x-s,y),(x,y-s),(x+s,y),(x,y+s)];kind='rhombus;'
            self.lines.append(fr'\draw[fill=black!{fill},line width=.64bp] '+'--'.join(xy(*v) for v in pts)+'--cycle;')
            self.obj(x-s,y-s,2*s,2*s,kind+style)
    def export(self,out):
        s='fig'+str(self.num)
        out.mkdir(parents=True,exist_ok=True)
        dest=out/'src';dest.mkdir(exist_ok=True)
        self.lines.extend([r'\end{tikzpicture}',r'\end{document}'])
        (dest/(s+'.tex')).write_text('\n'.join(self.lines)+'\n')
        ET.indent(self.xml)
        ET.ElementTree(self.xml).write(dest/(s+'.drawio'),encoding='utf-8',xml_declaration=True)
        with tempfile.TemporaryDirectory() as tmp:
            run=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','-output-directory='+tmp,s+'.tex'],cwd=dest,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if run.returncode: raise RuntimeError(run.stdout[-1800:].decode(errors='replace'))
            (out/(s+'.pdf')).write_bytes((Path(tmp)/(s+'.pdf')).read_bytes())
        print('Built',s,flush=True)

def storage():
    c=Chart(4,504,173)
    c.text(1,6,'(a) Where the savings come from',8.7,'l',True)
    c.text(163,6,'(b) DREAM storage by topic',8.7,'l',True)
    c.text(363,6,'(c) DREAM-Max by recording',8.7,'l',True)
    def row(y,label,amount,saving='',head=False):
        c.text(3,y,label,8.1,'l',head)
        c.text(113,y,amount,8.1,'r',head or bool(saving))
        if saving:c.text(149,y,saving,8.05 if head else 8.8,'r',True)
    def pair(y,a,s,b,t,precision):
        row(y,a,f'{s:.{precision}f}')
        row(y+11,b,f'{t:.{precision}f}',f'{1-t/s:.0%}')
    c.h(1,152,14,.7)
    row(21,'All 57 topics','GB','Saved',True)
    c.h(1,152,27,.32)
    pair(34,'MCAP-Zstd3',n('AllMCAP'),'DREAM',n('AllFast'),1)
    c.h(1,152,51,.28,45)
    pair(58,'Best-per-topic',n('AllBest'),'DREAM-Max',n('AllSize'),1)
    c.h(1,152,75)
    row(82,'10 de-rendered topics','GB','Saved',True)
    pair(93,'MCAP-Zstd3',sizes[-1][3]/1000,'DREAM',sizes[-1][0]/1000,2)
    c.h(1,152,110,.28,45)
    pair(115,'Best-per-topic',sizes[-1][2]/1000,'DREAM-Max',sizes[-1][1]/1000,2)
    c.rect(1,132,151,40,7,0)
    c.h(1,152,132,.65)
    row(140,'Same 10, DREAM-Max','Ratio','Saved',True)
    row(152,'Fitting disabled','1.00×')
    saved=measurements['controlled_saving_percent']
    row(163,'Fitting enabled',f'{1-saved/100:.2f}×',f'{saved}%')
    c.h(1,152,172,.65)
    for x,k,ink in [(163,'State',61),(194,'XOR',0),(222,'Direct',18)]:
        c.rect(x,18,9,6,ink)
        if k=='XOR':c.hatch(x+.25,18.25,8.5,5.5)
        c.text(x+11,21,k,7.1)
    for x,shape,label in [(259,'open','Best-per-topic'),(310,'max','DREAM-Max')]:
        c.mark(x,21,shape,2.1);c.text(x+4.6,21,label,7.1)
    x0=233;w=111
    for v in [0,.25,.5,.75,1]:
        a=x0+w*v;c.v(a,31,134,.63 if v in (0,1) else .32,100 if v in (0,1) else 20,v==1)
        c.text(a,140.5,('%g'%v),7.6,'c')
    c.h(x0,353,134,.55)
    for i,(key,name) in enumerate(zip(topics,names)):
        dr,mx,be,z3=sizes[i]
        st,xor,oth=measurements['components_MB'][key]
        assert abs(st+xor+oth-dr)<.01
        y=36+10.1*i
        c.text(229,y,name,7.65,'r')
        a=x0+w*st/z3;b=a+w*xor/z3;e=x0+w*dr/z3
        c.rect(x0,y-3.2,e-x0,6.4,19,.48)
        c.rect(x0+.2,y-3,a-x0-.2,6,61,0)
        if xor>0:
            c.hatch(a,y-3,b-a,6);c.v(a,y-3,y+3,.38)
        if e-b>.3:c.v(b,y-3,y+3,.4)
        c.mark(x0+w*be/z3,y,'open',2.2)
        c.mark(x0+w*mx/z3,y,'max',1.95)
    for i in [4.5,7.5]: c.h(163,354,36+10.1*i,.3,50)
    for i,label in [(0,'LiDAR'),(5,'Depth'),(8,'Colour')]:
        c.text(342,36+10.1*i,label,7.1,'r',False,r'\textit{'+label+'}')
    c.text(289,154,'Stored bytes / MCAP-Zstd3',8.2,'c')
    c.text(363,21,'Smaller on 7 of 10 recordings',7.7)
    for v in (0,.5,1):
        a=426+48*v
        c.v(a,31,134,.57 if v!=.5 else .32,100 if v!=.5 else 25,v==1)
        c.text(a,140.5,'%g'%v,7.6,'c')
    c.h(426,477,134,.55)
    for i,(key,v) in enumerate(measurements['recording_Max_over_Best'].items()):
        y=36+10.1*i
        c.text(423,y,key,7.45,'r')
        c.rect(426,y-3.2,48*v,6.4,43 if v<1 else 0,.48)
        c.text(503,y,format(v,'.1%' if v<1 else '.2%'),7.3,'r')
    c.text(433,154,'DREAM-Max / Best-per-topic',8.2,'c')
    return c

def replay():
    c=Chart(6,242,148)
    for x,dev,kind in [(77,'HDD','open'),(122,'NVMe','solid')]:
        c.mark(x,6,kind,2.2);c.text(x+6,6,dev,8.1)
    for v in (0,.25,.5,.75,1):
        x=68+164*v
        c.v(x,15,121,.36 if v<1 else .65,26 if v<1 else 100)
        c.text(x,128,f'{v:.0%}',7.9,'c')
    for i,(key,name) in enumerate(zip(topics,names)):
        rate=4/q('Cpu'+key+'Dream')
        h,v=[q('Topic'+key+dev+'Dream')/rate for dev in devs]
        for dev,value in zip(devs,[h,v]):
            assert abs(value-q('Topic'+key+dev+'BoundFraction'))<.0002
        y=21+10.4*i
        c.text(1,y,name,8)
        a,b=68+164*h,68+164*v
        c.h(a,b,y,.61,55)
        c.mark(a,y,'open',2.25);c.mark(b,y,'solid',2.25)
    c.h(68,232,121,.54)
    c.text(150,141,'DREAM replay rate / (4/W)',8.3,'c')
    return c

def expansion():
    data=measurements['expansion']
    c=Chart(7,242,158)
    def x(v):return 29+50*math.log2(v/.5)
    def y(v):return 87-58*v
    for a,k,title in [(8,'square','LiDAR'),(75,'delta','Depth and confidence'),(193,'open','Colour')]:
        c.mark(a,6,k,2.2);c.text(a+6,6,title,7.9)
    c.rect(29,18,50,69,6,0)
    c.v(79,18,87,.6,100,True)
    c.v(29,18,87);c.h(29,229,87)
    c.text(5,52,'Match fraction Y',7.8,'c',False,r'\rotatebox{90}{Match fraction $Y$}')
    obj=c.root[-1];obj.set('style',obj.get('style')+'rotation=-90;')
    for u in (0,.5,1):
        c.h(26,29,y(u));c.text(23,y(u),'%g'%u,7.9,'r')
    for u in (.5,1,2,4,8):
        c.v(x(u),87,90);c.text(x(u),96,'%g'%u,7.9,'c')
    c.text(129,108,'Effective expansion Xeff (log scale)',8.1,'c')
    c.text(54,50,'No net',7.65,'c');c.text(54,59,'expansion',7.65,'c')
    for row in data['lidar']:
        u,v=row[:2]
        if len(row)>2:c.h(x(u),x(row[2]),y(v),.6)
        c.mark(x(u),y(v),'square',1.95)
    for u in data['depth_lower_bounds']:
        a=x(u);b=y(1)
        end=a+(4.75 if u==1.14 else 8)
        c.h(a,end,b,.58)
        c.path([(end-1.65,b-1.16),(end,b),(end-1.65,b+1.16)],.55)
        c.mark(a,b,'delta',2.2)
    for u,v in data['colour']:c.mark(x(u),y(v),'open',2.15)
    c.path([(x(1.5)+1,32),(122,40),(128,40)],.45,65)
    c.text(130,40,'ZED L/R',7.55)
    c.text(x(5.65)-5,y(.82),'RELLIS',7.5,'r')
    c.text(x(5.91)-5,y(.49),'GEODE',7.5,'r')
    c.h(x(1.5)+4,115,y(.15),.43,65)
    c.text(117,y(.15),'UrbanNav (2), NarrowWide',7.5)
    c.h(1,241,117,.54)
    priced,wins,resolved,expwins,explosses=(int(n(k)) for k in ('PricedTopics','FittedWins','ResolvedWins','ExpansionWins','ExpansionLosses'))
    c.text(1,127,f'{priced} topics priced both ways',7.8,'l',True)
    c.text(241,127,f'Fitting won on {wins}; Xeff > 1 in {expwins} of {resolved}',7.85,'r',True,fr'Fitting won on {wins}; $X_{{\rm eff}}>1$ in {expwins} of {resolved}')
    c.text(1,139,'Winners without expansion: Hesai, CMHT reordering (0.02%)',7.4,'l',False,r'Winners without expansion: Hesai, CMHT reordering (0.02\%)')
    c.text(1,150,f'Xeff > 1 but direct: {explosses} (4 ties within 0.1%, 2 rectified CitrusFarm, UrbanNav left)',7.4,'l',False,
           fr'$X_{{\rm eff}}>1$ but direct: {explosses} (4 ties within 0.1\%, 2 rectified CitrusFarm, UrbanNav left)')
    return c

def drive():
    c=Chart(8,242,196)
    c.text(121,6,'6,001 scans    ·    1 projection program    ·    0 refits',8.65,'c',True)
    left,right,top,low=43,231,30,81
    c.v(left,top,low);c.h(left,right,low)
    for a,t in zip(traces['log_tick_positions'],['500k','1M','2M','5M']):
        z=top+(low-top)*a
        c.h(left-2,left,z)
        c.text(left-5,z,t,7.65,'r')
    for i in range(7):
        x=left+(right-left)*i/6
        c.v(x,low,low+2.5);c.text(x,low+9,100*i,7.6,'c')
    c.text(137,101,'Recorder time (s)',8.0,'c')
    c.text(7,55,'Bytes per scan',7.9,'c',False,r'\rotatebox{90}{Bytes per scan}')
    obj=c.root[-1]
    obj.set('style',obj.get('style')+'rotation=-90;')
    for j,(nm,label,l,ink,dash) in enumerate([('original','Original',24,100,True),('zstd3','Zstd level 3 per scan',80,58,False),('dream','DREAM',181,100,False)]):
        width=.59 if j!=2 else .61
        c.h(l,l+14,20,width,ink,dash);c.text(l+18,20,label,7.8)
        pts=[(left+x*(right-left),top+y*(low-top)) for x,y in traces['paths'][nm]]
        for offset in range(0,len(pts)-1,75):
            c.path(pts[offset:offset+76],width,ink,dash)
    c.text(1,20,'(a)',8.2,'l',True)
    # (b) Per-second correction ratio from results/raw/q5/scans.csv.gz,
    # aggregated by data/fig8-correction.csv, against the refit threshold.
    rows=list(csv.DictReader((DATA/'fig8-correction.csv').read_text().splitlines()))
    ratio=[int(r['correction_B'])/int(r['original_B']) for r in rows]
    first=rows[:2]
    p_ratio=sum(int(r['correction_B']) for r in first)/sum(int(r['original_B']) for r in first)
    limit=max(.05,2*p_ratio)
    assert len(rows)==600 and max(ratio)<limit
    top2,low2=128,170
    def yr(v): return low2-(low2-top2)*v/.08
    c.text(1,122,'(b)',8.2,'l',True)
    c.v(left,top2,low2);c.h(left,right,low2)
    for v in (0,.02,.04,.06,.08):
        c.h(left-2,left,yr(v));c.text(left-5,yr(v),f'{100*v:g}%',7.65,'r')
    for i in range(7):
        x=left+(right-left)*i/6
        c.v(x,low2,low2+2.5);c.text(x,low2+9,100*i,7.6,'c')
    c.text(137,190,'Recorder time (s)',8.0,'c')
    c.text(7,149,'Correction share',7.9,'c',False,r'\rotatebox{90}{Correction}')
    obj=c.root[-1];obj.set('style',obj.get('style')+'rotation=-90;')
    c.h(left,right,yr(limit),.6,100,True)
    c.text(right,yr(limit)-4.5,f'Refit threshold {100*limit:.1f}%',7.4,'r')
    pts=[(left+(right-left)*(int(r['recorder_second'])+.5)/600,yr(v)) for r,v in zip(rows,ratio)]
    for offset in range(0,len(pts)-1,75):
        c.path(pts[offset:offset+76],.5,100)
    c.text(left+3,yr(.075),f'Ratio on P {100*p_ratio:.1f}%, maximum {100*max(ratio):.1f}%',7.4,'l',False,'Ratio on $P$ %.1f\\%%, maximum %.1f\\%%'%(100*p_ratio,100*max(ratio)))
    return c

# A second rendering of the same measurements for comparison in the paper.
def reads():
    c=Chart(5,504,195)
    c.text(1,6,'(a) Request completion',9,'l',True)
    c.text(272,6,'(b) Full-topic replay',9,'l',True)
    c.text(1,20,'DREAM speedup over MCAP-Zstd3',8.3)
    fills={'HDD':0, 'NVMe':38}  # Percent black for the legend and the four bar pairs.
    for d,x in [('HDD',167),('NVMe',211)]:
        c.rect(x,16.8,9,6.4,fills[d],.65)
        c.text(x+13,20,d,8.05)
    c.text(272,20,'DREAM rate / MCAP-Zstd3 rate',8.3)
    keys=['WOne','WTwo','WThree','WFour']
    base=101
    for tick in range(4):
        y=base-23*tick
        c.text(16,y,str(tick)+'×',7.65,'r')
        c.h(19,22,y,.55)
        if tick==1:c.h(22,253,y,.51,65,True)
    c.v(22,32,base,.55)
    for i,(k,title) in enumerate(zip(keys,['Topic window','Replay suffix','Scan + support','Scan history'])):
        x=50+58*i
        c.text(x,110,f"W{i+1}  (n = {int(q(k+'HDDCount'))})",7.55,'c')
        c.text(x,121,title,7.85,'c')
        for j,d in enumerate(devs):
            v=q(k+d+'ZstdThreePairedPfiftySpeedup')
            xx=x+(-10 if j==0 else 10)
            c.rect(xx-7.2,base-v*23,14.4,v*23,fills[d],.66)
            c.text(xx,base-v*23-5.7,f'{v:.2f}',7.95,'c',True)
    c.h(22,253,base,.63)
    c.h(1,255,126.8,.47)
    c.text(1,132.4,'Full replay startup (ms)',8.0,'l',True)
    for y,reader in [(142,'DREAM'),(152,'MCAP-Zstd3')]:
        c.text(1,y,reader,7.95)
    for i,d in enumerate(devs):
        x=138+i*82
        c.text(x,132.4,d,8,'c',True)
        dm=q('First'+d+'DreamPfiftyMS');mc=q('First'+d+'ZstdThreePfiftyMS')
        c.text(x,142,f'{dm:,.0f}',7.9,'c',dm<=mc)
        c.text(x,152,f'{mc:,.0f}',7.9,'c',mc<=dm)
    for x,lab in zip([429,495],devs):c.text(x,20,lab,8.2,'r',True)
    c.h(272,502,27,.48)
    def speedup(key,device):
        ident='Topic'+key+device
        return q(ident+'Dream')/q(ident+'ZstdThree')
    peak={d:max(speedup(k,d) for k in topics) for d in devs}
    for i,(key,lab) in enumerate(zip(topics,names)):
        y=34+i*10.75
        c.text(272,y,lab,8.14)
        for j,d in enumerate(devs):
            a=speedup(key,d)
            c.text(429+66*j,y,f'{a:.2f}×',8.07,'r',a==peak[d])
    c.h(272,502,137.5,.45)
    c.text(272,146.5,'Geometric mean',8.25,'l',True)
    for j,d in enumerate(devs):
        c.text(429+66*j,146.5,f"{q('Topic'+d+'Geom'):.2f}×",8.25,'r',True)
    def limits(vals):
        assert min(vals)>1
        return f'{min(vals):.2f}–{max(vals):.2f}×'
    # Keep the individual ratios in CSV. Ranges in (a) span the four medians,
    # whereas ranges in (b) span ten topic-level rate ratios.
    for start,end,x0,x1,heading in [(1,255,138,220,'Across W1–W4'),(272,502,410,477,'Across ten topics')]:
        c.h(start,end,158,.68)
        c.text(start,165.5,heading,8.0,'l',True)
        c.text(x0,165.5,'HDD',7.8,'c',True)
        c.text(x1,165.5,'NVMe',7.8,'c',True)
        for m,(codec,lab) in enumerate(zip(codecs[1:],['DREAM vs. MCAP-Zstd19','DREAM vs. MCAP-LZ4'])):
            y=177+10.4*m
            c.text(start,y,lab,7.95)
            for j,d in enumerate(devs):
                if start==1:
                    vals=[q(k+d+codec+'PairedPfiftySpeedup') for k in keys]
                else:
                    vals=[q('Topic'+k+d+'Dream')/q('Topic'+k+d+codec) for k in topics]
                c.text([x0,x1][j],y,limits(vals),8.03,'c')
    return c

def cost_comparison():
    c=Chart(9,242,223)
    c.text(1,6,'(a) Build CPU-seconds per recorded second',8.65,'l',True)
    c.h(1,241,11.8,.55)
    c.text(1,25.7,'Topic',7.7,'l',True)
    c.text(95,16.6,'Verified builds',7.55,'c',True)
    c.text(157,16.6,'Encoding only',7.5,'c',True)
    c.h(57,132,21,.32)
    c.h(137,179,21,.32)
    c.text(84.5,25.7,'DREAM',7.5,'r')
    c.text(132,25.7,'Best-per-topic',7.5,'r')
    c.text(179,25.7,'MCAP-Zstd3',7.5,'r')
    c.text(214,16.6,'DREAM /',7.5,'c')
    c.text(214,25.7,'Best-per-topic',7.5,'c')
    c.h(1,241,30.5,.34)
    zero=218
    step=9.25
    for i,(key,name) in enumerate(zip(topics,names)):
        y=36+9.35*i
        dr,best,z3=measurements['cpu_seconds_per_recorded_second'][key]
        c.text(1,y,name,7.45)
        # MCAP-Zstd3 times encoding alone, so only compare the verified builds.
        for x,v,better in [(84.5,dr,dr<=best),(132,best,best<=dr),(179,z3,False)]:
            c.text(x,y,f'{v:.3f}',7.55,'r',better)
        end=zero+step*math.log2(dr/best)
        c.rect(min(zero,end),y-2.75,abs(end-zero),5.5,62 if dr<best else 0,.35)
    c.v(zero,31,127,.57)
    c.v(zero-2*step,127,128.6,.4)
    for val in [.125,.5,1,2,4]:
        x=zero+step*math.log2(val)
        c.v(x,127,130,.48)
        c.text(x,135,{.125:'1/8',.25:'1/4',.5:'1/2',1:'1',2:'2',4:'4'}[val],7.0,'c')
    c.h(1,241,127,.43)
    c.text(1,135,'Fixed program and codec choices',7.5)
    # Analytical sensitivity to sharing. The endpoints are the rounded
    # retention thresholds supplied for zero search and one full search.
    c.text(1,144,'(b) Break-even retention under shared search',8.45,'l',True)
    left,right=28,232
    def x(qty):return left+(qty-1)*(right-left)/9
    def y(months):return 199-months*3.23
    c.v(left,y(14.0),199,.55);c.h(left,right,199,.55)
    c.text(5,176,'Months',7.5,'c',False,r'\rotatebox{90}{Months}')
    obj=c.root[-1];obj.set('style',obj.get('style')+'rotation=-90;')
    fixed=n('MainPayback')
    extra=n('BuildFullPayback')-fixed
    assert round(fixed+extra/10,1)==n('BuildSharedPayback')
    for v in [0,5,10]:
        c.h(left-2,left,y(v),.45)
        c.text(left-5,y(v),str(v),7.45,'r')
    for k in range(1,11):
        c.v(x(k),199,201.2,.4)
        c.text(x(k),206.2,k,7.5,'c')
    c.h(left,right,y(fixed),.56,85,True)
    c.path([(x(1+t/20),y(fixed+extra/(1+t/20))) for t in range(181)],.92)
    c.text(left+5,y(fixed+extra)-.2,f'{fixed+extra:.1f}',7.9)
    c.text(right,y(fixed+extra/10)-6,f'{fixed+extra/10:.1f}',7.9,'r')
    c.h(112,127,155,.92)
    c.text(132,155,'Search cost included',7.65)
    c.h(112,127,165,.56,85,True)
    c.text(132,165,'Known choices (1.0 month)',7.65)
    c.text(130,217,'Recordings per search, r',7.85,'c',False,r'Recordings per search, $r$')
    return c

def export(directory):
    for make in (storage,reads,replay,expansion,drive,cost_comparison):
        make().export(directory)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output_directory',type=Path)
    export(ap.parse_args().output_directory.resolve())
