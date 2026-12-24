"""Offline generation, construction and explicit, user-launched native evaluation."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import math
import os
from pathlib import Path
import random
import time
from types import SimpleNamespace
from uuid import uuid4

import numpy as np

import buildarena_adaptive as native
import buildarena_game_profile as profile
import buildarena_mcts_physics as adapter
import benchmark_scenes as scenes
from besiege_machine_import import keep_desktop_awake
from machine_estimator import ROOT, build_features, car_features, digest, estimate
from mechanism_search import TARGETS, program, shortlist

SETTINGS = [*TARGETS, *(f"movement_{i}" for i in range(1, 5))]
DEFAULT = SETTINGS[:6]
METRIC = {"lift": "max_height", "support": "ballast_max_weight_at_threshold","transport":"max_transport_distance",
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
    score = a["effective_propulsion_force" if task=="lift" and job.get("level")=="soft" else METRIC[task]]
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
        receipt = native.read(path/row["slot"]/"receipt.json")
        if key.startswith("lift_") and receipt["job"].get("scene_proof",{}).get("environment") != scenes.BARREN:
            continue
        out = observed(receipt)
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


def plan(run, settings, count, seed, policy, archive, prior=None, *,
         proposal_seed=None, exclusions=None, expanded=False, proposals=None):
    if count < 1 or not settings or len(set(settings)) != len(settings):
        raise ValueError("Use distinct settings and a positive count.")
    if prior and policy != "ranked":
        raise ValueError("Refinement uses --policy ranked.")
    run.mkdir(parents=True, exist_ok=True)
    request = dict(settings=settings, count=count, seed=seed, policy=policy,
                   archive=native.digest(archive), prior=str(prior) if prior else None,
                   sources=native.sources())
    if proposal_seed is not None:
        request["proposal_seed"] = proposal_seed
    if expanded:
        request["expanded"] = True
    if proposals is not None:
        if len(settings)!=1 or prior or policy!="ranked" or not proposals:
            raise ValueError("Expected a nonempty ordered comparison for one setting.")
        request["proposals_sha256"] = digest(proposals)
        if (run/"proposals.json").exists() and native.read(run/"proposals.json")!=proposals:
            raise ValueError("Comparison list changed in "+str(run))
        native.write(run/"proposals.json", proposals)
    forbidden, old_poses = set(), set()
    if exclusions is not None:
        excluded = native.read(exclusions)
        forbidden.update(excluded["keys"])
        old_poses.update(excluded["geometries"])
        request["exclusion_sha256"] = native.digest(exclusions)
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
        training = [r for r in rows if (r["task"], r["level"]) == (t, l)
                    and (t != "lift" or r.get("scene") == scenes.BARREN)]
        draw_seed = seed if proposal_seed is None else proposal_seed
        if proposals is not None:
            result = dict(candidates=proposals, seconds=None, configurations=len(proposals))
        else:
            result = shortlist(t, l, max(32, 2*count), uniform_seed=draw_seed if policy == "uniform" else None,
                               expanded=expanded)
        data["grids"][key] = dict(configurations=result["configurations"], seconds=result["seconds"],
                                  first=result["candidates"][0])
        seen, poses = set(), set()
        n = 0
        for arm, p, priority, old in candidates(key, result, policy, prior):
            design = program(t, l, p)
            identity = digest(design)
            if identity in seen or identity in old or identity in forbidden:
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
            if geom in poses or geom in old_poses:
                item["skip"] = "archived geometry" if geom in old_poses else "repeated geometry"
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

def clone_trial(archive, source_dir, run, slot):
    """Copy only native inputs and re-key the telemetry. Never inherit scores or launches."""
    r = native.read(source_dir/"receipt.json")
    old = r["job"]
    task, level = old["category"], old["level"]
    environment = scenes.required_environment(task, level)
    suffix = "_sim_1" if task == "transport" else "_sim"
    duration = 17 if task == "support" else 10 if (task, level) == ("lift", "soft") else 30
    if (r["status"] not in ("prepared", "scored") or not old["id"].isalnum() or
            old["machine_name"] != old["id"]+suffix or old["duration_seconds"] != duration or
            native.digest(old["prepared_bsg"]) != old["prepared_sha256"]):
        raise ValueError("Incomplete or altered native input at "+str(source_dir))
    mid = "mc"+uuid4().hex[:14]
    work = run/slot/mid
    work.mkdir(parents=True)
    project = run/"machines"/f"{task}_{level}_mcts_native_0_sim"
    sim, machine = project/"simulation"/mid, project/"machine"/mid
    sim.mkdir(parents=True)
    machine.mkdir(parents=True)
    name = mid+suffix
    job = {k:old[k] for k in ("index","category","level","parts","tracked_ids","boolean_ids",
                              "mass_ids","duration_seconds")}
    job.update(id=mid, machine_id=mid, directory=str(work), machine_project=str(project),
               status="prepared", environment=environment, simulation_dir=str(sim),
               machine_name=name, csv_path=str(sim/f"simulation_log_{name}.csv"))

    def copy_input(path, dest):
        if not path.resolve().is_relative_to(archive.resolve()):
            raise ValueError("Archived input outside the source campaign.")
        out = dest/path.name.replace(old["id"],mid)
        content = path.read_bytes().replace(old["id"].encode(),mid.encode())
        with out.open("xb") as stream:
            stream.write(content)
        return str(out)

    for key in ("machine_bsg","machine_json","prepared_bsg"):
        job[key] = copy_input(Path(old[key]), sim if key=="prepared_bsg" else machine)
    for file in (old["machine_name"]+".json","block_id_"+old["machine_name"]+".json"):
        copy_input(Path(old["simulation_dir"])/file, sim)
    for file in ("instrumented.lua","original.lua","design.json"):
        copy_input(Path(old["directory"])/file, work)
    if task == "transport":
        if not old["control_validated"]:
            raise ValueError("Unvalidated Transport controls.")
        job.update(control_path=copy_input(Path(old["control_path"]),work),control_validated=True)
    job["prepared_sha256"] = native.digest(job["prepared_bsg"])
    origin = dict(id=old["id"], sha256=old["prepared_sha256"], environment=old["environment"])
    if task == "lift" and "analysis" in old:
        origin["max_height"] = old["analysis"]["max_height"]
    fresh = dict(status="prepared", job=job, design_key=r["design_key"],
                 tracking_seed=r["tracking_seed"], reference=origin)
    native.write(run/slot/"receipt.json", fresh)
    return fresh


def retest(source, run):
    """Clone scored Lift inputs only. Preserve every block GUID, key, strength and sampled ID."""
    source, run = source.resolve(), run.resolve()
    previous = verified(source)
    entries = [r for r in previous["entries"] if "skip" not in r and r["setting"].startswith("lift_")]
    if not entries:
        raise ValueError("No eligible Lift entries to retest.")
    run.mkdir(parents=True, exist_ok=False)
    request = dict(previous["request"], replay_of=str(source), parent_sha256=native.digest(source/"plan.json"),
                   settings=sorted({e["setting"] for e in entries}), environment=scenes.BARREN)
    native.write(run/"request.json", request)
    data = dict(request=request, entries=[], diagnostic_coverage_seed=previous.get("diagnostic_coverage_seed"))
    for row in entries:
        slot = row["slot"]
        r = native.read(source/slot/"receipt.json")
        old = r["job"]
        if r["status"] != "scored" or not old["id"].isalnum() or old["duration_seconds"] != 30:
            raise ValueError(f"{slot} requires a completed 30 s Lift reference.")
        fresh = clone_trial(source, source/slot, run, slot)
        job, origin = fresh["job"], fresh["reference"]
        data["entries"].append(dict(row, raw=Path(job["machine_bsg"]).relative_to(run).as_posix(),
                                    prepared_sha256=job["prepared_sha256"], reference=origin,
                                    ranking=dict(use="paired replay only")))
    native.write(run/"plan.json", data)
    return verified(run)


def verified(run):
    data = native.read(run/"plan.json")
    archived=data["request"].get("policy")=="archived_sol_reconstruction"
    if archived:
        from sol_replay import verify
        verify(run,data)
    if "proposals_sha256" in data["request"]:
        proposals = native.read(run/"proposals.json")
        if digest(proposals)!=data["request"]["proposals_sha256"]:
            raise ValueError("Changed proposal list")
        positions = {tuple(p["params"]):i for i,p in enumerate(proposals)}
        indices = [positions.get(tuple(e["params"]),-1) for e in data["entries"]]
        if not indices or min(indices)<0 or indices != sorted(set(indices)):
            raise ValueError("Missing or reordered proposal")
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
        if "replay_of" in data["request"]:
            import hashlib
            origin = row["reference"]
            restored = Path(job["prepared_bsg"]).read_bytes().replace(job["id"].encode(),origin["id"].encode())
            if (origin != r["reference"] or job["id"] == origin["id"] or
                    hashlib.sha256(restored).hexdigest()!=origin["sha256"] or
                    job["environment"]!=scenes.BARREN or job["tracked_ids"]!=row["tracking"]["tracked"]):
                raise ValueError("Replay no longer matches the source in "+row["slot"])
        raw = run/row["raw"]
        if job['category']=='transport' and len(row.get('params',[]))==9:
            from transport_study import check_aligned
            check_aligned(job)
        if job["category"] == "movement":
            geometry = car_features(job["program"])[0]
        else:
            geometry = build_features(raw, job["category"], job["level"])[0]
        if geometry != row["geometry"] or (not archived and
                digest(program(job["category"], job["level"], row["params"])) != r["design_key"]):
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
        if "reference" in row:
            entry["old_editor_height_m"] = row["reference"]["max_height"]
            proof = r['job'].get('scene_proof',{})
            entry["verified_scene"] = proof.get("observed",{}).get("name")
            if entry['outcome'] and entry["verified_scene"]=='BARREN EXPANSE':
                entry['change_m'] = round(entry['outcome']['score']-entry['old_editor_height_m'],2)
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


def checked_movement_input(session):
    """Use the measured loader and foreground-checked holds for the CLI campaign."""
    from besiege_machine_import import ObserverVerifiedGame, LoaderError
    ui = session.ui
    original = ui.click
    loader = ObserverVerifiedGame(session.run)
    loader.game, loader.bridge = ui, session.bridge
    submitted = None
    entered = None
    verify_import = ui.verify_loaded_machine
    prepare = session.prepare_candidate

    def prepare_stopped(job, setting, *, already_loaded=False):
        # Only recover inside the loader, before a capture is created or the
        # monitor is armed. Rebuild the level inventory on every fresh import.
        for i in range(3):
            try:
                return prepare(job,setting,already_loaded=already_loaded and not i)
            except RuntimeError as exc:
                recognized=isinstance(exc,LoaderError) or str(exc).startswith((
                    'Besiege did not confirm loading ', 'Machine loader still open before arm',
                    'Candidate import was not verified: game LuaRoot does not match '))
                cap=session.run/'captures'/job['id']
                if (i==2 or not recognized or 'capture_dir' in job or cap.exists() or
                    (session.bridge.root/'captures'/job['id']).exists()):
                    raise
                session.stop_check()
                ui.check(recover=False)
                if str(session.bridge.command('ping')['simulating']).lower()!='false':
                    raise
                out=session.run/'physics_evaluation'/f"import_{job['id']}_{i}.png"
                ui.screenshot(out)
                print('Retrying unarmed loader only',job['id'],str(exc),flush=True)
                time.sleep(1.)
                if loader.dialog_open():
                    loader.close_loader()
                time.sleep(1.)

    def enter(name):
        nonlocal submitted, entered
        loader.enter_name(name)
        # Level and machine dialogs share the open-button calibration.
        is_machine=name.startswith('ms') and len(name)==14 and all(
            c in '0123456789abcdef' for c in name[2:])
        submitted = name if is_machine or name.startswith('bf30_') else None
        entered=submitted

    def check_import(job):
        # This call takes place three seconds after the expected dialog close.
        # Some Unity redraws briefly hide the controls, then restore the dialog.
        for attempt in range(3):
            ui.check(recover=False)
            if not loader.dialog_open():
                break
            session.stop_check()
            if (entered!=job['machine_name'] or job['id']!=entered or
                    str(session.bridge.command('ping')['simulating']).lower()!='false'):
                raise RuntimeError('Expected the verified stopped machine loader')
            saved=Path(session.m['game_root'])/'Besiege_Data'/'SavedMachines'/(entered+'.bsg')
            if native.digest(saved)!=job['prepared_sha256']:
                raise RuntimeError('Staged blueprint changed during import')
            width,height=ui.gui.size()
            ui.gui.moveTo(round(.54*width),round(.096*height))
            time.sleep(.6)
            ui.check(recover=False)
            if loader.dialog_open():
                print('Confirming stopped import',entered,attempt+1,flush=True)
                original('POS_OPEN_MACHINE')
                time.sleep(2.5)
        if loader.dialog_open():
            raise RuntimeError('Machine loader still open before arm')
        verify_import(job)

    def click(name, *, hold=None):
        nonlocal submitted
        if name=='POS_OPEN_MACHINE' and submitted is not None:
            target, submitted = submitted, None
            for attempt in range(3):
                session.stop_check()
                ui.check()
                if not loader.dialog_open():
                    return
                if str(session.bridge.command('ping')['simulating']).lower()!='false':
                    raise RuntimeError('Unexpected active simulation during machine import')
                if not attempt and target.startswith('ms'):
                    ui.keys('end')
                    ui.keys('enter')
                    time.sleep(.5)
                if attempt:
                    width,height=ui.gui.size()
                    ui.gui.moveTo(round(.54*width),round(.096*height))
                    time.sleep(.65)
                    ui.check(recover=False)
                if loader.dialog_open():
                    # A second press without selecting the text field lets Unity
                    # finish committing the filename before reading the click.
                    if attempt:
                        original(name)
                    else:
                        original(name,hold=.25)
                time.sleep(.8)
                if not loader.dialog_open():
                    return
                time.sleep(1.)
            return
        if name=='POS_ENTER_NAME':
            loader.wait_until(loader.dialog_open,'Waiting for the stopped load dialog before entering text',timeout=5)
        duration = (.20 if name in ("POS_START_SIMU", "POS_OPEN_MACHINE", "POS_OPEN_FOLDER")
                    else .12)
        original(name, hold=hold if hold is not None else duration)

    ui.click = click
    ui.text = enter
    ui.verify_loaded_machine = check_import
    session.prepare_candidate=prepare_stopped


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
    if suite == "buildarena":
        for row in selected:
            saved = native.read(run/row['slot']/'receipt.json')
            if saved['status']=='prepared':
                scenes.check_job(saved['job'])
    (run/"physics_evaluation").mkdir(exist_ok=True)
    mixed = suite == "buildarena" and len({scenes.target(scenes.required_environment(
        *row["setting"].split("_"))) for row in selected}) > 1
    with native.console.exclusive_runner(run), scenes.automatic(mixed), ExitStack() as stack:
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
                    checked_movement_input(active)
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
                # A verified archive control already has a receipt and a frozen native export.
                proposal = SimpleNamespace(key=row["design_key"])
                if data["request"].get("policy")!="archived_sol_reconstruction":
                    proposal.design=program(task, level, row["params"])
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
    replay = sub.add_parser("retest", help="Prepare a fresh Barren Expanse replay of a scored Lift campaign")
    replay.add_argument("source", type=Path)
    live = sub.add_parser("run", help="Foreground user-observed physics, no paid model requests")
    for p in (make, check, live, replay):
        p.add_argument("directory", type=Path)
    make.add_argument("--settings", choices=SETTINGS, nargs="+", default=DEFAULT)
    make.add_argument("--count", type=int, default=2)
    make.add_argument("--seed", type=int, default=17)
    make.add_argument("--proposal-seed", type=int, help="Uniform sampling seed independent of tracked blocks")
    make.add_argument("--exclude", type=Path, help="JSON with prior design keys and geometries to omit")
    make.add_argument("--policy", choices=("mixed", "ranked", "uniform", "spin"), default="mixed")
    make.add_argument("--archive", type=Path, default=ROOT/"outputs/fast/fit1/observations.json")
    make.add_argument("--refine", type=Path, help="Use measured incumbents from this prior plan")
    live.add_argument("--suite", choices=("buildarena", "besiegefield"), required=True)
    live.add_argument("--slots", nargs="+")
    live.add_argument("--auto-scenes", action="store_true",
                      help="Allow switching stopped local scenes. Save any work first.")
    live.add_argument("--require-paper-build", action="store_true",
                      help="Block BuildArena trials unless the runtime reports 1.75 build 23370.")
    args = parser.parse_args()
    run = args.directory.resolve()
    if args.mode == "plan":
        plan(run, args.settings, args.count, args.seed, args.policy, args.archive, args.refine,
             proposal_seed=args.proposal_seed, exclusions=args.exclude)
        status(run)
    elif args.mode == "retest":
        retest(args.source, run)
        status(run)
    elif args.mode == "status":
        status(run)
    else:
        if args.require_paper_build:
            if args.suite != 'buildarena':
                parser.error('--require-paper-build is specific to BuildArena.')
            os.environ["BUILDARENA_REQUIRE_PAPER_BUILD"] = "1"
        with scenes.automatic(args.auto_scenes):
            run_trials(run, args.suite, args.slots)


if __name__ == "__main__":
    main()
