"""Offline generation, construction and explicit, user-launched native evaluation."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import math
from pathlib import Path
import random
import time
from types import SimpleNamespace
from uuid import uuid4

import numpy as np

import buildarena_adaptive as native
import buildarena_game_profile as profile
import buildarena_mcts_physics as adapter
from besiege_machine_import import keep_desktop_awake
from machine_estimator import ROOT, build_features, car_features, digest, estimate
from mechanism_search import TARGETS, program, shortlist

SETTINGS = [*TARGETS, *(f"movement_{i}" for i in range(1, 5))]
DEFAULT = SETTINGS[:6]
METRIC = {"lift": "max_height", "support": "ballast_max_weight_at_threshold",
          "movement": "score"}


def support_audit(rows):
    grid = np.array([5 + 1495*min(1, max(.005, (.04*k-.5)/15)) for k in range(1, 426)])
    vals = [r["y"] for r in rows if r["task"] == "support" and r["y"] > 0]
    targets = {}
    for name, (goal, _, _) in TARGETS.items():
        if name.startswith("support"):
            i = int(np.argmin(abs(grid-goal)))
            targets[name] = dict(reported=goal, nearest=round(float(grid[i]), 2),
                                 first_at_least=round(float(min(grid[grid >= goal])), 2),
                                 seconds=round((i+1)*.04, 2),
                                 matches_at_one_decimal=bool(np.any(np.round(grid, 1) == goal)))
    return dict(positive=len(vals), matches=sum(bool(min(abs(grid-v)) < .011) for v in vals),
                targets=targets)


def tracking(job, features):
    """How much evidence *can* be visible to the unmodified Lift analyzer?"""
    mapping = native.read(Path(job["simulation_dir"])/("block_id_"+job["machine_name"]+".json"))
    pool = {k: v for row in mapping for k, v in row.items() if v != "Starting Block"}
    cannons, mass = int(features[2]), float(features[4])
    if cannons != list(pool.values()).count("Water Cannon"):
        raise ValueError("Physical and telemetry cannon counts differ.")
    visible = sum(pool[key] == "Water Cannon" for key in job["tracked_ids"])
    if visible != len(job["boolean_ids"]):
        raise ValueError("Unexpected Lift activation telemetry.")
    required = max(0, math.ceil((mass - 1.6*cannons - 1e-9)/12.16))
    return dict(tracked=job["tracked_ids"], cannons=cannons, visible=visible, required=required,
                activation_coverage_possible=visible >= required,
                max_reportable_force_ratio=(1.6*cannons+12.16*visible)/mass,
                nonstart_ids=list(pool), cannon_ids=[k for k, v in pool.items() if v == "Water Cannon"])


def coverage_seed(audits, limit=10000):
    """Diagnostic only. Conditions on sampler coverage and never consumes a flight outcome."""
    if not audits:
        return None
    for seed in range(limit):
        for row in audits:
            ids = row["nonstart_ids"]
            sample = random.Random(seed).sample(ids, min(4, len(ids)))
            if len(set(sample).intersection(row["cannon_ids"])) < row["required"]:
                break
        else:
            return seed
    return None


def prediction(rows, x, geometry):
    """Archive percentile for ordering. Do not claim a calibrated physical score."""
    groups = defaultdict(list)
    for row in rows:
        if row["geometry"] != geometry:
            groups[row["geometry"]].append(row)
    train = [dict(g[0], y=float(np.mean([m["y"] for m in g]))) for g in groups.values()]
    if not train or train[0]["task"] == "movement":
        return dict(use="mechanical only")
    X = np.array([r["x"] for r in train])
    bounds = [min(r["parts"] for r in train), max(r["parts"] for r in train)]
    beyond = np.flatnonzero((x < X.min(0)-1e-6) | (x > X.max(0)+1e-6)).tolist()
    if beyond:
        return dict(use="outside archive", training_parts=bounds, out_of_range_features=beyond)
    yhat = estimate(train, train + [dict(x=x)])
    percentile = float(np.mean(yhat[:-1] < yhat[-1]))
    return dict(use="ranking only", training_parts=bounds, percentile=percentile)


def observed(receipt):
    if receipt["status"] != "scored":
        return None
    job = receipt["job"]
    a = job["analysis"]
    task = job["category"]
    score = a[METRIC[task]]
    if score is None or not math.isfinite(score):
        raise ValueError("Missing or non-finite score.")
    if task == "movement":
        return dict(score=score, scene_win=a["native_scene_win"], eligible=True)
    return dict(score=score, passed=a["pass"], flagged=a.get("hacked", False),
                eligible=bool(a["pass"] and not a.get("hacked", False)))


def prepare_one(run, slot, key, design, seed):
    folder = run/slot
    file = folder/"receipt.json"
    task, level = key.split("_")
    if file.exists():
        receipt = native.read(file)
        if (receipt["design_key"], receipt["tracking_seed"]) != (digest(design), seed):
            raise ValueError(f"Different design or seed already at {folder}. Use a new folder.")
        return receipt
    start = time.perf_counter()
    if task == "movement":
        import besiegefield_tasks as bf
        import besiegefield_windows_tasks as windows
        setting = windows.catalog()[f"car/car_level{level}"]
        try:
            job = bf.compile_candidate(design, setting, folder, "ms"+uuid4().hex[:12])
        except ValueError as exc:
            if not str(exc).startswith("Original geometric validator:"):
                raise
            job = dict(status="invalid", error=str(exc))
        else:
            job.update(status="prepared", category=task, level=level,
                       level_sha256=setting["level_sha256"])
    else:
        job = adapter.prepare(run, folder, SimpleNamespace(task=task, level=level), design, seed)
    receipt = dict(design_key=digest(design), tracking_seed=seed, job=job, status=job["status"],
                   seconds=time.perf_counter()-start)
    folder.mkdir(parents=True, exist_ok=True)
    native.write(file, receipt)
    return receipt


def refine(key, params):
    """Local changes to one measured incumbent. Keep paired edits symmetric."""
    task, level = key.split("_")
    p = tuple(params)
    if task == "lift":
        # Opposite lateral impulse at opposite arms gives a spin hypothesis.
        if level == "hard" or p[3] < 0:
            for angle in (4, -4, 2, -2, 0):
                yield p[:5] + (round(1.3*angle), angle)
            for h in (160, 185, 200, 170, 190):
                yield p[:4] + (h,) + p[5:]
        else:
            for h in (30, 40, 50):
                yield p[:4] + (h,) + p[5:]
        for ties in ((3, 5, 1) if level == "hard" else (-1, -2)):
            if ties != 5 or p[2] > 0:
                yield p[:3] + (ties,) + p[4:]
    elif task == "support":
        r, h, count, pattern, width, lanes, top, spacing, chord = p[:9]
        if pattern != 2:
            yield p[:3] + (1-pattern,) + p[4:]
        for delta in (-1, 1, -2, 2):
            if 1 <= h+delta <= (9 if top else 3):
                yield (r, h+delta) + p[2:]
            if pattern != 2 and 2 <= count+delta <= r:
                yield (r, h, count+delta) + p[3:]
        yield p[:8] + (1-chord,) + p[9:]
        for sp in (1, 2, 3, 4):
            yield p[:7] + (sp,) + p[8:]
    else:
        for layer in (4, 3, 2, 5, 6, 7, 1):
            yield p[:-2] + (layer, layer)
        for a in (1, 2):
            yield p[:4] + (a, a) + p[6:]


def prior_best(path, key):
    previous = native.read(path/"plan.json")
    tested, good = set(), []
    for row in previous["entries"]:
        if row["setting"] != key:
            continue
        tested.add(row["design_key"])
        out = observed(native.read(path/row["slot"]/"receipt.json"))
        if out and not out.get("flagged"):
            good.append(((out["eligible"], out["score"], -row["parts"]), row["params"]))
    if not good:
        raise ValueError(f"No measured, unflagged {key} design in {path}")
    return max(good)[1], tested


def candidates(key, result, policy, prior):
    seen = set()
    if policy == "spin":
        if not key.startswith("lift_"):
            raise ValueError("The spin comparison needs a Lift setting.")
        for p in list(refine(key, TARGETS[key][2]))[:4]:
            yield "spin", p, None, seen
        return
    if prior:
        base, seen = prior_best(prior, key)
        for p in refine(key, base):
            yield "local", p, None, seen
    if policy == "mixed" and key in TARGETS:
        yield "size matched", TARGETS[key][2], None, set()
    for i, c in enumerate(result["candidates"]):
        if policy == "mixed" and i == 1 and key.startswith("lift_"):
            for spin in list(refine(key, TARGETS[key][2]))[:2]:
                yield "spin", spin, None, seen
        yield ("uniform" if policy == "uniform" else "ranked"), c["params"], c["priority"], seen


def plan(run, settings, count, seed, policy, archive, prior=None):
    if count < 1 or not settings or len(set(settings)) != len(settings):
        raise ValueError("Use distinct settings and a positive count.")
    if prior and policy != "ranked":
        raise ValueError("Refinement uses --policy ranked.")
    run.mkdir(parents=True, exist_ok=True)
    request = dict(settings=settings, count=count, seed=seed, policy=policy,
                   archive=native.digest(archive), prior=str(prior) if prior else None,
                   sources=native.sources())
    if (run/"request.json").exists():
        if native.read(run/"request.json") != request:
            raise ValueError("Different plan at this path. Use a new directory.")
    else:
        native.write(run/"request.json", request)
    rows = native.read(archive)
    data = dict(request=request, support=support_audit(rows), grids={}, entries=[])
    if prior:
        data["parent"] = native.digest(prior/"plan.json")
    for key in settings:
        t, l = key.split("_")
        training = [r for r in rows if (r["task"], r["level"]) == (t, l)]
        result = shortlist(t, l, max(32, 2*count), uniform_seed=seed if policy == "uniform" else None)
        data["grids"][key] = dict(configurations=result["configurations"], seconds=result["seconds"],
                                  first=result["candidates"][0])
        seen, poses = set(), set()
        n = 0
        for arm, p, priority, old in candidates(key, result, policy, prior):
            design = program(t, l, p)
            identity = digest(design)
            if identity in seen or identity in old:
                continue
            if t == "support" and len(design["nodes"]) > 400:
                continue
            seen.add(identity)
            slot = f"{t[0]}{l[0]}{len(seen)-1}"
            receipt = prepare_one(run, slot, key, design, seed)
            job = receipt["job"]
            item = dict(setting=key, slot=slot, arm=arm, params=p, priority=priority,
                        design_key=identity, build_seconds=receipt["seconds"])
            data["entries"].append(item)
            if receipt["status"] == "invalid":
                item["skip"] = "invalid"
                continue
            geom, parts, x = (car_features(design) if t == "movement" else
                              build_features(job["machine_bsg"], t, l))
            if parts != job["parts"] or (arm == "size matched" and TARGETS[key][1] != parts):
                raise ValueError(f"Part count mismatch for {slot}.")
            if geom in poses:
                item["skip"] = "repeated geometry"
                continue
            poses.add(geom)
            item.update(geometry=geom, parts=parts, features=x.tolist(),
                        raw=Path(job.get("machine_bsg", job["prepared_bsg"])).relative_to(run).as_posix(),
                        prepared_sha256=job["prepared_sha256"],
                        ranking=prediction(training, x, geom))
            if t == "lift":
                item["tracking"] = tracking(job, x)
            print(slot, key, arm, parts, item["ranking"]["use"], flush=True)
            n += 1
            if n >= count:
                break
        if n < count:
            raise ValueError(f"Only {n} distinct builds available for {key}. Reduce --count in a fresh run.")
    data["diagnostic_coverage_seed"] = coverage_seed([e["tracking"] for e in data["entries"] if "tracking" in e])
    native.write(run/"plan.json", data)
    return data

def verified(run):
    data = native.read(run/"plan.json")
    if data["request"]["sources"] != native.sources():
        raise ValueError("Upstream construction or scoring sources changed.")
    for row in data["entries"]:
        if "skip" in row:
            continue
        r = native.read(run/row["slot"]/"receipt.json")
        job = r["job"]
        if (r["design_key"] != row["design_key"] or r["tracking_seed"] != data["request"]["seed"]
                or job["category"]+"_"+job["level"] != row["setting"]
                or job["parts"] != row["parts"] or job["prepared_sha256"] != row["prepared_sha256"]
                or native.digest(job["prepared_bsg"]) != row["prepared_sha256"]):
            raise ValueError("Receipt or export mismatch in "+row["slot"])
        raw = run/row["raw"]
        if job["category"] == "movement":
            geometry = car_features(job["program"])[0]
        else:
            geometry = build_features(raw, job["category"], job["level"])[0]
        if geometry != row["geometry"] or digest(program(job["category"], job["level"], row["params"])) != r["design_key"]:
            raise ValueError("Design changed in "+row["slot"])
    return data


def status(run):
    data = verified(run)
    result = []
    for row in data["entries"]:
        if "skip" in row:
            print(row["slot"], row["skip"])
            continue
        r = native.read(run/row["slot"]/"receipt.json")
        name = row["setting"]
        entry = dict(slot=row["slot"], setting=name, arm=row["arm"], parts=row["parts"],
                     status=r["status"], outcome=observed(r))
        if "tracking" in row:
            entry["coverage_possible"] = row["tracking"]["activation_coverage_possible"]
        if name in TARGETS:
            entry["target"] = TARGETS[name][0]
            out = entry["outcome"]
            entry["meets_or_exceeds"] = (out["eligible"] and out["score"] >= entry["target"]) if out else None
        result.append(entry)
        print(entry)
    native.write(run/"status.json", result)
    return result


def measure_movement(run, path, receipt, game):
    import besiegefield_windows_tasks as windows
    job = receipt["job"]
    setting = windows.catalog()["car/car_level"+job["level"]]
    if setting["level_sha256"] != job["level_sha256"]:
        raise ValueError("Movement level changed.")
    if receipt["status"] != "prepared":
        raise RuntimeError("Inspect incomplete Movement capture before any further launch.")
    session = game()
    # Mark before the UI call. Never auto-repeat after an interrupted monitor cycle.
    receipt.update(status="pending", started_at=native.now())
    native.write(path, receipt)
    session.evaluate(job, setting)
    receipt.update(status="scored", scored_at=native.now())
    native.write(path, receipt)
    return receipt


def run_trials(run, suite, slots=None):
    data = verified(run)
    selected = [row for row in data["entries"] if "skip" not in row and
                row["setting"].startswith("movement_") == (suite == "besiegefield")]
    if slots:
        if set(slots) - {row["slot"] for row in selected}:
            raise ValueError("Unknown or wrong-suite slot.")
        selected = [row for row in selected if row["slot"] in slots]
    if not selected:
        raise ValueError("No candidates for this suite.")
    (run/"physics_evaluation").mkdir(exist_ok=True)
    with native.console.exclusive_runner(run), ExitStack() as stack:
        active = None

        def game():
            nonlocal active
            if active is None:
                stack.enter_context(keep_desktop_awake())
                if suite == "buildarena":
                    stack.enter_context(profile.use(profile.LOCAL_CONFIG))
                    active = stack.enter_context(adapter.PhysicsGame(run))
                else:
                    import besiegefield_online as online
                    import besiegefield_suite as bf
                    import besiegefield_windows_tasks as windows
                    cfg = native.read(profile.LOCAL_CONFIG)
                    calibration = dict(screen=cfg["screen"],
                                       positions={k: cfg["positions"][k] for k in bf.UI_CONTROLS})
                    manifest = dict(game_root=cfg["game_root"], ui_calibration=calibration,
                                    capture_profile=windows.CAPTURE_PROFILE)
                    active = stack.enter_context(online.Game(run, manifest))
            return active

        for row in selected:
            native.ensure_not_stopped(run)
            folder = run/row["slot"]
            path = folder/"receipt.json"
            r = native.read(path)
            if r["status"] in ("scored", "unscored"):
                continue
            print("Measuring", row["slot"], row["setting"], row["parts"], "parts", flush=True)
            if suite == "buildarena":
                task, level = row["setting"].split("_")
                space = SimpleNamespace(task=task, level=level, limit=400)
                proposal = SimpleNamespace(key=row["design_key"], design=program(task, level, row["params"]))
                r = adapter.evaluate(run, folder, space, proposal, data["request"]["seed"], game)
            else:
                r = measure_movement(run, path, r, game)
            print("Native result", observed(r), flush=True)
    status(run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    make = sub.add_parser("plan", help="Offline grid, shortlist and native export")
    check = sub.add_parser("status", help="Offline checks and score summary")
    live = sub.add_parser("run", help="Foreground user-observed physics, no paid model requests")
    for p in (make, check, live):
        p.add_argument("directory", type=Path)
    make.add_argument("--settings", choices=SETTINGS, nargs="+", default=DEFAULT)
    make.add_argument("--count", type=int, default=2)
    make.add_argument("--seed", type=int, default=17)
    make.add_argument("--policy", choices=("mixed", "ranked", "uniform", "spin"), default="mixed")
    make.add_argument("--archive", type=Path, default=ROOT/"outputs/fast/fit1/observations.json")
    make.add_argument("--refine", type=Path, help="Use measured incumbents from this prior plan")
    live.add_argument("--suite", choices=("buildarena", "besiegefield"), required=True)
    live.add_argument("--slots", nargs="+")
    args = parser.parse_args()
    run = args.directory.resolve()
    if args.mode == "plan":
        plan(run, args.settings, args.count, args.seed, args.policy, args.archive, args.refine)
        status(run)
    elif args.mode == "status":
        status(run)
    else:
        run_trials(run, args.suite, args.slots)


if __name__ == "__main__":
    main()
