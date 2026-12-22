"""Run paired BuildArena searches, evolve on L1/L2, and evaluate each generation on L3."""
import argparse
from contextlib import ExitStack
from datetime import datetime
import json
from pathlib import Path
import random
import shutil
import statistics
import tempfile
from uuid import uuid4

import buildarena_adaptive as native
import benchmark_scenes as scenes
import buildarena_game_profile as profile
import buildarena_mcts as mcts
import buildarena_mcts_design as grammar
import buildarena_mcts_physics as physics
from besiege_machine_import import keep_desktop_awake


STORE = native.ROOT/"outputs"/"mcts"
DEFAULT_ROLLOUTS = 4
PROPOSALS_PER_SLOT = 12


def development_level(cycle):
    return "soft" if cycle % 2 else "medium"


def budget(cycles, rollouts):
    development = len(grammar.TASKS) * cycles * 2 * rollouts
    evaluation = len(grammar.TASKS) * cycles * len(mcts.ARMS) * rollouts
    seconds = 0
    for task in grammar.TASKS:
        for cycle in range(1, cycles+1):
            for level in [development_level(cycle)]*2 + ["hard"]*len(mcts.ARMS):
                duration = 17 if task == "support" else 10 if (task, level) == ("lift", "soft") else 30
                seconds += rollouts * duration
    return dict(development_launches=development, l3_launches=evaluation,
                total_launches=development+evaluation, simulated_seconds=seconds, api_usd=0)


def source_hashes():
    sources = [Path(m.__file__) for m in (mcts, grammar, physics, native, native.generation, profile)]
    sources += [Path(__file__), Path(physics.compiler.__file__), Path(native.original_physics.__file__),
                Path(native.generation.single.__file__), Path(profile.game.__file__),
                Path(native.console.__file__), Path(__file__).with_name("besiege_machine_import.py")]
    sources += [native.BASE/path for path in ("levels.yaml", "spatial/build.py", "spatial/components.py",
                "spatial/utils.py", "analyze/sim_common.py", "simulation/operations.py")]
    sources += [native.BASE/f"asset/support_{level}.blv" for level in grammar.LEVELS]
    sources += list((native.BASE/"blocks/configs").glob("*.yaml"))
    for task in grammar.TASKS:
        sources.extend([native.BASE/f"simulation/simulation_{task}.py", native.BASE/f"analyze/sim_{task}.py"])
    return {p.relative_to(native.ROOT).as_posix(): native.digest(p) for p in sources}


def plan(cycles, rollouts, seed):
    if cycles <= 0 or rollouts < 2:
        raise ValueError("Use at least one evolution cycle and two rollout slots per search.")
    run = STORE / ("l3_" + datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:4])
    run.mkdir(parents=True)
    shutil.copyfile(profile.LOCAL_CONFIG, run/profile.SAVED_PROFILE)
    manifest = dict(cycles=cycles, rollouts=rollouts, seed=seed, tasks=grammar.TASKS,
                    development=["soft", "medium"], test="hard", evaluation_arms=mcts.ARMS,
                    initial_rule=[], initial_weights=mcts.INITIAL, proposal_cap=rollouts*PROPOSALS_PER_SLOT,
                    native_transport_trials_per_candidate=1, component_library=False,
                    rule_selection="Paired development searches only; tie retains parent",
                    budget=budget(cycles, rollouts), sources=source_hashes(),
                    game_profile_sha256=native.digest(run/profile.SAVED_PROFILE))
    native.write(run/"campaign.json", manifest)
    return run


def verify(run):
    config = native.read(run/"campaign.json")
    if config["sources"] != source_hashes():
        raise ValueError("Experiment sources differ from the saved campaign. Compare versions before resuming.")
    if native.digest(run/profile.SAVED_PROFILE) != config["game_profile_sha256"]:
        raise ValueError("The saved game profile differs from the planned profile.")
    return config


def check(run):
    """Exercise the real builder, exporters, original preprocessing and buffered Lua, without a live launch."""
    config = verify(run)
    game_root, screen, _ = profile.read(run/profile.SAVED_PROFILE)
    data = game_root/"Besiege_Data"
    mods = ["Mods/BuildArenaObserver/BuildArenaObserver.dll", "Mods/LuaScripting/Main.dll"]
    missing = [name for name in mods if not (data/name).is_file()]
    if missing:
        raise FileNotFoundError("Missing game modules in saved profile: " + ", ".join(missing))
    checks = []
    with tempfile.TemporaryDirectory(prefix="offline_", dir=run) as tmp:
        base = Path(tmp)
        for task in grammar.TASKS:
            for level in grammar.LEVELS:
                space = grammar.TaskSpace(task, level)
                search = mcts.Search(space, "fixed_rule", mcts.seed_for("offline", task, level, config["seed"]))
                rejected = 0
                for i in range(20):
                    proposed = search.propose()
                    if proposed.design is not None:
                        rec = physics.prepare(base, base/f"{task[0]}{level[0]}{i}", space,
                                              proposed.design, config["seed"])
                        if rec["status"] == "prepared":
                            script = (Path(rec["directory"])/"instrumented.lua").read_text(encoding="utf-8")
                            if (f"MATRIX_BEGIN {rec['id']}" not in script or f"MATRIX_END {rec['id']}" not in script
                                    or not rec["tracked_ids"] or native.digest(rec["prepared_bsg"]) != rec["prepared_sha256"]):
                                raise RuntimeError("Incomplete prepared telemetry contract.")
                            checks.append(dict(task=task, level=level, parts=rec["parts"], rejects=rejected,
                                               horizon_seconds=rec["duration_seconds"], marker=rec["id"],
                                               bsg_bytes=Path(rec["prepared_bsg"]).stat().st_size))
                            print(f"OFFLINE {task}/{level}: {rec['parts']} parts, prepared", flush=True)
                            break
                    search.observe(proposed, 0., learn=False)
                    rejected += 1
                else:
                    raise RuntimeError(f"No native machine could be prepared for {task}/{level}.")
    result = dict(checked_at=native.now(), calibrated_screen=screen, game_root=str(game_root), native_builds=checks,
                  live_launches=0, scope="Native construction and telemetry preparation; live capture starts at Run.")
    native.write(run/"offline_check.json", result)
    return result


def run_search(space, arm, seed, rule, slots, evaluator, on_progress=None):
    search = mcts.Search(space, arm, seed, rule)
    seen, trace, outcomes = {}, [], []
    for number in range(1, slots * PROPOSALS_PER_SLOT + 1):
        proposal = search.propose()
        row = dict(proposal=number, key=proposal.key, tree_depth=proposal.depth)
        if proposal.design is None:
            row.update(status="dead_end")
            search.observe(proposal, 0., learn=False)
        elif proposal.key in seen:
            row.update(status="duplicate")
            search.observe(proposal, seen[proposal.key], learn=False)
        else:
            receipt = evaluator(number, len(outcomes)+1, proposal)
            state = receipt["status"]
            row.update(status=state)
            if state == "scored":
                result = receipt["result"]
                row.update(result=result, slot=len(outcomes)+1)
                outcomes.append(result)
                seen[proposal.key] = result["reward"]
                search.observe(proposal, result["reward"])
            elif state == "invalid":
                seen[proposal.key] = 0.
                search.observe(proposal, 0., learn=False)
            elif state == "unscored":
                row["slot"] = len(outcomes)+1
                outcomes.append(None)
            else:
                raise ValueError(f"Unexpected physics receipt {state}")
        trace.append(row)
        if on_progress:
            on_progress(row)
        if len(outcomes) == slots:
            break
    scored = [r for r in outcomes if r is not None]
    first = next((i for i, r in enumerate(outcomes, 1) if r and r["passed"]), None)
    best = max((row for row in trace if row["status"] == "scored"),
               key=lambda row: row["result"]["reward"], default=None)
    rewards = [r["reward"] for r in scored]
    return dict(arm=arm, rule=list(rule), seed=seed, slots=slots, launches=len(outcomes), scored=len(scored),
                complete=len(scored)==slots, first_pass=first, ever_passed=first is not None,
                best_proposal=best["proposal"] if best else None, best_reward=max(rewards, default=0.),
                best_parts=best["result"]["parts"] if best else None,
                mean_reward=statistics.mean(rewards) if rewards else 0.,
                pass_by_slot=[any(r and r["passed"] for r in outcomes[:i]) for i in range(1, len(outcomes)+1)],
                root_visits=search.root.visits, final_weights=search.weights, trace=trace)


def select(parent_rule, challenger_rule, parent, challenger):
    def merit(s):
        return sum(s["pass_by_slot"]), s["best_reward"], s["mean_reward"]
    if not parent["complete"] or not challenger["complete"]:
        return list(parent_rule), "incomplete development pair"
    if merit(challenger) > merit(parent):
        return list(challenger_rule), "challenger"
    return list(parent_rule), "parent"


def cycle_dir(run, task, cycle):
    return run/f"{task}{cycle:02}"


def run_cycle(run, config, task, cycle, incumbent, evaluate, show=True):
    directory = cycle_dir(run, task, cycle)
    directory.mkdir(exist_ok=True)
    challenger = mcts.mutate(incumbent, random.Random(mcts.seed_for(config["seed"], task, cycle, "mutation")))

    def search(arm, rule, level):
        sub = directory/arm
        path = sub/"search.json"
        seed = mcts.seed_for(config["seed"], task, cycle, level)
        if path.is_file():
            saved = native.read(path)
            if (saved["arm"], saved["rule"], saved["seed"], saved["slots"]) != (arm, list(rule), seed, config["rollouts"]):
                raise ValueError(f"Saved search differs from replay at {path}")
            return saved
        if show:
            print(f"{task} cycle {cycle}/{config['cycles']} | {level} | {arm} | rule={rule}", flush=True)
        space = grammar.TaskSpace(task, level)
        def trial(number, slot, proposal):
            if (run/"STOP").exists():
                raise InterruptedError("Stopped before next candidate.")
            return evaluate(run, sub/f"p{number:03}", space, proposal, mcts.seed_for(seed, "tracking", slot))
        def progress(row):
            if show and row["status"] in ("scored", "unscored"):
                result = row.get("result", {})
                print(f"  slot {row['slot']}/{config['rollouts']} {row['status']} "
                      f"pass={result.get('passed')} reward={result.get('reward')}", flush=True)
        result = run_search(space, arm, seed, rule, config["rollouts"], trial, progress)
        native.write(path, result)
        return result

    level = development_level(cycle)
    entrants = {"parent": incumbent, "challenger": challenger}
    order = ("challenger", "parent") if cycle % 2 == 0 else ("parent", "challenger")
    dev = {arm: search(arm, entrants[arm], level) for arm in order}
    winner, decision = select(incumbent, challenger, dev["parent"], dev["challenger"])
    # Freeze before any L3 feedback exists. Only the rule passes to the new independent search.
    selection = dict(task=task, generation=cycle, development_level=level, parent=incumbent,
                     challenger=challenger, decision=decision, selected_rule=winner)
    native.write(directory/"selection.json", selection)
    offset = (cycle-1) % len(mcts.ARMS)
    for arm in mcts.ARMS[offset:] + mcts.ARMS[:offset]:
        search(arm, winner if arm == "evolved_rule" else [], "hard")
    return winner


def status(run):
    cfg = native.read(run/"campaign.json")
    groups = {}
    total_launches = total_scored = finished_searches = 0
    for task in cfg["tasks"]:
        methods = {arm: [] for arm in mcts.ARMS}
        cycles_complete, promotions = 0, 0
        for cycle in range(1, cfg["cycles"]+1):
            base = cycle_dir(run, task, cycle)
            choice = base/"selection.json"
            if choice.is_file():
                promotions += native.read(choice)["decision"] == "challenger"
            closed = 0
            for arm in ("parent", "challenger", *mcts.ARMS):
                path = base/arm/"search.json"
                if not path.is_file():
                    for p in (base/arm).glob("p*/receipt.json"):
                        st = native.read(p)["status"]
                        total_launches += st in ("launched", "scored", "unscored")
                        total_scored += st == "scored"
                    continue
                s = native.read(path)
                total_launches += s["launches"]
                total_scored += s["scored"]
                finished_searches += 1
                closed += 1
                if arm in methods:
                    methods[arm].append(s)
            cycles_complete += closed == 2+len(mcts.ARMS)
        summaries = {}
        for arm, searches in methods.items():
            complete = [s for s in searches if s["complete"]]
            passing_parts = [r["result"]["parts"] for s in complete for r in s["trace"]
                             if r["status"] == "scored" and r["result"]["passed"]]
            summaries[arm] = dict(complete_searches=len(complete), incomplete_searches=len(searches)-len(complete),
                                  passes_by_budget=[sum(s["pass_by_slot"][i] for s in complete)
                                                    for i in range(cfg["rollouts"])],
                                  first_passing_slots=[s["first_pass"] for s in complete if s["ever_passed"]],
                                  mean_best_reward=statistics.mean(s["best_reward"] for s in complete) if complete else None,
                                  mean_parts_in_passing_designs=statistics.mean(passing_parts) if passing_parts else None,
                                  flagged_native_passes=sum(r["result"]["passed"] and r["result"]["flagged"]
                                      for s in searches for r in s["trace"] if r["status"] == "scored"))
            if task == "transport":
                summaries[arm]["searches_with_completed_route"] = sum(any(
                    r["status"] == "scored" and r["result"]["route"]["route_complete"] for r in s["trace"])
                    for s in complete)
        groups[task] = dict(cycles_finished=cycles_complete, rule_promotions=promotions, l3=summaries)
    complete = all(g["cycles_finished"] == cfg["cycles"] for g in groups.values())
    state = "finished" if complete and total_scored == cfg["budget"]["total_launches"] else (
        "finished_with_missing_trials" if complete else "in_progress" if finished_searches or total_launches else "planned")
    return dict(status=state, budget=cfg["budget"], launches=total_launches, scored=total_scored, tasks=groups)


def run_campaign(run, skip_missing=False):
    cfg = verify(run)
    (run/"physics_evaluation").mkdir(exist_ok=True)
    with native.console.exclusive_runner(run), scenes.automatic(), ExitStack() as stack:
        active_game = None
        def game():
            nonlocal active_game
            if active_game is None:
                stack.enter_context(profile.use(run/profile.SAVED_PROFILE))
                stack.enter_context(keep_desktop_awake())
                active_game = stack.enter_context(physics.PhysicsGame(run))
            return active_game
        def evaluate(*args):
            return physics.evaluate(*args, game, skip_missing=skip_missing)
        for task in cfg["tasks"]:
            rule = []
            for cycle in range(1, cfg["cycles"]+1):
                rule = run_cycle(run, cfg, task, cycle, rule, evaluate)
                native.write(run/"results.json", status(run))
    return status(run)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    new = cmds.add_parser("plan")
    new.add_argument("--cycles", type=int, default=10)
    new.add_argument("--rollouts", type=int, default=DEFAULT_ROLLOUTS)
    new.add_argument("--seed", type=int, default=20261210)
    for action in ("check", "run", "status"):
        sub = cmds.add_parser(action)
        sub.add_argument("--run-dir", type=Path, required=True)
        if action == "run":
            sub.add_argument("--skip-missing", action="store_true")
    args = parser.parse_args(argv)
    if args.action == "plan":
        run = plan(args.cycles, args.rollouts, args.seed)
        print(run)
        print(json.dumps(native.read(run/"campaign.json")["budget"], indent=2))
        return
    run = args.run_dir.resolve()
    if args.action == "check":
        check(run)
    elif args.action == "run":
        print(json.dumps(run_campaign(run, args.skip_missing), indent=2))
    else:
        print(json.dumps(status(run), indent=2))


if __name__ == "__main__":
    main()
