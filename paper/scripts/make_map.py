"""Join the three projected change ledgers to the integrated source and recalculated tables."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import re

from measurements import ROOT, OUT, WORK

SOURCE = ROOT/"paper/source"
LEDGER = json.loads(Path(__file__).with_name("ledger.json").read_bytes())
EVAL = "06-evaluation"
CODES = {
    "q1": ("q1/topics.csv, recordings.csv, default.csv, components.csv", "measurements.sizes", "make q1"),
    "q2": ("q2/timed/*/trials.jsonl.gz, q2/audits/trace/*/*/summary.json", "read_analysis.analyze → read_values.reads", "make q2 DEVICE=HDD ARCHIVES=/hdd ARGS=--measure (also NVMe)"),
    "q3": ("q3/axes.csv, other-counts.json", "measurements.sensors", "make q3"),
    "q4": ("q4/topics.csv, whole-build.csv, prices.json, q1/topics.csv", "measurements.costs", "make q4"),
    "q5": ("q5/drive.csv, scans.csv.gz, drive-zstd19.json", "make_values.drive", "make q5"),
    "q6": ("q1/topics.csv, q2/timed/*/trials.jsonl.gz", "measurements.sizes + read_analysis.replay", "make q6"),
    "findings": ("q1/findings/{rendering.csv,word-counts.csv,elevations.json}", "measurements.findings", "make findings"),
}
MARK = chr(96)
HEADER = """# Paper map

Locations use the integrated [paper](paper/source/main.tex). Line numbers start at 1 in [sections](paper/source/sections) or [data](paper/source/data). A definition without a use location is retained by the source but has no direct invocation in the prose. Table bodies show their TeX cells. A dash in a command means the source defines no observation for it.

Paths in the next three columns start at [derived](results/derived), [raw](results/raw) and [scripts](paper/scripts), respectively. A bare filename inherits the preceding directory. Each command runs the corresponding [evaluation](evaluation) entry point. See [REPRODUCE](REPRODUCE.md) for input setup, both device commands and the separate untimed trace and SHA passes. The vehicle command checks the released evidence. The recording is private.

The [ledger projection](paper/scripts/ledger.json) keeps section keys, command names, figure coordinates grouped by series and input hashes. The generator joins these keys to the current source, discovers additional definitions and recomputes locations and values. Figure numbers follow the order of appearance in the compiled paper. The filenames for Figures 6 and 7 are reversed.

- The [search spaces and budget](README.md#search-spaces-and-budget) list candidate sets and source lines. The writer uses [binding](dream/binding.py), [selection](dream/select.py), [parameters](dream/parameters.py) and [families](dream/families). The [reader](dream/reader.py) uses the [native kernels](dream/native).
- Q1 and Q4 call the [MCAP writer](baselines/mcap/writer.py) and [Best selection](baselines/best_per_topic). Q2 calls the [delivery harness](evaluation/q2_reads/delivery.py) and the official MCAP library. Q3 uses [predictions](evaluation/q3_sensors/prediction.py). Q5 uses the [drive evidence](results/raw/q5). Q6 combines the Q1 and Q2 outputs.
- [Literal checks](results/derived/literals.csv) keep the printed value, unrounded recomputation, rounding rule, expected answer and status. [Command values](results/derived/commands.csv) include the full generated cell text. The [figure series](results/derived/series.json) retain plotting precision.

| Paper location and element | Printed value | Derived file and column | Raw files | Script and function | Evaluation command |
|---|---|---|---|---|---|"""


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


def question(name):
    if name.startswith(("Qtwo","TopicReads")):return "q2"
    if name.startswith("Deploy"):return "q5"
    if name.startswith("Build") or name=="MainPayback":return "q4"
    if name in ("DecidableTopics","CueAgreements"):return "q3"
    if name=="RellisFidelity":return "findings"
    return "q1"


def write_csv(filename,rows):
    with (OUT/filename).open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def make():
    sections={p.stem:p.read_text().splitlines() for p in sorted((SOURCE/"sections").glob("*.tex"))}
    defs={k:(f,n,v) for k,f,n,v in commands(WORK/"paper/source/data")}
    if not set(LEDGER["commands"])<=defs.keys():
        raise ValueError("A ledger command has no generated definition")
    found=defaultdict(list)
    for sec in dict.fromkeys([*LEDGER["sections"],*sections]):
        for n,line in enumerate(sections[sec],1):
            for name in dict.fromkeys(re.findall(r'\\([a-zA-Z]+)',line)):
                if name in defs:found[name].append(f"{sec} L{n}")
    records=[]
    def append(where,value,column,q,fn=None,raw=None,run=None):
        files,script,command=CODES[q]
        def fmt(x):
            return " ".join(str(x).split()).replace("|",r"\|")
        records.append("| "+" | ".join(map(fmt,(where,MARK+str(value)+MARK,column,raw or files,fn or script,run or command)))+" |")
    series=json.loads((OUT/"series.json").read_bytes())
    for number,filename,q,what,fn,more in [
        (4,"fig4","q1","Storage, by cohort, recording and topic","make_eval_figures",[]),
        (5,"fig5","q2","Completion times and full-topic replay","plot_reads.draw",[]),
        (6,"fig7","q3","Expansion X and fidelity Y","make_eval_figures",["xy_depth"]),
        (7,"fig6","q4","Build cost and payback","make_eval_figures",["build"]),
        (8,"fig8","q5","Bytes, fitted fractions and refits","plot_vehicle.figure",[]),
        (2,"fig_patterns","findings","Rendering patterns","make_fig_patterns",["patterns"])]:
        keys=[*LEDGER["series"].get(filename,{}),*more]
        if not set(keys)<=series.keys():raise ValueError(filename)
        sec,n=next((s,i) for s,lines in sections.items() for i,l in enumerate(lines,1)
                   if "includegraphics" in l and "figures/"+filename+"." in l)
        col="series.json / "+", ".join(keys) if keys else "vehicle-series.json / panel_a_sha256, panel_b_sha256"
        append(f"{sec} L{n} Figure {number} ({filename}.pdf)",what,col,q,CODES[q][1]+" → "+fn)
    for num,a,b,q,desc,col,fn in [
        (3,19,36,"q1","Recordings and topics","measurements.json / q1, q3, q5","claims.collect"),
        (4,64,70,"q1","Topic charges (MB)","commands.csv / TopicSizesSlim.value","measurements.sizes"),
        (5,79,101,"q2","First, tail, physical MB and extents","explanation.csv / to_first_s, tail_s, physical_read_B, extents","claims.collect"),
        (6,103,115,"q2","Bytes, W and eight replay rates","replay.csv / rate → TopicReadsFinal","read_values.topic_table")]:
        append(f"{EVAL} L{a}–{b} Table {num}",desc,col,q,fn,
               "q1/topics.csv, q3/axes.csv, q5/drive.csv" if num==3 else None,
               "make q1, make q3, make q5" if num==3 else None)
    checks=list(csv.DictReader((OUT/"literals.csv").open()))
    for i,r in enumerate(checks,2):
        sec,n,q=r["section"],int(r["line"]),r["source"]
        raw=None
        if sec==EVAL:
            if n==38:raw="q2/host.json"
            if n==40:raw="q2/design/units.json.gz, q2/timed/complete.json, q2/timed/*/trials.jsonl.gz"
            if n==42:raw="q1/controls/*.json, layout.csv" if q=="q1" else "q2/placement/sn810-placement.json"
            if n==46 and q=="q1":raw="q1/default.csv, correctness/gates/*.json"
        append(f"{sec} L{n} {r['quantity']}",r["printed"],f"literals.csv L{i} / printed, unrounded, status",q,"claims.collect",raw)
    literal_index=[]
    for sec in (EVAL,"00-abstract","01-introduction","09-conclusion"):
        for n,line in enumerate(sections[sec],1):
            if line.lstrip().startswith(("%",r"\fontsize",r"{\fontsize",r"\label",r"\cmidrule",r"\includegraphics")):continue
            if sec==EVAL and (n in (84,85,86,87,108,109,110) or 88<=n<=98):continue
            line=re.sub(r"\\(?:ref|cite|eqref|label|input)\{[^}]+\}","",line)
            for m in re.finditer(r"(?<![a-zA-Z0-9.])\d+(?:,\d{3})*(?:\.\d+)?(?![a-zA-Z0-9])",line):
                word=m[0]
                if any(r["section"]==sec and int(r["line"])==n and word==r["printed"] for r in checks):continue
                if sec!=EVAL:continue
                q="q1" if n<59 else "q2" if n<117 else "q3" if n<132 else "q4" if n<142 else "q5" if n<153 else "q6"
                item=dict(section=sec,line=n,number=word,context=line[max(0,m.start()-22):m.end()+20])
                literal_index.append(item)
                append(f"{sec} L{n} {item['context']}",word,f"inline.csv L{len(literal_index)+1} / number",q,"make_map.make (source index)")
    if literal_index:write_csv("inline.csv",literal_index)
    macro_index=[]
    retired=set(json.loads(Path(__file__).with_name("inventory.json").read_bytes())["unmeasured"])
    for name in dict.fromkeys([*LEDGER["commands"],*sorted(defs)]):
        file,n,value=defs[name]
        use=", ".join(found[name])
        where=f"data/{file} L{n} "+MARK+"\\"+name+MARK+(" · "+use if use else "")
        q=question(name)
        macro_index.append(dict(command=name,file=file,line=n,uses=use,value=value,question=q))
        fn=raw=run=None
        if name in retired:
            fn,raw,run="read_values.reads / inventory.json","No measurement","make paper-values"
        elif name=="TopicReadsFinal":fn="read_values.topic_table"
        append(where,value,f"commands.csv L{len(macro_index)+1} / value",q,fn,raw,run)
    write_csv("commands.csv",macro_index)
    (WORK/"PAPER_MAP.md").write_text(HEADER+"\n"+"\n".join(records)+"\n")
    print(len(records),"paper elements,",len(defs),"command definitions,",len(checks),"checks")


if __name__=="__main__":
    make()
