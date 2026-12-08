"""Select individual repair screenshots from event and camera metadata."""

from collections import defaultdict
from itertools import zip_longest
from pathlib import Path

import httpx

from evaluate_one_shot_matrix import file_path, read, write
from phase_evidence import LIMIT, numeric


POLICY = "jev_frames_v1"
RICH_POLICY = "jev_frames_v2"
FRAME_POLICIES = (POLICY, RICH_POLICY)
# Before, after, and up to two during checkpoints with two angles each.
MAX_CANDIDATES = 8


def candidate_frames(event, available):
    by_phase = defaultdict(list)
    for frame in available:
        by_phase[frame["phase"]].append(frame)
    by_time = defaultdict(list)
    for frame in by_phase["during"]:
        if frame.get("source_time") is not None:
            by_time[frame["source_time"]].append(frame)

    overview = [by_phase["before"], by_phase["after"]]
    if event:
        time = event["time_s"]
        earlier = max((tick for tick in by_time if tick <= time), default=None)
        later = min((tick for tick in by_time if tick > time), default=None)
        checkpoints = sorted((tick for tick in (earlier, later) if tick is not None),
                             key=lambda tick: abs(tick - time))
        groups = [by_time[tick] for tick in checkpoints] + overview
    else:
        checkpoints = sorted(by_time)
        groups = overview + [by_time[tick] for tick in dict.fromkeys(checkpoints[:1] + checkpoints[-1:])]

    motion = (event or {}).get("metric", "")
    if motion.endswith("horizontal_displacement"):
        views = ("top", "front", "right", "isometric")
    elif motion.endswith(".height") or (event or {}).get("event") == "ballast_below_threshold":
        views = ("front", "right", "isometric", "top")
    else:
        views = ("isometric", "front", "right", "top")
    order = {view: rank for rank, view in enumerate(views)}
    # One view per checkpoint first, followed by alternative angles.
    angles = [sorted(group, key=lambda frame: order.get(frame["view"], len(order)))[:2] for group in groups]
    unique = {}
    for row in zip_longest(*angles):
        for frame in row:
            if frame:
                unique.setdefault(frame["path"], frame)
    return {f"frame_{number:02d}": frame for number, frame in enumerate(unique.values(), 1)}


def run_context(revision, diagnostics, series, program, available):
    score = revision.get("analysis", {})
    outcome = dict(passed=diagnostics["passed"], simulation_duration_s=diagnostics["terminal_time_s"])
    for key in ("tracking_target", "max_transport_distance", "final_position", "max_progress_ratio", "wheel_count",
                "hold_time_above_threshold", "ballast_max_weight_at_threshold", "max_height",
                "effective_propulsion_force"):
        if key in score:
            outcome[key] = score[key]
    threshold = score.get("hyperparameters", {}).get("DISTANCE_THRESHOLD")
    if numeric(threshold) and "max_transport_distance" in score:
        outcome["distance_pass_rule"] = dict(operator=">", threshold=threshold)

    controls = [dict(key=item["key"], start_s=item["time"],
                     end_s=round(item["time"] + item["hold_for"], 6),
                     intended_action=item.get("motion_action"),
                     bindings=[{"block_id": binding["block_id"], "action": binding["action"]}
                               for binding in program.get("control_config", [])
                               if binding["key"] == item["key"]])
                for item in program.get("control_sequence", [])]
    inventory = {}
    for phase in ("before", "during", "after"):
        frames = [frame for frame in available if frame["phase"] == phase]
        inventory[phase] = dict(count=len(frames), times_s=sorted({frame["source_time"] for frame in frames
                                                                   if frame.get("source_time") is not None}),
                                views=sorted({frame["view"] for frame in frames}))
    columns = {
        "root_height": "root.height",
        "target_height": "target.height",
        "target_x": "target.x",
        "target_y": "target.y",
        "target_horizontal_displacement": "target.horizontal_displacement",
    }
    points = {name: dict(series.get(metric, [])) for name, metric in columns.items()}
    times = sorted({t for stream in points.values() for t in stream})
    sample_times = set(times[:1] + times[-1:])
    sample_times.update(event["time_s"] for event in diagnostics["events"])
    for checkpoint in diagnostics["control_checkpoints"].values():
        for observations in checkpoint.values():
            sample_times.update(point[0] for point in observations.values() if point is not None)
    if times:
        sample_times.update(min(times, key=lambda t: abs(t - captured)) for captured in inventory["during"]["times_s"])
    rows = [[t, *(stream.get(t) for stream in points.values())] for t in sorted(sample_times)]
    return dict(
        source_revision=revision["index"],
        outcome=outcome,
        motion_trace=dict(events=diagnostics["events"], tracked_ids=revision.get("tracked_ids", []),
                          sample_counts=diagnostics["sample_counts"], sample_columns=["time_s", *columns],
                          selected_samples=rows, connection_observations=diagnostics["connection_observations"]),
        scheduled_controls=controls,
        capture_inventory=inventory,
        selection_instruction="Use the official outcome, measured motion and scheduled controls to select distinct "
                              "views from the listed frames. Use phase and camera metadata to judge each candidate.",
    )


def request_payload(diagnostics, candidates, model, context=None):
    event = next(iter(diagnostics["events"]), None)
    focus = "the measured event" if event else "the failed test"
    metadata = {}
    questions = {}
    for frame_id, frame in candidates.items():
        time = frame.get("source_time")
        metadata[frame_id] = dict(file=Path(frame["path"]).name, phase=frame["phase"],
                                  time_s=time, view=frame["view"])
        if event and time is not None:
            metadata[frame_id]["seconds_from_event"] = round(time - event["time_s"], 4)
        instructions = (
            f"Should GPT receive {frame_id} to investigate the failed test? "
            "Use its phase, simulated time and camera angle in relation to the recorded outcome and controls."
            if context is not None else
            f"Should GPT receive {frame_id} to investigate {focus}? "
            "Use its simulated time, camera angle and role. A late frame shows aftermath."
        )
        questions[frame_id] = dict(
            type="choice",
            instructions=instructions,
            criteria=dict(INCLUDE="The frame provides useful context.",
                          SKIP="The frame adds little, is redundant, or is too late."),
        )
    state = dict(task=diagnostics["task"], event=event, frames=metadata)
    if context is None:
        state["max_selected_frames"] = LIMIT
    else:
        state.update(context)
    return dict(model=model, state=state, questions=questions)


def select(directory, diagnostics, available, model, ask, context=None):
    event = next(iter(diagnostics["events"]), None)
    candidates = candidate_frames(event, available)
    payload = request_payload(diagnostics, candidates, model, context)
    packet = directory / "frame_candidates.json"
    saved = directory / "jev_selection.json"
    audit = dict(request=payload, candidate_sha256={key: frame["sha256"] for key, frame in candidates.items()})
    if file_path(saved).is_file():
        if read(packet) != audit:
            raise ValueError("Saved Jev frame selection belongs to different evidence.")
        decision = read(saved)
    else:
        write(packet, audit)
        decision = dict(status="no_frames", selected_ids=[])
        if candidates:
            try:
                answers = ask(payload)["answers"]
                choices = {key: answers[key]["choice"] for key in candidates}
                if any(choice not in ("INCLUDE", "SKIP") for choice in choices.values()):
                    raise ValueError("Invalid Jev screenshot choice.")
                requested = [key for key, choice in choices.items() if choice == "INCLUDE"]
                decision = dict(status="jev_selected", choices=choices,
                                selected_ids=requested if context is not None else requested[:LIMIT])
                if context is not None:
                    confidences = {key: answers[key].get("confidence") for key in candidates}
                    decision["confidence_by_frame"] = {
                        key: value if numeric(value) and 0 <= value <= 1 else None
                        for key, value in confidences.items()
                    }
            except InterruptedError:
                raise
            except (httpx.HTTPError, OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
                decision = dict(status="fallback", error_type=type(error).__name__,
                                selected_ids=list(candidates)[:LIMIT])
        write(saved, decision)
    frames = [candidates[key] for key in decision["selected_ids"]]
    phase_order = {"before": 0, "during": 1, "after": 2}
    frames.sort(key=lambda frame: (phase_order[frame["phase"]], frame.get("source_time") or 0))
    return decision, frames
