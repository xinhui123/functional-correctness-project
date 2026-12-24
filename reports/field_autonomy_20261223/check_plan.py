"""Read-only check of the proposed six-setting budget and the existing field survey."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SURVEY = ROOT / "reports/overnight_20261222"
LEVELS = ROOT / "baseline/BesiegeField/environments/env_files"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def records(name):
    with (SURVEY / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def budget(plan, settings):
    require(plan["status"] == "proposal_only" and len(settings) == len(set(settings)) == 6,
            "Expected the six-setting planning snapshot")
    require(set(settings) == set(plan["family_adapters"]), "Unexpected task scope")
    require(plan["retire_on_first_verified_win"] and plan["primary_outcome"] == "native_scene_win",
            "Incompatible success or retirement rule")
    require(not any(plan[k] for k in ["live_source_edits", "provider_calls", "operator_calls"]),
            "External intervention enabled")
    waves = plan["waves"]
    require([w["id"] for w in waves] == ["A", "B", "C", "D", "E1", "E2", "audit"],
            "Unexpected wave order")
    width = plan["fresh_parents_per_group"] + plan["single_edit_children_per_group"]
    starts = {w["id"]: w["groups_per_setting"] * width for w in waves}
    require(width == 4 and sum(starts.values()) == plan["max_starts_per_setting"]
            and sum(starts.values()) * len(settings) == plan["max_starts_total"], "Budget mismatch")
    return starts


def audit():
    plan = read(HERE / "plan.json")
    settings = read(ROOT / plan["scope"])["settings"]
    starts = budget(plan, settings)
    menus = read(LEVELS / "level_menus.json")
    rows = [r for r in records("field.csv") if r["task"] in settings]
    checked = {r["receipt"]: r for r in records("recheck.csv") if r["verified"] == "True"}
    require(len(rows) == len({r["receipt"] for r in rows}), "Repeated receipt")
    result = {}
    for name in settings:
        subset = [r for r in rows if r["task"] == name]
        level = (LEVELS / (name + ".blv")).read_bytes()
        asset = hashlib.sha256(level).hexdigest()
        require(subset and all(r["asset"] == asset for r in subset), f"Level mismatch for {name}")
        ids = [o.attrib["ID"] for o in ET.fromstring(level).findall("./Objects/Object")
               if o.attrib["Prefab"] == "7014"]
        props = Counter()
        signals = defaultdict(list)
        wins = 0
        for row in subset:
            path = row["receipt"]
            receipt = read(ROOT / path)
            job = receipt["job"]
            capture = Path(job["capture_dir"])
            a = job["analysis"]
            samples = (capture / "samples.jsonl").read_bytes()
            require(receipt["status"] == "scored" and receipt["task"] == name
                    and checked[path]["trace"] == hashlib.sha256(samples).hexdigest()
                    and checked[path]["blueprint"] == job["prepared_sha256"] == row["blueprint"]
                    and read(capture / "analysis.json") == a, f"Evidence mismatch at {path}")
            wins += int(a["native_scene_win"])
            props.update({b["id"] for b in job["program"]})
            if name.startswith("fly/"):
                require(" O start 100" in a["control_log"], "Missing Fly key event")
                roots = [s for s in map(json.loads, samples.splitlines()) if s["kind"] == "part"
                         and s["index"] == 0 and s["alive"] and s["tick"] >= 100]
                require(roots[0]["tick"] == 100, "Missing Fly reference sample")
                signals["root_rise_from_tick_100_m"].append(max(r["y"] for r in roots) - roots[0]["y"])
            if name.startswith("fetch/"):
                require(len(ids) == 1, "Ambiguous payload")
                ball = [s for s in map(json.loads, samples.splitlines()) if s["kind"] == "entity"
                        and s["entity_id"] == ids[0] and s["alive"]]
                require(ball[0]["phase"] == "initial", "Missing initial payload sample")
                signals["payload_rise_from_start_m"].append(max(r["y"] for r in ball) - ball[0]["y"])
        result[name] = dict(trials=len(subset), wins=wins, score=next(iter(subset))["metric"],
                            allowed=menus[name]["block_limitations"], designs_using_type=dict(props),
                            peak_diagnostics={k: round(max(v), 7) for k, v in signals.items()})
    return dict(scope="Historical survey only. No live launch authorization.",
                settings=result, trials=len(rows), distinct_geometry_ids=len({r["geometry"] for r in rows}),
                wins=sum(t["wins"] for t in result.values()), proposed_per_setting_starts=starts,
                proposed_ceiling=plan["max_starts_total"])


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, ensure_ascii=True))
