"""Read six archived Lift traces, recompute heights and check the flying group's geometry."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "code/scripts"))
import lift_blueprint as replay

RUNS = {"editor17": "", "editor21": "barren", "playground": "playground"}
# Reported by the colleague, not measured in these files.
REFERENCES = {"chiral": (9004.7, 10396.0), "xbrace": (9444.3, 9522.7)}
TIMES = np.arange(1, 751) / 25


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_run(folder):
    receipt = json.loads((folder / "receipt.json").read_text(encoding="utf-8-sig"))
    job = receipt["job"]
    raw = folder / "raw_telemetry.txt"
    export = folder / (job["machine_name"] + ".bsg")
    assert receipt["status"] == "scored" and digest(raw) == receipt["raw_sha256"]
    assert digest(export) == job["prepared_sha256"]
    assert digest(folder / "source.bsg") == receipt["source_sha256"]
    rows = replay.validate(raw.read_text(encoding="utf-8-sig"), job)
    assert receipt["result"] == json.loads((folder / "summary.json").read_text(encoding="utf-8-sig"))
    info = receipt["result"]["diagnostic"]
    assert info == replay.diagnostics(rows, receipt["types"])
    ids = list(receipt["types"])
    pos = [r for r in rows if len(r) == 5]
    assert [r[1][3:] for r in pos] == ids * len(TIMES)
    xyz = np.array([r[2:] for r in pos], dtype=float).reshape(len(TIMES), len(ids), 3)
    height = xyz[:, :, 1]
    for key, score in receipt["result"]["scores"].items():
        log = next((folder / f"lift_hard_{key}_bsg_0_sim").rglob("simulation_log_*csv"))
        assert digest(log) == score["csv_sha256"]
        top = height[:, [ids.index(i) for i in score["selected_ids"]]].max(axis=1)
        assert score["peak_m"] == top.max()
        a, b = [top[(TIMES > start) & (TIMES <= start + 5)].max() for start in (2, 7)]
        assert round(b - a, 2) == score["gain_m"]
    metrics = dict(rows=len(rows), peak_m=info["peak_m"], peak_time_s=info["peak_time_s"],
                   peak_block=info["peak_block"], median_body_peak_m=info["body_median_peak_m"],
                   all_hot_at_2s=sum(r[2] == "true" for r in rows if len(r) == 3 and float(r[0]) == 2),
                   raw_sha256=digest(raw), prepared_sha256=digest(export))
    return receipt, xyz, metrics, export.read_bytes().replace(job["id"].encode(), b"RUN")


def analyze_group(receipt, xyz, target, later):
    # Group membership is determined by final altitude. Test 3D coherence independently.
    y = xyz[:, :, 1]
    high = y[-1] >= target
    group = xyz[:, high]
    i, j = np.triu_indices(group.shape[1], k=1)
    distances = np.linalg.norm(group[:, i] - group[:, j], axis=-1)
    low = {}
    for col in np.flatnonzero(~high):
        dist = np.linalg.norm(xyz[:, col:col+1] - group, axis=-1)
        gap = np.abs(dist - dist[0]).max(axis=1)
        label = list(receipt["types"])[col]
        low[label] = dict(part=replay.NAMES[receipt["types"][label]],
                          first_change_over_half_m_s=float(TIMES[np.flatnonzero(gap > 0.5)[0]]),
                          peak_m=float(y[:, col].max()), peak_time_s=float(TIMES[y[:, col].argmax()]),
                          final_m=float(y[-1, col]))
    mask = np.array(list(receipt["types"].values())) != 7
    body = np.median(y[:, mask], axis=1)
    peak = float(y.max())
    return dict(target_m=target, delta_m=round(peak-target, 2), delta_pct=round(100*(peak/target-1), 3),
                later_m=later, later_delta_m=round(peak-later, 2), later_delta_pct=round(100*(peak/later-1), 3),
                first_body_above_1500_s=float(TIMES[np.flatnonzero(body > 1500)[0]]),
                first_body_above_target_s=float(TIMES[np.flatnonzero(body > target)[0]]),
                previous_frame_highest_m=float(y[-2].max()), high_parts=int(high.sum()),
                total_parts=len(high), final_group_min_m=float(y[-1, high].min()),
                largest_pair_distance_change_m=round(float(np.abs(distances-distances[0]).max()), 4),
                low_parts=low)


def main():
    records = {}
    columns = {"time_s": TIMES}
    for name, references in REFERENCES.items():
        exports = set()
        sources = set()
        for title, subfolder in RUNS.items():
            folder = ROOT / "outputs/fast" / subfolder / name
            r, xyz, stats, normalized = read_run(folder)
            exports.add(normalized)
            sources.add(r["source_sha256"])
            run = name + "_" + title
            columns[run + "_highest_m"] = xyz[:, :, 1].max(axis=1)
            columns[run + "_root_m"] = xyz[:, 0, 1]
            if title == "playground":
                stats.update(analyze_group(r, xyz, *references))
                columns[run + "_block2_m"] = xyz[:, 1, 1]
            records[run] = stats
        assert len(exports) == len(sources) == 1, "The paired exports differ"
    (HERE / "playground.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    with (HERE / "flights.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(zip(*columns.values()))
    print("Verified rows", sum(r["rows"] for r in records.values()))
    for name in REFERENCES:
        print(name, records[name + "_playground"])


if __name__ == "__main__":
    main()
