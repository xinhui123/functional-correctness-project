"""Select among measured evidence bundles with a single bounded Jev request."""
import asyncio
import json
from pathlib import Path

import httpx

import experiment_api
from evaluate_one_shot_matrix import file_path, read, write
import phase_evidence as phase
import strategy_evidence as images


def native_images(revision, digest):
    capture = revision.get("capture_dir")
    if not capture:
        return []
    folder = Path(capture)
    result = []
    for line in file_path(folder / "images.jsonl").read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        name = Path(row["path"]).name
        path = folder / name
        if not file_path(path).is_file() or path.suffix.lower() != ".png":
            continue
        label = "during" if row["phase"].startswith("during_") else row["phase"]
        result.append(dict(path=str(path), phase=label, view=row["view"], source_time=row["t"],
                           revision=revision["index"], sha256=digest(path)))
    return result


def bounded_frames(records):
    selected = {}
    for frame in records:
        if frame and frame["path"] not in selected and len(selected) < phase.LIMIT:
            selected[frame["path"]] = frame
    return list(selected.values())


def bundles(diagnostics, available):
    def frame(label, *views):
        return next((item for view in views for item in available
                     if item["phase"] == label and item["view"] == view), None)

    before = frame("before", "isometric", "scene", "front")
    after = frame("after", "scene", "isometric", "front")
    during = [item for item in available if item["phase"] == "during"]
    options = dict(TEXT_ONLY=dict(frames=[], description="Use measured text evidence without images.", focus=None))
    if not available:
        return options
    overview = bounded_frames([before, frame("before", "top", "front"), after,
                               frame("after", "front", "isometric"), *available])
    options["OVERVIEW"] = dict(frames=overview, description="Inspect general build geometry and terminal state.", focus=None)

    def around(time):
        prior = sorted((item for item in during if item["source_time"] <= time),
                       key=lambda item: (time - item["source_time"], item["view"] != "scene"))
        later = sorted((item for item in during if item["source_time"] > time),
                       key=lambda item: (item["source_time"] - time, item["view"] != "scene"))
        return bounded_frames([before, *(prior[:1]), *(later[:1]), after, *prior, *later])

    if during and diagnostics["events"]:
        first = diagnostics["events"][0]
        options["FIRST_EVENT"] = dict(frames=around(first["time_s"]),
                                      description="Inspect frames nearest the first prioritized measured event.",
                                      focus=first)
        motion = next((event for event in diagnostics["events"] if event["event"] == "observed_motion"), None)
        if motion and motion != first:
            options["MOTION"] = dict(frames=around(motion["time_s"]),
                                     description="Inspect frames nearest the onset of observed motion.", focus=motion)
    prediction = diagnostics["prediction_check"] or {}
    if during and prediction.get("status") == "not_met":
        options["PREDICTION_CHECK"] = dict(frames=around(prediction["evidence_time_s"]),
                                           description="Inspect the discrepancy in the preceding repair's prediction.",
                                           focus=prediction)
    control = next(((name, window) for name, window in reversed(list(diagnostics["windows"].items()))
                    if name.startswith("after_") and window["reached"]), None)
    if during and control:
        phase_name, window = control
        options["CONTROL_PHASE"] = dict(frames=around(window["start_s"]),
                                         description="Inspect the latest observed control transition.",
                                         focus=dict(window=phase_name, time_s=window["start_s"],
                                                    observations=diagnostics.get("control_checkpoints", {}).get(phase_name, {})))
    for option in options.values():
        focus = option["focus"]
        if focus and ("time_s" in focus or "evidence_time_s" in focus):
            time = focus.get("time_s", focus.get("evidence_time_s"))
            option["frame_offsets_s"] = [round(item["source_time"] - time, 3) for item in option["frames"]]
    return options


def resolve_selection(directory, diagnostics, available, model, ask):
    directory = Path(directory)
    saved = directory / "jev_selection.json"
    options = bundles(diagnostics, available)
    choices = {key: dict(value, frames=[{k: v for k, v in f.items() if k != "path"} for f in value["frames"]])
               for key, value in options.items()}
    state = json.loads(json.dumps({**diagnostics, "bundles": choices}, allow_nan=False))
    packet = directory / "repair_evidence.json"
    fallback = "OVERVIEW" if "OVERVIEW" in options else "TEXT_ONLY"
    if file_path(saved).is_file():
        selection = read(saved)
        # Recompute to catch stale or replaced frames on resume.
        if selection["bundle"] not in options or read(packet) != state:
            raise ValueError("Saved evidence selection does not match the current evidence.")
        return selection, options[selection["bundle"]]
    write(packet, state)
    selection = dict(bundle=fallback, status="no_visual_evidence" if not available else "fallback")
    if available:
        # Give Jev representative views of the competing bundles at reduced detail.
        preferred = [options[name] for name in ("PREDICTION_CHECK", "FIRST_EVENT", "MOTION", "CONTROL_PHASE", "OVERVIEW")
                     if name in options]
        candidates = [f for option in preferred for f in option["frames"] if f["phase"] == "during"]
        candidates += [f for option in preferred for f in option["frames"]]
        unique = list({frame["path"]: frame for frame in candidates}.values())[:8]
        previews = [images.sheet(directory, f"jev_preview_{i // 4 + 1}", unique[i:i + 4])
                    for i in range(0, len(unique), 4)]
        payload = dict(model=model, state={**state, "preview_images": [images.image_part(p, "low") for p in previews]},
                       questions={"evidence_bundle": dict(type="choice",
                           instructions=("Select one existing evidence bundle for GPT to investigate the failed revision. "
                                         "Use the observed discrepancy and the timestamps. Images distant from an event "
                                         "may only show the aftermath. Choose UNSURE when evidence is ambiguous. "
                                         "This choice controls input evidence only."),
                           criteria={**{key: choice["description"] for key, choice in choices.items()},
                                     "UNSURE": "Use the controller's default overview."})})
        try:
            reply = ask(payload)
            answer = reply["answers"]["evidence_bundle"]
            choice = answer["choice"]
            if choice in options:
                selection.update(bundle=choice, status="jev_selected")
            elif choice == "UNSURE":
                selection.update(status="jev_unsure")
            else:
                selection.update(status="invalid_choice")
        except (httpx.HTTPError, OSError, RuntimeError, ValueError, KeyError, TypeError, AttributeError) as error:
            selection.update(error_type=type(error).__name__, status="decision_unavailable")
    write(saved, selection)
    return selection, options[selection["bundle"]]


def gpt_evidence(diagnostics, selection, bundle):
    """The selected excerpt is optional. Official results and claim checks stay visible."""
    return dict(revision=diagnostics["revision"], status=diagnostics["status"], bundle=selection["bundle"],
                selected_observation=bundle["focus"], first_observed_events=diagnostics["events"][:1],
                prediction_check=diagnostics["prediction_check"], frame_offsets_s=bundle.get("frame_offsets_s", []),
                connection_observations=diagnostics["connection_observations"])


def decision_http(payload, key):
    async def send():
        async with httpx.AsyncClient(follow_redirects=False, timeout=20) as client:
            response = await client.post(experiment_api.DECISIONS, json=payload,
                                         headers={"Authorization": "Bearer " + key})
            return response.status_code, response.text.replace(key, "[REDACTED]")

    async def bounded():
        return await asyncio.wait_for(send(), timeout=30)

    return asyncio.run(bounded())

