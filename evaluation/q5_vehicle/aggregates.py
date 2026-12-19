"""Reduce only the released vehicle aggregates, without opening the drive recording."""
from collections import defaultdict
from statistics import median

from dream.parameters import REFIT_FLOOR, REFIT_MULTIPLIER, SAMPLE_SECONDS


def timeline(scans):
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
    return result


def decisions(drive):
    fields = {'Fit projection': ('Fit projection', 'projection', 'Fitted projection'),
              'Keep delivered values': ('Keep values', 'packed YUV permutation', 'Values kept, reordered into planes'),
              'Small-message chunks': ('Chunk by topic', 'chunk', 'Per-topic chunks')}
    for key, (prediction, mode, description) in fields.items():
        selected = {r['F_chosen'].split(' (')[0] for r in drive if r['expected'] == key}
        yield dict(subject=mode, prediction=prediction,
                   selected=description if selected == {mode} else ', '.join(sorted(selected)))


def summary(scans, seconds, drive):
    def total(records, col):
        return sum(int(r[col]) for r in records)

    if any(r['SHA_pass'] != 'True' or r['messages'] != r['exact_messages'] for r in drive):
        raise ValueError('Incomplete per-topic verification')
    if any(r['program_sha256'] != r['stored_program_sha256'] for r in scans):
        raise ValueError('The stored program differs from the active one')
    p = seconds[:SAMPLE_SECONDS]
    initial = total(p, 'correction_B') / total(p, 'original_B')
    threshold = max(REFIT_FLOOR, initial * REFIT_MULTIPLIER)
    fractions = [r['correction_B']/r['original_B'] for r in seconds]
    classes = {}
    for choice in decisions(drive):
        mode = choice['subject']
        group = [r for r in drive if r['F_chosen'].split(' (')[0] == mode]
        base = total(group, 'MCAP_B')
        classes[mode] = dict(topics=len(group), weight=base/total(drive, 'MCAP_B'),
                             ratio=total(group, 'F_B')/base)
    if sum(c['topics'] for c in classes.values()) != len(drive):
        raise ValueError('Unmapped drive topics')
    med = {k: median(int(r[k]) for r in scans)
           for k in ('original_B', 'Zstd3_alone_B', 'F_record_B', 'correction_B')}
    return dict(programs=len({r['program_sha256'] for r in scans}), program_changes=total(scans, 'program_changed'),
                scan_medians_B=med, median_over_original=med['F_record_B']/med['original_B'],
                median_over_zstd3=med['F_record_B']/med['Zstd3_alone_B'], seconds=len(seconds),
                prefix_fraction=initial, refit_threshold=threshold, minimum_after_fit=min(fractions[SAMPLE_SECONDS:]),
                maximum_after_fit=max(fractions[SAMPLE_SECONDS:]), first_minute=median(fractions[:60]),
                last_minute=median(fractions[-60:]), drive_bytes={k: total(drive, k) for k in
                ('original_B', 'F_B', 'S_B', 'MCAP_B')}, topic_mix=classes,
                drive_ratio=total(drive, 'F_B')/total(drive, 'MCAP_B'))
