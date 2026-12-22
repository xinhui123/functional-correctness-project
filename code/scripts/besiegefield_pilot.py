"""User-launched Windows BesiegeField car pilot: one Sol design, up to 3 repairs."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal
from functools import partial
import json
from pathlib import Path
import sys
import time
import traceback
from unittest.mock import patch
import uuid

import besiegefield_core as core
import adaptive_game as native
import matrix_physics_console as console
import evaluate_one_shot_matrix as persistence
from bounded_openrouter import post_json
import experiment_api

ROOT, STORE = core.ROOT, core.STORE
DEFAULT_GAME = native.GAME_ROOT


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, body):
    persistence.write(Path(path), body)


def manifest(run):
    return read(Path(run) / 'manifest.json')


def save(run, value):
    value['updated_utc'] = now()
    write(Path(run) / 'manifest.json', value)


def sources():
    paths = [Path(__file__), Path(core.__file__), Path(native.__file__), Path(console.__file__),
             ROOT / 'code/scripts/bounded_openrouter.py', Path(persistence.__file__), Path(experiment_api.__file__),
             ROOT / 'baseline/BuildArena/config.py', ROOT / 'baseline/BuildArena/simulation/operations.py']
    paths += [p for p in (core.UPSTREAM / 'AgenticCodes').rglob('*')
              if p.suffix in ('.py', '.txt', '.json')]
    paths += [core.UPSTREAM / 'environments/besiege_tools.py']
    return {str(p): core.sha(p) for p in paths if p.is_file()}


def verify(run, m):
    if m['schema'] != core.SCHEMA or m['model'] != core.MODEL or m['max_repairs'] != 3:
        raise ValueError('Unexpected pilot protocol/model/round limit.')
    if Path(m['run']).resolve() != Path(run).resolve():
        raise ValueError('This run moved. Audit path relocation before resuming; do not rewrite evidence blindly.')
    for path, digest in m['source_hashes'].items():
        if core.sha(path) != digest:
            raise ValueError('Pinned source changed: ' + path)
    if core.sha(m['task']['source_level']) != m['task']['level_sha256']:
        raise ValueError('Original task scene changed.')
    for field in ('system_prompt', 'prepared_level'):
        if core.sha(m[field]) != m[field + '_sha256']:
            raise ValueError('Pinned run asset changed: ' + field)


def load_prices():
    import httpx
    with httpx.Client(timeout=30) as client:
        r = client.get('https://openrouter.ai/api/v1/models')
        r.raise_for_status()
    card = next((x for x in r.json()['data'] if x['id'] == core.MODEL), None)
    if card is None:
        raise ValueError('Exact requested model is not listed: ' + core.MODEL)
    return dict(input=card['pricing']['prompt'], output=card['pricing']['completion'],
                cache_write=card['pricing'].get('input_cache_write') or card['pricing']['prompt'],
                max_completion_tokens=card.get('top_provider', {}).get('max_completion_tokens'),
                source='https://openrouter.ai/api/v1/models', checked=now())


def initial_prompt(m):
    public_spec = {k: v for k, v in m['task'].items() if k not in ('source_level', 'level_name', 'level_sha256')}
    return 'TASK AND ORIGINAL CONSTRAINTS\n' + json.dumps(public_spec, ensure_ascii=False, indent=2) + (
        f'\nOur pilot stopping target is starting-block displacement along +Z >= {m["target_distance"]} units '
        f'in {m["task"]["duration_seconds"]} simulated seconds. The reported task score remains rounded final 3D displacement. '
        'This is a pilot stop rule, not an official binary success label. Produce a complete working machine.'
    )


def plan(args):
    spec = core.task_spec(args.task)
    prices = experiment_api.openai_prices(core.MODEL)
    run = STORE / ('car_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:6])
    run.mkdir(parents=True)
    system = run / 'system_prompt.txt'
    system.write_text(core.system_prompt(spec), encoding='utf-8')
    prepared = run / (spec['level_name'] + '.blv')
    prepared.write_bytes(Path(spec['source_level']).read_bytes())
    m = dict(schema=core.SCHEMA, run=str(run), created_utc=now(), model=core.MODEL, api_provider='openai',
             status='planned', task=spec, game_root=str(args.game_root.resolve()),
             max_repairs=3, max_tokens=32768, target_distance=args.target_distance,
             goal_note='User-method pilot threshold; not an official binary BesiegeField success definition.',
             system_prompt=str(system), system_prompt_sha256=core.sha(system),
             prepared_level=str(prepared), prepared_level_sha256=core.sha(prepared),
             source_hashes=sources(), prices=prices, requests=[], revisions=[], smoke_attempts=[])
    save(run, m)
    write(STORE / 'latest.json', dict(run=str(run)))
    print('Planned:', run, flush=True)
    if prices:
        print('Text-only initial planning allowance:', json.dumps(core.allowance(system.read_text(encoding='utf-8'), initial_prompt(m), [], m['max_tokens'], prices)), flush=True)
    print('No API key loaded, game input sent or inference submitted. Run Smoke before paid Run.', flush=True)
    return run


def install_assets(run, m):
    target = Path(m['game_root']) / 'Besiege_Data/CustomLevels' / Path(m['prepared_level']).name
    if not (Path(m['game_root']) / 'Besiege.exe').is_file():
        raise FileNotFoundError('Configured Windows Besiege installation missing.')
    native.copy_new(m['prepared_level'], target)
    print('Verified/copied original scene:', target, flush=True)


class CarGame(native.AdaptiveGame):
    def __init__(self, run, m):
        super().__init__(run)
        self.manifest = m

    def __enter__(self):
        bridge_type = native.ObserverBridge
        bridge_dir = Path(self.manifest['game_root']) / 'Besiege_Data/Mods/BuildArenaObserver/bridge'
        with patch.object(native, 'ObserverBridge', partial(bridge_type, directory=bridge_dir)):
            super().__enter__()
        # Patching stays local to this foreground runner/context.
        self.stack.enter_context(patch.object(self.game.config, 'GAME_ROOT', Path(self.manifest['game_root'])))
        return self

    def level(self, environment):
        if environment != self.manifest['task']['level_name']:
            raise ValueError('Unexpected task scene.')
        install_assets(self.run, self.manifest)
        with patch.object(console, 'ENVIRONMENTS', console.ENVIRONMENTS + (environment,)):
            console.load_level(self.game, environment, self.run)
        self.loaded_environment = environment

    def verify_scene(self, revision, reply):
        # This older Car pilot shares the observer, but has its own competition level.
        scene = native.scenes.state(reply)
        if (not native.scenes.matches(scene, 'editor') or
                revision['environment'] != self.manifest['task']['level_name']):
            raise RuntimeError('Expected the BesiegeField Car pilot in the local Level Editor.')
        native.scenes.check_entities(scene,Path(self.manifest['prepared_level']))

    def load(self, revision):
        self.check_stop()
        self.bridge.command('release')
        if core.sha(revision['prepared_bsg']) != revision['prepared_sha256']:
            raise ValueError('Prepared candidate changed.')
        destination = Path(self.manifest['game_root']) / 'Besiege_Data/SavedMachines' / Path(revision['prepared_bsg']).name
        native.copy_new(revision['prepared_bsg'], destination)
        self.level(revision['environment'])
        self.game.click('POS_OPEN_FOLDER')
        time.sleep(1)
        self.game.click('POS_ENTER_NAME')
        self.game.keys('ctrl', 'a')
        self.game.keys('backspace')
        self.game.text(revision['machine_name'])
        self.game.click('POS_OPEN_MACHINE')
        time.sleep(3)
        self.game.verify_loaded_machine(revision)
        # Retain the author's compiler ground fit, rather than shift its global transform.
        self.game.click('POS_EMPTY_SPACE')


def evaluate(game, revision):
    game.evaluate(revision)
    directory = Path(revision['capture_dir'])
    analysis, csv_text = core.analyze_raw((directory / 'raw_telemetry.txt').read_text(encoding='utf-8-sig'),
                                        revision['id'], revision['duration_seconds'], revision['parts'])
    (directory / 'telemetry.csv').write_text(csv_text, encoding='utf-8')
    revision.update(status='evaluated', analysis=analysis, selected_images=core.choose_images(revision))


def smoke(run, m, game_ready):
    if not game_ready:
        raise ValueError('User must launch Smoke with stopped calibrated game prerequisites.')
    # Fresh IDs preserve prior failures/screenshots without any model generation.
    token = 'bfsm_' + uuid.uuid4().hex[:12]
    folder = run / 'smoke' / token
    fixture = core.fixture()
    revision = core.compile_candidate(fixture, m['task'], folder, token, 0)
    write(folder / 'program.json', fixture)
    m['smoke_attempts'].append(revision)
    save(run, m)
    print('FREE SMOKE: fixed seven-part fixture; no API key loaded or request sent.', flush=True)
    try:
        with CarGame(run, m) as game:
            evaluate(game, revision)
        a = revision['analysis']
        usable = a['starting_block_survived'] and a['signed_forward_distance'] > .1
        revision['smoke_passed'] = bool(usable)
        m['smoke'] = dict(status='passed' if usable else 'motion_check_failed', revision_id=token,
                          source_hashes=m['source_hashes'], scene_sha256=m['task']['level_sha256'],
                          analysis=a, capture_dir=revision['capture_dir'], checked_utc=now())
        if not usable:
            raise RuntimeError('Telemetry/captures completed, but fixture did not move forward. Inspect images/control compatibility before paid inference.')
        print('SMOKE PASSED:', json.dumps(a), flush=True)
    except BaseException:
        revision['error'] = traceback.format_exc()
        if revision.get('status') != 'evaluated':
            revision['status'] = 'infrastructure_error'
        raise
    finally:
        save(run, m)


def request_model(run, m, index, prompt, images):
    folder = run / 'requests' / f'{index:02d}'
    system = Path(m['system_prompt']).read_text(encoding='utf-8')
    provider = experiment_api.provider_for(m)
    endpoint, body = experiment_api.chat_request(provider, core.payload(system, prompt, images, m['max_tokens']))
    response_path = folder / 'response.json'
    if response_path.exists():
        if read(folder / 'request.json') != body:
            raise ValueError('Saved API request differs; refusing to reuse or silently resubmit.')
        response = read(response_path)
        record = next((r for r in m['requests'] if r['index'] == index), None)
        if record is None:
            record = dict(index=index, kind='generation' if index == 0 else 'repair', directory=str(folder), recovered_from_saved_response=True)
            m['requests'].append(record)
        experiment_api.record_usage(record, response, m['prices'])
        save(run, m)
        return response
    if (folder / 'started.json').exists():
        raise RuntimeError('Unresolved paid request; no automatic resubmission. Inspect ' + str(folder))
    if len(m['requests']) >= 4:
        raise RuntimeError('Initial plus three-repair request limit reached.')
    key = experiment_api.api_key(provider)
    print('API ALLOWANCE BEFORE REQUEST:', json.dumps(core.allowance(system, prompt, images, m['max_tokens'], m['prices'])), flush=True)
    print('Remaining calls including this one:', 4 - len(m['requests']), '; six selected images per visual repair; no HTTP retries.', flush=True)
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / 'request.json', body)
    write(folder / 'image_selection.json', images)
    record = dict(index=index, kind='generation' if index == 0 else 'repair', started_utc=now(),
                  api_provider=provider, status='started', directory=str(folder))
    m['requests'].append(record)
    write(folder / 'started.json', record)
    save(run, m)
    try:
        status, text = post_json(endpoint, body, key, folder,
                                 total_seconds=900, label=f'BesiegeField {record["kind"]} {index}')
        text = text.replace(key, '[REDACTED]')
        (folder / 'response.txt').write_text(text, encoding='utf-8')
        if status != 200:
            raise RuntimeError(f'HTTP {status}; sanitized response preserved; no retry.')
        response = json.loads(text)
        if response.get('error') or not response.get('choices'):
            raise RuntimeError('Provider returned an error/no completion choices; inspect response.txt.')
        experiment_api.record_usage(record, response, m['prices'])
        record['finished_utc']=now()
        write(response_path, response)
        return response
    except BaseException:
        record.update(status='unresolved_error', error_type=type(sys.exc_info()[1]).__name__, billing='unknown unless provider usage is saved')
        raise
    finally:
        save(run, m)


def repair_prompt(m, revision):
    history = [dict(index=r['index'], status=r['status'], analysis=r.get('analysis'), construction_error=r.get('construction_error')) for r in m['revisions']]
    return (initial_prompt(m) + '\nREPAIR THE PREVIOUS COMPLETE DESIGN\n' +
            json.dumps(dict(previous_program=revision.get('program'), construction_error=revision.get('construction_error'),
                            measured_history=history), ensure_ascii=False, indent=2) +
            '\nUse measurements to identify the main failure. Inspect the selected before/after images when supplied. '
            'Return a concise diagnosis and a complete corrected construction-tree JSON array. Preserve all task/part constraints.')


def run_workflow(run, m, game_ready):
    if not game_ready:
        raise ValueError('Run requires stopped, calibrated game prerequisites.')
    if m.get('smoke', {}).get('status') != 'passed' or m['smoke']['scene_sha256'] != m['task']['level_sha256']:
        raise ValueError('Run the zero-cost Smoke successfully on this SAME planned task first.')
    if m.get('status') in ('target_met', 'round_limit'):
        print('Already finished; no inference or physics repeated.', flush=True)
        return
    if experiment_api.provider_for(m) == 'openai':
        m['prices'] = experiment_api.openai_prices(core.MODEL)
        experiment_api.check_model(core.MODEL)
    else:
        m['prices'] = load_prices()
    completion_limit = m['prices'].get('max_completion_tokens')
    if completion_limit and m['max_tokens'] > completion_limit:
        raise ValueError('Completion cap exceeds the exact model catalogue limit.')
    save(run, m)
    print('Model price source:', m['prices']['source'], 'checked', m['prices']['checked'], flush=True)
    with CarGame(run, m) as game:
        m['status'] = 'running'
        save(run, m)
        for index in range(4):
            if (run / 'STOP').exists():
                raise InterruptedError('STOP requested; no further inference/physics.')
            if index < len(m['revisions']):
                revision = m['revisions'][index]
                if revision['status'] in ('infrastructure_error', 'evaluating'):
                    raise RuntimeError('Prior physics attempt needs inspection; saved request/design retained. Do not create a new paid plan blindly.')
            else:
                previous = m['revisions'][-1] if m['revisions'] else None
                prompt = repair_prompt(m, previous) if previous else initial_prompt(m)
                images = previous.get('selected_images', []) if previous else []
                response = request_model(run, m, index, prompt, images)
                choice = response['choices'][0]
                text = choice.get('message', {}).get('content')
                revision = dict(index=index, status='construction_failed', program=None)
                folder = run / 'revisions' / f'{index:02d}'
                folder.mkdir(parents=True, exist_ok=True)
                try:
                    if choice.get('finish_reason') != 'stop' or not isinstance(text, str) or not text.strip():
                        raise ValueError('Incomplete/empty completion; not executed as a valid design.')
                    program = core.parse_program(text)
                    revision['program'] = program
                    write(folder / 'program.json', program)
                    token = 'bf_' + uuid.uuid4().hex[:12]
                    revision.update(core.compile_candidate(program, m['task'], folder, token, index))
                except (ValueError, TypeError, KeyError, IndexError) as error:
                    revision['construction_error'] = str(error)
                m['revisions'].append(revision)
                save(run, m)
            if revision['status'] == 'ready':
                revision['status'] = 'evaluating'
                save(run, m)
                try:
                    evaluate(game, revision)
                except BaseException:
                    revision.update(status='infrastructure_error', error=traceback.format_exc())
                    save(run, m)
                    raise
                save(run, m)
            print('REVISION', index, revision['status'], json.dumps(revision.get('analysis', revision.get('construction_error'))), flush=True)
            a = revision.get('analysis', {})
            if a.get('starting_block_survived') and (a.get('signed_forward_distance') or 0) >= m['target_distance']:
                m.update(status='target_met', final_revision=index, repairs_used=index)
                save(run, m)
                return
        m.update(status='round_limit', final_revision=3, repairs_used=3)
        save(run, m)


def status(run, m):
    scored = [r for r in m['revisions'] if r.get('analysis')]
    best = max(scored, key=lambda r: r['analysis']['score']) if scored else None
    usage = [r.get('usage') or {} for r in m['requests']]
    print(json.dumps(dict(run=str(run), status=m['status'], smoke=m.get('smoke', {}).get('status'),
                          revisions=[dict(index=r['index'], parts=r.get('parts'), status=r['status'], score=r.get('analysis', {}).get('score')) for r in m['revisions']],
                          best_revision=best['index'] if best else None, best_score=best['analysis']['score'] if best else None,
                          attempted_requests=len(m['requests']), known_cost_usd=str(sum((Decimal(str(u['cost'])) for u in usage if u.get('cost') is not None), Decimal(0))),
                          unknown_cost_requests=sum(u.get('cost') is None for u in usage),
                          target_distance=m['target_distance'], goal_note=m['goal_note']), indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=('plan', 'check', 'install', 'loadlevel', 'smoke', 'run', 'status'))
    p.add_argument('--run-dir', type=Path)
    p.add_argument('--task', default='car/car_level1')
    p.add_argument('--target-distance', type=float, default=10.)
    p.add_argument('--game-root', type=Path, default=DEFAULT_GAME)
    p.add_argument('--game-ready', action='store_true')
    args = p.parse_args(argv)
    if not 0 < args.target_distance <= 1000:
        p.error('Target distance must be 0..1000 units.')
    if args.stage == 'plan':
        plan(args)
        return
    run = args.run_dir or Path(read(STORE / 'latest.json')['run'])
    run = run.resolve()
    m = manifest(run)
    verify(run, m)
    try:
        if args.stage == 'check':
            print('Offline source, scene and prompt hashes verified. No API key loaded, game input or inference sent.')
        elif args.stage == 'install':
            install_assets(run, m)
        elif args.stage == 'loadlevel':
            if not args.game_ready:
                raise ValueError('Stopped calibrated game required.')
            with CarGame(run, m) as game:
                game.level(m['task']['level_name'])
        elif args.stage == 'smoke':
            (run / 'physics_evaluation').mkdir(exist_ok=True)
            with console.exclusive_runner(run):
                m = manifest(run)
                verify(run, m)
                smoke(run, m, args.game_ready)
        elif args.stage == 'run':
            # Serializes model submissions as well as game use for this run.
            (run / 'physics_evaluation').mkdir(exist_ok=True)
            with console.exclusive_runner(run):
                m = manifest(run)
                verify(run, m)
                run_workflow(run, m, args.game_ready)
        status(run, m)
    except BaseException:
        if args.stage == 'run':
            m['error'] = traceback.format_exc()
            if m['status'] not in ('target_met', 'round_limit'):
                m['status'] = 'stopped_or_error'
            save(run, m)
        raise


if __name__ == '__main__':
    main()
