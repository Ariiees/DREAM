"""Write rerun observations in the published schemas and compare deterministic fields."""
import csv

from . import rows, write

def emit(question, outputs, dest):
    if question=="correctness":
        for name,r in outputs.items():
            for arm,a in r["arms"].items():
                if not a.get("reference_files"):
                    continue
                if any(not f["match"] for f in a["reference_files"].values()):
                    raise ValueError((name,arm,"archive differs"))
                write(dest/f"{name}-{arm}.json",{f:z["actual"] for f,z in a["reference_files"].items()})
        return
    bycase={v["case"]:v for v in outputs.values()}
    files={"q1":["topics","recordings","default"],"q3":["axes"],"q4":["topics"]}[question]
    for key in files:
        source=list(rows(f"{question}/{key}.csv"))
        with (dest/f"{key}.csv").open("x",newline="") as stream:
            out=csv.DictWriter(stream,fieldnames=list(source[0]),lineterminator="\n")
            out.writeheader()
            for ref in source:
                case=ref["recording"]
                if case not in bycase:
                    continue
                r=bycase[case]
                row={"recording":case}
                if question=="q1":
                    arms=r["arms"]
                    for a,col in zip(("default","max","Best","MCAP-Zstd3","MCAP-Zstd19","MCAP-LZ4"),
                           {"topics":("F_B","S_B","Best_B","MCAP_Zstd3_B","MCAP_Zstd19_B","MCAP_LZ4_B"),
                            "recordings":("","ours_B","best_B","MCAP3_B","MCAP19_B","LZ4_B"),
                            "default":("fast_B","size_point_B","best_B","MCAP_Zstd3_B")}[key]):
                        if a in arms and col:
                            row[col]=arms[a]["topic_B"][ref["topic"]] if key=="topics" else arms[a]["bytes"]
                    if key=="topics":
                        topic=ref["topic"]
                        row.update(topic=topic,sid=ref["sid"],recorded_s=r["duration_s"],
                                   messages=r["observed"][topic]["messages"],wire_B=r["observed"][topic]["bytes"])
                        if "Best" in arms:
                            row["winner"]=arms["Best"]["streams"][topic]["winner"]
                        if "default" in arms:
                            row["F_payload_B"]=arms["default"]["streams"][topic]["payload_B"]
                            row["F_shared_B"]=row["F_B"]-row["F_payload_B"]
                        if "max" in arms:
                            g=arms["max"]["group_prices"].get(topic,{})
                            row.update(cohort=r["cohorts"][topic],family=ref["family"],
                                       fit_groups=g.get("fit_groups",0),total_groups=g.get("total_groups",0))
                    elif key=="recordings":
                        row.update(messages=r["messages"],raw_B=sum(v["bytes"] for v in r["observed"].values()))
                    else:
                        row.update(source_messages=r["messages"],wire_B=sum(v["bytes"] for v in r["observed"].values()),
                                   ordered_sha256=next(iter(arms.values()))["ordered_sha256"],status="certified")
                elif question=="q3":
                    topic=ref["topic"]
                    if topic not in r["topics"]:
                        raise ValueError((case,topic,"missing verdict"))
                    a=r["topics"][topic]
                    g=a["prices"]
                    row.update(topic=topic,sid=ref["sid"],sensor_family=ref["sensor_family"],
                               messages=a.get("counts",{}).get("messages"),production_X=a["X"],production_Y=a["Y"],
                               internal_outcome=a["decision"],selected_family=a["computation"],
                               exact_words=a.get("counts",{}).get("exact_words"),modeled_words=a.get("counts",{}).get("modeled_words"),
                               fitted_B=g.get("guarded_B"),direct_B=g.get("direct_B"),priced_groups=g.get("priced_groups"),
                               total_groups=g.get("total_groups"),fit_groups=g.get("fit_groups"),direct_groups=g.get("direct_groups"),
                               row_status=ref["row_status"])
                    if ref["internal_outcome"] and ref["internal_outcome"]!=a["decision"]:
                        raise ValueError((case,topic,a["decision"],ref["internal_outcome"]))
                else:
                    if ref["topic"] not in r["topics"]:
                        continue
                    a=r["topics"][ref["topic"]]
                    row.update(topic=ref["topic"],**{k:a[k] for k in ("messages","wire_B","recorded_s","Best_codec")})
                    for k,v in (("fit","fit"),("extract","derender"),("coder","coder"),("assembly","assembly_write_other"),("verify","verify")):
                        row[v+"_cpu_s_per_recorded_s"]=a["components_cpu_s"][k]/a["recorded_s"]
                    row.update(Best_encode_cpu_per_recorded_s=a["best_encode"],Best_verify_cpu_per_recorded_s=a["best_verify"],
                               MCAP_Zstd3_encode_cpu_per_recorded_s=a["mcap_encode_cpu_per_s"])
                    if any(str(row[k])!=ref[k] for k in ("messages","wire_B","Best_codec")):
                        raise ValueError((case,ref["topic"],"build interval differs"))
                out.writerow(row)
