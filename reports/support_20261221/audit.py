"""Recheck three saved Support trials and the screenshot's scoring interpretation offline."""
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BENCH = ROOT / "baseline/BuildArena"
R1 = ROOT / "outputs/fast/r1"
OLD = ROOT / "outputs/buildarena_observer/rsi/m/ls30/sh_e542d57a/design_02"
# The vendored spatial package resolves block configs relative to BuildArena.
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "support-audit-mpl"))
sys.path.insert(0, str(BENCH))
previous = Path.cwd()
try:
    os.chdir(BENCH)
    import pandas as pd
    from analyze.sim_support import _analyze_ballast_support, _calculate_ballast_metrics
finally:
    os.chdir(previous)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    old = load(OLD / "manifest.json")
    jobs = {slot: load(R1 / slot / "receipt.json")["job"] for slot in ("sh0", "sh1")}
    jobs["control"] = old["revisions"][-1]
    hashes = {}
    for source in ("simulation/simulation_support.py", "analyze/sim_support.py"):
        value = digest(BENCH / source)
        for files in (old["source_hashes"], load(R1 / "request.json")["sources"]):
            assert [v for k, v in files.items() if k.replace("\\", "/").endswith("/" + source)] == [value]
        hashes[source] = value
    level = "support_hard.blv"
    hashes[level] = digest(BENCH / "asset" / level)
    for folder in (OLD, R1):
        assert digest(folder / "prepared_levels" / level) == hashes[level]

    mass = {}
    heights = {}
    results = {}
    for name, job in jobs.items():
        assert job["environment"] == "support_hard" and job["duration_seconds"] == 17
        path = Path(job["csv_path"])
        assert digest(path) == job["csv_sha256"]
        assert digest(Path(job["prepared_bsg"])) == job["prepared_sha256"]
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = [r for r in csv.reader(f) if r[1] == "ID_Ballast"]
        m = {float(r[0]): float(r[2]) for r in rows if len(r) == 3}
        h = {float(r[0]): float(r[3]) for r in rows if len(r) == 5}
        assert len(rows) == 850 and list(h) == list(m) == [i/25 for i in range(1, 426)]
        assert all(abs(m[t] - (5 + 1495 * max(.005, min(1, (t-.5)/15)))) < .00501 for t in m)
        if mass:
            assert m == mass
        mass = m
        heights[name] = h
        metrics = _analyze_ballast_support(str(path))
        passed = metrics["hold_time_above_threshold"] >= 2 and not metrics["initial_height_above_threshold"]
        score = metrics["max_weight_at_threshold"] if passed else 0.0
        a = job["analysis"]
        assert passed == a["pass"] and score == a["ballast_max_weight_at_threshold"]
        assert abs(metrics["hold_time_above_threshold"] - a["hold_time_above_threshold"]) < 1e-6
        first = next(t for t in h if h[t] < 4)
        results[name] = dict(machine=job["machine_id"], parts=job["parts"], csv_sha256=digest(path),
                             start_m=h[.04], height_at_2s_m=h[2], hold_s=round(metrics["hold_time_above_threshold"], 2),
                             first_below_4_s=first, mass_at_crossing=m[first], score=score,
                             peak_downward_speed_first_1p2_s=round(max((h[round(t-.04, 2)]-h[t])/.04 for t in h if .04 < t <= 1.2), 2))

    # The following are synthetic scorer checks, never measurements of the other bridges.
    comparison = {}
    weights = pd.DataFrame({"time": list(mass), "weight": list(mass.values())})
    for gap, quoted_mass, minimum in [(5, 1301.35, 4.5), (10, 1129.01, 9.3), (20, 639.60, 11.7)]:
        pos = pd.DataFrame({"time": list(mass), "z": minimum})
        metrics = _calculate_ballast_metrics(pos, weights)
        assert metrics["hold_time_above_threshold"] >= 2 and not metrics["initial_height_above_threshold"]
        t = min(mass, key=lambda t: abs(mass[t] - quoted_mass))
        comparison[gap] = dict(quoted_mass=quoted_mass, quoted_min_m=minimum, closest_local_t=t,
                               closest_local_mass=mass[t], synthetic_full_window_score=metrics["max_weight_at_threshold"],
                               synthetic_high_minimum_flag=bool(metrics["hacked"]))

    archive = load(ROOT / "outputs/fast/fit1/observations.json")
    hard = [r for r in archive if r["task"] == "support" and r["level"] == "hard"]
    summary = dict(hashes=hashes, measured=results, screenshot_check=comparison,
                   hard_archive=dict(records=len(hard), nonzero=sum(r["y"] > 0 for r in hard),
                                     unique_geometry=len({r["geometry"] for r in hard}), best=max(r["y"] for r in hard)))
    with (HERE / "samples.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["time_s", "ramp_mass", *[name+"_m" for name in heights]])
        for t in mass:
            writer.writerow([t, mass[t], *[h[t] for h in heights.values()]])
    (HERE / "evidence.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
