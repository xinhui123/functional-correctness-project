"""User-launched one-shot -> physics -> Jev -> bounded Sol repair experiment.

Plan/check/status never call inference. The existing matrix and scorers are read
only. Run is foreground, sequential, resumable, and never retries HTTP requests.
"""
import argparse
import base64
from collections import Counter
from contextlib import chdir, redirect_stdout
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import importlib
import io
import json
from pathlib import Path
from benchmark_scenes import required_environment
import random
import re
import shutil
import sys
import time
import traceback
from unittest.mock import patch
import uuid
import xml.etree.ElementTree as ET

import buildarena_one_shot_matrix as generation
import evaluate_one_shot_matrix as original_physics
import matrix_physics_console as console
import experiment_api

ROOT, BASE = generation.ROOT, generation.BASE
STORE = ROOT / 'outputs/buildarena_observer'
BRIDGE = STORE / 'bridge'
MODEL = 'openai/gpt-6.1-sol'
SUPPORTED_MODELS = (MODEL, 'openai/gpt-5')
DECIDER = 'typesafe/jev-1.14'
MAX_ROUNDS = 3
VIEWS = ('front', 'right', 'back', 'left', 'top', 'isometric')
ACTIONS = ('REPAIR_TEXT', 'REPAIR_VISUAL', 'ABANDON')
DEFAULT_SOURCE = original_physics.DEFAULT
SEED_ID = 'sol_lift_hard_01'


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return original_physics.read(Path(path))


def write(path, value):
    original_physics.write(Path(path), value)


def digest(path):
    return original_physics.sha(Path(path))


def event(run, kind, **data):
    with (run / 'events.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(at=now(), event=kind, **data), default=str) + '\n')
        stream.flush()


def save(run, manifest):
    manifest['updated'] = now()
    write(run / 'manifest.json', manifest)
    report(run, manifest)


def resolve_run(value=None):
    return Path(value).resolve() if value else Path(read(STORE / 'latest.json')['run'])


def bootstrap_core():
    if str(BASE) not in sys.path:
        sys.path.insert(0, str(BASE))


def ensure_not_stopped(run):
    if (run / 'STOP').exists():
        raise InterruptedError('STOP file present. No further request or physics test started.')


def sources():
    names = ('prompt.yaml', 'levels.yaml', 'spatial/build.py', 'spatial/utils.py',
             'simulation/simulation_lift.py', 'simulation/simulation_transport.py',
             'simulation/simulation_support.py', 'analyze/sim_lift.py',
             'analyze/sim_transport.py', 'analyze/sim_support.py')
    return {str(BASE / name): digest(BASE / name) for name in names}


def verify(run, manifest):
    model_for(manifest)
    if not 1 <= manifest['max_rounds'] <= MAX_ROUNDS:
        raise ValueError('Maximum three review rounds is a hard limit.')
    for name, expected in manifest['source_hashes'].items():
        if digest(name) != expected:
            raise ValueError('Pinned upstream source changed: ' + name)
    for name, expected in manifest['implementation_hashes'].items():
        if digest(name) != expected:
            raise ValueError('Adaptive implementation changed since Plan; create a new plan: ' + name)
    if digest(run / 'combined_prompt.txt') != manifest['prompt_sha256']:
        raise ValueError('Planned task/prompt changed.')
    if manifest.get('source_generation_prompt_sha256') and digest(run/'source_generation_prompt.txt') != manifest['source_generation_prompt_sha256']:
        raise ValueError('Archived initial-generation prompt changed.')
    if digest(run / 'seed_design.json') != manifest['seed_design_sha256']:
        raise ValueError('Seed design changed.')


def model_for(manifest):
    model = manifest.get('model', MODEL)
    if model not in SUPPORTED_MODELS:
        raise ValueError('Unsupported planned generation/repair model: ' + str(model))
    return model


def planning_prices(source_manifest, model=MODEL):
    # Public catalog is refreshed by the user-launched Run command when possible.
    # This offline fallback is dated, visible, and is not a guaranteed spend cap.
    return {
        model: dict(source_manifest['prices'][model]),
        DECIDER: dict(input='0.000000042', output='0', cache_write='0.000000042',
                      source='https://docs.typesafe.ai/models', checked='2026-11-12')
    }


def estimate(manifest, text_bytes=None, images=None):
    images = manifest.get('max_sol_images', 12) if images is None else images
    prompt_bytes = text_bytes if text_bytes is not None else manifest['planned_text_bytes']
    allowance = prompt_bytes + images * 8192 + 4096
    prices = manifest['prices'][model_for(manifest)]
    input_rate = max(Decimal(prices['input']), Decimal(prices['cache_write']))
    output_rate = Decimal(prices['output'])
    if model_for(manifest) == MODEL and allowance > 272000:
        input_rate *= 2
        output_rate *= Decimal('1.5')
    sol = allowance * input_rate + manifest['max_tokens'] * output_rate
    jev_calls = manifest.get('max_jev_requests', manifest['max_rounds'])
    jev = ((32000 + manifest.get('max_jev_preview_images', 0) * 8192) * Decimal(manifest['prices'][DECIDER]['input'])
           if jev_calls else Decimal(0))
    return dict(repair_model=model_for(manifest), max_review_rounds=manifest['max_rounds'], max_sol_calls=manifest['max_rounds'],
                max_jev_calls=jev_calls, max_physics_tests=manifest['max_rounds'] + 1,
                max_images_per_visual_call=images, completion_cap_includes_reasoning=manifest['max_tokens'],
                estimated_full_remaining_batch_usd=str(sol * manifest['max_rounds'] + jev * jev_calls),
                note='Planning allowance, NOT an enforced dollar cap or guaranteed price. Uses text bytes '
                     'as a generous token allowance, 8192 tokens/image and the full completion cap. '
                     'The estimate excludes any timeout retry costs. Actual reported usage is logged.')


def print_estimate(manifest):
    print('API ESTIMATE BEFORE INFERENCE', flush=True)
    print(json.dumps(estimate(manifest), indent=2), flush=True)
    for model, prices in manifest['prices'].items():
        print(model, 'pricing source:', prices['source'], 'checked:', prices['checked'], flush=True)


def plan(source=DEFAULT_SOURCE, identifier=SEED_ID, max_rounds=3, max_tokens=32768):
    if not 1 <= max_rounds <= MAX_ROUNDS:
        raise ValueError('Choose one to three review rounds.')
    if not 1024 <= max_tokens <= 32768:
        raise ValueError('Completion cap must be between 1024 and 32768.')
    source = Path(source).resolve()
    source_manifest = read(source / 'manifest.json')
    for name, expected in source_manifest.get('source_sha256', {}).items():
        if digest(BASE / name) != expected:
            raise ValueError('Original one-shot source changed since seed generation: ' + name)
    job = next(j for j in source_manifest['jobs'] if j['id'] == identifier)
    if job['status'] != 'ready_for_simulation' or job['model'] != MODEL:
        raise ValueError('Select an exported GPT-6.1 Sol one-shot seed.')
    old_evaluation = read(source / 'physics_evaluation/evaluation.json')
    old = next(r for r in old_evaluation['records'] if r['id'] == identifier)
    if old['status'] != 'evaluated' or old['analysis']['pass']:
        raise ValueError('This pilot starts from a saved, validly evaluated failure.')
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:4]
    run = STORE / 'runs' / (job['category'] + '_' + job['level'] + '_' + stamp)
    run.mkdir(parents=True)
    bootstrap_core()
    with chdir(BASE):
        prompt, roles, task = generation.task_prompt(job['category'], job['level'])
    (run / 'combined_prompt.txt').write_text(prompt, encoding='utf-8')
    write(run / 'source_roles.json', roles)
    generation.prompts.snapshot(run,job['category'],job['level'])
    seed = Path(job['directory']) / 'design.json'
    shutil.copyfile(seed, run / 'seed_design.json')
    write(run / 'source_record.json', dict(generation=job, evaluation=old))
    write(run / 'original_analysis.json', old['analysis'])
    implementation = [Path(__file__), Path(experiment_api.__file__), Path(__file__).with_name('adaptive_game.py'),
                      ROOT / 'code/observer/BuildArenaObserver.cs', ROOT / 'code/observer/Mod.xml',
                      Path(generation.__file__), Path(generation.single.__file__), Path(console.__file__),
                      Path(original_physics.__file__), *generation.prompts.dependencies()]
    manifest = dict(prompt_version=generation.prompts.VERSION,schema='buildarena-adaptive-v1', status='planned', created=now(), run=str(run),
                    task=task, category=job['category'], level=job['level'], model=MODEL, jev_model=DECIDER,
                    seed_id=identifier, source_run=str(source), max_rounds=max_rounds, max_tokens=max_tokens,
                    tracking_seed=old['tracking_seed'], reviews_used=0, revisions=[], reviews=[], requests=[],
                    source_hashes=sources(), implementation_hashes={str(p): digest(p) for p in implementation},
                    prompt_sha256=digest(run / 'combined_prompt.txt'), seed_design_sha256=digest(run / 'seed_design.json'),
                    api_provider='openai',
                    prices=dict(planning_prices(source_manifest), **{MODEL: experiment_api.openai_prices(MODEL)}),
                    planned_text_bytes=len(prompt.encode()) + seed.stat().st_size + 16000,
                    machine_project=str(BASE / 'datacache' / f'{job["category"]}_{job["level"]}_sol-adapt_{stamp}'),
                    initial_generation_reused=True, rsi_claim=False, http_retries=0,
                    capture='Six views before/after plus six-view during captures every five simulation seconds; during saved locally; post-horizon observation freeze; original scorer unchanged.')
    write(STORE / 'latest.json', dict(run=str(run)))
    save(run, manifest)
    build_revision(run, manifest, 0, read(run / 'seed_design.json'))
    save(run, manifest)
    print_estimate(manifest)
    print('PLANNED RUN:', run, flush=True)
    return run, manifest


def build_revision(run, manifest, index, design):
    directory = run / 'revisions' / f'r{index:02}'
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'design.json', design)
    if 'construction_tree' in design:
        write(directory / 'construction_tree.json', design['construction_tree'])
    mid = 'ad' + hashlib.sha256(str(run).encode()).hexdigest()[:6] + f'r{index}'
    revision = dict(index=index, id=mid, design_path=str(directory / 'design.json'),
                    directory=str(directory), category=manifest['category'], level=manifest['level'],
                    model=model_for(manifest), design=1, machine_id=mid, machine_project=manifest['machine_project'],
                    status='construction_pending')
    manifest['revisions'].append(revision)
    save(run, manifest)  # write intent before executing local construction
    try:
        bootstrap_core()
        generation.parse_response(json.dumps(design), manifest['category'], manifest['level'])
        with chdir(BASE), (directory / 'construction.log').open('w', encoding='utf-8') as log, redirect_stdout(log):
            revision.update(generation.execute_design(design, revision, directory))
    except Exception:
        revision.update(status='construction_failed', error=traceback.format_exc())
        (directory / 'error.txt').write_text(revision['error'], encoding='utf-8')
    if revision['status'] == 'ready_for_simulation':
        if not revision.get('declared_part_count_matches'):
            revision.update(status='construction_failed', error='Declared and actual part counts differ; review required.')
        else:
            try:
                prepare_physics(run, manifest, revision)
            except Exception:
                revision.update(status='preparation_error', error=traceback.format_exc())
                (directory / 'error.txt').write_text(revision['error'], encoding='utf-8')
    event(run, 'construction', revision=index, status=revision['status'], parts=revision.get('parts'))
    save(run, manifest)
    return revision


def prepare_physics(run, manifest, revision):
    """Task adapter: original preprocessing/control protocol, logger and scorer."""
    category, level, mid = manifest['category'], manifest['level'], revision['machine_id']
    directory = Path(revision['directory'])
    saved = directory / 'prepared'; saved.mkdir(exist_ok=True)
    module = importlib.import_module('simulation.simulation_' + category)
    duration = 17 if category == 'support' else 10 if category == 'lift' and level == 'soft' else 30
    with chdir(BASE), (directory / 'prepare.log').open('w', encoding='utf-8') as log, redirect_stdout(log), \
            patch.object(module, 'SavedMachines', str(saved)), patch.object(module, 'run_simulation_sequence', return_value=None):
        random.seed(manifest['tracking_seed'])
        kwargs = dict(machine_json=revision['machine_json'], level=level)
        if category == 'transport': kwargs['control_path'] = revision['control_path']
        module.main(**kwargs)
    simulation_dir = Path(manifest['machine_project']) / 'simulation' / mid
    name = mid + ('_sim_1' if category == 'transport' else '_sim')
    bsg = simulation_dir / (name + '.bsg')
    xml = ET.parse(bsg)
    lua = xml.find("./Data/StringArray[@key='lua_data']")
    source_lua = lua.text
    (directory / 'original.lua').write_text(source_lua, encoding='utf-8')
    lua.text = original_physics.buffered_lua(source_lua, mid, duration)
    (directory / 'instrumented.lua').write_text(lua.text, encoding='utf-8')
    xml.write(bsg, encoding='utf-8', xml_declaration=True)
    revision.update(status='prepared', prepared_bsg=str(bsg), prepared_sha256=digest(bsg),
                    machine_name=name, duration_seconds=duration, simulation_dir=str(simulation_dir),
                    csv_path=str(simulation_dir / ('simulation_log_' + name + '.csv')),
                    tracked_ids=sorted(set(re.findall(r'position_(\w+) =', source_lua))),
                    boolean_ids=sorted(set(re.findall(r'burn_(\w+) =', source_lua))),
                    mass_ids=sorted(set(re.findall(r'"ID_(\w+)", mass_value', source_lua))),
                    environment=required_environment(category, level))


def score_revision(run, revision):
    bootstrap_core()
    raw = original_physics.file_path(Path(revision['capture_dir']) / 'raw_telemetry.txt')
    rows, coverage = original_physics.validate_and_extract(raw.read_text(encoding='utf-8'), revision)
    import csv
    buffer = io.StringIO(newline='')
    csv.writer(buffer).writerows(rows)
    csv_path = original_physics.file_path(revision['csv_path'])
    if csv_path.exists():
        if csv_path.read_text(encoding='utf-8').splitlines() != buffer.getvalue().splitlines():
            raise ValueError('Existing different telemetry preserved; do not rerun this test.')
    else:
        csv_path.write_text(buffer.getvalue(), encoding='utf-8', newline='')
    kwargs = dict(machine_dir=revision['simulation_dir'], verbose=True)
    if revision['category'] == 'transport': kwargs['sim_round'] = 1
    with chdir(BASE), (Path(revision['directory']) / 'scoring.log').open('w', encoding='utf-8') as log, redirect_stdout(log):
        # Original spatial.build reads ./blocks/configs at import time as well
        # as during scoring. A fresh CLI process must import inside BASE too.
        module = importlib.import_module('analyze.sim_' + revision['category'])
        analysis = getattr(module, 'analyze_simulation_' + revision['category'])(**kwargs)
    analysis['pass'] = bool(analysis['pass'])
    write(Path(revision['directory']) / 'analysis.json', analysis)
    revision.update(status='evaluated', analysis=analysis, telemetry=coverage,
                    raw_sha256=digest(raw), csv_sha256=digest(revision['csv_path']))
    event(run, 'physics_scored', revision=revision['index'], analysis=analysis)


def analyze_saved(run):
    """Recover complete saved evidence offline; never instantiate game or API."""
    manifest = read(run / 'manifest.json')
    verify(run, manifest)
    (STORE / 'physics_evaluation').mkdir(parents=True, exist_ok=True)
    with console.exclusive_runner(STORE):
        revision = manifest['revisions'][-1]
        if revision['status'] == 'evaluated':
            print('Already scored; saved result preserved.'); return
        if revision['status'] != 'infrastructure_error':
            raise ValueError('Analyze only recovers an interrupted saved capture; it cannot start physics.')
        images = image_inventory(revision)  # Require all pre/post images first.
        # score_revision independently validates exact telemetry marker/coverage
        # and refuses to replace a different existing CSV.
        score_revision(run, revision)
        revision['images'] = images
        if revision.get('error'):
            revision.setdefault('recovered_errors', []).append(dict(at=now(), error=revision.pop('error')))
        manifest['status'] = 'passed' if revision['analysis']['pass'] else 'physics_ready_for_review'
        save(run, manifest)
        event(run, 'offline_recovery', revision=revision['index'], status=manifest['status'],
              raw_sha256=revision['raw_sha256'], csv_sha256=revision['csv_sha256'])
        print('Recovered saved physics; no game input or API calls.', flush=True)
        print(json.dumps(dict(status=manifest['status'], analysis=revision['analysis'],
                              telemetry=revision['telemetry'], images=len(images)), indent=2))


def image_inventory(revision):
    directory = Path(revision.get('capture_dir', ''))
    if not revision.get('capture_dir'):
        return []
    images = []
    for phase in ('before', 'after'):
        metadata = directory / (phase + '.json')
        if not original_physics.file_path(metadata).is_file():
            raise ValueError('Missing camera metadata: ' + str(metadata))
        root = read(metadata)
        for item in root['images']:
            path = Path(item['path'])
            # Never attach an image from outside this candidate's capture folder.
            image = original_physics.file_path(path)
            if image.resolve().parent != original_physics.file_path(directory).resolve() or path.suffix != '.png':
                raise ValueError('Invalid image reference in camera metadata.')
            if image.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n':
                raise ValueError('Capture is not a PNG.')
            images.append(dict(phase=phase, view=item['view'], path=str(path), sha256=digest(path),
                               revision=revision['index'], coordinate_system=root.get('coordinate_system')))
    if len(images) != 12 or {(x['phase'], x['view']) for x in images} != {(p,v) for p in ('before','after') for v in VIEWS}:
        raise ValueError('Expected all six views in each pre/post capture.')
    return images


def program_summary(design):
    lists = [(c['name'], c['operations']) for c in design.get('components', [])]
    if 'operations' in design: lists.append(('machine', design['operations']))
    if 'assembly_operations' in design: lists.append(('assembly', design['assembly_operations']))
    return dict(summary=design.get('summary'), expected_parts=design.get('expected_parts'), checks=design.get('checks'),
                repair_notes=design.get('repair_notes'), components=[dict(name=name, operations=len(ops),
                op_counts=dict(Counter(o['op'] for o in ops)), key_operations=[o for o in ops if o['op'] in
                ('start','add_machine','rotate_machine','shift_machine','connect_blocks')][:24]) for name,ops in lists])


def evidence(manifest):
    revision = manifest['revisions'][-1]
    last_tested = next((r for r in reversed(manifest['revisions']) if r['status'] == 'evaluated'), None)
    design = read(revision['design_path'])
    result = dict(task=manifest['task'], category=manifest['category'], level=manifest['level'],
                  current_revision=revision['index'], construction_status=revision['status'],
                  construction_error=revision.get('error', '')[-7000:], program=program_summary(design),
                  reviews_remaining=manifest['max_rounds'] - manifest['reviews_used'],
                  latest_review_errors=[r['repair_error'][-2500:] for r in manifest['reviews'][-2:] if r.get('repair_error')],
                  history=[dict(revision=r['index'], status=r['status'], analysis=r.get('analysis'),
                                construction_error=r.get('error', '')[-1600:]) for r in manifest['revisions']],
                  limitations=['Tracked positions are not complete joint/stress telemetry.',
                               'Cannon burning flags describe heating, not direct proof of firing.',
                               'Screenshot paths are references; this Jev request contains NO images.'])
    if last_tested:
        result['last_valid_physics'] = dict(revision=last_tested['index'], analysis=last_tested['analysis'],
                                          telemetry=last_tested['telemetry'], images=image_inventory(last_tested))
    compact = json.dumps(design, ensure_ascii=False, separators=(',', ':'))
    # Small programs are supplied in full; larger programs retain the explicit summary.
    result['full_program_included'] = len(compact.encode()) <= 10000
    if result['full_program_included']: result['construction_program'] = design
    return result


def jev_payload(manifest):
    state = evidence(manifest)
    for image in state.get('last_valid_physics', {}).get('images', []):
        image.pop('path', None)  # local file paths are not visual evidence
    payload = dict(model=DECIDER, state=state, questions=dict(next_action=dict(type='choice',
        instructions='Choose the next action for this exact construction/physics state. You have not seen the screenshots. '
        'Request visual repair when geometry, assembly orientation, heating placement, motion or separation needs visual '
        'inspection. Use text repair when the supplied program/error/results support a concrete correction. '
        'Abandon when no useful intervention is justified. Do not override official scoring or infer hidden physical facts.',
        criteria=dict(REPAIR_TEXT='Ask GPT-6.1 Sol to diagnose and return one targeted repair using text evidence.',
                      REPAIR_VISUAL='Ask GPT-6.1 Sol to investigate the saved before/after views and return a targeted repair in the same call.',
                      ABANDON='Stop this design and retain its failed result.'))))
    if not state.get('last_valid_physics', {}).get('images'):
        # Construction can fail before a structure exists to photograph. Do not
        # offer a paid visual call with nonexistent evidence.
        payload['questions']['next_action']['criteria'].pop('REPAIR_VISUAL')
        payload['questions']['next_action']['instructions'] += ' No valid tested images exist; visual repair is unavailable.'
    if len(json.dumps(payload).encode()) > 32000:
        state.pop('construction_program', None); state['full_program_included'] = False
        state['construction_error'] = state['construction_error'][-2000:]
        state['history'] = [dict(revision=r['index'], status=r['status'], analysis=r.get('analysis')) for r in manifest['revisions']]
    if len(json.dumps(payload).encode()) > 32000:
        raise ValueError('Jev evidence exceeds the planned 32KB limit; no request sent.')
    return payload


def repair_payload(run, manifest, visual):
    revision = manifest['revisions'][-1]
    state = evidence(manifest)
    if 'construction_program' in state:
        state['construction_program'] = generation.prompts.program_for_model(state['construction_program'])
    instruction = (
        'ADAPTIVE REPAIR: The source one-shot prompt below supplies the original task, materials, tools and output schema. '
        'This call is ONE bounded repair response using explicitly supplied evidence. '
        'Diagnose from actual evidence and make targeted changes, preserving unaffected structure where feasible. '
        'Return a COMPLETE replacement JSON construction program in the SAME task-specific schema, not Python or BSG/XML. '
        'Do not change the evaluator, firing protocol, ballast, tracking, game settings or task. '
        'Lift/hard MUST retain independently built engine and chassis and actual cross-component braces. '
        'Add repair_notes with diagnosis, evidence_basis, changed_components, expected_observable_effect and uncertainties. '
        'Names/checks are model claims, not verified facts. Burning means heat state, not firing confirmation. '
        'Images use Unity world Y-up while construction uses Z-up. If images belong to an earlier tested revision '
        'than the current failed construction, do not label them images of the current revision. '
        'No hidden file access: all usable evidence is included below.\n\n'
    )
    text = instruction + (run / 'combined_prompt.txt').read_text(encoding='utf-8')
    text += '\n\nCURRENT COMPLETE PROGRAM:\n' + generation.prompts.program_text_for_model(revision['design_path'])
    text += '\n\nOBSERVED EVIDENCE:\n' + json.dumps(state, ensure_ascii=False, default=str)
    content = [dict(type='text', text=text)]
    attached = []
    if visual:
        images = state.get('last_valid_physics', {}).get('images', [])
        if not images:
            raise ValueError('Visual repair requested but no valid pre/post images exist. No paid request sent.')
        for image in images:
            path = Path(image['path'])
            if digest(path) != image['sha256']: raise ValueError('Image changed before upload.')
            content.append(dict(type='text', text=f"Tested revision {image['revision']} / {image['phase']} / {image['view']}"))
            content.append(dict(type='image_url', image_url=dict(url='data:image/png;base64,' + base64.b64encode(original_physics.file_path(path).read_bytes()).decode(), detail='high')))
            attached.append(image)
    # Additional evidence: bounded original compiler trace, not all accumulated conversation.
    trace = Path(revision['directory']) / 'assembly_operations.jsonl'
    if trace.exists(): content[0]['text'] += '\n\nRECENT EXECUTION TRACE:\n' + trace.read_text(encoding='utf-8')[-10000:]
    payload = dict(model=model_for(manifest), messages=[dict(role='user', content=content)], max_tokens=manifest['max_tokens'],
                   provider=dict(require_parameters=True), stream=False)
    return payload, attached


def request(run, manifest, name, endpoint, payload, key):
    """Durable intent -> one HTTP attempt -> durable raw response. Never resend on resume."""
    if manifest.get('decision_policy')=='gpt_only' and payload.get('model')==DECIDER:
        raise ValueError('Jev is disabled for this GPT-only experiment; no request sent.')
    directory = run / 'requests' / name; directory.mkdir(parents=True, exist_ok=True)
    response_path = directory / 'response.json'
    if response_path.is_file():
        data = read(response_path)
        existing = next((r for r in manifest['requests'] if r['name'] == name), None)
        if existing:
            experiment_api.record_usage(existing, data, manifest.get('prices', {}).get(existing['model']))
            save(run, manifest)
        return data
    if (directory / 'started.json').exists():
        raise RuntimeError('Unresolved previous HTTP attempt: ' + name + '. Inspect before any manual retry; no duplicate was sent.')
    ensure_not_stopped(run)
    selected_model = model_for(manifest)
    if payload['model'] not in (selected_model, DECIDER): raise ValueError('Unplanned model; no request sent.')
    limit = manifest['max_rounds']
    if payload['model'] == DECIDER and manifest.get('decision_policy') == 'strategy_v2':
        limit = manifest.get('max_jev_requests', 2 * manifest['max_rounds'])
        if type(limit) is not int or not 1 <= limit <= 2 * manifest['max_rounds']:
            raise ValueError('Invalid bounded Jev request allowance.')
    if sum(r['model'] == payload['model'] for r in manifest['requests']) >= limit:
        raise ValueError('Hard per-model request limit reached; no request sent.')
    if payload['model'] == selected_model:
        content = payload['messages'][0]['content']
        byte_count = sum(len(p['text'].encode()) for p in content if p['type'] == 'text')
        image_count = sum(p['type'] == 'image_url' for p in content)
        preview = estimate(manifest, byte_count, image_count)
        if byte_count + image_count * 8192 + manifest['max_tokens'] > int(manifest['prices'][selected_model].get('context_length') or 1050000):
            raise ValueError('Conservative context allowance exceeded; no paid request sent.')
        print('Current repair planning estimate:', json.dumps(preview), flush=True)
    logical_model = payload['model']
    provider = 'openrouter' if logical_model == DECIDER else experiment_api.provider_for(manifest)
    if logical_model == DECIDER:
        if endpoint != experiment_api.DECISIONS:
            raise ValueError('Jev requests must use the OpenRouter Decisions endpoint.')
    elif provider == 'openai':
        endpoint, payload = experiment_api.chat_request(provider, payload)
    write(directory / 'request.json', payload)
    write(directory / 'started.json', dict(at=now(), endpoint=endpoint, retries=0))
    info = dict(name=name, model=logical_model, api_provider=provider, started=now(), status='attempted',
                request_sha256=digest(directory / 'request.json'))
    manifest['requests'].append(info); save(run, manifest)
    event(run, 'request_started', name=name, model=logical_model)
    import httpx
    began = time.monotonic()
    try:
        ensure_not_stopped(run)
        if logical_model == DECIDER and manifest.get('decision_policy') in ('jev_evidence_v1', 'jev_frames_v1', 'jev_frames_v2'):
            from phase_router import decision_http
            status, body = decision_http(payload, key)
        elif logical_model == selected_model and (provider == 'openai' or manifest.get('http_transport')=='bounded_json_http_v1'):
            from bounded_openrouter import post_json
            status,body=post_json(endpoint,payload,key,directory,total_seconds=manifest.get('http_total_timeout',900),label=f"{payload['model']} {name}")
        else:
            with httpx.Client(timeout=httpx.Timeout(900, connect=30), follow_redirects=False) as client:
                response = client.post(endpoint, json=payload, headers={'Authorization': 'Bearer ' + key})
            status,body=response.status_code,response.text
        info.update(seconds=time.monotonic() - began, http_status=status)
        # Headers/keys are never persisted. Sanitize even an unexpected echoed secret.
        body = body.replace(key, '[REDACTED]')
        (directory / 'response.txt').write_text(body, encoding='utf-8')
        if status != 200:
            info['status'] = 'http_error'
            raise RuntimeError(f'{name}: HTTP {status}; no retry. See sanitized response.txt.')
        data = json.loads(body)
        if data.get('error'): raise ValueError('Provider returned an error object; raw response retained.')
        write(response_path, data)
        experiment_api.record_usage(info, data, manifest.get('prices', {}).get(logical_model))
        return data
    except BaseException as error:
        if info['status'] == 'attempted': info['status'] = 'unresolved_or_invalid'
        info.update(error_type=type(error).__name__,error=str(error).replace(key,'[REDACTED]')[:2000])
        raise
    finally:
        info.setdefault('seconds',time.monotonic()-began)
        save(run, manifest)
        event(run, 'request_ended', **info)


def parse_action(body, allowed=ACTIONS):
    answer = body['answers']['next_action']
    choice = answer['choice']
    if choice not in allowed: raise ValueError('Unsupported Jev decision.')
    probabilities = answer.get('probabilities')
    if not isinstance(probabilities, dict) or any(k not in probabilities for k in allowed):
        raise ValueError('Jev did not return probabilities for all permitted actions.')
    if any(type(v) not in (int,float) or not 0 <= v <= 1 for v in probabilities.values()):
        raise ValueError('Invalid Jev probabilities.')
    return dict(action=choice, probabilities=probabilities, confidence=answer.get('confidence'))


def parse_repair(body, category, level, representation='operations'):
    choice = body['choices'][0]
    if choice.get('finish_reason') != 'stop':
        raise ValueError('Repair did not finish normally; retained without a retry.')
    content = choice['message'].get('content')
    if not isinstance(content, str): raise ValueError('Repair response is not text JSON.')
    if representation == 'construction_tree_v1':
        from buildarena_tree import parse_response
    else:
        parse_response = generation.parse_response
    design = parse_response(content, category, level)
    notes = design.get('repair_notes')
    required = {'diagnosis', 'evidence_basis', 'changed_components', 'expected_observable_effect', 'uncertainties'}
    if not isinstance(notes, dict) or not required <= notes.keys():
        raise ValueError('Repair must include diagnosis, evidence and intended changes.')
    return design


def run_workflow(run, *, game_ready=False, refresh_prices=True, physics_only=False):
    if read(run / 'manifest.json').get('decision_policy') in (
            'strategy_v2', 'gpt_only', 'jev_evidence_v1', 'jev_frames_v1', 'jev_frames_v2'):
        from strategy_workflow import run_strategy
        return run_strategy(run, game_ready=game_ready, physics_only=physics_only)
    if not game_ready: raise ValueError('Supply --game-ready after checking stopped physics, Lua hidden, editor closed, speed 100%.')
    manifest = read(run / 'manifest.json'); verify(run, manifest)
    if manifest['status'] in ('passed','abandoned','round_limit'):
        print('Already terminal:', manifest['status']); return
    if any(r['status'] in ('running','infrastructure_error','preparation_error') for r in manifest['revisions']):
        raise RuntimeError('A physics attempt was interrupted. Inspect/recover its raw files; it will not automatically rerun.')
    if any(r['status'] == 'construction_pending' for r in manifest['revisions']):
        raise RuntimeError('A local construction attempt was interrupted. Inspect partial artifacts before continuing.')
    if refresh_prices and not physics_only:
        import httpx
        try:
            catalog = generation.api_catalog()
            if experiment_api.provider_for(manifest) == 'openrouter':
                manifest['prices'][model_for(manifest)] = generation.prices_for(catalog, model_for(manifest))
            for item in catalog:
                if item['id'] == DECIDER: manifest['prices'][DECIDER] = generation.prices_for(catalog, DECIDER)
        except (httpx.HTTPError, OSError, ValueError, KeyError, StopIteration):
            print('Public price refresh unavailable; using the visible dated planning rates.', flush=True)
    key = jev_key = None
    if physics_only:
        print('Physics/camera verification only: USD 0; no API key loaded or inference sent.', flush=True)
    else:
        print_estimate(manifest)
        provider = experiment_api.provider_for(manifest)
        key = experiment_api.api_key(provider)
        jev_key = key if provider == 'openrouter' else experiment_api.api_key('openrouter')
    from adaptive_game import AdaptiveGame
    with AdaptiveGame(run) as game:
        manifest['status'] = 'running'; save(run, manifest)
        while True:
            ensure_not_stopped(run)
            # A crash after durable construction but before closing its review
            # must not relabel old HTTP/image evidence using the next revision.
            unfinished = next((r for r in manifest['reviews'] if not r.get('completed')), None)
            if unfinished and any(r['index'] == unfinished['round'] for r in manifest['revisions']):
                unfinished.update(completed=now(), recovered='Existing durable construction result retained.')
                save(run, manifest)
            revision = manifest['revisions'][-1]
            if revision['status'] == 'preparation_error':
                manifest['status'] = 'infrastructure_error'; save(run, manifest)
                raise RuntimeError('Physics preparation failed; no model review should diagnose the harness. See error.txt.')
            if revision['status'] == 'prepared':
                revision['status'] = 'running'; save(run, manifest)
                try:
                    game.evaluate(revision)
                    score_revision(run, revision)
                    revision['images'] = image_inventory(revision)
                except BaseException:
                    revision.update(status='infrastructure_error', error=traceback.format_exc())
                    manifest['status'] = 'infrastructure_error'; save(run, manifest)
                    raise
                save(run, manifest)
            if revision.get('analysis', {}).get('pass'):
                manifest['status'] = 'passed'; break
            if physics_only:
                manifest['status'] = 'physics_ready_for_review'; break
            # Resume the same review using its saved raw response, never another request.
            pending = next((r for r in manifest['reviews'] if not r.get('completed')), None)
            if pending is None and manifest['reviews_used'] >= manifest['max_rounds']:
                manifest['status'] = 'round_limit'; break
            if pending is None:
                number = manifest['reviews_used'] + 1
                pending = dict(round=number, input_revision=revision['index'], started=now())
                manifest['reviews'].append(pending); manifest['reviews_used'] = number
                save(run, manifest)
            number = pending['round']
            print(f'REVIEW {number}/{manifest["max_rounds"]}: Jev deciding text repair / visual repair / abandon.', flush=True)
            decision_payload = jev_payload(manifest)
            body = request(run, manifest, f'review_{number:02}_jev', experiment_api.DECISIONS, decision_payload, jev_key)
            available = decision_payload.get('questions', {}).get('next_action', {}).get('criteria', ACTIONS)
            pending.update(parse_action(body, tuple(available))); save(run, manifest)
            if pending['action'] == 'ABANDON':
                pending['completed'] = now(); manifest['status'] = 'abandoned'; break
            payload, images = repair_payload(run, manifest, pending['action'] == 'REPAIR_VISUAL')
            pending['attached_images'] = images; save(run, manifest)
            print(f'  Sol repair: {len(images)} images; one request, no automatic retries.', flush=True)
            repaired = request(run, manifest, f'review_{number:02}_sol', 'https://openrouter.ai/api/v1/chat/completions', payload, key)
            try:
                design = parse_repair(repaired, manifest['category'], manifest['level'])
                before = read(revision['design_path'])
                diff = dict(before_sha256=digest(revision['design_path']), after_program=design,
                            summary_before=program_summary(before), summary_after=program_summary(design))
                write(run / 'requests' / f'review_{number:02}_sol' / 'change_record.json', diff)
                if not any(r['index'] == number for r in manifest['revisions']):
                    build_revision(run, manifest, number, design)
            except (ValueError, KeyError, TypeError, json.JSONDecodeError):
                pending['repair_error'] = traceback.format_exc()
                # Malformed output consumes a review. Preserve current valid program.
                event(run, 'repair_invalid', review=number, error=pending['repair_error'])
            pending['completed'] = now(); save(run, manifest)
        manifest['finished'] = now(); save(run, manifest)
        print('FINISHED:', manifest['status'], 'reviews:', manifest['reviews_used'], flush=True)


def report(run, manifest=None):
    manifest = manifest or read(run / 'manifest.json')
    initial = manifest.get('initial_request')
    origin = 'Initial one-shot generation reused, not charged again.' if manifest.get('initial_generation_reused', True) else 'Fresh one-shot generation; initial request included in accounting.'
    lines = ['# Adaptive BuildArena pilot', '', f"Status: {manifest['status']}; task: {manifest['category']}/{manifest['level']}; seed: {manifest['seed_id']}.",
             f"Reviews used: {manifest['reviews_used']}/{manifest['max_rounds']}. {origin}", '',
             '| Revision | State | Parts | Official pass | Indicator | Before/after views | During views saved |', '|---|---|---|---|---|---|---|']
    key = 'ballast_max_weight_at_threshold' if manifest['category']=='support' else 'max_transport_distance' if manifest['category']=='transport' else 'effective_propulsion_force' if manifest['level']=='soft' else 'max_height'
    for r in manifest['revisions']:
        a = r.get('analysis', {})
        lines.append(f"| {r['index']} | {r['status']} | {r.get('parts','—')} | {a.get('pass','—')} | {a.get(key,'—')} | {len(r.get('images',[]))} | {r.get('during_capture',{}).get('image_count',0)} |")
    requests = manifest.get('initial_request_history', []) + manifest['requests'] + ([initial] if initial else [])
    costs = [q.get('usage',{}).get('cost') for q in requests if isinstance(q.get('usage'),dict)]
    known = [Decimal(str(x)) for x in costs if x is not None]
    estimates = [Decimal(q['estimated_cost_usd']) for q in requests if q.get('estimated_cost_usd') is not None]
    lines.extend(['', f"API attempts: {len(requests)}. Reported cost USD {sum(known)}. Estimated OpenAI token cost USD {sum(estimates)}.",
                  'Revisions are adaptive attempts on ONE task instance, not independent benchmark samples or evidence of held-out transfer.',
                  'Original telemetry/scorers are unchanged. Before/after views feed visual repair; timed during views are saved locally with observer-clock metadata. Rendering adds wall-clock overhead; hidden/internal details may remain occluded.',
                  'See manifest.json, events.jsonl, requests/, revisions/ and captures/ for complete evidence.'])
    (run / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    # Portable cases, not promoted universal rules or automatic held-out RAG.
    experiences = []
    for revision in manifest['revisions']:
        if revision['status'] != 'evaluated': continue
        program = read(revision['design_path'])
        experiences.append(dict(schema='buildarena-experience-v1', run=str(run),
             category=manifest['category'], level=manifest['level'], task=manifest.get('task'),
             revision=revision['index'], program_sha256=digest(revision['design_path']),
             program_summary=program_summary(program), analysis=revision['analysis'],
             images=revision.get('images', []), parent_revision=revision['index']-1 if revision['index'] else None,
             status='observed_case_not_general_rule', limitations=['Single adaptive trajectory; transfer not tested.']))
    write(run / 'experience_records.json', experiences)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['plan','check','physics','analyze','run','status','stop'])
    parser.add_argument('--run-dir')
    parser.add_argument('--source-run', default=str(DEFAULT_SOURCE))
    parser.add_argument('--source-id', default=SEED_ID)
    parser.add_argument('--max-rounds', type=int, default=3)
    parser.add_argument('--max-tokens', type=int, default=32768)
    parser.add_argument('--game-ready', action='store_true')
    args = parser.parse_args()
    if args.stage == 'plan':
        plan(args.source_run, args.source_id, args.max_rounds, args.max_tokens); return
    run = resolve_run(args.run_dir)
    if args.stage == 'stop':
        (run / 'STOP').write_text(now(), encoding='utf-8')
        print('STOP saved. Current HTTP request may finish; no later request or physics test should start.'); return
    manifest = read(run / 'manifest.json')
    if args.stage == 'status':
        report(run, manifest)
        print(json.dumps(dict(run=str(run), status=manifest['status'], reviews=manifest['reviews_used'],
                             requests=manifest['requests'], revisions=[{k:r.get(k) for k in ('index','status','parts','analysis')} for r in manifest['revisions']]), indent=2))
    elif args.stage == 'analyze':
        analyze_saved(run)
    elif args.stage == 'check':
        verify(run, manifest)
        from adaptive_game import ObserverBridge
        reply = ObserverBridge().command('ping')
        print('Observer:', reply)
        if reply.get('simulating','').lower() == 'true': raise ValueError('Stop physics before Run.')
        print_estimate(manifest)
        print('Checks passed. No inference or simulation started.')
    else:
        run_workflow(run, game_ready=args.game_ready, physics_only=args.stage=='physics')


if __name__ == '__main__':
    main()
