"""Read revision-zero designs and their labels from the saved BuildArena campaigns."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from xml.etree import ElementTree


TASKS = ("lift", "support", "transport")
LEVELS = ("soft", "medium", "hard")
MAX_REPAIRS = 3
NEEDED = "repair_needed"
CHALLENGING = "repair_challenging"
CAMERA_IMAGE = re.compile(r"(before|after|during_\d+)_(front|back|left|right|top|isometric)\.png")
STRUCTURE_FIELDS = {"operations", "components", "assembly_operations", "construction_tree"}
COMMENT_FIELDS = {"note", "notes", "summary", "checks", "repair_notes", "repair_contract", "result"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def json_text(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(data):
    return hashlib.sha256(json_text(data).encode("utf-8")).hexdigest()


def archived_path(root, saved):
    """Rebase absolute paths written before the Windows workspace migration."""
    if not isinstance(saved, str):
        return None
    parts = PurePosixPath(saved.replace("\\", "/")).parts
    for index, part in enumerate(parts):
        if part in ("outputs", "baseline") and ".." not in parts[index:]:
            return root.joinpath(*parts[index:])
    return None


def first_file(*paths):
    return next((path for path in paths if path is not None and path.is_file()), None)


def structure_only(data):
    if isinstance(data, dict):
        return {key: structure_only(value) for key, value in data.items() if key not in COMMENT_FIELDS}
    if isinstance(data, list):
        return [structure_only(value) for value in data]
    return data


def load_structure(export, program, machine):
    """Prefer the original BSG export. Its machine-level Data holds scripts and metadata."""
    if export is not None:
        try:
            xml = ElementTree.parse(export).getroot()
        except ElementTree.ParseError:
            xml = None
        if xml is not None and xml.tag == "Machine" and xml.findall("./Blocks/Block"):
            xml.attrib.pop("name", None)
            for child in list(xml):
                if child.tag not in ("Global", "Blocks"):
                    xml.remove(child)
            for element in xml.iter():
                if element.text and not element.text.strip():
                    element.text = None
                if element.tail and not element.tail.strip():
                    element.tail = None
            return export, "besiege_xml", ElementTree.tostring(xml, encoding="unicode")
    if program is not None:
        fields = {key: value for key, value in read(program).items() if key in STRUCTURE_FIELDS}
        if fields:
            return program, "buildarena_json", structure_only(fields)
    if machine is not None:
        operations = read(machine)
        if isinstance(operations, list) and operations and all(isinstance(op, dict) and "op" in op for op in operations):
            return machine, "buildarena_json", structure_only(operations)
    return None, None, None


def repair_history(manifest):
    """Count model attempts that reached an outcome, including unusable returned edits."""
    revisions = {row["index"]: row for row in manifest["revisions"]}
    reviews = {row["round"]: row for row in manifest.get("reviews", [])}
    requests = {row["name"]: row for row in manifest.get("requests", [])}
    infrastructure = {row["round"] for row in manifest.get("infrastructure_consumed_attempts", [])}
    outcomes = []
    for number in range(1, MAX_REPAIRS + 1):
        revision = revisions.get(number, {})
        review = reviews.get(number, {})
        request = requests.get(f"review_{number:02}_sol", {})
        verdict = (revision.get("analysis") or {}).get("pass")
        if revision.get("status") == "evaluated" and type(verdict) is bool:
            outcomes.append("passed" if verdict else "physics_failed")
            if verdict:
                return False, outcomes
        elif number in infrastructure or review.get("action") == "ABANDON":
            outcomes.append("unobserved")
        elif revision.get("status") == "construction_failed":
            status = "construction_failed"
            error = revision.get("error", "")
            if re.search(r"(?m)^(OSError|FileNotFoundError|PermissionError|MemoryError|ImportError|ModuleNotFoundError):", error):
                status = "unobserved"
            outcomes.append(status)
        elif not revision and review.get("completed") and review.get("repair_error") and request.get("status") == "returned":
            outcomes.append("invalid_or_unchanged_repair")
        else:
            outcomes.append("unobserved")
    complete = manifest.get("status") == "round_limit" and "unobserved" not in outcomes
    return (True if complete else None), outcomes


@dataclass(frozen=True)
class Observation:
    identity: str
    task: str
    level: str
    source: Path
    record_id: str
    created: datetime
    reused: bool
    structure_path: Path | None
    structure_format: str | None
    structure: str | dict | list | None
    initial_pass: bool | None
    initial_status: str
    evidence_files: dict
    physics: dict
    difficulty: bool | None
    repair_outcomes: list
    repair_policy: str | None
    builder: str | None


@dataclass(frozen=True)
class Case:
    identity: str
    question: str
    truth: bool
    observation: Observation


def observation(root, source, record, program, *, manifest=None, directory=None):
    manifest = manifest or {}
    directory = directory or source.parent
    task = record.get("category") or manifest.get("category") or manifest.get("task")
    level = record.get("level") or manifest.get("level")
    if isinstance(task, str):
        task = task.lower()
    if type(level) is int and 1 <= level <= len(LEVELS):
        level = LEVELS[level - 1]
    if task not in TASKS or level not in LEVELS:
        return None
    record_id = str(record.get("id", record.get("machine_id", source.parent.name)))
    machine = archived_path(root, record.get("machine_json") or record.get("source_json"))
    export = first_file(archived_path(root, record.get("machine_bsg")), machine and machine.with_suffix(".bsg"))
    program = first_file(program)
    structure_path, structure_format, structure = load_structure(export, program, first_file(machine))
    # Replays and migrated copies preserve the original program, even when the
    # machine GUIDs change. Scope identity to the benchmark setting.
    identity = digest([task, level, read(program) if program else record.get("machine_id", record_id)])
    test_attempts = [item for item in record.get("attempts", []) if item.get("status") == "evaluated"]
    latest = (test_attempts or record.get("attempts") or [{}])[-1]
    stamp = manifest.get("created") or record.get("live_started") or latest.get("started") or latest.get("captured")
    created = datetime.fromisoformat(stamp) if stamp else datetime.max.replace(tzinfo=timezone.utc)
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)

    analysis = record.get("analysis") or {}
    status = record["status"]
    verdict = analysis.get("pass") if status == "evaluated" else None
    initial_pass = verdict if type(verdict) is bool else None
    capture = archived_path(root, record.get("capture_dir"))
    csv = first_file(archived_path(root, record.get("csv_path")))
    # Carried-forward runs may rename their CSV while retaining the original machine name.
    machine_name = record.get("machine_name") or (csv.stem.removeprefix("simulation_log_") if csv else "")
    simulation = archived_path(root, record.get("simulation_dir"))
    mapping = f"block_id_{machine_name}.json"
    images = sorted(path for path in capture.glob("*.png") if CAMERA_IMAGE.fullmatch(path.name)) if capture else []
    evidence_files = dict(
        trace=first_file(csv, capture and capture / "raw_telemetry.txt", archived_path(root, latest.get("raw"))),
        controls=first_file(archived_path(root, record.get("control_path")), directory / "control_1.json"),
        block_ids=first_file(simulation and simulation / mapping, csv and csv.parent / mapping),
        diagnostics=first_file(directory / "phase_diagnostics.json"),
        images=images,
    )
    camera_timing = {
        PurePosixPath(item["path"].replace("\\", "/")).stem: {
            key: item[key] for key in ("requested_seconds", "observed_seconds") if key in item
        }
        for item in (record.get("during_capture") or {}).get("images", [])
    }
    physics = dict(
        analysis={key: value for key, value in analysis.items()
                  if key not in ("machine_bsg_path", "machine_json_path", "model_name", "machine_id", "round_suffix")},
        telemetry=record.get("telemetry"),
        duration_seconds=record.get("duration_seconds", manifest.get("duration_seconds")),
        environment=record.get("environment"),
        camera_timing_seconds=camera_timing,
    )
    difficulty, repairs = repair_history(manifest) if initial_pass is False and "revisions" in manifest else (None, [])
    return Observation(identity, task, level, source, record_id, created,
                       bool(manifest.get("initial_generation_reused", False)),
                       structure_path, structure_format, structure, initial_pass, status,
                       evidence_files, physics, difficulty, repairs, manifest.get("decision_policy"),
                       record.get("model") or manifest.get("model"))


def discover(root):
    """Read native adaptive manifests and historical one-shot physical evaluations."""
    legacy = root / "outputs" / "buildarena"
    observer = root / "outputs" / "buildarena_observer"
    for source in sorted(observer.rglob("manifest.json")):
        manifest = read(source)
        if manifest.get("schema") != "buildarena-adaptive-v1":
            continue
        initial = next((r for r in manifest.get("revisions", []) if r["index"] == 0), None)
        if initial is not None:
            directory = source.parent / "revisions" / "r00"
            yield observation(root, source, initial, directory / "design.json",
                              manifest=manifest, directory=directory)
    for source in sorted(legacy.glob("*/**/evaluation.json")):
        evaluation = read(source)
        run = source.parent.parent
        for record in evaluation.get("records", []):
            directory = (run / "designs" / record["id"] if "id" in record
                         else run / f'design_{record["design"]:02}')
            yield observation(root, source, record, directory / "design.json",
                              manifest=evaluation, directory=directory)
    for source in sorted(legacy.glob("one_case_*/manifest.json")):
        manifest = read(source)
        analysis = source.with_name("analysis.json")
        if manifest.get("pipeline_completed") is True and analysis.is_file():
            record = dict(manifest, status="evaluated", analysis=read(analysis))
            yield observation(root, source, record, None)


def select_cases(observations):
    groups = defaultdict(list)
    for item in observations:
        if item is not None:
            groups[item.identity].append(item)
    cases = []
    audit = []
    for identity, histories in sorted(groups.items()):
        # Prefer the original run when it has a label. Use the earliest
        # complete replay for a label unavailable from the original.
        histories.sort(key=lambda row: (row.reused, row.created, row.source.as_posix(), row.record_id))
        scored = [row for row in histories if row.initial_pass is not None and row.structure is not None]
        initial_failed = bool(scored and not scored[0].initial_pass)
        difficulty = [row for row in scored if row.difficulty is not None and row.evidence_files["trace"]]
        if scored:
            first = scored[0]
            cases.append(Case(identity, NEEDED, not first.initial_pass, first))
        if initial_failed and difficulty:
            first = difficulty[0]
            cases.append(Case(identity, CHALLENGING, first.difficulty, first))
        audit.append(dict(
            identity=identity, histories=histories,
            physics_conflict=len({row.initial_pass for row in scored}) > 1,
            repair_conflict=len({row.difficulty for row in difficulty}) > 1,
            initial_exclusion=None if scored else ("missing_structure" if any(
                row.initial_pass is not None for row in histories) else "no_initial_physics_verdict"),
            difficulty_exclusion=None if initial_failed and difficulty else (
                "no_scored_initial_failure" if not initial_failed
                else "missing_initial_trace" if any(row.difficulty is not None for row in scored)
                else "repair_outcome_unobserved"),
        ))
    return cases, audit


def inventory(cases, audit):
    counts = Counter((row.observation.task, row.observation.level, row.question, row.truth) for row in cases)
    settings = []
    for task in TASKS:
        for level in LEVELS:
            row = dict(task=task, level=level)
            for question in (NEEDED, CHALLENGING):
                row[question] = dict(yes=counts[task, level, question, True],
                                     no=counts[task, level, question, False])
            settings.append(row)
    return dict(
        unique_designs=len(audit), archive_records=sum(len(row["histories"]) for row in audit),
        question_counts={question: dict(
            yes=sum(row[question]["yes"] for row in settings),
            no=sum(row[question]["no"] for row in settings),
        ) for question in (NEEDED, CHALLENGING)},
        settings=settings,
        exclusions={key: dict(Counter(row[key] for row in audit if row[key]))
                    for key in ("initial_exclusion", "difficulty_exclusion")},
        physics_conflicts=sum(row["physics_conflict"] for row in audit),
        repair_conflicts=sum(row["repair_conflict"] for row in audit),
    )
