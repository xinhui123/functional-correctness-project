"""One Jev-guided Sol repair for each of 45 archived BesiegeField machines."""

import argparse
from collections import Counter
from decimal import Decimal
import json
import math
from pathlib import Path
import uuid

import besiegefield_online as online
import numpy as np


core = online.core
native = online.native
tasks = online.tasks
suite = online.suite
api = online.experiment_api
read, write, save = online.read, online.write, online.save
canonical, signature = online.skills.canonical, online.skills.signature
ROOT = core.ROOT
RUN = ROOT / 'outputs/bf_jev45'
SOURCES = (
    ROOT / 'outputs/bf30/20261202_172036_647e6e',
    ROOT / 'outputs/besiegefield_suite/sol25_20261119_180638_da3e6',
)
LEVELS = ('jump/jump_level1', 'lift/lift_level1', 'lift/lift_level5',
          'cogplate/cogplate_level0', 'cogplate/cogplate_level1')
PROTOCOL = 'besiegefield-jev-repair-v1'
JEV_MODEL = 'typesafe/jev-1.14'
JEV_INPUT_RATE = Decimal('0.042') / 1_000_000
# A UTF-8 byte allowance comfortably below the model's 262,144-token context.
JEV_REQUEST_BYTES = 250_000
SOL_OUTPUT_TOKENS = online.BUILDER_TOKENS
TOP_TARGETS = 3
TRACE_FIELDS = ('phase', 'tick', 't', 'block_type', 'alive', 'x', 'y', 'z',
                'qx', 'qy', 'qz', 'qw', 'speed', 'angular_speed')
METRIC_CONTRACT = ('level_sha256', 'duration_ticks', 'controls', 'scene_signature',
                   'base_program', 'WHEEL_AUTO_ON', 'block_limitations')
TRACE_FILES = ('samples.jsonl', 'events.jsonl', 'outcome.json', 'images.jsonl')


def byte_count(value):
    return len(canonical(value).encode('utf-8'))


def spawn_offset(run, manifest, setting):
    if isinstance(manifest['smokes'], dict):
        smoke = manifest['smokes'][setting['id']]
        if not smoke['passed']:
            raise ValueError(f"Missing successful scene check for {setting['id']} in {run}.")
        return smoke['ground_offset']
    if setting['id'] != LEVELS[0]:
        return 0.0
    # The November suite added the platform top to the exported machine height.
    scene = read(run / 'scene_inventory' / (setting['level_name'] + '.json'))
    return next(entity['max_y'] for entity in scene if entity['id'] == '6786419917733318148')


def source_cases(settings):
    cases = {}
    eligible = 0
    for run in SOURCES:
        manifest = read(run / 'manifest.json')
        if manifest['status'] != 'completed':
            raise ValueError(f'Source campaign is incomplete: {run}')
        for level in LEVELS:
            original, setting = manifest['settings'][level], settings[level]
            if any(original[k] != setting[k] for k in METRIC_CONTRACT):
                raise ValueError(f'Scene, controls or construction contract changed: {run.name}/{level}')
            ground = spawn_offset(run, manifest, original)
            for job in (j for j in manifest['jobs'] if j['task'] == level):
                for revision in job['revisions']:
                    if revision['status'] != 'evaluated' or revision['analysis']['native_scene_win']:
                        continue
                    eligible += 1
                    program = revision['program']
                    digest = signature([level, setting['level_sha256'], setting['duration_ticks'],
                                        setting['controls'], program])
                    if digest in cases:
                        continue
                    capture = Path(revision['capture_dir']).resolve()
                    if not capture.is_relative_to(run):
                        raise ValueError(f'Source capture is outside its campaign: {capture}')
                    cases[digest] = dict(task=level, design_sha256=digest, program=program,
                        source_run=run.name, source_design=job['id'], source_revision=revision['index'],
                        capture_dir=str(capture), capture_profile=manifest.get('capture_profile'),
                        original_analysis=revision['analysis'], ground_offset=ground,
                        source_target_ids=original['target_ids'],
                        evidence_hashes={name: core.sha(capture / name) for name in TRACE_FILES})
    counts = Counter(case['task'].split('/')[0] for case in cases.values())
    if eligible != 61 or counts != {'jump': 18, 'lift': 18, 'cogplate': 9}:
        raise ValueError(f'Expected 45 unique machines from 61 failures, found {dict(counts)} from {eligible}.')
    ordered = sorted(cases.values(), key=lambda case: LEVELS.index(case['task']))
    return [dict(case, id=f'{i:02}') for i, case in enumerate(ordered, 1)]


def trace_columns(series):
    # All objects share the same clock. A scalar represents a constant column.
    columns = {}
    float32_columns = []
    for i, name in enumerate(TRACE_FIELDS[3:], 3):
        values = [row[i] for row in series]
        constant = all(value == values[0] for value in values)
        stored = values[:1] if constant else values
        if name not in ('block_type', 'alive'):
            native_values = np.asarray(stored, dtype=np.float32)
            if native_values.tolist() == stored:
                # Shorter decimal spellings carry the same Unity Float32 data.
                compact = [float(v) for v in native_values.astype(str)]
                if (byte_count(compact) < byte_count(stored)
                        and np.asarray(compact, dtype=np.float32).tolist() == stored):
                    stored = compact
                    float32_columns.append(name)
        columns[name] = stored[0] if constant else stored
    return dict(values=columns, float32_columns=float32_columns)


def evidence(case, setting):
    capture = Path(case['capture_dir'])
    if any(core.sha(capture / name) != digest for name, digest in case['evidence_hashes'].items()):
        raise ValueError(f'Archived simulation evidence changed: {capture}')
    outcome = read(capture / 'outcome.json')
    fixed_ticks = sorted({*range(4, outcome['ticks'] + 1, 4), outcome['ticks']})
    expected_ticks = [('initial', 0), *(('fixed', tick) for tick in fixed_ticks), ('terminal', outcome['ticks'])]
    blocks = {str(b['order_id']): [] for b in case['program']}
    entities = {str(identity): [] for identity in case['source_target_ids']}
    rows = native.jsonl(capture / 'samples.jsonl')
    if (outcome['won'] or not outcome['complete'] or outcome['ticks'] != setting['duration_ticks']
            or outcome['scene_signature'] != setting['scene_signature']
            or outcome['expected_parts'] != len(blocks) or outcome['samples'] != len(rows)
            or not math.isclose(outcome['fixed_delta'], .01, abs_tol=1e-6)):
        raise ValueError(f'Incomplete or incompatible source simulation: {capture}')
    for row in rows:
        if set(row) != set(TRACE_FIELDS) | {'kind', 'index', 'entity_id'}:
            raise ValueError(f'Unexpected telemetry fields: {capture}')
        values = [row[field] for field in TRACE_FIELDS]
        if row['kind'] == 'part':
            blocks[str(row['index'])].append(values)
        elif row['kind'] == 'entity':
            entities[str(row['entity_id'])].append(values)
        else:
            raise ValueError(f'Unknown telemetry row type: {capture}')
    clock = [row[:3] for row in blocks['0']]
    if ([(phase, tick) for phase, tick, _ in clock] != expected_ticks
            or any([row[:3] for row in series] != clock for series in (*blocks.values(), *entities.values()))):
        raise ValueError(f'Missing or duplicate physics samples: {capture}')
    images = tasks.repair_images(capture, count=online.REPAIR_IMAGES, capture_profile=case['capture_profile'])
    catalogue = core.upstream()[0].BLOCKPROPERTY
    types = {str(block['id']) for block in case['program']}
    context = dict(task=case['task'], objective=setting['deafult_prompt'],
                   controls=setting['controls'], permitted_block_types=setting['block_limitations'],
                   block_type_names={key: catalogue[key]['name'] for key in types},
                   duration_ticks=setting['duration_ticks'], prior_construction_tree=case['program'],
                   prior_analysis=case['original_analysis'], termination=outcome,
                   game_events=native.jsonl(capture / 'events.jsonl'),
                   sample_clock_columns=['phase', 'tick', 't'], sample_clock=clock,
                   trace_encoding=('Each values field is aligned to sample_clock. Scalars repeat at every '
                                   'sample. Arrays provide one value per sample. Decimals in float32_columns '
                                   'reconstruct the exact archived values when cast to Unity Float32.'),
                   scene_entity_traces={key: trace_columns(series) for key, series in entities.items()},
                   units='Unity world coordinates, Y up. Time in simulation seconds. Angular speed in radians/sec.',
                   unavailable_samples='When alive is false, pose and speed fields are placeholders.')
    return context, {key: trace_columns(series) for key, series in blocks.items()}, images


def jev_requests(context, blocks, setting):
    fixed_count = max(1, len(setting['base_program']))
    fixed = {str(i): blocks[str(i)] for i in range(fixed_count)}
    state = dict(context, fixed_block_traces=fixed, candidate_block_traces={})
    parts = state['candidate_block_traces']
    questions = {}

    def request():
        return dict(model=JEV_MODEL, state=dict(state, candidate_block_traces=dict(parts)),
                    questions=dict(questions))

    shared_bytes = used = byte_count(request())
    for identity, trace in blocks.items():
        if identity in fixed:
            continue
        question_id = 'block_' + identity
        question = dict(type='noul', instructions=(
            f'Using the task and recorded trajectory of block index {identity}, does the observed '
            'failure give a concrete reason to change this block or its attachment during repair? '
            'Use the attachment tree, timed controls and outcome. Treat lack of evidence as weak support. '
            'Judge evidence for targeting this block, without guessing the result of an untested edit.'),
            criteria={'true': 'The observed behaviour supports targeting this block or its attachment.',
                      'false': 'The recorded evidence provides no concrete reason to target this block.'})
        # Each new key adds its JSON entry and, for a nonempty batch, two commas.
        entry_bytes = byte_count({identity: trace}) + byte_count({question_id: question}) - 4
        if shared_bytes + entry_bytes > JEV_REQUEST_BYTES:
            raise ValueError(f'One complete block trace and context exceed the request allowance: {identity}')
        if questions and used + entry_bytes + 2 > JEV_REQUEST_BYTES:
            yield request()
            parts.clear()
            questions.clear()
            used = shared_bytes
        used += entry_bytes + (2 if questions else 0)
        parts[identity], questions[question_id] = trace, question
    if questions:
        yield request()


def rank_targets(batches):
    scores = {}
    for payload, reply in batches:
        answers = reply.get('answers', {})
        if not isinstance(answers, dict) or answers.keys() != payload['questions'].keys():
            raise ValueError('Jev returned missing or unexpected block answers.')
        for name, answer in answers.items():
            score = answer.get('noul') if isinstance(answer, dict) else None
            if (type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1
                    or answer.get('type') != 'noul'):
                raise ValueError(f'Invalid Jev yes probability for {name}.')
            index = int(name.removeprefix('block_'))
            if index in scores:
                raise ValueError(f'Duplicate Jev decision for block {index}.')
            scores[index] = score
    ranked = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))
    return dict(ranked=[dict(index=index, probability=score) for index, score in ranked],
                selected=[index for index, _ in ranked[:TOP_TARGETS]])


def repair_prompt(context, blocks, ranking, images, setting, case):
    chosen = {str(i): blocks[str(i)] for i in ranking['selected']}
    data = dict(context, selected_jev_targets=ranking['ranked'][:TOP_TARGETS],
                selected_block_traces=chosen, archived_export_ground_offset_m=case['ground_offset'],
                frames=[{k: v for k, v in image.items() if k not in ('path', 'sha256')} for image in images])
    return (native.task_prompt(setting)
            + '\nRepair this particular archived machine. Start with the selected block indices in the '
              'previous tree. Jev probabilities rank evidence for repair targets. Use the simulation evidence '
              'to choose targeted edits. Adjust connected parts when needed and preserve unrelated structure '
              'where feasible. Keep the supplied scene, preset controls, and immutable board blocks. Return '
              'one complete corrected construction tree that obeys the supplied DSL.\n'
            + canonical(data))


def score_case(run, manifest, case, payloads, key):
    revision_dir = run / 'designs' / case['id']
    batches = []
    for number, payload in enumerate(payloads, 1):
        online.stop_check(run)
        batch = f'{number:02}'
        attempt = 1
        # Explicit account and rate-limit rejections can be retried on the next launch.
        while True:
            token = batch if attempt == 1 else f'{batch}-a{attempt}'
            folder = revision_dir / 'requests' / f'{token}-jev'
            record = next((r for r in manifest['requests'] if r['directory'] == str(folder)), None)
            if not record or record.get('http_status') not in (401, 402, 403, 429):
                break
            attempt += 1
        reply = suite.jev_request(run, manifest, case, token, payload, key)
        batches.append((payload, reply))
    ranking = rank_targets(batches)
    if not ranking['selected']:
        raise ValueError(f"No editable repair targets for case {case['id']}.")
    write(revision_dir / 'jev_ranking.json', ranking)
    return ranking


def compile_repair(run, case, setting, revision):
    folder = run / 'designs' / case['id'] / 'revisions/1'
    token = 'bfj_' + uuid.uuid4().hex[:12]
    revision.update(native.compile_candidate(revision['program'], setting, folder, token,
                                             ground=case['ground_offset']))


def run_case(run, manifest, case, setting, game, jev_key, sol_key):
    folder = run / 'designs' / case['id']
    if 'repair' not in case:
        context, blocks, images = evidence(case, setting)
        ranking = score_case(run, manifest, case, jev_requests(context, blocks, setting), jev_key)
        prompt = repair_prompt(context, blocks, ranking, images, setting, case)
        result = online.request_model(run, manifest, folder / 'requests/sol', sol_key,
                                      tasks.system_prompt(setting), prompt, images=images,
                                      label=f"{case['id']} Jev-guided Sol repair", output_tokens=SOL_OUTPUT_TOKENS)
        revision = dict(index=1, status='construction_failed', jev_targets=ranking['selected'])
        try:
            revision['program'] = core.parse_program(online.completion(result))
            write(folder / 'revisions/1/program.json', revision['program'])
            compile_repair(run, case, setting, revision)
        except (IndexError, KeyError, OverflowError, TypeError, ValueError) as error:
            revision['construction_error'] = str(error)
            write(folder / 'revisions/1/construction_error.json', dict(error=str(error)))
        case['repair'] = revision
        save(run, manifest)
    revision = case['repair']
    if revision['status'] in ('infrastructure_error', 'evaluating'):
        prior = {k: revision[k] for k in ('id', 'status', 'capture_dir', 'error') if k in revision}
        revision.setdefault('physics_interruptions', []).append(prior)
        compile_repair(run, case, setting, revision)
        for field in ('capture_dir', 'error', 'analysis', 'selected_images'):
            revision.pop(field, None)
    if revision['status'] == 'ready':
        revision['status'] = 'evaluating'
        save(run, manifest)
        try:
            game.evaluate(revision, setting)
        except BaseException as error:
            revision.update(status='infrastructure_error', error=f'{type(error).__name__}: {error}')
            save(run, manifest)
            raise
    case['status'] = ('won' if revision.get('analysis', {}).get('native_scene_win')
                      else 'no_win' if revision['status'] == 'evaluated' else 'construction_failed')
    save(run, manifest)


def estimate(cases, settings, prices):
    estimate_sol = Decimal(0)
    jev_calls = jev_bytes = 0
    for case in cases:
        setting = settings[case['task']]
        context, blocks, images = evidence(case, setting)
        for payload in jev_requests(context, blocks, setting):
            jev_calls += 1
            jev_bytes += byte_count(payload)
        editable = [int(key) for key in blocks if int(key) >= max(1, len(setting['base_program']))]
        largest = sorted(editable, key=lambda i: -byte_count(blocks[str(i)]))[:TOP_TARGETS]
        ranking = dict(selected=largest, ranked=[dict(index=i, probability=0.123456789) for i in largest])
        prompt = repair_prompt(context, blocks, ranking, images, setting, case)
        cost = core.allowance(tasks.system_prompt(setting), prompt, images, SOL_OUTPUT_TOKENS, prices)
        estimate_sol += Decimal(cost['estimated_usd'])
    return dict(jev_requests=jev_calls, sol_requests=len(cases), max_physics_replays=len(cases),
                jev_planning_usd=round(jev_bytes * JEV_INPUT_RATE, 2), sol_planning_usd=round(estimate_sol, 2))


def report(run, manifest):
    cases = manifest['jobs']
    rows = []
    for level in LEVELS:
        counts = Counter(j['status'] for j in cases if j['task'] == level)
        rows.append(dict(level=level, cases=sum(counts.values()), wins=counts['won'],
                         simulated_without_win=counts['no_win'], construction_rejections=counts['construction_failed'],
                         pending=counts['pending']))
    sol = sum((Decimal(r['estimated_cost_usd']) for r in manifest['requests']
               if r.get('estimated_cost_usd') is not None), Decimal(0))
    jev = sum((Decimal(str(r['usage']['cost'])) for r in manifest['requests']
               if r['api_provider'] == 'openrouter' and (r.get('usage') or {}).get('cost') is not None), Decimal(0))
    write(run / 'summary.json', dict(levels=rows, sol_estimated_usd=str(sol), jev_reported_usd=str(jev),
                                    wins=sum(row['wins'] for row in rows), cases=len(cases),
                                    status=manifest['status']))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate saved inputs and estimate cost offline.')
    args = parser.parse_args(argv)
    settings = {key: setting for key, setting in tasks.catalog().items() if key in LEVELS}
    cases = source_cases(settings)
    prices = api.openai_prices(core.MODEL)
    local = read(online.profile.LOCAL_CONFIG)
    calibration = dict(screen=local['screen'], positions={k: local['positions'][k] for k in suite.UI_CONTROLS})
    suite.ui_positions(calibration)
    launcher = Path(__file__).with_name('run_besiegefield_jev_repair.ps1')
    pins = online.source_hashes() | {str(path): core.sha(path) for path in (Path(__file__), launcher)}
    contract = dict(schema=PROTOCOL, game_root=str(Path(local['game_root']).resolve()), ui_calibration=calibration,
                    settings=settings, capture_profile=tasks.CAPTURE_PROFILE, api_provider='openai',
                    model=suite.OPENAI_MODEL, jev_provider='openrouter', jev_model=JEV_MODEL, prices=prices,
                    source_hashes=pins, cohort_sha256=signature(cases))
    online.verify_installation(contract)
    if args.check:
        budget = estimate(cases, settings, prices)
        print('Verified 45 unique source machines across five levels, complete telemetry, and the installed monitor.')
        print(canonical({key: str(value) if isinstance(value, Decimal) else value for key, value in budget.items()}))
        return
    (RUN / 'physics_evaluation').mkdir(parents=True, exist_ok=True)
    with suite.console.exclusive_runner(RUN):
        path = RUN / 'manifest.json'
        if path.is_file():
            manifest = read(path)
            if any(manifest.get(key) != value for key, value in contract.items()):
                raise ValueError(f'Saved cohort, evaluator, or game calibration changed: {path}')
            saved_cases = [{key: value for key, value in job.items() if key not in ('status', 'repair')}
                           for job in manifest['jobs']]
            if saved_cases != cases:
                raise ValueError(f'Saved case inputs differ from the archived cohort: {path}')
        else:
            print('Validating archived telemetry and estimating the 45-case campaign.', flush=True)
            budget = {key: str(value) if isinstance(value, Decimal) else value
                      for key, value in estimate(cases, settings, prices).items()}
            manifest = dict(contract, status='planned', jobs=[dict(case, status='pending') for case in cases],
                            requests=[], budget=budget, created_utc=suite.now())
            save(RUN, manifest)
        print(f'Run directory: {RUN}\nAPI planning estimates in USD: {canonical(manifest["budget"])}', flush=True)
        if manifest['status'] == 'completed':
            report(RUN, manifest)
            print('The 45-case run is already complete.', flush=True)
            return
        online.stop_check(RUN)
        with online.Game(RUN, manifest) as game:
            sol_key = online.check_api_access(manifest)
            jev_key = suite.api_key('openrouter')
            credit = suite.openrouter_key_credit(jev_key)['remaining_usd']
            if credit is not None and Decimal(str(credit)) <= 0:
                raise RuntimeError('The saved OpenRouter key has no remaining credit for Jev.')
            manifest['status'] = 'running'
            manifest.setdefault('started_utc', suite.now())
            save(RUN, manifest)
            for case in manifest['jobs']:
                if case['status'] != 'pending':
                    continue
                online.stop_check(RUN)
                print(f"CASE {case['id']}/45 {case['task']} | {case['source_run']} "
                      f"design {case['source_design']} revision {case['source_revision']}", flush=True)
                run_case(RUN, manifest, case, settings[case['task']], game, jev_key, sol_key)
                report(RUN, manifest)
        manifest.update(status='completed', finished_utc=suite.now())
        save(RUN, manifest)
        report(RUN, manifest)
        print(f'Finished. Results: {RUN / "summary.json"}', flush=True)


if __name__ == '__main__':
    main()
