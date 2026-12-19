"""Export the values behind the ratio, model and sensitivity plots. Python 3.9+."""
from pathlib import Path
import csv, json, sys
from statistics import geometric_mean
root=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(root.parent/'evaluation'))
from make_eval_figures import q, n, measurements, topics, names, sizes, devs, codecs

def save(name,columns,rows):
    with (root/name).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)

def main():
    save('fig4-topics.csv','topic MCAP_Zstd3_MB DREAM_MB Best_per_topic_MB DREAM_Max_MB DREAM_state_MB DREAM_correction_MB DREAM_other_MB',
         [[lab,s[3],s[0],s[2],s[1]]+measurements['components_MB'][k] for lab,k,s in zip(names,topics,sizes)])
    values=[]
    for d in devs:
        for code,label in zip(codecs,['MCAP-Zstd3','MCAP-Zstd19','MCAP-LZ4']):
            for i,w in enumerate(['WOne','WTwo','WThree','WFour']):
                values.append(['5a',f'W{i+1}',d,label,int(q(w+d+'Count')),q(w+d+code+'PairedPfiftySpeedup')])
            ratios=[]
            for key,name in zip(topics,names):
                k='Topic'+key+d
                v=q(k+'Dream')/q(k+code)
                ratios.append(v)
                values.append(['5b',name,d,label,'',f'{v:.7f}'])
            if code=='ZstdThree':
                assert abs(geometric_mean(ratios)-q('Topic'+d+'Geom'))<.00025
    save('fig5-speedups.csv','panel unit device baseline n_matched DREAM_speedup',values)
    save('fig9-build.csv','topic DREAM_cpu_s Best_per_topic_verified_cpu_s MCAP_Zstd3_encode_cpu_s',
         [[name]+measurements['cpu_seconds_per_recorded_second'][key] for name,key in zip(names,topics)])
    m=n('MainPayback'); delta=n('BuildFullPayback')-m
    assert round(m+delta/10,1)==n('BuildSharedPayback')
    save('fig9-model.csv','recordings_per_search modelled_months known_choices_months',
         [[r,round(m+delta/r,6),m] for r in range(1,11)])
    print('Exported per-topic sizes, 24 matched speedups, 60 rate ratios, build times and model estimates.')
if __name__=='__main__':main()
