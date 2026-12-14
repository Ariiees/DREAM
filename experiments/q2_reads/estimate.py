"""Recompute the Q2 runtime forecast from the v17 request matrix and limited trial logs."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median


ARMS = {"DREAM", "MCAP-Zstd3", "MCAP-Zstd3-stock", "Best"}
STATS = (min, median, max)


def historical_times(folder, manifest, slugs):
    seconds = {}

    def rows(name):
        p = folder / name
        if hashlib.sha256(p.read_bytes()).hexdigest() != manifest[name]:
            raise ValueError(f"Forecast design file differs: {p}")
        opener = gzip.open if p.suffix == ".gz" else open
        with opener(p, "rt", newline="") as f:
            for row in csv.DictReader(f):
                if row["arm"] in ARMS:
                    yield row

    def add(row, cores, condition, family, target, wall):
        device = "HDD" if row["device"] == "HDD" else "NVMe-storage"
        key = (slugs[row["recording"]], device, int(cores), row["arm"], condition, family, str(target))
        if key in seconds:
            raise ValueError(f"Duplicate registered trial: {key}")
        seconds[key] = float(wall)

    for r in rows("requests.csv.gz"):
        add(r, r["k"], r["condition"], r["request"], r["number"], r["last_s"])
    for r in rows("first-message.csv"):
        for k in (1, 4):
            for cond in ("cold", "immediate-repeat"):
                add(r, k, cond, "first", 0, median(json.loads(r["verified_trials_s"])))
    for r in rows("whole-replay.csv"):
        wall = float(r["duration_s"]) / float(r["rate_x_realtime"])
        k = int(r["k"])
        add(r, k, "cold" if r["condition"] == "cold" else "immediate-repeat", "whole", 0, wall)
        if r["condition"] == "preloaded" and k == 1:
            for service_cores in (1, 4):
                add(r, service_cores, "preloaded", "whole", 0, wall)
    for r in rows("topic-replay.csv"):
        for k in (1, 4):
            for cond in ("cold", "immediate-repeat", "preloaded"):
                add(r, k, cond, "topic", r["topic"], r["wall_s_median"])
    return seconds


def pilot_design(baseline, recordings):
    first_anchor = {}
    selected = set()
    for key in baseline:
        recording, device, cores, arm, condition, family, number = key
        if recording not in recordings:
            continue
        if family in ("W1", "W2", "W3", "W4") and (device, cores, arm, condition) == ("HDD", 4, "DREAM", "cold"):
            first_anchor.setdefault((recording, family), number)
    for key in baseline:
        recording, _, _, _, _, family, number = key
        if recording in recordings and (family in ("first", "whole", "topic") or
                                        first_anchor.get((recording, family)) == number):
            selected.add(key)
    return selected


def forecast(root, design_folder):
    receipt = json.loads((root / "results/verification/q2-pilot.json").read_bytes())
    baseline = historical_times(design_folder, receipt["published_design_files_sha256"], receipt["case_slugs"])
    input_bytes = receipt["source_input_files_by_recording_B"]
    sampled = receipt["covered_recordings"]
    measured, ratios, cache_rates, setup_rates = {}, defaultdict(list), defaultdict(list), {}
    answers = {}
    host_time = []

    def stored(slug, arm):
        key = "default" if arm == "DREAM" else arm.removesuffix("-stock")
        return receipt["stored_files_by_recording_B"][slug][key]

    for block in receipt["pilot_blocks"]:
        slug, device, k = block["recording"], block["device"], block["block_cores"]
        header = block["run_header"]
        options = header["options"]
        host = receipt["measurement_host"]
        if (block["measurement_host"] != host or not header["platform"].startswith("Linux-" + host["kernel"] + "-")
                or not header["complete"] or options["recording"] != [slug] or options["device"] != device
                or options["cores"] != k or (options["limit"], options["repeats"]) != (1, 1)):
            raise ValueError(f"Pilot run header differs for {(slug, device, k)}")
        files = block["host_files_sha256"]
        if not {"before.log", "after.log"}.issubset(files):
            raise ValueError(f"Missing a host snapshot for {(slug, device, k)}")
        for name, digest in files.items():
            snapshot = root / (block["host_receipt_prefix"] + "-" + name + ".gz")
            if hashlib.sha256(gzip.decompress(snapshot.read_bytes())).hexdigest() != digest:
                raise ValueError(f"Host snapshot differs at {snapshot}")
        path = root / block["trials_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != block["raw_trials_sha256"]:
            raise ValueError(f"Pilot log differs: {path}")
        delivery = cache = 0.0
        with gzip.open(path, "rt") as stream:
            for line in stream:
                row = json.loads(line)
                arm = "DREAM" if row["arm"] == "default" else row["arm"]
                cond, family = row["condition"], row["family"]
                key = (slug, device, k, arm, cond, family, str(row.get("topic", row["number"])))
                if key in measured:
                    raise ValueError(f"Duplicate pilot trial: {key}")
                if cond == "cold" and row["resident_pages"] != 0:
                    raise ValueError(f"Cold pilot trial started with resident pages: {key}")
                if cond == "preloaded" and row["resident_pages"] != row["cache_pages"]:
                    raise ValueError(f"Preload was incomplete: {key}")
                if row["cores"] != (1 if cond == "preloaded" else k) or row["repeat"] != 0:
                    raise ValueError(f"Pilot core count or trial number differs: {key}")
                if family == "first" and not 0 <= row["first_delivery_s"] <= row["first_s"] <= row["last_s"]:
                    raise ValueError(f"First-message arrival and verification times differ in order: {key}")
                if row["read_B"] < 0 or row["physical_read_B"] < 0 or row["returned_wire_B"] <= 0:
                    raise ValueError(f"Invalid I/O or wire count: {key}")
                answer = (row["messages"], row["returned_wire_B"], row["delivered_sha256"],
                          row.get("request_sha256"), row.get("callbacks"))
                if answer != answers.setdefault((slug, family, key[-1]), answer):
                    raise ValueError(f"Readers disagree on the response: {key}")
                if row.get("origin") == "recorded" and (
                        row["messages"] != row["reference_messages"] or
                        row["request_sha256"] != row["reference_sha256"] or
                        row.get("reference_callbacks") != row.get("callbacks")):
                    raise ValueError(f"Request or callback differs from the registered answer: {key}")
                wall, pre = row["last_s"], row["cache_prepare_s"]
                measured[key] = wall + pre
                group = (slug, device, k, arm, cond, family)
                ratios[group].append(wall / baseline[key])
                cache_rates[group].append(pre / stored(slug, arm))
                delivery += wall
                cache += pre
        service = (slug, device, k)
        if service in setup_rates:
            raise ValueError(f"Duplicate pilot block: {service}")
        setup_rates[service] = (block["elapsed_s"] - delivery - cache) / input_bytes[slug]
        host_time.append(block["service_elapsed_s"] - block["elapsed_s"])

    wanted = pilot_design(baseline, sampled)
    if measured.keys() != wanted:
        raise ValueError(f"Pilot coverage differs: {len(wanted - measured.keys())} missing and "
                         f"{len(measured.keys() - wanted)} unexpected trials")
    services = sorted({key[:3] for key in baseline})
    totals = [len(services) * stat(host_time) for stat in STATS]
    for (slug, device, k) in services:
        samples = [setup_rates[case, device, k] for case in sampled]
        for i, stat in enumerate(STATS):
            rate = setup_rates.get((slug, device, k), stat(samples)) if i == 1 else stat(samples)
            totals[i] += input_bytes[slug] * rate

    for key, registered in baseline.items():
        slug, device, k, arm, condition, family, target = key
        repeats = 1 if condition == "preloaded" else 3
        if key in measured:
            for i in range(3):
                totals[i] += repeats * measured[key]
            continue
        group = (device, k, arm, condition, family)
        ratios_by_case = {case: median(ratios[(case, *group)]) for case in sampled}
        cache_by_case = {case: median(cache_rates[(case, *group)]) for case in sampled}
        for i, stat in enumerate(STATS):
            ratio, pre = stat(ratios_by_case.values()), stat(cache_by_case.values())
            if i == 1 and slug in sampled:
                ratio, pre = ratios_by_case[slug], cache_by_case[slug]
            totals[i] += repeats * (registered * ratio + stored(slug, arm) * pre)

    staging = [0.0] * 3
    for arm, samples in receipt["stage_samples"].items():
        remaining = receipt["physical_archives_B"][arm] - sum(s["bytes"] for s in samples)
        per_byte = [s["staging_s"] / s["bytes"] for s in samples]
        for i, stat in enumerate(STATS):
            staging[i] += remaining * stat(per_byte)
    for calculated, label in ((totals, "full_elapsed_s"), (staging, "estimated_remaining_staging_s")):
        for value, reported in zip(calculated, receipt[label], strict=True):
            if not math.isclose(value, reported, rel_tol=1e-10, abs_tol=1e-5):
                raise ValueError(f"{label} differs: {value} vs {reported}")
    return len(measured), len(services), totals, staging


def disk_requirements(root):
    receipt = json.loads((root / "results/verification/q2-pilot.json").read_bytes())
    sampled = set(receipt["covered_recordings"])
    sizes = receipt["stored_files_by_recording_B"]
    all_files = sum(sum(arms.values()) for arms in sizes.values())
    controls = {name: arms["MCAP-Zstd3"] + arms["Best"] for name, arms in sizes.items()}
    staged = sum(controls[name] for name in sampled)
    remaining = sum(controls.values()) - staged
    largest = max(size for name, size in controls.items() if name not in sampled)
    source = receipt["source_release_sizes"]
    raw = (root / source["receipt"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("The release-size receipt differs")
    release = json.loads(raw)
    downloads = {item["recording"]: item for item in release["missing_sources"]}
    order = release["fetch_order"]
    if len(set(order)) != len(order) or set(order) != set(downloads):
        raise ValueError("The fetch order must include each missing recording once")
    acquired = peak = 0
    for recording in order:
        item = downloads[recording]
        acquired += item["selected_file_B"]
        package = item["release_download_B"] if item["member"] else 0
        peak = max(peak, acquired + package)
    available = receipt["devices_after_pilot"]["storage NVMe"]["available_B"]
    output = receipt["estimated_compressed_trial_receipts_B"] + receipt["peak_observed_work_B"] + receipt["additional_receipt_allowance_B"]
    margin = available + staged - acquired - largest - output
    observed = (all_files, staged, remaining, largest, acquired, peak, margin)
    recorded = (receipt["staged_files_B_per_placement"], receipt["pilot_staged_control_B"], receipt["full_remaining_control_B"],
                receipt["single_nvme_staging"]["largest_unsampled_control_pair_B"], receipt["source_readiness"]["additional_public_input_B"],
                source["peak_during_sequential_fetch_B"], receipt["single_nvme_staging"]["single_recording_controls_with_all_missing_sources_margin_B"])
    if observed != recorded:
        raise ValueError(f"Storage calculation differs from the receipt: {observed} versus {recorded}")
    return all_files, remaining, available, peak, margin


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, default=Path(__file__).resolve().parents[2],
                        help="artifact checkout with the pilot receipt (defaults to this checkout)")
    parser.add_argument("--design", type=Path, help="v17 results/raw/q2 directory (defaults to the checkout)")
    args = parser.parse_args()
    n, services, durations, stages = forecast(args.artifact, args.design or args.artifact / "results/raw/q2")
    print(f"{n} pilot deliveries, {services} full measurement blocks")
    for label, duration, stage in zip(("Lower", "Central", "Upper"), durations, stages):
        print(f"{label}: {duration/3600:.2f} h measurement + {stage/60:.1f} min staging")
    physical, remaining, available, peak, margin = disk_requirements(args.artifact)
    print(f"Physical archives per device, {physical:,} B")
    print(f"Remaining measured controls, {remaining:,} B | available on the storage NVMe at pilot completion, {available:,} B")
    print(f"Peak missing-source acquisition space, {peak:,} B | margin with rotating controls, {margin:,} B")
