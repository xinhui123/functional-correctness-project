"""Run the 20-design GPT-6.3 Astra BesiegeField campaign with online skills."""
from __future__ import annotations

import argparse
from decimal import Decimal
import json
from pathlib import Path
import traceback

import besiegefield_online as online


core, suite, tasks = online.core, online.suite, online.tasks
read, write, save = online.read, online.write, online.save
RUN = core.ROOT / 'outputs/bf_astra_first_batch'
FIXTURE_ARCHIVE = online.STORE / '20261202_172036_647e6e'
SCHEMA = 'besiegefield-astra-first-batch-v1'
MODEL = 'gpt-6.3-astra'
SAMPLES = 2
LEVELS = (
    'catapult/catapult_level9', 'catapult/catapult_level10', 'catapult/catapult_level11',
    'delivery/delivery_level4', 'delivery/delivery_level9', 'fetch/fetch_level1',
    'fly/fly_level1', 'fly/fly_level2', 'cogplate/cogplate_level0', 'cogplate/cogplate_level1',
)
PRICES = dict(input='0.000008', output='0.000040', cached_input='0.0000004', cache_write='0.000010',
              context_length=1050000, max_completion_tokens=128000, long_context_threshold=272000,
              source='https://developers.openai.com/api/docs/models/gpt-6.3-astra', checked='2026-12-14')
PROMPT_FIELDS = {'system_prompt', 'system_prompt_sha256'}


def task_settings():
    catalog = tasks.catalog()
    return {level: dict(catalog[level], score_learning=False) for level in LEVELS}


def design_slots():
    return [(f'{number:02}_{sample:02}', task, sample)
            for number, task in enumerate(LEVELS, 1) for sample in range(1, SAMPLES + 1)]


def source_hashes():
    driver = Path(__file__)
    return online.source_hashes() | {
        str(path): core.sha(path) for path in (driver, driver.with_name('run_besiegefield_astra.ps1'))
    }


def budget():
    designs = len(design_slots())
    repairs = designs * online.MAX_REPAIRS
    builder_requests = designs + repairs
    skill_requests = builder_requests + designs
    estimates = (
        core.allowance('', 'x' * 32000, [], online.BUILDER_TOKENS, PRICES, designs),
        core.allowance('', 'x' * 65000, [{}] * online.REPAIR_IMAGES, online.BUILDER_TOKENS, PRICES, repairs),
        core.allowance('', 'x' * 45000, [], online.SKILL_TOKENS, PRICES, skill_requests),
    )
    return dict(builder_requests=builder_requests, skill_requests=skill_requests,
                full_use_estimated_usd=str(sum(Decimal(item['estimated_usd']) for item in estimates)),
                note='Planning allowance at Standard rates with all eligible calls and full output limits.')


def verified_fixtures(settings):
    source = read(FIXTURE_ARCHIVE / 'manifest.json')
    if source['status'] != 'completed' or source['capture_profile'] != tasks.CAPTURE_PROFILE:
        raise ValueError('The completed BesiegeField fixture archive is required.')

    smokes = {}
    for task, setting in settings.items():
        archived = {key: value for key, value in source['settings'][task].items() if key not in PROMPT_FIELDS}
        if dict(archived, score_learning=False) != setting:
            raise ValueError(f'The archived fixture uses a different task contract for {task}.')
        smoke = source['smokes'][task]
        revision = smoke['revision']
        outcome = Path(revision['capture_dir']) / 'outcome.json'
        result = read(outcome)
        if (not smoke['passed'] or not result['complete'] or result['won']
                or result['scene_signature'] != setting['scene_signature']
                or result['capture_profile'] != tasks.CAPTURE_PROFILE
                or len(revision['selected_images']) != online.REPAIR_IMAGES):
            raise ValueError(f'The scene and repair camera fixture is incomplete for {task}.')
        smokes[task] = dict(passed=True, ground_offset=smoke['ground_offset'],
                           outcome=str(outcome), sha256=core.sha(outcome))
    return source['game_root'], source['ui_calibration'], smokes


def plan(run):
    if (run / 'manifest.json').is_file():
        return verified_plan(run)

    settings = task_settings()
    game_root, calibration, smokes = verified_fixtures(settings)
    suite.ui_positions(calibration)
    manifest = dict(schema=SCHEMA, run=str(run), status='planned', model=MODEL, api_provider='openai',
                    source_commit=tasks.UPSTREAM_COMMIT, source_hashes=source_hashes(), prices=PRICES,
                    game_root=game_root, ui_calibration=calibration, capture_profile=tasks.CAPTURE_PROFILE,
                    fixture_source=str(FIXTURE_ARCHIVE), settings=settings, smokes=smokes, requests=[],
                    samples=SAMPLES, max_repairs=online.MAX_REPAIRS, repair_images=online.REPAIR_IMAGES,
                    jobs=[dict(id=slot, task=task, sample=sample, status='pending', revisions=[])
                          for slot, task, sample in design_slots()], budget=budget(), created_utc=suite.now())
    online.verify_installation(manifest)
    run.mkdir(parents=True)
    for number, setting in enumerate(settings.values(), 1):
        folder = run / 'settings' / f'{number:02}'
        folder.mkdir(parents=True)
        prompt = folder / 'system.txt'
        prompt.write_text(tasks.system_prompt(setting), encoding='utf-8')
        setting.update(system_prompt=str(prompt), system_prompt_sha256=core.sha(prompt))
        write(folder / 'task.json', setting)
    for family in dict.fromkeys(setting['family'] for setting in settings.values()):
        write(run / 'skills' / family / 'library.json', dict(skills={}, pairs={}))
    save(run, manifest)
    report(run, manifest)
    return manifest


def verified_plan(run):
    manifest = read(run / 'manifest.json')
    if (manifest['schema'], manifest['run'], manifest['api_provider'], manifest['model'],
            manifest['source_commit'], manifest['capture_profile'], manifest['samples'],
            manifest['max_repairs'], manifest['repair_images']) != (
            SCHEMA, str(run), 'openai', MODEL, tasks.UPSTREAM_COMMIT, tasks.CAPTURE_PROFILE,
            SAMPLES, online.MAX_REPAIRS, online.REPAIR_IMAGES):
        raise ValueError('The saved manifest does not match the Astra batch protocol.')
    if (manifest['source_hashes'] != source_hashes() or manifest['prices'] != PRICES
            or manifest['fixture_source'] != str(FIXTURE_ARCHIVE) or manifest.get('skills_from')):
        raise ValueError('The pinned campaign files, rates or fixture source changed.')
    if (tuple(manifest['settings']) != LEVELS or set(manifest['smokes']) != set(LEVELS)
            or [(job['id'], job['task'], job['sample']) for job in manifest['jobs']] != design_slots()):
        raise ValueError('The selected scenes or two design slots per level changed.')

    settings = task_settings()
    for number, (task, setting) in enumerate(manifest['settings'].items(), 1):
        prompt = run / 'settings' / f'{number:02}' / 'system.txt'
        fixture = manifest['smokes'][task]
        if ({key: value for key, value in setting.items() if key not in PROMPT_FIELDS} != settings[task]
                or Path(setting['system_prompt']) != prompt or core.sha(prompt) != setting['system_prompt_sha256']
                or prompt.read_text(encoding='utf-8') != tasks.system_prompt(setting)
                or not fixture['passed'] or core.sha(fixture['outcome']) != fixture['sha256']):
            raise ValueError(f'The pinned task, prompt or fixture changed for {task}.')
    suite.ui_positions(manifest['ui_calibration'])
    online.verify_installation(manifest)
    return manifest


def report(run, manifest):
    summary = online.report(run, manifest)
    # The shared report was written for the full 30-level campaign.
    path = run / 'results.md'
    original = f"{summary['ready_scenes']}/30 fixtures passed."
    current = f"{summary['ready_scenes']}/{len(LEVELS)} scene fixtures verified."
    path.write_text(path.read_text(encoding='utf-8').replace(original, current, 1), encoding='utf-8')


def run_campaign(run):
    if not (run / 'manifest.json').is_file():
        raise ValueError('Prepare the Astra batch with the Plan stage first.')
    (run / 'physics_evaluation').mkdir(exist_ok=True)
    with online.exclusive_runner(run):
        manifest = verified_plan(run)
        if manifest['status'] == 'completed':
            print(f'All {len(manifest["jobs"])} designs are already complete. Results are in {run}.', flush=True)
            return
        try:
            online.stop_check(run)
            key = online.check_api_access(manifest)
            ask = online.skill_callback(run, manifest)
            with online.Game(run, manifest) as game:
                manifest['status'] = 'running'
                manifest.setdefault('started_utc', suite.now())
                manifest.pop('error', None)
                save(run, manifest)
                for number, job in enumerate(manifest['jobs'], 1):
                    if job['status'] in online.DONE:
                        continue
                    online.stop_check(run)
                    print(f"DESIGN {number}/{len(manifest['jobs'])}: {job['task']} #{job['sample']}", flush=True)
                    family = manifest['settings'][job['task']]['family']
                    online.run_design(run, manifest, game, job, run / 'skills' / family, key, ask)
                    report(run, manifest)
            manifest.update(status='completed', finished_utc=suite.now())
            save(run, manifest)
        except BaseException:
            manifest.update(status='stopped_or_error', error=traceback.format_exc())
            save(run, manifest)
            raise
        finally:
            report(run, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('plan', 'check', 'run', 'status'))
    stage = parser.parse_args().stage
    run = RUN.resolve()
    if stage == 'run':
        run_campaign(run)
    elif stage == 'status':
        print(json.dumps(read(run / 'results.json'), indent=2))
    else:
        manifest = plan(run) if stage == 'plan' else verified_plan(run)
        online.configured_openai_key()
        print(f"Verified {len(manifest['settings'])} levels and {len(manifest['jobs'])} design slots in {run}.")
        print(json.dumps(manifest['budget'], indent=2))


if __name__ == '__main__':
    main()
