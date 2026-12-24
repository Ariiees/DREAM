"""Reconstruct the numerical summaries from normalized measurements in results/raw."""
import csv
import gzip
import json
import sys
import os
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
if not __package__:
    sys.path.insert(0, str(ROOT))
from evaluation.common.recordings import CASES

RAW = ROOT / "results/raw"
WORK = Path(os.environ.get("DREAM_OUTPUT",ROOT/".build/review")).resolve()
if WORK==ROOT or (ROOT in WORK.parents and ROOT/".build" not in WORK.parents):
    raise ValueError("DREAM_OUTPUT must be under .build or outside the repository")
OUT = WORK / "results/derived"
NAMES = {"UrbanNav-HK-Tunnel":"UrbanNav tunnel","CMHT":"McMaster CMHT",
         "Minimal-circles-02":"Minimal-circles","OpenLORIS-office1-1":"OpenLORIS office"}
# Row order in Tables 4 and 5.
TOPICS = [
    ("RELLIS","/os1_cloud_node/points","RELLIS points","RELLIS"),
    ("GEODE","/ouster/points","GEODE points","GEODE"),
    ("UrbanNav-HK-Tunnel","/right/velodyne_points","UrbanNav right","UrbanNav right"),
    ("UrbanNav-HK-Tunnel","/velodyne_points","UrbanNav main","UrbanNav main"),
    ("NarrowWide","/velodyne_points","NarrowWide points","NarrowWide"),
    ("CitrusFarm","/zed2i/zed_node/confidence/confidence_map","CitrusFarm confidence","Citrus confid."),
    ("CitrusFarm","/zed2i/zed_node/depth/depth_registered","CitrusFarm depth","Citrus depth"),
    ("Freiburg3-far","/camera/depth/image","Freiburg3 depth","Freiburg3"),
    ("UrbanNav-HK-Tunnel","/zed2/camera/left/image_raw","ZED left colour","ZED left"),
    ("UrbanNav-HK-Tunnel","/zed2/camera/right/image_raw","ZED right colour","ZED right"),
]
CODECS = {"LAZ-xyz/lossless":"LAZ","fpzip/lossless":"fpzip","MCAP-Zstd19":"Zstd19",
          "JPEG-XL/default":"JPEG XL","transpose+Zstd3":"Regroup"}


def rows(name):
    path = RAW/name
    with (gzip.open(path,"rt",newline="") if path.suffix == ".gz" else path.open(newline="")) as stream:
        return list(csv.DictReader(stream))


def data(name):
    return json.loads((RAW/name).read_text())


def key(r):
    return r["recording"],r["topic"]


def sumint(records, col):
    return sum(int(r[col]) for r in records)


def tex_rows(cells, breaks=()):
    return "\n".join((r"\midrule " if i in breaks else "") + " & ".join(row) + r"\\" for i,row in enumerate(cells))


def sizes(m, series, facts):
    alltopics = rows("q1/topics.csv")
    groups = {k:[r for r in alltopics if r["cohort"]==k] for k in ("de-rendered","complement")}
    fit, comp = groups.values()
    totals = {}
    for label,rs in (("Fit",fit),("Complement",comp),("All",alltopics)):
        t = {a:sumint(rs,col) for a,col in (("Fast","F_B"),("Size","S_B"),("Best","Best_B"),("MCAP","MCAP_Zstd3_B"),("ZstdNineteen","MCAP_Zstd19_B"),("LzFour","MCAP_LZ4_B"))}
        totals[label] = t
        for a,v in t.items():
            m[label+a] = f"{v/1e9:.1f}"
        m[label+"ZstdNineteenSavedGB"] = f"{(t['ZstdNineteen']-t['Fast'])/1e9:.1f}"
        for a,b in (("Fast","MCAP"),("Size","Best"),("Fast","ZstdNineteen"),("Fast","LzFour")):
            m[label+a+b] = f"{t[a]/t[b]:.2f}"
    series["size_labels"] = dict(default_saved=100*(1-totals["All"]["Fast"]/totals["All"]["MCAP"]),
                                 max_saved=100*(1-totals["All"]["Size"]/totals["All"]["Best"]),
                                 fit_default_ratio=totals["Fit"]["Fast"]/totals["Fit"]["MCAP"])
    series["pooled"] = []
    for label,a in (("MCAP-Zstd3","MCAP"),("DREAM","Fast"),(None,None),("Best-per-topic","Best"),("DREAM-Max","Size")):
        series["pooled"].append([label]+([round(totals[g][a]/1e9,1) for g in ("Fit","Complement","All")] if a else [0,0,0]))
    recordings = rows("q1/recordings.csv")
    fast = {r["recording"]:r for r in rows("q1/default.csv")}
    for r in recordings:
        current = fast[r["recording"]]
        assert int(current["size_point_B"])==int(r["ours_B"]) and int(current["best_B"])==int(r["best_B"])
        selected=[s for s in alltopics if s["recording"]==r["recording"]]
        for col,total in (("F_B",current["fast_B"]),("S_B",r["ours_B"]),("Best_B",r["best_B"]),("MCAP_Zstd3_B",r["MCAP3_B"]),("MCAP_Zstd19_B",r["MCAP19_B"])):
            assert sumint(selected,col)==int(total)
    z19 = {r["recording"]: int(fast[r["recording"]]["fast_B"])/int(r["MCAP19_B"]) for r in recordings}
    for name, tag in (("OpenLORIS-office1-1","OpenLoris"), ("Freiburg3-far","Freiburg"), ("Minimal-circles-02","Minimal")):
        m["ZstdNineteen"+tag+"Ratio"] = f"{z19[name]:.3f}"
    m["ZstdNineteenLargerCount"] = str(sum(v > 1 for v in z19.values()))
    m["ZstdNineteenMaxExtraPercent"] = f"{100*(max(z19.values())-1):.0f}"
    fit19 = {key(r): int(r["F_B"])/int(r["MCAP_Zstd19_B"]) for r in fit}
    depth = ("Freiburg3-far", "/camera/depth/image")
    others = [v for k,v in fit19.items() if k != depth]
    m["ZstdNineteenFitRange"] = f"{min(others):.2f}--{max(others):.2f}"
    m["ZstdNineteenFreiburgDepth"] = f"{fit19[depth]:.2f}"
    ratios=sorted((int(r["ours_B"])/int(r["best_B"]),r["recording"]) for r in recordings)
    series["size_labels"]["smaller"] = sum(v<1 for v,_ in ratios)
    series["recordings"]=[[NAMES.get(c,c),round(v,4)] for v,c in ratios]
    parts={key(r):r for r in rows("q1/components.csv")}
    streams={c:data("q1/"+i+"-streams.json") for c,i in CASES.items()}
    series["topics"]=[];cells=[];amounts=[];topic_ratios=[]
    for i,(case,topic,name,short) in enumerate(TOPICS):
        r=parts[case,topic];s=streams[case][topic]
        vs=[int(r[k]) for k in ("original_B","raw_plane_B","F_B","S_B","Best_B","MCAP_Zstd3_B")]
        assert vs[2]==sum(s[k] for k in ("state_B","correction_B","literal_B","envelope_B"))+int(r["shared_B"])
        amounts.append(vs);topic_ratios.append(vs[2]/vs[-1])
        series["topics"].append([name,*[round(x/1e6,1) for x in (s["state_B"],s["correction_B"],*vs[2:])],
                                 "LiDAR" if i<5 else "Depth" if i<8 else "Colour"])
        label=short
        cells.append([label,*[f"{v/1e6:,.1f}" for v in vs],CODECS[r["Best_codec"]]])
    pooled=list(map(sum,zip(*amounts)));cells.append(["Pooled",*[f"{v/1e6:,.1f}" for v in pooled],""])
    for row in cells:row[4]=r"\textbf{"+row[4]+"}"
    m["TopicSizesSlim"]=tex_rows(cells,(5,8,10))
    direct = sumint([parts[c,t] for c,t,_,_ in TOPICS], "raw_direct_B")
    m["PlanesRatioIncludingDirect"] = f"{(pooled[1]+direct)/pooled[0]:.2f}"
    raw=sumint(alltopics,"wire_B")
    schemas={(r["recording"],r["name"]):r["schema"] for r in rows("q1/findings/stream-types.csv")}
    small=sumint([r for r in alltopics if schemas[key(r)] not in ("PointCloud2","Image","CompressedImage")],"wire_B")
    m.update(ComplementCount=str(len(comp)),RExactMessages=f"{sumint(recordings,'messages'):,}",
             StorageRawGB=f"{raw/1e9:.1f}",RawTopicsGB=f"{raw/1e9:.1f}",StorageMCAPGB=m["AllMCAP"],
             StorageBestGB=m["AllBest"],FitOriginalGB=f"{pooled[0]/1e9:.1f}",FitWireShare=f"{100*pooled[0]/raw:.2f}",
             SmallWireShare=f"{100*small/raw:.2f}",PlanesRatio=f"{pooled[1]/pooled[0]:.2f}",
             DenseGB=f"{sumint([parts[c,t] for c,t,_,_ in TOPICS],'raw_XOR_B')/1e9:.1f}")
    for n,rs in (("Cloud",topic_ratios[:5]),("Depth",topic_ratios[5:8]),("Colour",topic_ratios[8:])):
        m[n+"Range"]=f"{min(rs):.2f}--{max(rs):.2f}"
    rest=[r for r in fit if r["recording"]!="RELLIS"];t=totals["Fit"]
    fcases={r["recording"] for r in fit}
    facts["q1"]=dict(topics=len(alltopics), fitted=len(fit), recordings=len(recordings), complement=len(comp), bytes=totals,
        public_messages=sumint(recordings,"messages"), raw_B=raw, rendered_B=pooled[0], plane_B=pooled[1], direct_B=direct, default_over_zstd_nineteen=z19,
        without_rellis=[sumint(rest,"F_B")/sumint(rest,"MCAP_Zstd3_B"),sumint(rest,"S_B")/sumint(rest,"Best_B")],
        wire_share=pooled[0]/raw, mcap_share=t["MCAP"]/totals["All"]["MCAP"], saving_B=t["MCAP"]-t["Fast"],
        whole_saving_B=totals["All"]["MCAP"]-totals["All"]["Fast"],
        fit_recording_ratios=[v for v,c in ratios if c in fcases],other_recording_ratios=[v for v,c in ratios if c not in fcases])


def reads(m,series,facts):
    if __package__:
        from .read_values import reads as calculate
    else:
        from read_values import reads as calculate
    calculate(m,series,facts)


def sensors(m,series,facts):
    axes=rows("q3/axes.csv"); index={key(r):r for r in axes}
    series["xy_lidar"]=[];series["xy_depth"]=[];series["xy_colour"]=[]
    # The figure draws the two UrbanNav clouds in main, right order.
    fit=[TOPICS[i] for i in (0,1,3,2,4,5,6,7,8,9)]
    for i,(case,t,_,_) in enumerate(fit):
        r=index[case,t];x=round(float(r["X_lower"]),2);y=float(r["production_Y"])
        if i<5:series["xy_lidar"].append([x,round(y,3 if i==4 else 2),round(float(r["X_upper"]),2) if float(r["X_upper"])-float(r["X_lower"])>.001 else None])
        elif i<8:series["xy_depth"].append([x,round(y,2)])
        else:series["xy_colour"].append([x,round(y,4)])
    counts=Counter(r["p1_score"] for r in axes);counts.update(data("q3/other-counts.json"))
    m.update(DecidableTopics=str(counts["hit"]+counts["miss"]),CueAgreements=str(counts["hit"]))
    h=next(r for r in axes if r["recording"]=="Hesai");l=next(r for r in axes if r["recording"]=="Livox")
    prices=[index[c,t] for c,t,*_ in TOPICS];ratio=[int(r["fitted_B"])/int(r["direct_B"]) for r in prices]
    facts["q3"]=dict(assessed=sum(counts.values()),decidable=counts["hit"]+counts["miss"],agreement=counts["hit"],scope_excluded=data("q3/other-counts.json"),
        hesai={k:h[k] for k in ("X_lower","X_upper","fitted_B","direct_B","internal_outcome","selected_family")},
        livox={k:l[k] for k in ("selected_family","internal_outcome")},fit_direct_range=[min(ratio),max(ratio)],
        direct_bytes=sumint(prices,"direct_B"),fit_off_vs_best=sumint(prices,"direct_B")/facts["q1"]["bytes"]["Fit"]["Best"])


def costs(m,series,facts):
    build=rows("q5/topics.csv");idx={key(r):r for r in build};series["build"]=[];full=[];best=[]
    for case,t,label,_ in TOPICS:
        r=idx[case,t];f=sum(float(r[k]) for k in r if k.endswith("_cpu_s_per_recorded_s"))
        b=float(r["Best_encode_cpu_per_recorded_s"])+float(r["Best_verify_cpu_per_recorded_s"])
        full.append(f);best.append(b);series["build"].append([label,round(f,3),round(b,3),round(float(r["MCAP_Zstd3_encode_cpu_per_recorded_s"]),3)])
    m.update(BuildExtractShort=f"{float(build[-1]['derender_cpu_s_per_recorded_s']):.2f}",BuildTotalMed=f"{median(full):.2f}",BuildBestMed=f"{median(best):.2f}")
    base=rows("q5/whole-build.csv");d=rows("q1/default.csv");price=data("q5/prices.json");h=price["hdd"]
    native=sum(sum(float(r[k]) for k in ("inventory_cpu_s","fit_cpu_s","encode_cpu_s","verification_cpu_s")) for r in base if r["arm"]=="MCAP-Zstd3")
    search=sum(float(r["selection_cpu_s"]) for r in base if r["arm"]=="Max")
    verification = json.loads((ROOT/"results/raw/q5/build-verification.json").read_text())["recordings"]
    fixed=sum(float(r["encoder_and_hash_pass_cpu_s"])+verification[r["recording"]]["cpu_s"] for r in d)-native
    gib=sum(int(r["MCAP_Zstd3_B"])-int(r["fast_B"]) for r in d)/2**30
    prices=[price["s3"][t][0] for t in ("Standard","Standard-IA","Glacier Instant")]+[h["USD"]*h["replicas"]/(h["raw_TB"]*1e12/2**30*h["lifetime_months"])]
    series["payback"]=[[label,*[round(cpu/3600*price["ec2"]["on_demand_USD_per_instance_hour"]/(gib*storage),1) for cpu in (fixed,fixed+search/10)]] for label,storage in zip(("S3 Standard","Standard-IA","Glacier Instant","Owned HDD"),prices)]
    m["MainPayback"]=str(series["payback"][0][1])
    durations = {(r["recording"],float(r["recorded_s"])) for r in rows("q1/topics.csv")}
    assert len(durations) == len(d) == len(dict(durations))
    duration = sum(seconds for _, seconds in sorted(durations))
    hourly = price["ec2"]["on_demand_USD_per_instance_hour"]
    full_months = (fixed + search) * hourly / 3600 / (gib * prices[0])
    pooled = float(next(r for r in build if r["recording"]=="pooled")["MCAP_Zstd3_encode_cpu_per_recorded_s"])
    m.update(BuildSearchCPU=f"{search:,.0f}", BuildSearchRoundedCPU=f"{round(search,-2):,.0f}",
             BuildSearchUSD=f"{search*hourly/3600:.2f}", BuildSearchPerSecond=f"{search/duration:.0f}",
             BuildMCAPPerSecond=f"{pooled:.2f}", BuildFullPayback=f"{full_months:.1f}",
             BuildSharedPayback=str(series["payback"][0][2]))
    facts["q5"]=dict(recorded_s=duration, full_months=full_months, pooled_mcap_cpu=pooled, extra_fixed_cpu_s=fixed,recorded_search_cpu_s=search,saved_GiB=gib,build_comparisons=sum(x<y for x,y in zip(full,best)))


def findings(m,series,facts):
    words=rows("q1/findings/word-counts.csv");fields={r["field"]:r for r in words if r["recording"]=="RELLIS" and r["topic"]==TOPICS[0][1]}
    m["RellisFidelity"]="/".join(f"{100*int(fields[k]['bit_exact'])/int(fields[k]['count']):.2f}" for k in "xyz")
    rend=rows("q1/findings/rendering.csv");patterns={"lidar":data("q1/findings/elevations.json")}
    for name,topic in (("colour","/camera/image_raw"),("rectified","/rectified/left/image")):
        r=next(r for r in rend if r["recording"]=="Pramuka" and r["topic"]==topic)
        patterns["pramuka_"+name+"_even_odd"]=json.loads(r["chroma_equal_and_eligible_counts"])[0][0][:2]
    series["patterns"]=patterns
    timeline=rows("q4/scans.csv.gz"); drive=rows("q4/drive.csv");total=drive[-1]
    if any(r["program_sha256"]!=r["stored_program_sha256"] for r in timeline) or any(r["SHA_pass"]!="True" for r in drive):
        raise ValueError("Vehicle digest or program differs")
    lidar=next(r for r in drive if r["F_fitted_scans"] and int(r["F_fitted_scans"]))
    facts["q4"]=dict(scans=len(timeline),messages=int(total["messages"]),duration=float(total["duration_s"]),raw_B=int(total["original_B"]),
        refits=sumint(timeline,"refit"),programs=len({r["program_sha256"] for r in timeline}),ratio=int(total["F_B"])/int(total["MCAP_B"]),
        lidar_ratio=int(lidar["F_B"])/int(lidar["MCAP_B"]),scan_medians={k:median(int(r[k]) for r in timeline) for k in ("original_B","F_record_B","Zstd3_alone_B","correction_B")})
    amb=rows("q1/findings/ambiguity.csv")[0];pair=patterns["pramuka_colour_even_odd"][0]
    facts["findings"]=dict(ambiguous_share=100*int(amb["multiple"])/int(amb["n"]),even_pair_share=100*pair[0]/pair[1],packets=data("q1/findings/packets-false.json")["stats"])


def compute(include_reads=True):
    macros,series,facts={},{},{}
    for fn in (sizes,reads,sensors,costs,findings):
        if include_reads or fn!=reads:
            fn(macros,series,facts)
    return macros,series,facts
