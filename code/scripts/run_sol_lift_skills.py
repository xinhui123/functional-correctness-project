"""Prepare or launch sequential Lift L3 designs with a persistent skill library."""
import argparse
from collections import Counter
from contextlib import ExitStack
from decimal import Decimal
from functools import partial
from pathlib import Path
from shutil import copyfile

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_game_profile as game_profile
import experiment_api
import sol_lift_skills as skills
import strategy_evidence as evidence
import strategy_workflow as strategy


def prepare():
    root = a.STORE/'rsi'/'sol'
    run, manifest = batch.plan(samples=5, category='lift', level='hard', max_rounds=3,
                               decision_policy='gpt_only', representation='operations',
                               compact_directory=True, output_store=root, update_latest=False)
    prepare_library(run, manifest)
    return run


def inherit_library(source, run, m):
    saved = a.read(source/'batch.json')
    if saved['status']!='finished' or saved['category']!=m['category']:
        raise ValueError('Expected a completed source campaign for the same task. Skills are shared across levels.')
    library = a.read(source/'library.json')
    results = a.read(source/'skill_results.json')
    if (len(library['skills']), len(library['pairs'])) != (results['skill_count'], results['learned_pairs']):
        raise ValueError('Source library disagrees with the completed results.')
    copyfile(source/'library.json', run/'library.json')
    seed = dict(source=str(source), sha256=a.digest(source/'library.json'),
                skills=len(library['skills']), pairs=len(library['pairs']))
    if a.digest(run/'library.json') != seed['sha256']:
        raise ValueError('Library copy differs from its source.')
    a.write(run/'archive.json', dict(pair_ids=[], inherited_pair_ids=list(library['pairs']), seed=seed))
    m['library_seed'] = seed
    m['implementation_hashes'][str((run/'archive.json').resolve())] = a.digest(run/'archive.json')
    batch.save(run, m)


def set_budget(manifest, historical_calls, input_allowance):
    samples = manifest['samples']
    builds = samples*(1+manifest['max_rounds'])
    rates = manifest['prices'][a.model_for(manifest)]
    per_call = Decimal(rates['input'])*input_allowance + Decimal(rates['output'])*8192
    allowance = Decimal(batch.estimate(manifest)['all_generation_and_review_allowance_usd'])
    extra_calls = historical_calls+samples+builds
    manifest['skill_budget'] = dict(historical_calls=historical_calls, max_online_learning_calls=samples,
                                    max_selection_calls=builds, max_builder_calls=builds,
                                    estimated_skill_input_tokens=input_allowance,
                                    estimated_total_usd=str(round(allowance+per_call*extra_calls, 2)))


def continue_with_gpt5(source):
    source = source.resolve()
    saved = a.read(source/'batch.json')
    if saved['status'] != 'finished' or saved['level'] != 'hard':
        raise ValueError('Expected a completed L3 source campaign.')
    model = 'openai/gpt-5'
    run, m = batch.plan(samples=10, category=saved['category'], level='hard', model=model, max_rounds=3,
                        decision_policy='gpt_only', representation='operations', cross_design_memory=True,
                        compact_directory=True, output_store=a.STORE/'rsi'/'gpt5', update_latest=False)
    inherit_library(source, run, m)
    for name in (__file__, skills.__file__, game_profile.__file__, run/'archive.json'):
        m['implementation_hashes'][str(Path(name).resolve())] = a.digest(name)
    # Size skill inputs against the largest observed request in the preceding campaign.
    tokens = max(u['usage']['prompt_tokens'] for u in
                 (a.read(p) for p in (source/'skill_calls').glob('*/usage.json')))
    set_budget(m, 0, tokens)
    batch.save(run, m)
    print('GPT-5 continuation:', run, 'Budget:', m['skill_budget'], flush=True)
    return run


def prepare_library(run, manifest, source_models=(a.MODEL,)):
    pairs, archive = skills.archive(a.STORE.parent, exclude=run, category=manifest['category'],
                                   source_models=source_models)
    for pair in pairs:
        a.write(run/'historical_pairs'/(pair['id']+'.json'), pair)
    archive.update(pair_ids=[p['id'] for p in pairs], counts=dict(Counter(p['level'] for p in pairs)),
                   historical_repair_models=list(source_models), extraction_model=a.model_for(manifest),
                   pairs_by_source_model={model: dict(Counter(p['level'] for p in pairs
                                                             if p['repair_model'] == model))
                                          for model in source_models})
    a.write(run/'archive.json', archive)
    a.write(run/'library.json', dict(skills={}, pairs={}))
    manifest['cross_design_memory'] = True
    for name in (__file__, skills.__file__, game_profile.__file__, run/'archive.json'):
        manifest['implementation_hashes'][str(Path(name).resolve())] = a.digest(name)
    # Planning estimate for additional calls. Use one input byte as a conservative
    # token proxy. Future catalog size, repair evidence and actual completions vary.
    examples = [len(skills.canonical(p['evidence']).encode()) for p in pairs]
    avg = sum(examples)//max(1, len(examples))
    set_budget(manifest, len(pairs), avg+32000)
    batch.save(run, manifest)
    print(f"Historical pairs: {archive['counts']}. Estimated full campaign USD "
          f"{manifest['skill_budget']['estimated_total_usd']} at saved rates.", flush=True)
    print('CAMPAIGN:', run, flush=True)


def audit_design(run, job, manifest):
    child = Path(job['run'])
    revisions = {r['index']: r for r in manifest.get('revisions', [])}
    attempts = []
    for idx in [0]+[r['round'] for r in manifest.get('reviews', [])]:
        selection_path = run/'skill_calls'/f"d{job['design']}_r{idx}"/'selection.json'
        if not selection_path.is_file():
            continue
        selected = a.read(selection_path)
        revision = revisions.get(idx)
        attempt = dict(round=idx, **selected, builder_reported_use=None, operation_changes=[],
                       pass_result=None, status=job['status'] if not idx else 'no_revision')
        if revision:
            design = a.read(revision['design_path'])
            base = {}
            if idx:
                review = next(r for r in manifest['reviews'] if r['round'] == idx)
                base = a.read(revisions[review['base_revision']]['design_path'])
            claims = design.get('skill_use')
            attempt.update(status=revision['status'], builder_reported_use=claims,
                           operation_changes=skills.changes(base, design),
                           construction_traces=[dict(scope=r['scope'], index=r.get('index'),
                                                     op=r.get('op'), executed=r.get('executed_params'),
                                                     tool_success=r.get('success')) for r in evidence.traces(revision)],
                           pass_result=revision.get('analysis', {}).get('pass'),
                           analysis=revision.get('analysis'), design_path=revision['design_path'])
        elif idx:
            review = next(r for r in manifest['reviews'] if r['round'] == idx)
            attempt['repair_error'] = review.get('repair_error')
        attempts.append(attempt)
    return dict(design=job['design'], status=job['status'], attempts=attempts)


def report(run, manifest, library):
    rows = []
    for job in manifest['jobs']:
        path = Path(job['run'])/'manifest.json'
        rows.append(audit_design(run, job, a.read(path) if path.is_file() else {}))
    usage = [a.read(p) for p in sorted((run/'skill_calls').glob('*/usage.json'))]
    builders = a.read(run/'summary.json')
    inherited = manifest.get('library_seed', {}).get('pairs', 0)
    a.write(run/'skill_results.json', dict(status=manifest['status'], designs=rows,
            skill_count=len(library['skills']), learned_pairs=len(library['pairs']),
            historical_pairs=inherited+len(a.read(run/'archive.json')['pair_ids']),
            inherited_pairs=inherited, model=a.model_for(manifest),
            skill_model_calls=len(usage), builder_calls=builders['api_attempts'],
            estimated_token_cost_usd=str(sum(Decimal(u.get('estimated_cost_usd') or '0') for u in usage)
                                         + Decimal(builders['estimated_openai_cost_usd'])),
            outcome_note='Reported use is a builder claim. Program differences and construction traces record the edits; physics scores apply to the complete design.'))


def experiment(run, policy=None):
    lock = a.STORE/'batch_runner'
    (lock/'physics_evaluation').mkdir(parents=True, exist_ok=True)
    with a.console.exclusive_runner(lock), ExitStack() as runtime:
        manifest = a.read(run/'batch.json')
        batch.verify(run, manifest)
        if not manifest.get('cross_design_memory') or 'skill_budget' not in manifest:
            raise ValueError('Expected a skill-library campaign.')
        if manifest.get('inherit_after') and 'library_seed' not in manifest:
            inherit_library(Path(manifest['inherit_after']), run, manifest)
        library = a.read(run/'library.json')
        archive = a.read(run/'archive.json')
        if 'library_seed' in manifest:
            if not set(archive['inherited_pair_ids']).issubset(library['pairs']):
                raise ValueError('Working library is missing inherited evidence.')
            if manifest['status'] == 'planned' and a.digest(run/'library.json') != manifest['library_seed']['sha256']:
                raise ValueError('Initial library differs from the prepared seed.')
        if manifest['status'] == 'finished':
            report(run, manifest, library)
            print('Already finished:', run/'skill_results.json')
            return
        a.ensure_not_stopped(run)
        runtime.enter_context(game_profile.use(game_profile.LOCAL_CONFIG))
        batch.check_observer()
        key = experiment_api.api_key('openai')
        skill_request = partial(skills.ask, model=a.model_for(manifest))
        if policy is not None:
            def skill_request(directory, instruction, data, schema, key):
                stage = 'learn' if schema == skills.LEARNING else 'retrieve'
                instruction, _ = policy(stage, instruction, data, [])
                return skills.ask(directory, instruction, data, schema, key, model=a.model_for(manifest))
        print('Campaign:', run, 'Budget:', manifest['skill_budget'], flush=True)
        manifest['status'] = 'running'
        batch.save(run, manifest)
        try:
            for i, pid in enumerate(archive['pair_ids'], 1):
                a.ensure_not_stopped(run)
                pair = a.read(run/'historical_pairs'/(pid+'.json'))
                if pair['id'] != pid or skills.signature(pair['evidence']) != pair['sha256']:
                    raise ValueError('Historical evidence integrity check failed.')
                if pid not in library['pairs']:
                    print(f"Historical pair {i}/{len(archive['pair_ids'])}, {manifest['category']} {pair['level']}", flush=True)
                skills.learn(run, library, pair, key, skill_request)
            for job in manifest['jobs']:
                a.ensure_not_stopped(run)
                if job['status'] in ('passed', 'round_limit', 'generation_failed'):
                    continue
                child = Path(job['run'])
                a.ensure_not_stopped(child)
                label = f"d{job['design']}_r"
                if not (child/'manifest.json').exists():
                    query = dict(phase='initial', level=manifest['level'], category=manifest['category'], task=manifest['task'],
                                 requirements=(run/'combined_prompt.txt').read_text(encoding='utf-8'))
                    guidance = skills.select(run, label+'0', library, query, key, skill_request)
                    transform = (lambda prompt: policy('initial', prompt, query, [])[0]) if policy else None
                    options = dict(prompt_transform=transform) if policy else {}
                    body = batch.request_initial(run, manifest, job, key, guidance=guidance, **options)
                    batch.initialize_child(run, manifest, job, body)
                if job['status'] != 'generation_failed':
                    def repair_guidance(number, base, state):
                        a.ensure_not_stopped(run)
                        query = dict(phase='repair', current_design=a.read(base['design_path']), evidence=state)
                        return skills.select(run, label+str(number), library, query, key, skill_request)
                    def transform_repair(prompt, selected, state):
                        return policy('repair', prompt, state, selected)
                    options = dict(repair_transform=transform_repair) if policy else {}
                    strategy.run_strategy(child, game_ready=True, skill_guidance=repair_guidance, **options)
                    outcome = a.read(child/'manifest.json')
                    if outcome['status'] not in ('passed', 'round_limit'):
                        raise RuntimeError(f"Unexpected terminal status in {child}: {outcome['status']}")
                    for pair in skills.pairs(child, outcome):
                        a.ensure_not_stopped(run)
                        skills.learn(run, library, pair, key, skill_request)
                    job['status'] = outcome['status']
                batch.save(run, manifest)
                report(run, manifest, library)
                print(f"Design {job['design']}/{len(manifest['jobs'])}: {job['status']}; {len(library['skills'])} skills.", flush=True)
            manifest['status'] = 'finished'
        except BaseException:
            manifest['status'] = 'stopped_or_error'
            raise
        finally:
            batch.save(run, manifest)
            report(run, manifest, library)
        print('Results:', run/'skill_results.json', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--run-dir', type=Path, help='Prepared campaign folder. Reuses saved progress.')
    group.add_argument('--continue-with-gpt5', type=Path, metavar='SOURCE_CAMPAIGN',
                       help='Prepare ten Lift L3 designs from a finished skill library.')
    parser.add_argument('--game-ready', action='store_true', help='Launch with calibrated, stopped Besiege.')
    args = parser.parse_args()
    if args.run_dir:
        folder = args.run_dir.resolve()
    elif args.continue_with_gpt5:
        folder = continue_with_gpt5(args.continue_with_gpt5)
    else:
        folder = prepare()
    if args.game_ready:
        experiment(folder)

