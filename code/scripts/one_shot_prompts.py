"""Versioned, loss-audited adaptation of upstream roles to a single response.

The source role text is retained as provenance. Explicitly reviewed workflow and
output-presentation passages are adapted; engineering checks remain required.
"""
import hashlib
import json
from contextlib import chdir
from pathlib import Path

VERSION = 'buildarena-unified-v3'
ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'code/prompts/oneshot_v3'
EDITS = ASSETS / 'workflow_edits.json'
SECTION_NAMES = {
    'planner': 'Overall architecture and component planning',
    'drafter': 'Detailed blueprint and block annotations',
    'draft_reviewer': 'Structural, functional and physical verification',
    'builder': 'Construction operations and tool semantics',
    'guidance': 'Construction sequence and final consistency checks',
    'controller': 'Transport control design and schedule',
}


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dependencies():
    return [Path(__file__).resolve(), EDITS.resolve()]


def metadata():
    return dict(version=VERSION, dependency_hashes={str(p): file_hash(p) for p in dependencies()})


def api_doc(text):
    """Keep signatures/semantics intact; remove only collaborator reminders."""
    for entry in json.loads(EDITS.read_text(encoding='utf-8'))['api_workflow_edits']:
        text = text.replace(entry['source'], entry['replacement'])
    return text


def adapt_role(role, source):
    """Fail on source drift instead of silently dropping new instructions."""
    edits = json.loads(EDITS.read_text(encoding='utf-8'))['roles'][role]
    text = source
    applied = []
    for entry in edits:
        old, new = entry['source'], entry['replacement']
        if text.count(old) != 1:
            raise ValueError(f'Prompt adaptation source drift: {role}/{entry["id"]}')
        text = text.replace(old, new, 1)
        applied.append(entry)
    if '{available_blks}' in text:
        raise ValueError('Unresolved inventory in adapted prompt: ' + role)
    return text.strip(), dict(source_sha256=hashlib.sha256(source.encode()).hexdigest(), edits=applied)


def engineering_sections(raw_roles, inventory):
    """Keep every unedited source character; consolidate identical inventories."""
    sections = [
        '## Available building blocks and connectors\n' + inventory,
        '## Engineering checks and construction output\n'
        'Use the planning, blueprint and verification requirements below as responsibilities '
        'of one designer. Apply ALL engineering requirements, numerical calculations and '
        'per-block checks to the design; they are not additional report deliverables. '
        'Return the complete construction program with the existing concise summary and '
        'checks fields. Use operation note arguments for useful block annotations. '
        'Do not add engineering_report or another standalone planning/blueprint/review report, '
        'and do not print a full calculation transcript. During repair, still provide '
        'repair_notes and repair_contract when requested by the repair instructions. '
        'Represent the complete build with ordered operation arrays. Do not emit a separate '
        'XML plan, dialogue, tool introduction, approval message or completion sentinel. '
        'Before returning, reconcile the architecture, blueprint, verification and actual '
        'operation sequence so that they describe the same complete machine.'
    ]
    audit = dict(version=VERSION, roles={},
                 api_workflow_edits=json.loads(EDITS.read_text(encoding='utf-8'))['api_workflow_edits'])
    for role, raw in raw_roles.items():
        adapted, record = adapt_role(role, raw)
        sections.append('## ' + SECTION_NAMES[role] + '\n' + adapted)
        audit['roles'][role] = record
    return sections, audit


def program_for_model(design):
    """Omit only the unused legacy report from API views, never saved artifacts."""
    return {key: value for key, value in design.items() if key != 'engineering_report'}


def program_text_for_model(path):
    raw = Path(path).read_text(encoding='utf-8')
    design = json.loads(raw)
    if 'engineering_report' not in design:
        return raw
    return json.dumps(program_for_model(design), indent=2, ensure_ascii=False)


def introduction(category, level):
    return (f'ONE-SHOT BUILD ARENA CONSTRUCTION EXPERIMENT\nSETTING: {category}/{level}\n'
            f'PROMPT VERSION: {VERSION}\n\n'
            '## Objective and response scope\n'
            'Design a complete, constructible machine that fulfills the original task below. '
            'Perform architecture planning, blueprint development, engineering verification, '
            'construction scheduling and any required control design within ONE response. '
            'You are one designer with all of these responsibilities. The supplied API is '
            'a specification for a construction program; no interactive tools or other agents '
            'are available during this response. Do not assume unprovided execution or physics '
            'feedback. Return the complete program in the final JSON contract. '
            'A separate external workflow may later supply measured evidence for a repair '
            'request; such evidence is available only when explicitly included in that request.\n\n'
            '## Original task, constraints and evaluation protocol\n')


def save_audit(directory, category, level, raw_roles, inventory):
    """Snapshot provenance alongside each newly planned prompt."""
    _, audit = engineering_sections(raw_roles, inventory)
    audit.update(category=category, level=level, **metadata())
    target = Path(directory) / 'prompt_audit.json'
    target.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return audit


def source_roles(config, include_controller=False):
    roles = {name: config['agents'][name]['system_message']
             for name in ('planner', 'drafter', 'draft_reviewer', 'builder', 'guidance')}
    if include_controller:
        roles['controller'] = config['controller']['system_message']
    return roles


def snapshot(directory, category, level):
    """Called only during planning; runtime uses the saved combined prompt."""
    import yaml
    import buildarena_one_shot as single
    directory = Path(directory).resolve()
    # Upstream imports AND Blocks construction read paths relative to its root.
    with chdir(single.BASE):
        _, Blocks, _, _ = single.upstream()
        config = yaml.safe_load((single.BASE/'prompt.yaml').read_text(encoding='utf-8'))
        return save_audit(directory, category, level, source_roles(config, category == 'transport'), Blocks()())
