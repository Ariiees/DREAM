"""§6.2. Charge all archive files, including framing, repairs and catalog shares."""
from collections import defaultdict
from experiments.common import execute,rows
from experiments.archives import build_all

def measure(src,name,path,args,dest):
    arms,_=build_all(src,name,path,args.profiles,args.refit,args.per_topic is None)
    historical={r["topic"]:r for r in rows("q1/topics.csv") if r["recording"]==src.drive}
    comparisons={}
    for arm,col in (("default","F_B"),("max","S_B"),("Best","Best_B"),("MCAP-Zstd3","MCAP_Zstd3_B")):
        if arm in arms and args.per_topic is None:
            comparisons[arm]={t:dict(measured=v,reference=int(historical[t][col]),match=v==int(historical[t][col]))
                              for t,v in arms[arm]["topic_B"].items() if t in historical}
    return dict(arms=arms,cohorts={t:r["cohort"] for t,r in historical.items()},table4=comparisons)

def pooled(outputs):
    totals=defaultdict(lambda:defaultdict(int))
    without=defaultdict(int)
    for name,r in outputs.items():
        for arm,v in r["arms"].items():
            for t,n in v["topic_B"].items():
                group=r["cohorts"].get(t,"unclassified")
                totals[group][arm]+=n
                if name!="rellis" and group=="de-rendered":
                    without[arm]+=n
    def ratios(d):
        return {a+"/"+b:d[a]/d[b] for a,b in (("default","MCAP-Zstd3"),("max","Best"),("direct-max","Best")) if d.get(b) and a in d}
    return dict(bytes=totals,ratios={g:ratios(v) for g,v in totals.items()},without_rellis=ratios(without))

if __name__=="__main__":
    execute(__file__,measure,aggregate=pooled)
