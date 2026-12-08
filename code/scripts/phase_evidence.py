"""Deterministic repair diagnostics shared by the two benchmark adapters."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from evaluate_one_shot_matrix import file_path

POLICY = "jev_evidence_v1"
JEV_MODEL = "typesafe/jev-1.14"
LIMIT = 4
PREDICTION_MARKER = "REPAIR_PREDICTION:"
REDUCERS = {"max": max, "min": min, "final": None}
COMPARISONS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b}
DEFAULT_METRICS = {
    "support": ("target.height", "score.hold_time_above_threshold"),
    "transport": ("target.horizontal_displacement", "score.max_transport_distance"),
    "lift": ("machine.tracked_peak_height", "score.max_height", "score.effective_propulsion_force"),
    "native_lift": ("target.height", "target.horizontal_displacement", "root.height"),
    "jump": ("root.height", "root.horizontal_displacement"),
    "cogplate": ("target.rotation_degrees", "target.angular_speed"),
}


def numeric(value):
    try:
        return type(value) in (float, int) and math.isfinite(value)
    except OverflowError:
        return False


def trace_pose(series, name, time, x, height, forward, origin, include_positions=False):
    if name not in origin:
        origin[name] = (x, forward)
    series[name + ".height"].append((time, height))
    series[name + ".horizontal_displacement"].append(
        (time, math.hypot(x - origin[name][0], forward - origin[name][1]))
    )
    if include_positions:
        series[name + ".x"].append((time, x))
        series[name + ".y"].append((time, forward))


def buildarena_trace(revision, program, include_positions=False):
    series, origin, machine_heights = defaultdict(list), {}, {}
    # The evaluator's exported positions use x, height, forward in the CSV.
    path = revision.get("csv_path")
    if path:
        known_ids = {"ID_1": "root", "ID_Ballast": "target"}
        tracked = ["ID_" + str(item) for item in revision.get("tracked_ids", [])]
        if "ID_Ballast" not in tracked and revision.get("category") == "transport":
            known_ids["ID_1"] = "target"  # Matches the original Transport scorer.
        if not tracked or not any(item in known_ids for item in tracked):
            known_ids.update({label: "tracked." + label for label in tracked[:4]})
        with file_path(path).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.reader(stream, skipinitialspace=True):
                if len(row) == 5 and row[1] in known_ids:
                    time, x, height, forward = map(float, (row[0], *row[2:]))
                    if all(map(numeric, (time, x, height, forward))):
                        trace_pose(series, known_ids[row[1]], time, x, height, forward, origin, include_positions)
                        if row[1] != "ID_Ballast":
                            machine_heights[time] = max(height, machine_heights.get(time, height))
    series["machine.tracked_peak_height"] = sorted(machine_heights.items())
    controls = [(str(item["key"]), float(item["time"])) for item in program.get("control_sequence", [])]
    return series, controls


def besiegefield_trace(revision, setting):
    series, origin = defaultdict(list), {}
    controls = [(str(item["key"]), item["tick"] / 100) for item in setting.get("controls", []) if item["down"]]
    capture = revision.get("capture_dir")
    if not capture:
        return series, controls
    targets = list(map(str, setting.get("target_ids", [])))
    target_names = {value: ("target" if len(targets) == 1 else "target." + value)
                    for value in targets}
    gear_index = next((i for i, block in enumerate(setting.get("base_program", []))
                       if str(block["id"]) == "51"), None)
    alive = defaultdict(dict)
    first_orientation = None
    with file_path(Path(capture) / "samples.jsonl").open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            time = row["tick"] / 100
            is_part = row["kind"] == "part"
            if is_part:
                alive[time][row["index"]] = bool(row["alive"])
                if not row["alive"]:
                    series[f'part.{row["index"]}.unavailable'].append((time, 1))
            if not row["alive"]:
                continue
            name = ("root" if row["index"] == 0 else None) if is_part else target_names.get(str(row["entity_id"]))
            if name:
                trace_pose(series, name, time, row["x"], row["y"], row["z"], origin)
            if is_part and gear_index is not None and row["index"] == gear_index:
                quaternion = [row[key] for key in ("qx", "qy", "qz", "qw")]
                if first_orientation is None:
                    first_orientation = quaternion
                cosine = abs(sum(a * b for a, b in zip(quaternion, first_orientation)))
                series["target.rotation_degrees"].append((time, math.degrees(2 * math.acos(min(1., cosine)))))
                series["target.angular_speed"].append((time, row["angular_speed"]))
    series["machine.alive_parts"] = [(time, sum(parts.values())) for time, parts in sorted(alive.items())]
    return series, controls


def check_prediction(spec, series, windows):
    if not spec or spec.get("status") != "pending":
        return spec
    metric, window, reducer = (spec[field] for field in ("metric", "window", "reducer"))
    result = dict(spec)
    if window not in windows or not windows[window]["reached"] or metric not in series:
        return dict(result, status="unobservable")
    bounds = windows[window]
    points = [point for point in series[metric]
              if bounds["start_s"] <= point[0] <= bounds["end_s"]
              and (not bounds.get("end_exclusive") or point[0] < bounds["end_s"])]
    if not points:
        return dict(result, status="unobservable")
    measured = points[-1] if reducer == "final" else REDUCERS[reducer](points, key=lambda point: point[1])
    compare = COMPARISONS[spec["operator"]]
    met = compare(measured[1], spec["value"])
    if not met and (reducer, spec["operator"]) in {("max", "<="), ("min", ">=")}:
        observed = next(point for point in points if not compare(point[1], spec["value"]))
    else:
        observed = measured
    return dict(result, status="met" if met else "not_met", measured=round(measured[1], 6),
                evidence_time_s=round(observed[0], 4), samples=len(points))


def describe(revision, task, series, controls):
    score = revision.get("analysis", {})
    terminal = score.get("simulated_seconds", revision.get("duration_seconds"))
    if not numeric(terminal):
        terminal = max((points[-1][0] for points in series.values() if points), default=0.)
    series = {name: sorted(dict(points).items()) for name, points in series.items() if points}
    for name, value in score.items():
        if numeric(value):
            series["score." + name] = [(terminal, value)]
    windows = {"whole": {"start_s": 0, "end_s": terminal, "reached": revision["status"] == "evaluated"}}
    for name, time in controls:
        # The first start per key is a stable reference, independent of subsequent pulses.
        key = name.lower()
        reached = time <= terminal and (not score.get("control_log") or f" {name} start " in score["control_log"])
        windows.setdefault("before_" + key, dict(start_s=0, end_s=time, reached=reached, end_exclusive=True))
        windows.setdefault("after_" + key, dict(start_s=time, end_s=terminal, reached=reached))
    events = []
    threshold = score.get("hyperparameters", {}).get("HEIGHT_THRESHOLD")
    if "ballast_max_weight_at_threshold" in score and numeric(threshold):
        points = series.get("target.height", [])
        crossing = next(((a, b) for a, b in zip(points, points[1:]) if a[1] >= threshold > b[1]), None)
        if crossing:
            above, below = crossing
            events.append(dict(event="ballast_below_threshold", time_s=below[0], threshold=threshold,
                               last_above=list(above), first_below=list(below)))
    for metric in ("target.horizontal_displacement", "target.rotation_degrees", "root.height", "target.height", "machine.tracked_peak_height"):
        points = series.get(metric, [])
        if len(points) > 1:
            observed = next((point for point in points if abs(point[1] - points[0][1]) >=
                             (5. if metric.endswith("degrees") else 0.5)), None)
            if observed:
                events.append(dict(event="observed_motion", metric=metric, time_s=observed[0],
                                   initial=round(points[0][1], 4), observed=round(observed[1], 4)))
    if numeric(score.get("initial_parts")) and numeric(score.get("parts_alive_at_end")):
        lost = next((point for point in series.get("machine.alive_parts", [])
                     if point[1] < score["initial_parts"]), None)
        if lost:
            ids = [int(metric.split(".")[1]) for metric, points in series.items()
                   if metric.startswith("part.") and points[0][0] == lost[0]]
            events.append(dict(event="part_no_longer_reported_alive", time_s=lost[0],
                               alive_parts=lost[1], block_indices=sorted(ids)))
    prediction = check_prediction(revision.get("physics_prediction"), series, windows)
    metrics = {}
    for metric, points in series.items():
        if not metric.startswith(("tracked.", "part.")):
            metrics[metric] = dict(initial=round(points[0][1], 4), max=round(max(v for _, v in points), 4),
                                   final=round(points[-1][1], 4))
    checkpoints = {}
    for name, window in windows.items():
        if not name.startswith("after_"):
            continue
        time = window["start_s"]
        observed = {}
        for metric in ("target.height", "target.horizontal_displacement", "target.rotation_degrees", "root.height"):
            points = series.get(metric, [])
            before = next((p for p in reversed(points) if p[0] < time), None)
            after = next((p for p in points if p[0] >= time), None) if window["reached"] else None
            if before or after:
                observed[metric] = {"last_before": list(before) if before else None,
                                    "first_after": list(after) if after else None}
        checkpoints[name] = observed
    priority = sorted(events, key=lambda item: (item["event"] == "observed_motion", item["time_s"]))
    return dict(task=task, revision=revision["index"], status=revision["status"],
                passed=score.get("pass", score.get("success")),
                construction_error=(revision.get("construction_error") or revision.get("error") or "")[-1200:],
                terminal_time_s=terminal if "analysis" in revision else None, windows=windows,
                events=priority, metrics=metrics, control_checkpoints=checkpoints, prediction_check=prediction,
                sample_counts={name: len(series[name]) for name in metrics if not name.startswith("score.")},
                connection_observations="unavailable")


def prediction_schema(diagnostics, task):
    current = diagnostics["metrics"]
    metrics = list(current) or list(DEFAULT_METRICS.get(task, ()))
    return {"metrics": metrics, "windows": list(diagnostics["windows"])}


def prediction_prompt(diagnostics):
    tracked = [name for name in diagnostics["metrics"] if not name.startswith("score.")]
    score_metrics = [name for name in diagnostics["metrics"] if name.startswith("score.")]
    if not tracked and not score_metrics:
        return ""
    return (
        "\nAfter the complete design, add one final line beginning REPAIR_PREDICTION: then a JSON object "
        "with fields metric, window, reducer, operator, value. Choose one specific numeric effect of your repair. "
        f"Trace metric choices: {json.dumps(tracked)}. Score metric choices: {json.dumps(score_metrics)} "
        f"(use whole window for scores). Windows: {json.dumps(list(diagnostics['windows']))}. "
        "Reducers: min, max, final. Operators: <=, >=. Value must be a finite number. "
        "The extra prediction line is a diagnostic addition to the normal design-output format. The scorer determines success."
    )


def split_prediction(text, diagnostics):
    lines = text.rstrip().splitlines()
    if not lines or not lines[-1].strip().startswith(PREDICTION_MARKER):
        return text, {"status": "missing"}
    content = "\n".join(lines[:-1])
    try:
        spec = json.loads(lines[-1].strip()[len(PREDICTION_MARKER):])
        if (set(spec) != {"metric", "window", "reducer", "operator", "value"}
                or spec["metric"] not in diagnostics["metrics"] or spec["window"] not in diagnostics["windows"]
                or spec["reducer"] not in REDUCERS or spec["operator"] not in COMPARISONS
                or not numeric(spec["value"]) or (spec["metric"].startswith("score.") and spec["window"] != "whole")):
            return content, {"status": "invalid"}
    except (TypeError, ValueError, KeyError):
        return content, {"status": "invalid"}
    return content, dict(spec, status="pending")

