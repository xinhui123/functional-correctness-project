"""Audit stored repair programs and exported machine poses. Run from the project root."""
import csv
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from difflib import SequenceMatcher
from functools import cache
from pathlib import Path, PureWindowsPath

OUT = Path(__file__).parent
LEDGER = Path("outputs/buildarena_repair_audit_20261125/repair_decisions.csv")
BF = Path("outputs/besiegefield_suite/sol25_20261119_180638_da3e6")
JSON_COMMENTS = re.compile(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/')
LEVEL = {"soft": "L1", "medium": "L2", "hard": "L3"}
METRICS = {
    "lift": ("max_height", "elevation_change", "water_cannon_active"),
    "support": ("ballast_max_weight_at_threshold", "ballast_min_height"),
    "transport": ("max_transport_distance", "final_distance_ratio"),
    "jump": ("max_root_height", "root_final"),
    "cogplate": ("target_cog_max_rotation_degrees", "target_cog_max_angular_speed"),
    "bf_lift": ("max_root_height", "root_final"),
}
OP_FAMILIES = {
    "attach_block_to": "attach/remove block",
    "remove_block": "attach/remove block",
    "start": "root or module pose",
    "add_machine": "root or module pose",
    "rotate_machine": "root or module pose",
    "shift_machine": "root or module pose",
    "shift_block": "individual block offset or rotation",
    "twist_block": "individual block offset or rotation",
    "connect_blocks": "brace/join",
    "flip_spin": "spin or key binding",
}


@cache
def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rel(path):
    return path.as_posix() if path else None


def program_sections(design):
    component_names = [component["name"] for component in design.get("components", [])]

    def clean_operation(operation):
        params = {key: value for key, value in operation["params"].items() if key != "note"}
        if operation["op"] == "add_machine" and params.get("machine_id") in component_names:
            params["machine_id"] = component_names.index(params["machine_id"]) + 1
        return {"op": operation["op"], "params": params}

    sections = {}
    for name in ("operations", "assembly_operations"):
        if name in design:
            sections[name] = [clean_operation(op) for op in design[name] if not op["op"].startswith("get_")]
    for index, component in enumerate(design.get("components", []), 1):
        sections[f"component {index} operations"] = [
            clean_operation(op) for op in component["operations"] if not op["op"].startswith("get_")
        ]
    for name in ("control_config", "control_sequence"):
        if name in design:
            sections[name] = [
                {key: value for key, value in entry.items() if key != "motion_action"}
                for entry in design[name]
            ]
    tree = design.get("construction_tree")
    if tree:
        for name, nodes in sorted(tree.get("components", {}).items()):
            sections[f"tree {name} nodes"] = nodes
        for name in ("nodes", "placements", "joins", "control_config", "control_sequence"):
            if name in tree:
                value = tree[name]
                sections[f"tree {name}"] = value if isinstance(value, list) else [value]
    return sections


def key(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sequence_diff(before, after):
    result = []
    match = SequenceMatcher(a=list(map(key, before)), b=list(map(key, after)), autojunk=False)
    for tag, a, b, c, d in match.get_opcodes():
        if tag != "equal":
            result.append({"old_range": [a, b], "new_range": [c, d], "old": before[a:b], "new": after[c:d]})
    return result


def diff_sections(before, after):
    return {name: changes for name in sorted(before.keys() | after.keys())
            if (changes := sequence_diff(before.get(name, []), after.get(name, [])))}


def program_labels(before, after):
    """Use multiset changes to avoid counting a reorder as a different instruction."""
    labels = set()
    for section in before.keys() | after.keys():
        if section.startswith("tree"):
            continue
        old, new = before.get(section, []), after.get(section, [])
        old_counts, new_counts = Counter(map(key, old)), Counter(map(key, new))
        if old == new:
            continue
        if old_counts == new_counts:
            labels.add("order only in a section")
            continue
        if section == "control_config":
            labels.add("spin or key binding")
        elif section == "control_sequence":
            labels.add("control timing")
        else:
            for item in (old_counts - new_counts) + (new_counts - old_counts):
                if label := OP_FAMILIES.get(json.loads(item)["op"]):
                    labels.add(label)
    return sorted(labels)


def snapshot_path(revision, directory):
    if raw := revision.get("machine_bsg"):
        parts = PureWindowsPath(raw).parts
        if "baseline" in parts:
            path = Path(*parts[parts.index("baseline"):])
            if path.is_file():
                return path
    if not directory.is_dir():
        return None
    return next(iter(sorted(directory.glob("prepared/*.bsg"))), None)


def vector(element, axes):
    return tuple(round(float(element.attrib[axis]), 3) for axis in axes)


@cache
def block_poses(path):
    poses = Counter()
    if path is None:
        return poses
    for block in ET.parse(path).findall(".//Blocks/Block"):
        transform = block.find("Transform")
        rotation = vector(transform.find("Rotation"), "xyzw")
        first_nonzero = next((axis for axis in rotation[::-1] if axis), 0)
        if first_nonzero < 0:
            rotation = tuple(-axis for axis in rotation)
        poses[(block.attrib["id"], vector(transform.find("Position"), "xyz"), rotation,
               vector(transform.find("Scale"), "xyz"))] += 1
    return poses


def export_delta(before, after):
    """Compare local exported block poses by type. Fresh GUIDs do not encode identity."""
    if before is None or after is None:
        return None
    old, new = block_poses(before), block_poses(after)
    assert old and new, (before, after)
    def poses(counter):
        return [{"type_id": part, "xyz": xyz, "quaternion_xyzw": rotation, "scale": scale, "count": count}
                for (part, xyz, rotation, scale), count in sorted(counter.items())]
    return {"old_export": rel(before), "new_export": rel(after),
            "exact_poses_retained": sum((old & new).values()), "old_blocks": sum(old.values()),
            "new_blocks": sum(new.values()), "old_only": poses(old - new), "new_only": poses(new - old)}


def decode_rejected(path):
    if not path.is_file():
        return None, None
    content = read(path)["choices"][0]["message"].get("content")
    if not isinstance(content, str):
        return None, None
    def decode(value):
        if fence := re.search(r"\x60\x60\x60(?:json)?\s*([\s\S]*?)\x60\x60\x60", value, re.IGNORECASE):
            value = fence.group(1)
        return json.loads(value)
    try:
        return decode(content), "saved response was JSON, rejected by workflow"
    except json.JSONDecodeError:
        # Forensic view only. The original response remains rejected and never reached the builder.
        comments_removed = JSON_COMMENTS.sub(
            lambda match: "" if match[0].startswith("/") else match[0], content
        )
        if comments_removed != content:
            try:
                return decode(comments_removed), "reconstructed by removing JSON comments, never executed"
            except json.JSONDecodeError:
                pass
    return None, "could not decode a design"


def metrics(revision, task):
    analysis = revision.get("analysis", {})
    return {key: analysis[key] for key in METRICS[task] if key in analysis}


def buildarena():
    with LEDGER.open(encoding="utf-8-sig", newline="") as stream:
        decisions = list(csv.DictReader(stream))
    for row in decisions:
        manifest_path = Path(row["manifest"])
        manifest = read(manifest_path)
        revision_index, base_index = int(row["round"]), int(row["base_revision"])
        revisions = {revision["index"]: revision for revision in manifest["revisions"]}
        before, after = revisions[base_index], revisions.get(revision_index, {})
        directories = [manifest_path.parent / "revisions" / f"r{index:02}" for index in (base_index, revision_index)]
        old_dir, new_dir = directories
        old_path, new_path = [directory / "design.json" for directory in directories]
        response = manifest_path.parent / "requests" / f"review_{revision_index:02}_sol" / "response.json"
        if new_path.is_file():
            new, provenance = read(new_path), "saved builder input"
        elif row["repair_request_status"] == "returned":
            new, provenance = decode_rejected(response)
        else:
            new, provenance = None, None
        old = read(old_path)
        after_sections = None
        if new is not None:
            # For rejected tree responses retain the authored tree even though no compiler output exists.
            if manifest.get("representation") == "construction_tree_v1" and "construction_tree" not in new:
                new = {"construction_tree": new, "repair_notes": new.get("repair_notes", {})}
                old = {"construction_tree": old.get("construction_tree")}
            before_sections, after_sections = program_sections(old), program_sections(new)
        geometry = export_delta(snapshot_path(before, old_dir), snapshot_path(after, new_dir)) if after else None
        yield {"benchmark": "BuildArena", "campaign": row["campaign"], "manifest": rel(manifest_path),
               "task": row["task"], "level": LEVEL[row["level"]], "design": manifest_path.parent.name,
               "model": row["repair_model"], "decision": row["decision"], "repair_round": revision_index,
               "base_revision": base_index, "photo_count": int(row["image_count"]),
               "prior_outcome": row["prior_outcome"], "outcome": row["outcome"],
               "request_status": row["repair_request_status"], "base_design": rel(old_path),
               "repair_design": rel(new_path) if new_path.is_file() else None,
               "response": rel(response) if response.is_file() else None,
               "diff_source": provenance,
               "edit_families": program_labels(before_sections, after_sections) if after_sections is not None else [],
               "requested_changes": diff_sections(before_sections, after_sections) if after_sections is not None else None,
               "realized_poses": geometry, "before_metrics": metrics(before, row["task"]),
               "after_metrics": metrics(after, row["task"]), "reported_parts_before": before.get("parts"),
               "reported_parts_after": after.get("parts"), "model_notes": new.get("repair_notes", {}) if new else {},
               "contract_results": dict(Counter(goal["status"] for goal in after.get("repair_verification", []))),
               "error": row["error"]}


def besiegefield():
    manifest_path = BF / "manifest.json"
    manifest = read(manifest_path)
    for job in manifest["jobs"]:
        task, level = job["task"].split("/")
        metric_key = "bf_lift" if task == "lift" else task
        for before, after in zip(job["revisions"], job["revisions"][1:]):
            index = after["index"]
            directory = BF / "designs" / job["id"] / "revisions" / str(index)
            previous = directory.with_name(str(before["index"]))
            base_program, program = before.get("program"), after.get("program")
            geometry = export_delta(next(iter(sorted(previous.glob("*.bsg"))), None),
                                    next(iter(sorted(directory.glob("*.bsg"))), None))
            outcome = "pass" if after.get("analysis", {}).get("success") else {
                "evaluated": "physics fail", "construction_failed": "construction_failed",
            }.get(after["status"], after["status"])
            responses = [r for r in manifest["requests"] if r["design"] == job["id"] and r["revision"] == index]
            returned = next((r for r in responses if r["status"] == "returned"), {})
            assert returned, (job["id"], index)
            request_name = str(index) if returned["attempt"] == 1 else f'{index}-attempt-{returned["attempt"]}'
            response_path = directory.parent.parent / "requests" / request_name / "response.json"
            content = read(response_path)["choices"][0]["message"]["content"]
            rationale = re.split(r"\x60\x60\x60", content, maxsplit=1)[0].strip().removesuffix("JSON:").strip()
            yield {"benchmark": "BesiegeField", "campaign": "Sol native physics", "manifest": rel(manifest_path),
                   "task": task, "level": re.sub(r".*level", "L", level), "design": job["id"],
                   "model": manifest["model"], "repair_round": index, "base_revision": before["index"],
                   "photo_count": returned["estimate"]["image_count"], "prior_outcome": before["status"],
                   "outcome": outcome, "request_status": returned["status"],
                   "base_design": rel(previous / "program.json") if (previous / "program.json").is_file() else None,
                   "repair_design": rel(directory / "program.json") if (directory / "program.json").is_file() else None,
                   "diff_source": "saved tree nodes" if base_program is not None and program is not None else None,
                   "requested_changes": {"node list": sequence_diff(base_program, program)}
                   if base_program is not None and program is not None else None,
                   "realized_poses": geometry, "before_metrics": metrics(before, metric_key),
                   "after_metrics": metrics(after, metric_key), "reported_parts_before": before.get("parts"),
                   "reported_parts_after": after.get("parts"), "response": rel(response_path),
                   "model_notes": {"changed_components": [rationale]},
                   "error": after.get("construction_error") or after.get("error")}


def build_index(rows):
    def notes(row):
        value = row.get("model_notes")
        description = value.get("changed_components") if isinstance(value, dict) else None
        if isinstance(description, list):
            description = " ".join(
                item if isinstance(item, str) else f"{item.get('component', '')} {item.get('change', '')}".strip()
                for item in description
            )
        return " ".join(str(text) for text in (description, row.get("error")) if text)
    table_head = "| Task | Design | Round | Result | Edited items (old → new) | Model’s stated changes or error |\n|---|---|---:|---|---:|---|\n"
    lines = [
        "# Repair changes by case",
        "",
        "BuildArena covers all saved adaptive review rounds. BesiegeField covers every saved Sol repair in the completed native-physics campaign. The older one-shot and construction-agent baseline runs did not have this post-test repair loop.",
        "",
        "The edit count comes from a sequence diff of saved programs, excluding notes and read-only tool calls. A renumbering or reorder may change multiple entries. For trees with compiled operations, the table counts compiled entries and the JSONL also contains authored tree diffs. The contract and exported poses in the JSONL are separate evidence. Poses describe local build coordinates with GUIDs ignored and 0.001 rounding. They do not identify which physical block moved across a rebuild.",
        "",
        "The [exact changes file](case_changes.jsonl) uses zero-based half-open index ranges and retains the exact changed instruction bodies, metric values, and paired exported poses where available. For responses rejected by the runner, recovered source is for inspection only.",
        "",
    ]
    for campaign in dict.fromkeys(row["campaign"] for row in rows):
        lines.extend([f"## {campaign}", "", table_head.rstrip()])
        for row in rows:
            if row["campaign"] != campaign:
                continue
            requested = row["requested_changes"]
            delta = "—"
            if requested is not None:
                changes = [change for section, diffs in requested.items() if not section.startswith("tree") for change in diffs]
                if not changes:
                    changes = [change for diffs in requested.values() for change in diffs]
                delta = f"{sum(len(x['old']) for x in changes)} → {sum(len(x['new']) for x in changes)}"
            model_text = notes(row).replace("|", "\\|").replace("\r", " ").replace("\n", " ")
            prep = f"{row['task']} {row['level']}"
            evidence = Path(row.get("repair_design") or row.get("response") or row["manifest"])
            link = "../../" + evidence.as_posix()
            lines.append(f"| {prep} | [{row['design']}]({link}) | {row['repair_round']} | {row['outcome']} | {delta} | {model_text} |")
        lines.append("")
    (OUT / "cases.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    rows = list(buildarena()) + list(besiegefield())
    with (OUT / "case_changes.jsonl").open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    build_index(rows)
    assert len(rows) == 289
    assert sum(row["requested_changes"] is not None for row in rows) == 285
    for row in rows:
        assert all(Path(row[field]).is_file() for field in ("manifest", "base_design", "repair_design", "response")
                   if row.get(field)), (row["design"], row["repair_round"])
    print(f"Audited {len(rows)} rows")
    for campaign in dict.fromkeys(row["campaign"] for row in rows):
        selected = [row for row in rows if row["campaign"] == campaign]
        counts = Counter(row["outcome"] for row in selected)
        verified = Counter()
        for row in selected:
            verified.update(row.get("contract_results", {}))
        sources = Counter(row["diff_source"] for row in selected)
        paired = sum(row["realized_poses"] is not None for row in selected)
        print(campaign, counts, sources, f"paired poses={paired}", verified)


if __name__ == "__main__":
    main()

