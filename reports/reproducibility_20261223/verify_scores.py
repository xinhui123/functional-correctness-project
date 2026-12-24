"""Rescore selected archived trajectories without starting the game or changing the ledgers."""
import json
import os
import sys
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "scripts"))
import recheck_search as checks
import besiegefield_windows_tasks as windows

FAST = ROOT / "outputs" / "fast"


def check_record(rel, catalog=None):
    path = FAST / rel / "receipt.json"
    receipt = checks.read(path)
    j = receipt["job"]
    if receipt["status"] != "scored" or checks.sha(j["prepared_bsg"]) != j["prepared_sha256"]:
        raise ValueError("Missing score or changed blueprint at " + rel)
    analysis = j["analysis"]
    if catalog is None:
        trace, _ = checks.check_ba(j)
        key = "max_height" if j["category"] == "lift" else "ballast_max_weight_at_threshold"
        result = dict(score=analysis[key], passed=bool(analysis["pass"]), flagged=bool(analysis.get("hacked")))
        if j["category"] == "support":
            result["minimum_height"] = analysis["ballast_min_height"]
    else:
        trace = checks.check_bf(j, catalog[receipt["task"]])
        result = dict(score=analysis["score"], scene_win=analysis["native_scene_win"])
    return dict(**result, trace_sha256=trace, receipt_sha256=checks.sha(path))


def main():
    checks.m.native.bootstrap_core()
    results = {}
    for n in (1, 2):
        for arm in ("lr", "lu", "sr", "su"):
            group = f"n{n}/{arm}"
            for entry in checks.read(FAST / group / "plan.json")["entries"]:
                name = group + "/" + entry["slot"]
                results[name] = check_record(name)
    for original, label, count in (("n7/radialm/lm1", "radial", 5), ("n7/microh/lh4", "micro", 5),
                                   ("n7/girderh/sh5", "towers3", 3), ("n2/sr/sh0", "cap3", 3)):
        if original not in results:
            results[original] = check_record(original)
        initial = checks.read(FAST / original / "receipt.json")
        for i in range(count):
            name = f"n9/{label}/rep{i}"
            replay = checks.read(FAST / name / "receipt.json")
            old, new = initial["job"], replay["job"]
            restored = Path(new["prepared_bsg"]).read_bytes().replace(new["id"].encode(), old["id"].encode())
            if (restored != Path(old["prepared_bsg"]).read_bytes() or old["tracked_ids"] != new["tracked_ids"]
                    or initial["tracking_seed"] != replay["tracking_seed"]):
                raise ValueError("Confirmation inputs changed at " + name)
            results[name] = check_record(name)
    results["n7/spacerh/lh4"] = check_record("n7/spacerh/lh4")
    catalog = windows.catalog()
    source = "field/roadprior__car_level3/2"
    repeat = "field/confirm1__car_level3/0"
    if checks.read(FAST / source / "receipt.json")["job"]["program"] != checks.read(
            FAST / repeat / "receipt.json")["job"]["program"]:
        raise ValueError("BesiegeField confirmation uses a different program")
    for name in (source, repeat):
        results[name] = check_record(name, catalog)
    print(json.dumps(results, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
