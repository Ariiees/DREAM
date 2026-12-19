"""Generate the manuscript's inputs and unrounded figure and measurement files."""
import json
from vehicle_series import trace_digest
from measurements import ROOT, WORK, OUT, compute, rows

DEST = WORK / 'fig/raw/data'


def drive():
    records = rows('q4/drive.csv')
    total = records[-1]
    lidar = next(r for r in records if r['F_fitted_scans'])
    values = dict(Duration=f"{float(total['duration_s']):.1f}", Messages=total['messages'],
                  Exact=total['exact_messages'], Refits=lidar['F_refits'])
    for label, field in [('Original', 'original'), ('Fast', 'F'), ('Size', 'S'),
                         ('Best', 'Best'), ('MCAP', 'MCAP')]:
        values[label + 'GB'] = f"{int(total[field+'_B'])/1e9:.3f}"
    for a, b, label in [('F', 'MCAP', 'FastMCAP'), ('S', 'Best', 'SizeBest')]:
        values[label] = f"{int(total[a+'_B'])/int(total[b+'_B']):.4f}"
    values['HesaiFastMCAP'] = f"{int(lidar['F_B'])/int(lidar['MCAP_B']):.4f}"
    for k, x, y in [('RenderedShare', lidar['original_B'], total['original_B']),
                    ('HesaiFitShare', lidar['F_fitted_scans'], lidar['messages'])]:
        values[k] = f"{100*int(x)/int(y):.2f}\\%"
    # These eight independently verified candidates include individual indexes.
    # No whole-drive MCAP-Zstd19 file exists in the measurement receipts.
    candidates = json.loads((ROOT / 'results/raw/q4/drive-zstd19.json').read_text())['topics']
    by_topic = {r['topic']: r for r in candidates}
    if len(by_topic) != len(candidates) or set(by_topic) != {r['topic'] for r in records[:-1]}:
        raise ValueError('Incomplete drive candidates')
    for row in records[:-1]:
        item = by_topic[row['topic']]
        if (item['messages'] != item['certified'] or item['certified'] != int(row['messages'])
                or item['raw_B'] != int(row['original_B']) or item['status'] != 'verified'
                or item['bytes'] != item['data_B'] + item['index_B']):
            raise ValueError('Unverified drive candidate ' + row['topic'])
    values['HesaiZstdNineteenGB'] = f"{by_topic[lidar['topic']]['bytes']/1e9:.3f}"
    values['ZstdNineteenCandidateSumGB'] = f"{sum(r['bytes'] for r in candidates)/1e9:.3f}"
    return {'Deploy' + name: value for name, value in values.items()}


def expansion_counts(axes):
    """Whole topics only. A lower bound of exactly one cannot establish expansion."""
    priced = [r for r in axes if r["priced_groups"] == r["total_groups"]
              and int(r["priced_groups"] or 0) and r["fitted_B"] and r["direct_B"]]
    wins = [r for r in priced if int(r["fitted_B"]) < int(r["direct_B"])]
    def expands(r):
        return bool(r["X_lower"]) and float(r["X_lower"]) > 1
    resolved = [r for r in wins if expands(r) or (r["X_upper"] and float(r["X_upper"]) <= 1)]
    return dict(PricedTopics=len(priced), FittedWins=len(wins), ResolvedWins=len(resolved),
                ExpansionWins=sum(map(expands, wins)),
                ExpansionLosses=sum(expands(r) and int(r["direct_B"]) < int(r["fitted_B"]) for r in priced))


def inputs(include_reads=True):
    macros, series, facts = compute(include_reads=include_reads)
    macros.update(drive())
    counts = expansion_counts(rows('q3/axes.csv'))
    macros.update({name: str(value) for name, value in counts.items()})
    # The inventory supplies only the grouping of retained non-Q2 commands.
    groups = json.loads((ROOT / 'paper/scripts/inventory.json').read_text())['macros']
    files = {}
    for name, value in sorted(macros.items()):
        if name.startswith('Qtwo'):
            filename = 'q2-values.tex'
        elif name.startswith('Deploy'):
            filename = 'deployment-values.tex'
        elif name in ('TopicReadsQtwo', 'TopicReadsTableQtwo'):
            continue
        elif name in groups:
            filename = groups[name]['file']
        elif 'ZstdNineteen' in name or 'LzFour' in name or name == 'PlanesRatioIncludingDirect':
            filename = 'storage-totals.tex'
        elif name in counts or name.startswith('Build') or name in ('DecidableTopics','CueAgreements'):
            filename = 'final-values.tex'
        else:
            continue
        if '\n' in value:
            value = '\n' + value
        files.setdefault(filename, []).append('\\newcommand{\\' + name + '}{' + value + '}\n')
    outputs = {DEST / file: ''.join(commands) for file, commands in files.items()}
    for name, content in [('series', series), ('measurements', facts)]:
        outputs[OUT / (name + '.json')] = json.dumps(content, indent=2, allow_nan=False) + '\n'
    timeline = trace_digest(ROOT / "results/raw/q4/scans.csv.gz")
    outputs[OUT / "vehicle-series.json"] = json.dumps(timeline, indent=2) + "\n"
    return outputs


if __name__ == '__main__':
    for path, content in inputs().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
