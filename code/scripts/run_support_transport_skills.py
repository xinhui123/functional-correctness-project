"""One sequential, resumable Support L3 then Transport L3 skill-learning experiment."""
import argparse
from decimal import Decimal
from pathlib import Path
import uuid

import run_sol_lift_skills as runner


a = runner.a
MODELS = (a.MODEL, 'openai/gpt-5')
TASKS = ('support', 'transport')


def prepare():
    folder = a.STORE/'rsi'/'st'/uuid.uuid4().hex[:8]
    folder.mkdir(parents=True)
    stages = []
    for category in TASKS:
        source = None
        for model in MODELS:
            run, m = runner.batch.plan(samples=10, category=category, level='hard', model=model,
                max_rounds=3, decision_policy='gpt_only', representation='operations',
                cross_design_memory=True, compact_directory=True, output_store=folder, update_latest=False)
            for path in (__file__, runner.__file__, runner.skills.__file__, runner.game_profile.__file__):
                m['implementation_hashes'][str(Path(path).resolve())] = a.digest(path)
            if source is None:
                runner.prepare_library(run, m, source_models=MODELS)
                source = run
                allowance = m['skill_budget']['estimated_skill_input_tokens']
            else:
                m['inherit_after'] = str(source)
                runner.set_budget(m, 0, allowance)
                runner.batch.save(run, m)
            stages.append(dict(directory=run.name, category=category, model=model,
                               budget=m['skill_budget']))
    total = sum(Decimal(s['budget']['estimated_total_usd']) for s in stages)
    a.write(folder/'sequence.json', dict(stages=stages, estimated_total_usd=str(total)))
    validate(folder)
    print(f'Prepared sequence {folder} (full-use estimate USD {total}).')
    return folder


def validate(folder):
    plan = a.read(folder/'sequence.json')
    expected = [(task, model) for task in TASKS for model in MODELS]
    if [(s['category'], s['model']) for s in plan['stages']] != expected:
        raise ValueError('Unexpected stage sequence.')
    runs = []
    for stage in plan['stages']:
        run = (folder/stage['directory']).resolve()
        if run.parent != folder.resolve() or run in runs:
            raise ValueError('Invalid stage directory.')
        m = a.read(run/'batch.json')
        settings = (m['category'], m['model'], m['level'], m['samples'], m['max_rounds'],
                    m['decision_policy'], m['representation'], m['cross_design_memory'],
                    m['max_sol_images'], m['max_jev_requests'])
        if settings != (stage['category'], stage['model'], 'hard', 10, 3, 'gpt_only', 'operations', True, 16, 0):
            raise ValueError(f'Unexpected settings at {run}.')
        parent = str(runs[-1]) if m['model'] == MODELS[1] else None
        if m.get('inherit_after') != parent:
            raise ValueError(f'Unexpected library source at {run}.')
        runner.batch.verify(run, m)
        runs.append(run)
    return runs


def execute(folder):
    runs = validate(folder)
    for number, run in enumerate(runs, 1):
        a.ensure_not_stopped(folder)
        m = a.read(run/'batch.json')
        print(f"Stage {number}/4: {m['category']} L3, {m['model']}, {run}", flush=True)
        runner.experiment(run)
        if a.read(run/'batch.json')['status'] != 'finished':
            raise RuntimeError(f'Stage did not finish: {run}')
    print('All four stages finished:', folder, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--prepare', action='store_true', help='Snapshot historical pairs and prepare all stages offline.')
    group.add_argument('--run-dir', type=Path, help='Prepared sequence directory.')
    parser.add_argument('--game-ready', action='store_true')
    args = parser.parse_args()
    if args.prepare:
        if args.game_ready:
            parser.error('--prepare is offline')
        prepare()
    elif args.game_ready:
        execute(args.run_dir.resolve())
    else:
        validate(args.run_dir.resolve())
