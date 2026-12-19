"""Join pinned LaTeX identifiers and occurrences to the regenerated numerical ledgers."""
from collections import defaultdict
import re
from displays import FIG, DEST, OUT, SOURCE, WORK, floats, table, write_csv
from numbering import pinned


def commands(directory):
    for p in sorted(directory.glob("*.tex")):
        text=p.read_text()
        for match in re.finditer(r'\\newcommand\{\\([A-Za-z]+)\}\{',text):
            pos=match.end()
            depth=1
            while pos<len(text) and depth:
                if text[pos]=="\\" and text[pos+1:pos+2] in ("\\","{","}"):
                    pos+=2
                    continue
                depth+=(text[pos]=="{")-(text[pos]=="}")
                pos+=1
            if depth:
                raise ValueError("Open command in "+str(p))
            yield match[1],p.stem,text[:match.start()].count('\n')+1,text[match.end():pos-1].strip()



RAW_FILES = {
    'q1':'q1/{topics,recordings,default,components}.csv',
    'types':'q1/topics.csv + q1/findings/stream-types.csv',
    'components':'q1/*-streams.json + q1/components.csv',
    'layout':'q1/controls/{layout.csv,*-MCAP-*.json} + baselines/mcap/writer.py',
    'rellis':'q1/{programs/rellis-max.json,findings/word-counts.csv,components.csv}, q3/axes.csv, fig/raw/opening/assets/fig1-widths.csv',
    'widths':'fig/raw/opening/assets/fig1-widths.csv + §§1–2 field definitions',
    'alp':'references.bib (alp), external vector length',
    'beams':'dream/families/beams.py (quanta and errors)',
    'guard':'§4.4 example L83 + dream/guards.py direct_wins',
    'clocks':'paper/evidence/rellis-clocks.csv (i, sid, stamp, ts) + q2/placement/sn810-placement.json + q1/topics.csv',
    'citation':'references.bib (hot), external estimate',
    'article':'Author definition at the cited source line',
    'elevation':'q1/findings/elevations.json',
    'colour':'q1/findings/rendering.csv',
    'ambiguity':'q1/findings/ambiguity.csv',
    'q3':'q3/{axes.csv,other-counts.json}',
    'control':'q3/axes.csv (direct_B) + q1/topics.csv (S_B, Best_B)',
    'parameters':'dream/parameters.py, dream/select.py',
    'q4':'q4/drive.csv + q4/scans.csv.gz',
    'scans':'q4/scans.csv.gz + dream/parameters.py',
    'q5':'q5/topics.csv',
    'payback':'q5/{topics.csv,whole-build.csv,prices.json,build-verification.json} + q1/{topics,default}.csv',
    'host':'q2/{host.json,timed/complete.json}',
    'units':'q2/{design/units.json.gz,timed/complete.json}',
    'placement':'q2/placement/sn810-placement.json',
    'trace':'q2/audits/trace/*/*/summary.json',
}
TIMED='q2/timed/{complete.json,*/trials.jsonl.gz}'
for k in ('agreement','paired','absolute','replay','stages','least'):
    RAW_FILES[k]=TIMED
for k in ('least','stages'):
    RAW_FILES[k]+=' + '+RAW_FILES['trace']
SOURCES={
    'clocks':'clock_example.delays, all 2,231 left images',
    'paired':'by-request.csv value → paired.csv p50, p95, no_slower + by-recording.csv',
    'absolute':'absolute.csv p50, p95',
    'stages':'explanation.csv to_first_s, tail_s, physical_read_B, extents',
    'replay':'replay.csv rate, W, read_B, recorded_s + geomeans.csv rate_ratio',
    'agreement':'agreement.csv median_abs_log',
    'trace':'trace.csv requested_B, extents',
    'least':'least-squares.csv R_squared, seconds_per_MB, seconds_per_extent',
    'scans':'fig8-correction.csv correction_B, original_B + measurements.json q4',
    'q4':'measurements.json q4',
    'q1':'measurements.json q1',
    'q3':'measurements.json q3',
    'q5':'series.json build + measurements.json q5',
    'payback':'series.json payback + measurements.json q5',
    'control':'measurements.json q3.direct_bytes + q1.bytes.Fit',
    'components':'series.json topics',
    'elevation':'series.json patterns.lidar',
    'colour':'series.json patterns.pramuka_*',
    'ambiguity':'measurements.json findings.ambiguous_share',
}


def macro_source(name,body):
    if body==r'\textemdash{}':
        return 'No observation','inventory.json / unmeasured','read_values.reads (missing value)'
    if name.startswith('Deploy'):
        return RAW_FILES['q4']+(' + q4/drive-zstd19.json' if 'ZstdNineteen' in name else ''),'measurements.json q4','make_values.drive'
    if name in ('PricedTopics','FittedWins','ResolvedWins','ExpansionWins','ExpansionLosses'):
        return 'q3/axes.csv','priced_groups, total_groups, fitted_B, direct_B, X_lower, X_upper','make_values.expansion_counts'
    if name in ('DecidableTopics','CueAgreements'):
        return RAW_FILES['q3'],'measurements.json q3','measurements.sensors'
    if name=='RellisFidelity':
        return 'q1/findings/word-counts.csv','bit_exact / count by field','measurements.findings'
    if name.startswith('Build') or name=='MainPayback':
        k='q5' if name in ('BuildBestMed','BuildExtractShort','BuildTotalMed','BuildMCAPPerSecond') else 'payback'
        return RAW_FILES[k],SOURCES[k],'measurements.costs'
    if name.startswith('Qtwo') and name.endswith(('ToFirstMS','AfterResolveMS')):
        origin='t_open' if name.endswith('ToFirstMS') else 't_resolve'
        return TIMED,'measurements.json q2.selective readers, median(t_first − '+origin+') × 1000','read_values.times → q2.add'
    if name=='ReadStages':
        return RAW_FILES['stages'],SOURCES['stages'],'read_values.times → displays.derive + prepare-summary.py'
    if name=='QtwoFigureDevices':
        return 'q2/host.json + q2/timed/complete.json','paired.csv device','read_analysis.DEVICES → read_values.reads'
    if name=='QtwoPlacement':
        return RAW_FILES['placement']+' + q2/host.json','NVMe model and capacity_GB','read_values.reads'
    if name.startswith(('TopicReads','TopicMean','Fraction','QtwoCpu','QtwoTopic','QtwoWhole','QtwoReplay','QtwoAllTopic')):
        fn='topic_table' if name=='TopicReadsFinal' else 'add_replays'
        return TIMED,SOURCES['replay'],'read_analysis.analyze → read_values.'+fn+(' → prepare-summary.py' if name.startswith(('TopicMean','Fraction')) else '')
    if name=='QtwoStageRows':
        return TIMED,'measurements.json q2.selective, readers','read_values.selective'
    if name.startswith(('Qtwo','ScanSpeed','HistorySpeed','ReadMedian')):
        if 'Explanation' in name:
            return RAW_FILES['stages'],SOURCES['stages'],'read_values.reads'
        k='paired' if any(x in name for x in ('Paired','Speedup','Faster','NoSlower','ReadMedian','Ratio','Speed')) else 'absolute'
        col=SOURCES[k] if k=='paired' else 'absolute.csv + measurements.json q2.selective (reader, metric)'
        return TIMED,col,'read_values.selective → q2.add'+(' → prepare-summary.py' if not name.startswith('Qtwo') else '')
    return RAW_FILES['q1']+(' + q1/findings/stream-types.csv' if name=='SmallWireShare' else ''),'measurements.json q1 + series.json topics','measurements.sizes'+(' → prepare-summary.py' if name=='ArchivePairs' else '')


def macro_rows():
    defs={k:(f+'.tex',n,v) for k,f,n,v in commands(FIG/'data')}
    generated={k:v for k,_,_,v in commands(DEST)}
    sites=defaultdict(list)
    for file in sorted((SOURCE/'sections').glob('*.tex')):
        for n,line in enumerate(file.read_text().splitlines(),1):
            for name in re.findall(r'\\([A-Za-z]+)',line):
                if name in defs:
                    sites[name].append(f'{file.stem} L{n}')
    rows=[]
    for name,(f,n,value) in defs.items():
        current=generated.get(name,'[missing calculation]')
        raw,col,fn=macro_source(name,value)
        status='match' if current==value else 'mismatch'
        if value==current==r'\textemdash{}':
            status='no observation'
        rows.append(dict(command=name,file=f,line=n,uses=', '.join(sites[name]),printed=value,value=current,
                         inputs=col,raw=raw,calculation=fn,status=status))
    if generated.keys()-defs.keys():
        raise ValueError('Unmapped generated commands '+str(generated.keys()-defs.keys()))
    write_csv(OUT/'commands.csv',rows)
    return rows


INFO={
 'figure1':('Nominal range and pixel widths','opening/fig1-{flow,widths}.tex + assets/fig1-widths.csv','widths','opening'),
 'figure2':('Elevation and chroma','series.json patterns + opening/fig2-patterns.tex','elevation colour','opening'),
 'figure3':('RELLIS geometry and layout','fig3.json + opening/fig3-architecture.tex + assets/fig3-rellis.json and PNGs','rellis','opening'),
 'figure4':('Storage by comparison, topic, recording','fig4-topics.csv + artwork.json components_MB, recording_Max_over_Best, controlled_saving_percent','q1 components control','storage'),
 'figure5':('Paired completion and replay','fig5-speedups.csv DREAM_speedup + matched-reads.csv median_ms + replay-rates.csv','paired','reads'),
 'figure6':('Replay against 4/W','replay-rates.csv DREAM_over_estimate, CPU_estimate_4_over_W','replay','replay'),
 'figure7':('Expansion and exact matches','artwork.json expansion + commands.csv PricedTopics through ExpansionLosses','q3','expansion'),
 'figure8':('Bytes and correction share','vehicle-series.json panel_a_sha256 + fig8-vertices.json + fig8-correction.csv correction_ratio','scans','drive'),
 'figure9':('Verified build and payback','fig9-build.csv *_cpu_s + fig9-model.csv modelled_months','payback','cost_comparison'),
 'table1':('Acquisition and nominal expansion','literals.csv nominal widths + author categories','widths',''),
 'table2':('W1–W4 definitions','dream/workloads.py + dream/read_plan.py','article',''),
 'table3':('Recordings','literals.csv seconds, messages, GB, counts + data/manifest.csv','q1 types',''),
 'table4':('Comparisons by question','literals.csv comparison assignment + author protocol','article',''),
 'table5':('Storage and codecs','commands.csv ArchivePairs + TopicSizesSlim','q1',''),
 'table6':('Stages, physical bytes, extents','commands.csv ReadStages + '+SOURCES['stages'],'stages',''),
 'table7':('Predictions and decisions','table7.csv selected, prediction + literals.csv counts + q3/axes.csv internal_outcome + q4/drive.csv expected, F_chosen','q3 q4',''),
}

HEAD="""# From the paper to DREAM

[Snapshot](paper/source/main.tex) · [SHA-256 manifest](paper/author.sha256) · [LaTeX counters](paper/numbering.json) · [Audit and exceptions](paper/CHECK_PAPER.md) · [Reproduction](REPRODUCE.md)

Run `make check-paper` for an offline recomputation from the sealed measurements. `make displays` uses just the released derived files and the paper's drawing sources. Use `RAW=1` with an individual display target to rebuild all derived inputs from measurements and check their bytes before drawing. Neither path runs a benchmark.

| Paper question | Subject | Evaluation module | Receipt directory under results/raw | Entry point |
|---|---|---|---|---|
| Q1 | Storage | evaluation/q1_size | q1 | `make q1` |
| Q2 | Reads | evaluation/q2_reads | q2 | `make q2` |
| Q3 | Generalisation to new sensors | evaluation/q3_sensors | q3 | `make q3` |
| Q4 | Stability on the real drive | evaluation/q4_vehicle | q4 | `make q4` (released drive aggregates) |
| Q5 | Build cost and payback | evaluation/q5_cost | q5 | `make q5` |
| Q6 | Limits | evaluation/q6_boundaries | q1, q2, q4 | `make q6` |

The [provenance index](results/provenance.csv) associates each receipt with its current question and command. See the [runner arguments and hardware](REPRODUCE.md) before any full run. [Sections 3–5](README.md#paper-terms--code) describe the implementation and [search spaces](REPRODUCE.md#search-spaces-and-budget).

The two sealed provenance records preserve their command strings. For Figure 8, the scan file named in the pinned drawing notes and generator comment now lives at [results/raw/q4/scans.csv.gz](results/raw/q4/scans.csv.gz). Use the commands above for this checkout.

## How to read the map

Section files live in [paper/source/sections](paper/source/sections). Lines and columns start at 1. Display and definition paths below refer to [fig/raw](paper/source/fig/raw). Derived columns use [results/derived](results/derived), receipts use [results/raw](results/raw), and calculations use [paper/scripts](paper/scripts). The generated plot CSVs also appear in the working directory under `fig/raw/data`. Source line numbers in the command index identify definitions even where the paper never invokes a macro. Multiline values show TeX cells in reading order. A dash (`\\textemdash{}`) denotes no observation.

For W3, divide MCAP-Zstd3 elapsed seconds by DREAM seconds at the **same request key and device**, then take the median. [by-request.csv](results/derived/by-request.csv) holds `value` and [paired.csv](results/derived/paired.csv) holds `p50`. The result is 1.68× on HDD and 2.22× on NVMe. Dividing the two marginal latency medians answers a different question.

The abstract and Figure 4a compare DREAM-Max to Best-per-topic. Section 1 and the last block of Figure 4a compare against direct prices with fitting disabled. Section 6.2 gives both comparisons. These denominators differ even though both savings round to 36%. The five counts under Figure 7 use whole-topic prices. A strict lower bound above one resolves expansion, an upper bound at most one resolves non-expansion, and a lower bound of one with no upper endpoint leaves the test unresolved.

For Figure 8b, use `sum(correction_B)/sum(original_B)` per recorder second. The prefix pools bytes over seconds 0 and 1. The plotted reference is max(5%, twice that fraction). The drive example in Equation (6) uses approximate weights and omits the small-message terms from its illustration. The full-drive calculation includes every topic.

The four NVMe W1 MCAP-Zstd3 first-delivery definitions carry six significant digits. Table 6 uses the median of `t_first − t_resolve`. The two unused `ToFirstMS` definitions include resolution in the artifact calculation. [The audit](paper/CHECK_PAPER.md) distinguishes these time origins and lists the auxiliary replay rates that differ when rounded once.

## Worked lookups

| Paper location | Calculation from the released files | Command |
|---|---|---|
| §5.2 L25 | Global source ordinal 123 on RELLIS. [clock_example.delays](paper/scripts/clock_example.py) selects image 113 from the [clock extract](paper/evidence/rellis-clocks.csv) by nearest sensor time. Subtracting stamp and ts gives 9.279128 and 17.628630 ms. Pass the rebuilt RELLIS DREAM catalog path to verify this extract against its placement hash. | `python3 paper/scripts/clock_example.py` |
| Abstract L6 and §1 L45 | 1 − sum(S_B) / sum(Best_B) in q1/topics.csv for the ten de-rendered topics gives 36.4405%. For §1 L45, §6 L68 (controlled comparison) replace the denominator with the same topics’ direct_B in q3/axes.csv. | `make check-paper` |
| §6 L137–140, Figure 7 | `make_values.expansion_counts` uses q3/axes.csv, both byte charges and priced_groups = total_groups. Of 31 priced topics, 14 fitted wins include 13 resolved and 11 above one. Seven direct wins also exceed one. | `make fig7 RAW=1` |
| §6 L147–150, Figure 8 | `displays.vehicle` reduces q4/scans.csv.gz to [600 second rows](results/derived/fig8-correction.csv). The refit threshold is 6.47% before rounding to 6.5% for the text. | `make fig8 RAW=1` |
| §6 L156–167, Figure 9 | `measurements.costs` uses q5/topics.csv for fitting (0.005), extraction (0.24) and MCAP-Zstd3 encoding (0.11 CPU-s/s). q5/whole-build.csv gives 123,907 CPU-s or 80 per recorded second. The price model gives 1.0, 13.2 and 2.2 months, with 1.8, 5.8 and 12.6 for the other storage choices. | `make fig9 RAW=1` |
| §6 L177, Equation (6) | `claims.collect` divides camera and LiDAR MCAP_B by TOTAL in q4/drive.csv for weights 0.80 and 0.20. The class F_B / MCAP_B ratios are 0.70 and 0.34. TOTAL gives 0.63. | `make check-paper` |

## Numbered displays
"""

def compact(x):
    return ' '.join(str(x).split()).replace('|',r'\|')


def grid(header, records):
    return ['| '+' | '.join(map(compact,row))+' |' for row in [header,['---']*len(header),*records]]+['']


def make():
    labels=pinned()
    macros=table(OUT/'commands.csv')
    literals=table(OUT/'literals.csv')
    displays=floats()
    if set(displays)!=set(INFO):
        raise ValueError('Review float coverage')
    lines=[HEAD]
    rows=[]
    for name in INFO:
        info=displays[name]
        desc,cols,src,method=INFO[name]
        call='displays.table_body → claims.collect' if not method else (
            'displays.figure → build.check, compile_tex' if method=='opening' else
            'displays.populate → evaluation/make_eval_figures.'+method)
        location=f"{info['section']} L{info['line']}–{info['end']}"
        target=name.replace('figure','fig')
        files=', '.join(f+'.pdf' for f in info['files']) or name+'.tex'
        rows.append([name.capitalize().replace('Figure','Figure ').replace('Table','Table ')+' · '+location,
                     desc+' · '+files,cols,' + '.join(RAW_FILES[k] for k in src.split()),call,f'`make {target}`'])
    lines+=grid(['Item and source','Printed display','Derived values or source','Raw files or definitions','Script and function','Command'],rows)
    lines+=['[Display cells and coordinates](results/derived/display-values.csv) record the plot data and drawing checks. [Table 7](results/derived/table7.csv) records the selected modes. The literal and command ledgers carry the other table cells. The audit compares the numbers in both the PDF and the plot files. Tables 1, 2 and 4 use author definitions. Tables 3 and 7 combine author labels with measured values. Tables 5 and 6 expand generated commands.','',
            '## Sections, equations and algorithm','']
    implementations={
        'eq:restore':('dream/record.py rebuild + dream/restore.py', 'make test'),
        'eq:objective':('dream/equations.py archive_bytes + dream/verify.py', 'make q1'),
        'eq:selection':('dream/select.py certified_price, select', 'make q1 ARGS="--refit"'),
        'eq:bound':('dream/guards.py direct_wins + dream/layout.py materialize', 'make test'),
        'eq:read':('dream/equations.py read_time + replay.csv W, rate', 'make fig6 RAW=1'),
        'eq:mix':('dream/equations.py mix + claims.collect, q4/drive.csv F_B, MCAP_B','make check-paper'),
        'alg:writer':('dream/build.py build', 'make review-smoke')}
    numbers=[]
    for p in sorted((SOURCE/'sections').glob('*.tex')):
        for n,line in enumerate(p.read_text().splitlines(),1):
            for label in re.findall(r'\\label\{((?:sec|eq|alg):[^}]+)\}',line):
                fn,cmd=implementations[label] if not label.startswith('sec:') else ('main.aux → numbering.counters','make paper')
                numbers.append([label,labels[label],f'{p.stem} L{n}',fn,'`'+cmd+'`'])
    lines+=grid(['LaTeX label','Number in main.aux','Source','Implementation','Command'],numbers)
    lines+=['## Printed literals','',
            'Use `make check-paper` for any row. [literals.csv](results/derived/literals.csv) contains the unrounded values, printed precision, comparison rule and status. The ledger includes repeated occurrences, captions, accessibility descriptions, examples and configuration names. Cross-references use the counters above.','']
    records=[]
    inline=[]
    for r in literals:
        code=r['source']
        location=f"{r['section']} L{r['line']} C{r['column']}"
        where=f"{location} · {r['quantity']}"
        value=r['printed']
        records.append([where,'`'+value+'`',f"literals.csv / unrounded ({r['status']}) "+SOURCES.get(code,''),
                        RAW_FILES[code],'claims.collect' if code!='article' else 'claims.positions','`make check-paper`'])
        inline.append(dict(location=location,element=r['quantity'],printed=value,status=r['status']))
    lines+=grid(['Source and quantity','Printed','Derived file and column','Raw files or definition','Calculation','Command'],records)
    lines+=['## Macro definitions and uses','',
            'Each row links to [commands.csv](results/derived/commands.csv) by command name. The `value` column is the regenerated body. `printed` preserves the source body. Names with no section line have no direct invocation in the prose.','']
    lines+=['For the Q2 rows, **timed** means `q2/timed/complete.json` (used entries) and `q2/timed/*/trials.jsonl.gz`. **Paired** selects `by-request.csv / value`, `paired.csv / p50, p95, no_slower` and `by-recording.csv`. **Reader** selects `absolute.csv` and `measurements.json / q2.selective` for the device, pattern, reader and metric in the command. **Replay** selects `replay.csv / rate, W, read_B, recorded_s` and `geomeans.csv / rate_ratio`. All rows use `commands.csv / value` keyed by the macro.','']
    short={SOURCES['paired']:'Paired',SOURCES['replay']:'Replay',
           'absolute.csv + measurements.json q2.selective (reader, metric)':'Reader'}
    records=[]
    for r in macros:
        where=f"fig/raw/data/{r['file']} L{r['line']} `\\{r['command']}` "+r['uses']
        records.append([where,'`'+r['printed']+'`','value ← '+short.get(r['inputs'],r['inputs']),r['raw'].replace(TIMED,'timed'),r['calculation'],'`make check-paper`'])
        for loc in r['uses'].split(', '):
            if loc:
                inline.append(dict(location=loc,element=r['command'],printed=r['printed'],status=r['status']))
    lines+=grid(['Definition and use','Printed value or TeX cells','Derived file and column','Raw files','Script and function','Command'],records)
    write_csv(OUT/'inline.csv',inline)
    (WORK/'PAPER_MAP.md').write_text('\n'.join(lines).rstrip()+'\n')
