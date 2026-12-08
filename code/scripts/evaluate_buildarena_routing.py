"""Compare two OpenRouter Decisions models on archived initial BuildArena designs."""
import argparse
import base64
from collections import Counter
from contextlib import contextmanager
import csv
import io
import json
import math
import os
from pathlib import Path
import sys

import buildarena_routing_archive as archive
import experiment_api


ROOT = experiment_api.ROOT
MODELS = {
    "jev": ("typesafe/jev-1.14", 0.042),
    "gemini": ("google/gemini-decision-1", 0.10),
}
OUTPUT = ROOT / "outputs" / "buildarena_routing_eval"
SCHEMA = "buildarena-initial-routing-v1"
MAX_TEXT_BYTES = 224_000
CAMERA_TILE_HEIGHT = 157
CAMERA_BACKGROUND = "#101318"
PADDED_REQUEST = "request_padded.json"
RUN_BLOCKING_HTTP_STATUSES = {401, 402, 429}
QUESTIONS = {
    archive.NEEDED: dict(
        type="choice",
        instructions=("Predict whether this machine would fail the stated official BuildArena pass rule "
                      "on its first Besiege test. Use the structure and fixed task description in the state."),
        criteria=dict(YES="The initial simulation would fail, so repair is needed.",
                      NO="The initial simulation would pass."),
    ),
    archive.CHALLENGING: dict(
        type="choice",
        instructions=("Forecast whether this failed initial design would still lack an official pass "
                      "after three attempts to repair it. Use the initial structure and its observed physics evidence. "
                      "A repair attempt may return an unbuildable or unusable edit."),
        criteria=dict(YES="The design would remain unsuccessful after all three repair attempts.",
                      NO="A repair would produce an official pass within three attempts."),
    ),
}
PASS_RULES = {
    ("lift", "soft"): "Effective propulsion force (total thrust divided by machine mass) must exceed 1.0.",
    ("lift", "medium"): "Maximum height must exceed 30 and elevation change must exceed 5.",
    ("lift", "hard"): "Maximum height must exceed 30 and elevation change must exceed 5.",
    ("support", None): "Cargo must accumulate at least 2 seconds at height 4 or higher and start at height 20 or below.",
    ("transport", "soft"): "Target displacement must exceed 10, initial height must be below 20, and at least four wheels are required.",
    ("transport", None): "Cargo displacement must exceed 10 and initial height must be below 20.",
}


def task_catalog():
    import yaml

    baseline = ROOT / "baseline" / "BuildArena"
    levels = yaml.safe_load_all((baseline / "levels.yaml").read_text(encoding="utf-8"))
    tasks = {(item["category"], item["level"]): item["task"] for item in levels if item}
    blocks = {}
    for path in sorted((baseline / "blocks" / "configs").glob("*.yaml")):
        block = yaml.safe_load(path.read_text(encoding="utf-8"))
        blocks[str(block["id"])] = block["name"]
    return tasks, blocks


def contact_sheet(paths):
    """Retain each saved in-game camera view in a labelled JPEG sheet."""
    from PIL import Image, ImageDraw, ImageOps

    width, height, columns = 240, CAMERA_TILE_HEIGHT, 6
    rows = max(2, math.ceil(len(paths) / columns))
    canvas = Image.new("RGB", (width * min(columns, len(paths)), height * rows), CAMERA_BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    for index, path in enumerate(paths):
        x, y = index % columns * width, index // columns * height
        with Image.open(path) as original:
            tile = ImageOps.contain(original.convert("RGB"), (width - 4, height - 20))
        canvas.paste(tile, (x + (width - tile.width) // 2, y))
        draw.text((x + 4, y + height - 17), path.stem.replace("_", " "), fill="white")
    image = io.BytesIO()
    canvas.save(image, format="JPEG", quality=82)
    url = "data:image/jpeg;base64," + base64.b64encode(image.getvalue()).decode("ascii")
    return dict(type="image_url", image_url=dict(url=url))


def request_for(case, catalog):
    observed = case.observation
    tasks, blocks = catalog
    setting = observed.task, observed.level
    rules = PASS_RULES.get(setting) or PASS_RULES[observed.task, None]
    context = dict(task=observed.task, level=observed.level, task_description=tasks[setting],
                   official_pass_rule=rules, structure_format=observed.structure_format, block_type_ids=blocks)
    structure = observed.structure
    if not isinstance(structure, str):
        structure = archive.json_text(structure)
    sections = ["BuildArena initial design", archive.json_text(context), "Initial machine structure", structure]
    images = []
    if case.question == archive.CHALLENGING:
        paths = observed.evidence_files
        evidence = dict(observed.physics)
        for label in ("controls", "block_ids", "diagnostics"):
            if paths[label]:
                evidence[label] = archive.read(paths[label])
        trace = paths["trace"]
        sections.extend([
            "Besiege evidence from the initial simulation",
            archive.json_text(evidence),
            "Initial telemetry in Unity coordinates (Y is up). CSV rows give time, stream ID, "
            "and either x, y, z or one scalar. Raw logger traces retain their original format.",
            trace.read_text(encoding="utf-8-sig"),
        ])
        endpoints = [path for path in paths["images"] if not path.name.startswith("during_")]
        during = [path for path in paths["images"] if path.name.startswith("during_")]
        for saved_views in (endpoints, during):
            if saved_views:
                images.append(contact_sheet(saved_views))
        if images:
            sections.append("Camera sheets show the named views of the initial design before, during, or after its test. "
                            "The camera timing field gives the associated simulation times where recorded.")
    text = "\n\n".join(sections)
    size = len(text.encode("utf-8"))
    if size > MAX_TEXT_BYTES:
        raise ValueError(f"Initial evidence exceeds {MAX_TEXT_BYTES:,} text bytes in {observed.source} ({size:,}).")
    state = [text, *images] if images else text
    return dict(state=state, questions={case.question: QUESTIONS[case.question]})


def summarize_input_sizes(requests):
    text_bytes = images = max_bytes = 0
    for request in requests:
        state = request["state"]
        text = state if isinstance(state, str) else state[0]
        size = len(text.encode("utf-8"))
        text_bytes += size
        max_bytes = max(max_bytes, size)
        if isinstance(state, list):
            images += len(state) - 1
    # Numeric telemetry was billed much closer to one token per byte in the first run.
    tokens = text_bytes + images * 1_000
    return dict(text_bytes_per_model=text_bytes, max_text_bytes=max_bytes, image_sheets_per_model=images,
                estimated_input_tokens_per_model=tokens,
                estimated_total_usd=round(tokens * sum(rate for _, rate in MODELS.values()) / 1_000_000, 3))


def write_json(path, data):
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    pending.replace(path)


def case_directory(output, case):
    return output / "cases" / case.identity / case.question


def attempt_prefix(directory, alias):
    return f"{alias}_padded" if (directory / PADDED_REQUEST).is_file() else alias


def active_request_path(directory):
    padded = directory / PADDED_REQUEST
    return padded if padded.is_file() else directory / "request.json"


def pad_legacy_request(request):
    """Fix a single-row camera sheet while retaining the original text and image pixels."""
    from PIL import Image, ImageOps

    state = request["state"]
    if isinstance(state, str):
        return request
    revised = [state[0]]
    changed = False
    for part in state[1:]:
        encoded = part["image_url"]["url"].split(",", 1)[1]
        with Image.open(io.BytesIO(base64.b64decode(encoded))) as source:
            if source.height == CAMERA_TILE_HEIGHT:
                padded = ImageOps.expand(source, (0, 0, 0, CAMERA_TILE_HEIGHT), fill=CAMERA_BACKGROUND)
                image = io.BytesIO()
                padded.save(image, format="PNG")
                url = "data:image/png;base64," + base64.b64encode(image.getvalue()).decode("ascii")
                part = {**part, "image_url": {**part["image_url"], "url": url}}
                changed = True
        revised.append(part)
    return {**request, "state": revised} if changed else request


def can_revise_request(directory):
    for alias in MODELS:
        marker = directory / f"{alias}_started.json"
        result = directory / f"{alias}_result.json"
        response_path = directory / f"{alias}_response.json"
        if not (marker.exists() or result.exists() or response_path.exists()):
            continue
        if not response_path.is_file():
            return False
        response = archive.read(response_path)
        if response["http_status"] != 400 or "Invalid image dimensions." not in response["body"]:
            return False
    return True


def prepare_saved_request(directory, case, catalog):
    directory.mkdir(parents=True, exist_ok=True)
    path = active_request_path(directory)
    if not path.exists():
        request = request_for(case, catalog)
        write_json(path, request)
        return request
    request = archive.read(path)
    if path.name == "request.json" and isinstance(request["state"], list) and can_revise_request(directory):
        revised = pad_legacy_request(request)
        if revised is not request:
            write_json(directory / PADDED_REQUEST, revised)
            return revised
    return request


def observation_reference(row):
    return dict(log=row.source.relative_to(ROOT).as_posix(), record_id=row.record_id,
                initial_status=row.initial_status, initial_pass=row.initial_pass, repair_challenging=row.difficulty,
                repair_attempts=row.repair_outcomes, repair_policy=row.repair_policy, builder=row.builder,
                structure=row.structure_path.relative_to(ROOT).as_posix() if row.structure_path else None)


def save_dataset(output, cases, audit, counts):
    snapshot = dict(
        schema=SCHEMA, models={name: info[0] for name, info in MODELS.items()}, questions=QUESTIONS, inventory=counts,
        cases=[dict(design=row.identity, question=row.question, truth=row.truth,
                    selected_history=observation_reference(row.observation)) for row in cases],
        audit=[{**entry, "histories": [observation_reference(row) for row in entry["histories"]]} for entry in audit],
    )
    path = output / "dataset.json"
    if path.exists():
        if archive.read(path) != snapshot:
            raise ValueError("The saved dataset differs from this archive or protocol. Select a fresh --output directory.")
    else:
        write_json(path, snapshot)


def decision(body, question):
    answer = body["answers"][question]
    choice = answer["choice"]
    if choice not in ("YES", "NO") or body.get("error"):
        raise ValueError("Invalid decision response.")
    probabilities = answer.get("probabilities")
    confidence = answer.get("confidence")
    scores = [] if confidence is None else [confidence]
    if probabilities is not None:
        scores.extend(probabilities[label] for label in ("YES", "NO"))
    if any(type(value) not in (int, float) or not 0 <= value <= 1 for value in scores):
        raise ValueError("Invalid decision probabilities.")
    return dict(status="answered", prediction=choice == "YES", confidence=confidence,
                probabilities=probabilities, usage=body.get("usage"), provider=body.get("provider"),
                response_id=body.get("id"))


def provider_error_code(response):
    try:
        error = json.loads(response["body"])["error"]
        code = error.get("code")
        if isinstance(code, str):
            return code
        # OpenRouter can wrap the upstream JSON inside its HTTP error message.
        message = error.get("message", "")
        prefix = f'HTTP {response["http_status"]}: '
        if message.startswith(prefix):
            upstream = json.loads(message.removeprefix(prefix))["error"]
            code = upstream.get("code")
            if isinstance(code, str):
                return code
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    return None


def rejected_outcome(response):
    http_status = response["http_status"]
    code = provider_error_code(response)
    if code == "prohibited_content":
        status = "provider_refusal"
    elif http_status in RUN_BLOCKING_HTTP_STATUSES:
        status = "http_error"
    else:
        status = "request_error"
    info = dict(status=status, http_status=http_status)
    if code:
        info["error_type"] = code
    return info


def saved_outcome(directory, prefix):
    path = directory / f"{prefix}_result.json"
    if path.is_file():
        info = archive.read(path)
        response_path = directory / f"{prefix}_response.json"
        if info["status"] == "http_error" and response_path.is_file():
            return rejected_outcome(archive.read(response_path))
        return info
    marker = directory / f"{prefix}_started.json"
    return dict(status="unresolved" if marker.exists() else "pending")


def query(directory, request, alias, question, key, post):
    import httpx

    model = MODELS[alias][0]
    prefix = attempt_prefix(directory, alias)
    result_path = directory / f"{prefix}_result.json"
    if result_path.exists():
        return
    marker = directory / f"{prefix}_started.json"
    response_path = directory / f"{prefix}_response.json"
    if response_path.exists():
        response = archive.read(response_path)
    else:
        if marker.exists():
            return
        write_json(marker, dict(model=model, endpoint=experiment_api.DECISIONS, request_sha256=archive.digest(request)))
        try:
            status, body = post(dict(model=model, **request), key)
        except (TimeoutError, OSError, httpx.HTTPError) as error:
            write_json(result_path, dict(status="transport_error", error_type=type(error).__name__))
            raise RuntimeError(f"OpenRouter transport failed for {model}. The attempt was recorded.") from None
        response = dict(http_status=status, body=body.replace(key, "[REDACTED]"))
        write_json(response_path, response)
    status = response["http_status"]
    if status != 200:
        outcome = rejected_outcome(response)
        write_json(result_path, outcome)
        if outcome["status"] == "http_error":
            raise RuntimeError(f"OpenRouter returned HTTP {status} for {model}. See {response_path}.")
        print(f"Skipping {question} for {model} after HTTP {status}. Response saved to {response_path}.", flush=True)
        return
    try:
        info = decision(json.loads(response["body"]), question)
    except (KeyError, ValueError, TypeError, AttributeError):
        info = dict(status="invalid_response")
    write_json(result_path, info)


def metrics(rows):
    answered = [row for row in rows if row["status"] == "answered"]
    confusion = Counter((row["truth"], row["prediction"]) for row in answered)
    tp, fn = confusion[True, True], confusion[True, False]
    tn, fp = confusion[False, False], confusion[False, True]
    positive = sum(row["truth"] for row in rows)
    return dict(
        planned=len(rows), answered=len(answered), statuses=dict(Counter(row["status"] for row in rows)),
        accuracy=(tp + tn) / len(answered) if answered else None,
        balanced_accuracy=(tp / (tp + fn) + tn / (tn + fp)) / 2 if tp + fn and tn + fp else None,
        majority_baseline=max(positive, len(rows) - positive) / len(rows) if rows else None,
        true_positive=tp, false_negative=fn, true_negative=tn, false_positive=fp,
    )


def summarize(output, cases, counts):
    rows = []
    paired = Counter()
    for case in cases:
        observed = case.observation
        outcomes = []
        for alias, (model, _) in MODELS.items():
            folder = case_directory(output, case)
            info = saved_outcome(folder, attempt_prefix(folder, alias))
            correct = info["prediction"] == case.truth if info["status"] == "answered" else None
            outcomes.append(correct)
            rows.append(dict(design=case.identity, task=observed.task, level=observed.level,
                             question=case.question, model=model, truth=case.truth, correct=correct,
                             log=observed.source.relative_to(ROOT).as_posix(), record_id=observed.record_id, **info))
        if None not in outcomes:
            paired[case.question, *outcomes] += 1
    evaluations = []
    for question in QUESTIONS:
        for model, _ in MODELS.values():
            subset = [row for row in rows if row["question"] == question and row["model"] == model]
            by_setting = [
                dict(task=task, level=level, **metrics([
                    row for row in subset if row["task"] == task and row["level"] == level]))
                for task in archive.TASKS for level in archive.LEVELS
            ]
            evaluations.append(dict(question=question, model=model, overall=metrics(subset), settings=by_setting))
    statuses = Counter(row["status"] for row in rows)
    summary = dict(inventory=counts, statuses=dict(statuses), evaluations=evaluations, paired={
        question: dict(both_correct=paired[question, True, True], jev_only_correct=paired[question, True, False],
                       gemini_only_correct=paired[question, False, True], both_wrong=paired[question, False, False])
        for question in QUESTIONS
    })
    write_json(output / "summary.json", summary)
    fields = ["design", "task", "level", "question", "model", "truth", "prediction", "correct", "confidence",
              "probabilities", "status", "http_status", "error_type", "log", "record_id", "provider", "response_id", "usage"]
    pending = output / "predictions.tmp"
    with pending.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: archive.json_text(v) if isinstance(v, dict) else v for k, v in row.items()} for row in rows)
    pending.replace(output / "predictions.csv")
    return statuses


@contextmanager
def hold_output_lock(output):
    output.mkdir(parents=True, exist_ok=True)
    with (output / "run.lock").open("a+b") as stream:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError("Another process holds the routing evaluation output lock.") from None
        yield


def run(output, cases, audit, counts):
    from phase_router import decision_http

    key = experiment_api.api_key("openrouter")
    save_dataset(output, cases, audit, counts)
    catalog = task_catalog()
    print("Preparing all archived inputs before the first model call.", flush=True)

    def prepare_inputs():
        for case in cases:
            yield prepare_saved_request(case_directory(output, case), case, catalog)

    print(json.dumps(summarize_input_sizes(prepare_inputs()), indent=2), flush=True)
    total = len(cases) * len(MODELS)
    try:
        for index, case in enumerate(cases, start=1):
            directory = case_directory(output, case)
            request = archive.read(active_request_path(directory))
            print(f"{index}/{len(cases)} {case.question} {case.observation.task}/{case.observation.level}", flush=True)
            for alias in MODELS:
                query(directory, request, alias, case.question, key, decision_http)
    finally:
        statuses = summarize(output, cases, counts)
        answered, refusals = statuses["answered"], statuses["provider_refusal"]
        skipped = statuses["request_error"] + statuses["invalid_response"]
        processed = answered + refusals + skipped
        print(f"Processed {processed}/{total} model requests. Results in {output}", flush=True)
        print(f"{answered} answered, {refusals} provider refusals, {skipped} skipped request errors.", flush=True)
    return 0 if processed == total else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage", required=True)
    census = stages.add_parser("inventory", help="Count the local labels without API calls.")
    census.add_argument("--estimate", action="store_true", help="Also build inputs offline to estimate API spend.")
    launch = stages.add_parser("run", help="Submit the paired model decisions and score the saved outcomes.")
    launch.add_argument("--output", type=Path, default=OUTPUT, help="Directory for inputs, checkpoints and scores.")
    args = parser.parse_args(argv)
    cases, audit = archive.select_cases(archive.discover(ROOT))
    counts = archive.inventory(cases, audit)
    counts["planned_model_requests"] = len(cases) * len(MODELS)
    if args.stage == "inventory":
        if args.estimate:
            catalog = task_catalog()
            counts["input_estimate"] = summarize_input_sizes(request_for(case, catalog) for case in cases)
        print(json.dumps(counts, indent=2))
        return 0
    if not cases:
        parser.error("No eligible initial designs found in the saved BuildArena archive.")
    try:
        output = args.output.resolve()
        with hold_output_lock(output):
            return run(output, cases, audit, counts)
    except (ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
