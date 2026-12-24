"""Rebuild the seven public CSV series directly from numerical reductions."""
import csv
from decimal import Decimal

from q2 import TOPIC, PATTERN
from read_analysis import DEVICES, READERS
from read_values import ARM


LABELS = ('RELLIS', 'GEODE', 'UrbanNav right', 'UrbanNav main', 'NarrowWide',
          'Citrus confidence', 'Citrus depth', 'Freiburg3', 'ZED left', 'ZED right')


def export_plots(values, series, summary, dest, corrections):
    dest.mkdir(parents=True, exist_ok=True)

    def save(name, header, rows):
        with (dest / name).open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(header.split())
            writer.writerows(rows)

    def metric(key):
        return Decimal(values['Qtwo' + key].replace(',', ''))

    topics = list(zip(LABELS, TOPIC, series['topics'], strict=True))
    save('fig4-topics.csv',
         'topic MCAP_Zstd3_MB DREAM_MB Best_per_topic_MB DREAM_Max_MB DREAM_state_MB DREAM_correction_MB DREAM_other_MB',
         [[name, t[6], t[3], t[5], t[4], *summary['components_MB'][key]] for name, key, t in topics])
    save('fig9-build.csv', 'topic DREAM_cpu_s Best_per_topic_verified_cpu_s MCAP_Zstd3_encode_cpu_s',
         [[name, *summary['cpu_seconds_per_recorded_second'][key]] for name, key, _ in topics])
    known = float(values['MainPayback'])
    search = float(values['BuildFullPayback']) - known
    save('fig9-model.csv', 'recordings_per_search modelled_months known_choices_months',
         [[n, round(known + search / n, 6), known] for n in range(1, 11)])
    (dest / 'fig8-correction.csv').write_bytes(corrections.read_bytes())

    ratios = []
    for device in DEVICES:
        for baseline in READERS[1:]:
            for pattern in ('W1', 'W2', 'W3', 'W4'):
                prefix = PATTERN[pattern] + device
                ratios.append(['5a', pattern, device, baseline, int(metric(prefix + 'Count')),
                               float(metric(prefix + ARM[baseline] + 'PairedPfiftySpeedup'))])
            for name, code, _ in topics:
                prefix = 'Topic' + code + device
                rate = float(metric(prefix + 'Dream')) / float(metric(prefix + ARM[baseline]))
                ratios.append(['5b', name, device, baseline, '', f'{rate:.7f}'])
    save('fig5-speedups.csv', 'panel unit device baseline n_matched DREAM_speedup', ratios)

    latency = []
    for pattern in ('W1', 'W2', 'W3', 'W4', 'first'):
        for device in DEVICES:
            prefix = PATTERN[pattern] + device
            count = int(metric(prefix + 'Count'))
            upper = 'Max' if count <= 10 else 'Pninetyfive'
            for reader in READERS:
                key = prefix + ARM[reader]
                ratio = 1 if reader == 'DREAM' else metric(key + 'PairedPfiftySpeedup')
                latency.append(['Startup' if pattern == 'first' else pattern, device, count, reader,
                                metric(key + 'PfiftyMS'), 'max' if count <= 10 else 'p95',
                                metric(key + upper + 'MS'), ratio])
    save('matched-reads.csv',
         'request device n reader median_ms upper_statistic upper_ms paired_median_reader_time_over_DREAM_time',
         latency)

    rates = []
    for label, code, _ in topics:
        limit = Decimal(4) / metric('Cpu' + code + 'Dream')
        for device in DEVICES:
            prefix = 'Topic' + code + device
            speed = [metric(prefix + ARM[reader]) for reader in READERS]
            rates.append([label.replace('Citrus confidence', 'Citrus conf.'), device,
                          f'{limit:.6f}', f'{speed[0]/limit:.6f}', *speed,
                          metric(prefix + 'BytesRatio') if device == 'HDD' else '',
                          metric('Cpu' + code + 'Ratio')])
    save('replay-rates.csv',
         'topic storage CPU_estimate_4_over_W DREAM_over_estimate DREAM_rate MCAP_Zstd3_rate '
         'MCAP_Zstd19_rate MCAP_LZ4_rate DREAM_over_MCAP_Zstd3_HDD_bytes DREAM_over_MCAP_Zstd3_CPU', rates)
