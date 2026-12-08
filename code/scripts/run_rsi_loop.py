"""Run a continuous BuildArena Lift L2 skill-learning experiment."""

import argparse
from decimal import Decimal
import json
from pathlib import Path
import uuid

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import experiment_api
import rsi_improver
import rsi_learning as learning
import rsi_skills
import run_rsi_learning as library_io
import run_rsi_skills as construction
import strategy_evidence as evidence
import strategy_workflow as strategy


STORE = a.STORE/'rsi'/'loops'
DONE = ('passed', 'round_limit', 'generation_failed')


def choose_trial(library, design, analysis, origin):
    """Find one applicable candidate or active skill on an independent start."""
    options, programs = [], {}
    for key, record in sorted(library['candidates'].items()):
        if origin in record['sources'] or origin in record['tests']:
            continue
        if any(not test['passed'] for test in record['tests'].values()):
            continue
        skill = record['program']
        try:
            patched, roles = learning.apply_skill(design, analysis, skill, 'lift', 'medium')
        except rsi_skills.Inapplicable:
            continue
        mode = 'reuse' if key in library['active'] else 'qualify'
        options.append(dict(id=key, topic='added_braces', stratum=mode, verdict='support',
                            effect=2 if mode == 'qualify' else 1))
        programs[key] = (mode, patched, roles, skill)
    pick, trace = rsi_improver.propose(library['policy'], {'kind': 'skill'}, options,
                                       lambda _, selected: next(iter(selected), None))
    if pick is not None:
        key = pick['id']
        mode, patched, roles, skill = programs[key]
        return dict(candidate=key, mode=mode, roles=roles, proposal=trace,
                    added=len(skill['edges']), connector_type=skill['connector_type']), patched
    return None


def reserve_review(child, manifest, current, store, origin):
    number = manifest['reviews_used'] + 1
    review = dict(round=number, input_revision=current['index'], base_revision=current['index'],
                  started=a.now(), controller='gpt_only', action='GPT_DIRECT_REPAIR')
    if current['status'] == 'evaluated' and not any('rsi_trial' in r for r in manifest['reviews']):
        trial = choose_trial(library_io.read_library(store), a.read(current['design_path']),
                             current['analysis'], origin)
        if trial is not None:
            selection, patched = trial
            path = child/'reviews'/f'review_{number:02}'/'skill_program.json'
            a.write(path, patched)
            review.update(controller='rsi_skill', action='APPLY_RSI_SKILL', rsi_trial=selection,
                          skill_path=str(path), skill_sha256=a.digest(path))
    manifest['reviews'].append(review)
    manifest['reviews_used'] = number
    a.save(child, manifest)
    return review


def sol_repair(child, manifest, current, review, key):
    number = review['round']
    state, groups, _ = evidence.make_review_evidence(child, manifest, number, include_previews=False)
    bundle = next(name for name in ('FULL_CONTEXT', 'MOTION', 'TEXT_ONLY') if groups.get(name) or name == 'TEXT_ONLY')
    decision = dict(strategy='GPT_DIRECT_REPAIR', focus='GPT_DIAGNOSES', evidence_bundle=bundle,
                    controller='deterministic_no_jev')
    state['previous_repair_errors'] = [r['repair_error'][-2500:] for r in manifest['reviews'][:-1]
                                       if r.get('repair_error')][-2:]
    payload, images = strategy.repair_payload(child, manifest, decision, state, groups, current)
    review.update(decision, controller='gpt_only', attached_images=images)
    a.save(child, manifest)
    body = a.request(child, manifest, f'review_{number:02}_sol',
                     experiment_api.OPENAI+'/chat/completions', payload, key)
    try:
        design = strategy.validate_contract(a.parse_repair(body, manifest['category'], manifest['level'],
                                                            manifest.get('representation', 'operations')))
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        review['repair_error'] = str(exc)
        return
    signature = evidence.fingerprint(design)
    if any(evidence.fingerprint(a.read(r['design_path'])) == signature for r in manifest['revisions']):
        review['repair_error'] = 'The submitted program duplicates an earlier revision.'
        return
    a.build_revision(child, manifest, number, design)


def record_trial(store, review, revision, origin):
    if revision['status'] == 'evaluated':
        analysis = library_io.scored(revision, Path(revision['directory']))
        passed = analysis['pass']
        artifact = str(Path(revision['directory'])/'analysis.json')
    else:
        passed = False  # Construction failure cannot qualify a program.
        artifact = str(Path(revision['directory'])/'design.json')
    selection = review['rsi_trial']
    key = selection['candidate']
    with library_io.lock(store):
        library = library_io.read_library(store)
        record = library['candidates'][key]
        if origin not in record['sources'] and origin not in record['tests']:
            learning.record_result(library, key, origin, artifact, passed)
            a.write(store/'library.json', library)
        active = key in library['active']
    review['rsi_outcome'] = dict(passed=passed, active=active, evidence=artifact,
                                native_status=revision['status'])


def learn_from_pass(child, manifest, current, store):
    if current['index'] == 0 or 'rsi_discovery' in manifest:
        return
    review = next(r for r in manifest['reviews'] if r['round'] == current['index'])
    if 'rsi_trial' in review:
        return
    base = next(r for r in manifest['revisions'] if r['index'] == review['input_revision'])
    if base['status'] != 'evaluated' or base['analysis']['pass'] is not False:
        return
    try:
        draft = library_io.discover(store, child/'manifest.json', base['index'], current['index'])
        manifest['rsi_discovery'] = dict(status=draft['status'], candidate=draft['candidate'],
                                         evidence=draft['evidence'])
    except (ValueError, FileNotFoundError) as exc:
        manifest['rsi_discovery'] = dict(status='outside_supported_extractor', reason=str(exc))


def run_episode(child, store, key, stop_root):
    manifest = a.read(child/'manifest.json')
    a.verify(child, manifest)
    if not manifest['revisions']:
        raise RuntimeError(f'Initial construction needs recovery: {child}')
    origin = library_io.lineage(child/'manifest.json')
    if 'rsi_release_at_start' not in manifest:
        manifest['rsi_release_at_start'] = library_io.read_library(store)['release']
        a.save(child, manifest)
    while True:
        a.ensure_not_stopped(stop_root)
        a.ensure_not_stopped(child)
        current = manifest['revisions'][-1]
        previous = next((r for r in manifest['reviews'] if r['round'] == current['index']), None)
        if current['status'] == 'prepared':
            if previous and 'rsi_trial' in previous and 'rsi_export_check' not in current:
                selected = previous['rsi_trial']
                parent = next(r for r in manifest['revisions'] if r['index'] == previous['input_revision'])
                try:
                    current['rsi_export_check'] = rsi_skills.verify_export(
                        parent['machine_bsg'], current['machine_bsg'], selected['added'],
                        selected['connector_type'])
                except ValueError as exc:
                    current.update(status='construction_failed', error=str(exc))
                a.save(child, manifest)
                if current['status'] == 'construction_failed':
                    continue
            strategy.run_strategy(child, game_ready=True, physics_only=True)
            manifest = a.read(child/'manifest.json')
            continue
        if current['status'] not in ('evaluated', 'construction_failed'):
            raise RuntimeError(f"Revision {current['index']} needs recovery from {current['status']}.")
        review = next((r for r in manifest['reviews'] if not r.get('completed')), None)
        if review and review['round'] == current['index']:
            review['completed'] = a.now()
            a.save(child, manifest)
            review = None

        if previous and 'rsi_trial' in previous and 'rsi_outcome' not in previous:
            record_trial(store, previous, current, origin)
            a.save(child, manifest)
        if current.get('analysis', {}).get('pass') is True:
            learn_from_pass(child, manifest, current, store)
            manifest['status'] = 'passed'
            a.save(child, manifest)
            return manifest
        if review is None and manifest['reviews_used'] >= manifest['max_rounds']:
            manifest['status'] = 'round_limit'
            a.save(child, manifest)
            return manifest

        if review is None:
            review = reserve_review(child, manifest, current, store, origin)
        if review['input_revision'] != current['index']:
            raise RuntimeError('Pending repair lost its recorded input revision.')
        a.ensure_not_stopped(stop_root)
        if 'rsi_trial' in review:
            selected = review['rsi_trial']
            if a.digest(review['skill_path']) != review['skill_sha256']:
                raise ValueError('The prepared skill program changed.')
            print('Repair', review['round'], selected['mode'], selected['candidate'][:12], flush=True)
            construction.build_variant(child, manifest, review['round'], a.read(review['skill_path']),
                                       current['machine_bsg'], selected['added'], selected)
        else:
            sol_repair(child, manifest, current, review, key)
        review['completed'] = a.now()
        a.save(child, manifest)


def prepare(episodes, max_tokens):
    if episodes < 1:
        raise ValueError('Choose a positive episode count.')
    run = STORE/uuid.uuid4().hex[:8]
    (run/'physics_evaluation').mkdir(parents=True)
    paths = [__file__, learning.__file__, library_io.__file__, rsi_improver.__file__,
             rsi_skills.__file__, construction.__file__]
    pins = {str(Path(p).resolve()): a.digest(p) for p in paths}
    batches, estimates = [], []
    for first in range(0, episodes, 5):
        path, manifest = batch.plan(samples=min(5, episodes-first), category='lift', level='medium',
                                    decision_policy='gpt_only', max_rounds=3, max_tokens=max_tokens,
                                    output_store=run, update_latest=False, compact_directory=True)
        manifest['implementation_hashes'].update(pins)
        batch.save(path, manifest)
        batches.append(path.name)
        estimates.append(batch.estimate(manifest))
    budget = sum((Decimal(e['all_generation_and_review_allowance_usd']) for e in estimates), Decimal(0))
    a.write(run/'loop.json', dict(schema=1, batches=batches, episodes=episodes, status='planned',
                                 max_model_calls=4*episodes, planning_usd=str(budget),
                                 library=str(library_io.STORE.resolve())))
    print('PLANNED LOOP:', run, flush=True)
    return run


def print_budget(run, config):
    print(f"{config['episodes']} designs, three repair slots each, at most "
          f"{config['max_model_calls']} Sol calls. Estimated full allowance USD {config['planning_usd']} "
          "at the saved rates. Early passes and skill trials reduce usage.", flush=True)
    print('Loop directory:', run, flush=True)


def summary(run, config, batches, store):
    rows = []
    successes, finished, sol_calls = 0, 0, 0
    for _, manifest in batches:
        for job in manifest['jobs']:
            child = Path(job['run'])
            saved = a.read(child/'manifest.json') if (child/'manifest.json').is_file() else {}
            reviews = saved.get('reviews', [])
            scored = [r for r in saved.get('revisions', []) if r['status'] == 'evaluated']
            first_pass = next((r['index'] for r in scored if r['analysis']['pass']), None)
            requests = saved.get('requests', []) + ([job['initial_request']] if job.get('initial_request') else [])
            if job['status'] in DONE:
                finished += 1
                successes += job['status'] == 'passed'
                sol_calls += len(requests)
            rows.append(dict(episode=len(rows)+1, status=job['status'], first_pass=first_pass,
                             sol_calls=len(requests), physics_trials=len(scored),
                             release_at_start=saved.get('rsi_release_at_start'),
                             cumulative_pass_rate=successes/finished if job['status'] in DONE else None,
                             cumulative_calls_per_design=sol_calls/finished if job['status'] in DONE else None,
                             repairs=len(reviews), run=str(child), discovered=saved.get('rsi_discovery'),
                             skill_trials=[dict(mode=r['rsi_trial']['mode'], round=r['round'],
                                                candidate=r['rsi_trial']['candidate'],
                                                outcome=r.get('rsi_outcome')) for r in reviews if 'rsi_trial' in r]))
    state = library_io.read_library(store)
    result = dict(status=config['status'], completed=finished, passed=successes, sol_calls=sol_calls,
                  success_rate=successes/finished if finished else None,
                  current_release=state['release'], candidates=len(state['candidates']),
                  active=state['active'], episodes=rows)
    a.write(run/'summary.json', result)
    return result


def run_loop(run):
    config = a.read(run/'loop.json')
    store = Path(config['library'])
    lock = a.STORE/'batch_runner'
    (lock/'physics_evaluation').mkdir(parents=True, exist_ok=True)
    with a.console.exclusive_runner(lock):
        batches = [(run/name, a.read(run/name/'batch.json')) for name in config['batches']]
        for path, manifest in batches:
            batch.verify(path, manifest)
        if config['status'] == 'finished':
            return summary(run, config, batches, store)
        a.ensure_not_stopped(run)
        print_budget(run, config)
        batch.check_observer()
        key = experiment_api.api_key('openai')
        if not library_io.read_library(store)['candidates'] and construction.DEFAULT_SOURCE.is_file():
            library_io.discover(store, construction.DEFAULT_SOURCE, 1, 2)
        config['status'] = 'running'
        a.write(run/'loop.json', config)
        try:
            for path, manifest in batches:
                for job in manifest['jobs']:
                    a.ensure_not_stopped(run)
                    batch.stopped(path)
                    if job['status'] in DONE:
                        continue
                    child = Path(job['run'])
                    if not (child/'manifest.json').is_file():
                        body = batch.request_initial(path, manifest, job, key)
                        a.ensure_not_stopped(run)
                        batch.initialize_child(path, manifest, job, body)
                    if job['status'] != 'generation_failed':
                        result = run_episode(child, store, key, run)
                        job['status'] = result['status']
                    batch.save(path, manifest)
                    stats = summary(run, config, batches, store)
                    print(f"{stats['completed']}/{config['episodes']} complete; "
                          f"{stats['passed']} passes; {len(stats['active'])} active skills.", flush=True)
                manifest['status'] = 'finished'
                batch.save(path, manifest)
            config['status'] = 'finished'
        except BaseException:
            config['status'] = 'stopped_or_error'
            raise
        finally:
            a.write(run/'loop.json', config)
            result = summary(run, config, batches, store)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--episodes', type=int)
    group.add_argument('--run-dir', type=Path)
    parser.add_argument('--max-tokens', type=int, default=32768)
    parser.add_argument('--plan-only', action='store_true')
    parser.add_argument('--game-ready', action='store_true')
    args = parser.parse_args()
    if not (args.plan_only or args.game_ready):
        parser.error('Use --game-ready with stopped calibrated Besiege, or --plan-only.')
    run = prepare(args.episodes, args.max_tokens) if args.run_dir is None else args.run_dir.resolve()
    if args.plan_only:
        print_budget(run, a.read(run/'loop.json'))
    else:
        print(json.dumps(run_loop(run), indent=2))


if __name__ == '__main__':
    main()
