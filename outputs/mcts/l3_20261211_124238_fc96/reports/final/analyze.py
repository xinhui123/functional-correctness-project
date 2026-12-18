"""Reproduce the completed campaign's tables and winning-tree data from its saved evidence."""
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import statistics
import sys

OUT = Path(__file__).resolve().parent
RUN = OUT.parent.parent
ROOT = RUN.parents[2]
sys.path.insert(0, str(ROOT / "code/scripts"))
import buildarena_mcts_campaign as campaign
from buildarena_mcts import Search, design_key, objective, transport_route
from buildarena_mcts_design import TaskSpace

read = campaign.native.read
digest = campaign.native.digest
EXAMPLE = "transport04/evolved_rule"


def cargo_positions(rows, target):
    return sorted((float(row[0]), float(row[2]), float(row[4]))
                  for row in rows if len(row) == 5 and row[1] == target)


def audit_receipt(path, row, task, level):
    receipt = read(path)
    assert (receipt["status"], receipt["design_key"]) == (row["status"], row["key"])
    if row["status"] != "scored":
        return None
    job, result = receipt["job"], receipt["result"]
    assert (job["category"], job["level"]) == (task, level)
    assert result == row["result"]
    raw = Path(job["directory"]) / "raw_telemetry.txt"
    assert digest(raw) == job["raw_sha256"] and digest(job["csv_path"]) == job["csv_sha256"]
    rows, coverage = campaign.native.original_physics.validate_and_extract(raw.read_text(encoding="utf-8"), job)
    assert coverage == job["telemetry"]
    analysis = read(Path(job["directory"]) / "analysis.json")
    assert analysis == job["analysis"]
    with Path(job["csv_path"]).open(encoding="utf-8", newline="") as stream:
        assert rows == list(csv.reader(stream))
    route = None
    if task == "transport":
        target = analysis["tracking_target"]
        if level != "soft":
            assert target == "ID_Ballast"
        positions = cargo_positions(rows, target)
        radial = max(math.hypot(x, y) for _, x, y in positions)
        assert math.isclose(radial, analysis["max_transport_distance"], abs_tol=1e-8)
        passed = radial > 10 and analysis["initial_max_height"] < 20
        if level == "soft":
            passed = passed and analysis["wheel_count"] >= 4
        assert passed == analysis["pass"]
        route = transport_route(rows, target, level)
    assert result == objective(task, level, analysis, job["parts"], TaskSpace(task, level).limit + 1, route)
    return dict(task=task, level=level, key=row["key"], slot=row["slot"], depth=row["tree_depth"],
                id=job["id"], path=path.relative_to(RUN).as_posix(), analysis=analysis, result=result,
                rows=coverage["rows"], raw_sha256=job["raw_sha256"])


def summarize(trials):
    return dict(scored=len(trials), passed=sum(t["result"]["passed"] for t in trials),
                flagged_passes=sum(t["result"]["passed"] and t["result"]["flagged"] for t in trials),
                unique_designs=len({t["key"] for t in trials}),
                average_parts=statistics.mean(t["result"]["parts"] for t in trials),
                mean_trial_reward=statistics.mean(t["result"]["reward"] for t in trials))


def replay_example():
    directory = RUN / EXAMPLE
    saved = read(directory / "search.json")
    engine = Search(TaskSpace("transport", "hard"), saved["arm"], saved["seed"], saved["rule"])
    snapshots = []
    for row in saved["trace"]:
        proposal = engine.propose()
        assert (proposal.key, proposal.depth) == (row["key"], row["tree_depth"])
        assert row["status"] == "scored"
        receipt = read(directory / f"p{row['proposal']:03}" / "receipt.json")
        job = receipt["job"]
        design = read(Path(job["directory"]) / "design.json")
        assert proposal.design == design and design_key(design) == receipt["design_key"]
        prefix = [next(action for action, child in parent.children.items() if child is visited)
                  for parent, visited in zip(proposal.path, proposal.path[1:])]
        nodes = design["nodes"]
        for index, action in enumerate(prefix, start=1):
            assert (action.kind, action.parent + 1, action.face) == (
                nodes[index]["block"], nodes[index]["parent"], nodes[index]["face"])
        with Path(job["csv_path"]).open(newline="", encoding="utf-8") as stream:
            trajectory = cargo_positions(csv.reader(stream), job["analysis"]["tracking_target"])
        distance, when = min((math.hypot(x-10, y-10), t) for t, x, y in trajectory)
        picture = Path(receipt["native_raw"]).parent / "before_isometric.png"
        before = read(picture.with_name("before.json"))
        assert before["machine"] == job["machine_name"] and before["simulating"].lower() == "false"
        snapshots.append(dict(slot=row["slot"], depth=proposal.depth, id=job["id"], nodes=nodes,
            control=design["control_sequence"], design_key=proposal.key, result=receipt["result"],
            native_distance=job["analysis"]["max_transport_distance"], closest_to_goal=distance,
            closest_time=when, endpoint=trajectory[-1], points=trajectory,
            screenshot=str(picture), receipt=(directory / f"p{row['proposal']:03}/receipt.json").relative_to(RUN).as_posix()))
        engine.observe(proposal, receipt["result"]["reward"])
    assert list(engine.weights) == saved["final_weights"] and engine.root.visits == saved["root_visits"]
    assert snapshots[0]["nodes"][:2] == snapshots[1]["nodes"][:2]
    return dict(search=EXAMPLE, rule=saved["rule"], seed=saved["seed"], candidates=snapshots)


def main():
    cfg = campaign.verify(RUN)
    status = campaign.status(RUN)
    assert status == read(RUN / "results.json")
    tasks, arms = cfg["tasks"], cfg["evaluation_arms"]
    trials, missing, seen_receipts = [], [], set()
    searches, selection, attempts = {}, defaultdict(list), defaultdict(Counter)
    for task in tasks:
        for cycle in range(1, cfg["cycles"] + 1):
            cycle_dir = campaign.cycle_dir(RUN, task, cycle)
            selection[task].append(read(cycle_dir / "selection.json"))
            for arm in ["parent", "challenger", *arms]:
                level = campaign.development_level(cycle) if arm in ("parent", "challenger") else "hard"
                search_dir = cycle_dir / arm
                saved = read(search_dir / "search.json")
                searches[task, cycle, arm] = saved
                measured = []
                for row in saved["trace"]:
                    state = row["status"]
                    attempts[task, level][state] += 1
                    if state in ("dead_end", "duplicate"):
                        continue
                    path = search_dir / f"p{row['proposal']:03}/receipt.json"
                    seen_receipts.add(path)
                    t = audit_receipt(path, row, task, level)
                    if t:
                        t.update(cycle=cycle, arm=arm)
                        trials.append(t)
                        measured.append(t)
                    elif state == "unscored":
                        missing.append(path.relative_to(RUN).as_posix())
                assert saved["scored"] == len(measured)
                assert saved["pass_by_slot"] == [any(t["result"]["passed"] and t["slot"] <= s for t in measured)
                                                  for s in range(1, cfg["rollouts"] + 1)]
        print(f"Checked {task} receipts and native telemetry.", flush=True)
    assert seen_receipts == set(RUN.glob("*/*/p*/receipt.json"))
    assert len(trials) == status["scored"] and len(trials) + len(missing) == status["launches"]
    l3 = [t for t in trials if t["level"] == "hard"]
    by_setting = {}
    for task in tasks:
        for level in ["soft", "medium", "hard"]:
            group = [t for t in trials if (t["task"], t["level"]) == (task, level)]
            by_setting[f"{task}/{level}"] = {**summarize(group), "proposals": dict(attempts[task, level])}
    by_arm = {}
    for arm in arms:
        group = [t for t in l3 if t["arm"] == arm]
        subrows = {}
        for task in tasks:
            sets = [searches[task, cycle, arm] for cycle in range(1, cfg["cycles"] + 1)]
            subrows[task] = dict(**summarize([t for t in group if t["task"] == task]),
                searches=len(sets), with_pass_by_slot=[sum(s["pass_by_slot"][i] for s in sets) for i in range(cfg["rollouts"])],
                mean_best_reward=statistics.mean(s["best_reward"] for s in sets))
        by_arm[arm] = dict(**summarize(group), tasks=subrows)
    trial_by_slot = {(t["task"], t["cycle"], t["arm"], t["slot"]): t for t in l3}
    pairwise = {}
    for task in tasks:
        values = Counter()
        for cycle in range(1, cfg["cycles"] + 1):
            fixed = searches[task, cycle, "fixed_rule"]
            evolved = searches[task, cycle, "evolved_rule"]
            delta = evolved["best_reward"] - fixed["best_reward"]
            values["higher" if delta > 1e-10 else "lower" if delta < -1e-10 else "tied"] += 1
            values["same_by_budget_outcome"] += evolved["ever_passed"] == fixed["ever_passed"]
            for slot in range(1, cfg["rollouts"] + 1):
                left = trial_by_slot[task,cycle,"evolved_rule",slot]
                right = trial_by_slot[task,cycle,"fixed_rule",slot]
                values[f"same_design_slot_{slot}"] += left["key"] == right["key"]
        pairwise[task] = dict(values)
    transport = [t for t in l3 if t["task"] == "transport"]
    winners = [t for t in l3 if t["result"]["passed"]]
    lift = [t for t in l3 if t["task"] == "lift"]
    support = [t for t in l3 if t["task"] == "support"]
    controls = [t for t in trials if t["level"] != "hard"]
    results = dict(campaign=RUN.name, pinned_sources=len(cfg["sources"]), cycles=cfg["cycles"], slots=cfg["rollouts"],
        charged=status["launches"], scored=len(trials), missing=missing, rows_verified=sum(t["rows"] for t in trials),
        searches=len(searches), total=summarize(trials), development=summarize(controls), l3=summarize(l3),
        count_winning_designs=len({t["key"] for t in winners}), settings=by_setting, arms=by_arm,
        selections={task:dict(Counter(s["decision"] for s in values)) for task,values in selection.items()},
        paired_evolved_vs_fixed=pairwise,
        transport=dict(l3_ballast_arrivals=sum(t["result"]["route"]["arrived_at"] is not None for t in transport),
            l3_completed_routes=sum(t["result"]["route"]["route_complete"] for t in transport),
            passed_one_piece=sum(t["analysis"]["one_piece"] for t in winners),
            maximum_radial_distance=max(t["analysis"]["max_transport_distance"] for t in transport)),
        support_max_hold=max(t["analysis"]["hold_time_above_threshold"] for t in support),
        lift_max_height=max(t["analysis"]["max_height"] for t in lift),
        lift_max_rise=max(t["analysis"]["elevation_change"] for t in lift),
        winning_trials=[dict(path=t["path"], key=t["key"], slot=t["slot"], depth=t["depth"], id=t["id"],
                        parts=t["result"]["parts"], distance=t["analysis"]["max_transport_distance"]) for t in winners],
        reused_scores=read(RUN / "reports/budget_change.json")["prior_measurements_used"])
    native_write = campaign.native.write
    native_write(OUT / "metrics.json", results)
    native_write(OUT / "winning-search.json", replay_example())
    print(json.dumps({k:results[k] for k in ("l3","development","paired_evolved_vs_fixed","transport","support_max_hold","lift_max_height","lift_max_rise","selections","rows_verified")},indent=2),flush=True)


if __name__ == "__main__":
    main()
