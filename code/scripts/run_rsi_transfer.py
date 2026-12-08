"""Run the saved eight-design Lift L2 loop and a frozen-library Lift L3 transfer test."""

import argparse
from decimal import Decimal
from pathlib import Path

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_game_profile as game_profile
import rsi_improver
import rsi_learning as learning
import rsi_skills
import run_rsi_learning as library_io
import run_rsi_loop as loop


BASELINE = a.STORE/'strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76'/'summary.json'


def select_transfer(library, design, analysis, origin):
    """Match the unchanged L2 program against the local block IDs of one L3 component."""
    components = design['components']
    if [c['name'] for c in components] != ['engine', 'chassis']:
        raise ValueError('Expected the native Lift L3 component layout.')
    options, matches = [], {}
    reasons = {}
    for key, record in sorted(library['candidates'].items()):
        if origin in record['sources'] or origin in record['tests']:
            reasons[key] = 'previously observed starting design'
            continue
        if any(not result['passed'] for result in record['tests'].values()):
            reasons[key] = 'retired on L2'
            continue
        skill = record['program']
        if (skill['category'], skill['level']) != ('lift', 'medium'):
            raise ValueError('Expected a skill from the Lift L2 library.')
        reasons[key] = {}
        for index in (1, 0):  # Prefer the chassis when both components match.
            component = components[index]
            try:
                # The hard-level scorer supplies the measurements. The component
                # implements the same machine API used by the source skill.
                edited, roles = learning.apply_skill(component, analysis, skill, 'lift', 'medium')
            except rsi_skills.Inapplicable as exc:
                reasons[key][component['name']] = str(exc)
                continue
            children = list(components)
            children[index] = edited
            added = len(skill['edges'])
            patched = dict(design, components=children, expected_parts=design['expected_parts']+added,
                           repair_notes=edited['repair_notes'])
            patched.pop('repair_contract', None)
            status = 'active' if key in library['active'] else 'pending'
            matches[key] = (dict(candidate=key, mode='transfer_'+status, component=component['name'],
                                 roles=roles, added=added, connector_type=skill['connector_type']), patched)
            options.append(dict(id=key, topic='added_braces', stratum=status, verdict='support',
                                effect=2 if status == 'active' else 1))
            break
    pick, trace = rsi_improver.propose(library['policy'], {'kind': 'skill'}, options,
                                       lambda _, selected: next(iter(selected), None))
    if pick is None:
        return None, reasons
    selection, patched = matches[pick['id']]
    selection['proposal'] = trace
    return (selection, patched), reasons


def reserve_transfer(child, manifest, revision, library, origin):
    number = manifest['reviews_used']+1
    review = dict(round=number, input_revision=revision['index'], base_revision=revision['index'],
                  started=a.now(), controller='gpt_only', action='GPT_DIRECT_REPAIR')
    if revision['status'] == 'evaluated' and not any('rsi_trial' in r for r in manifest['reviews']):
        trial, reasons = select_transfer(library, a.read(revision['design_path']), revision['analysis'], origin)
        review['transfer_check'] = dict(matched=trial is not None, reasons=reasons)
        if trial:
            selection, patched = trial
            path = child/'reviews'/f'review_{number:02}'/'skill_program.json'
            a.write(path, patched)
            review.update(controller='rsi_skill', action='APPLY_RSI_SKILL', rsi_trial=selection,
                          skill_path=str(path), skill_sha256=a.digest(path))
    manifest['reviews'].append(review)
    manifest['reviews_used'] = number
    a.save(child, manifest)
    return review


def transfer_episode(child, library, key, stop_root):
    manifest = a.read(child/'manifest.json')
    a.verify(child, manifest)
    if (manifest['category'], manifest['level']) != ('lift', 'hard') or not manifest['revisions']:
        raise ValueError(f'Expected a constructed Lift L3 starting design in {child}.')
    origin = library_io.lineage(child/'manifest.json')
    if 'rsi_release_at_start' not in manifest:
        manifest.update(rsi_release_at_start=library['release'], cross_design_memory=True)
        a.save(child, manifest)
    elif manifest['rsi_release_at_start'] != library['release']:
        raise ValueError('The L3 episode was started with a different L2 release.')
    while True:
        a.ensure_not_stopped(stop_root)
        a.ensure_not_stopped(child)
        rev = manifest['revisions'][-1]
        previous = next((r for r in manifest['reviews'] if r['round'] == rev['index']), None)
        trial = previous.get('rsi_trial') if previous else None
        if trial:
            parent = next(r for r in manifest['revisions'] if r['index'] == previous['input_revision'])
        if rev['status'] == 'prepared':
            if trial and 'rsi_export_check' not in rev:
                try:
                    rev['rsi_export_check'] = rsi_skills.verify_export(
                        parent['machine_bsg'], rev['machine_bsg'], trial['added'], trial['connector_type'])
                except ValueError as exc:
                    rev.update(status='construction_failed', error=str(exc))
                a.save(child, manifest)
                if rev['status'] == 'construction_failed':
                    continue
            loop.strategy.run_strategy(child, game_ready=True, physics_only=True)
            manifest = a.read(child/'manifest.json')
            continue
        if rev['status'] not in ('evaluated', 'construction_failed'):
            raise RuntimeError(f"Revision {rev['index']} needs recovery from {rev['status']}.")
        if previous:
            previous.setdefault('completed', a.now())
        if trial and 'rsi_outcome' not in previous:
            before = library_io.scored(parent, Path(parent['directory']))
            after = library_io.scored(rev, Path(rev['directory'])) if rev['status'] == 'evaluated' else {}
            previous['rsi_outcome'] = dict(passed=after.get('pass', False), native_status=rev['status'],
                                           component=trial['component'], before=before, after=after)
        pending = next((r for r in manifest['reviews'] if not r.get('completed')), None)
        passed = rev.get('analysis', {}).get('pass') is True
        if passed or (pending is None and manifest['reviews_used'] >= manifest['max_rounds']):
            manifest['status'] = 'passed' if passed else 'round_limit'
            a.save(child, manifest)
            return manifest
        review = pending or reserve_transfer(child, manifest, rev, library, origin)
        if review['input_revision'] != rev['index']:
            raise RuntimeError('Pending transfer repair lost its input revision.')
        a.ensure_not_stopped(stop_root)
        if 'rsi_trial' in review:
            trial = review['rsi_trial']
            if a.digest(review['skill_path']) != review['skill_sha256']:
                raise ValueError('The prepared L3 skill program changed.')
            loop.construction.build_variant(child, manifest, review['round'], a.read(review['skill_path']),
                                            rev['machine_bsg'], trial['added'], trial)
        else:
            loop.sol_repair(child, manifest, rev, review, key)
        review['completed'] = a.now()
        a.save(child, manifest)


def batches_for(folder, config, level):
    batches = []
    for name in config['batches']:
        path = folder/name
        manifest = a.read(path/'batch.json')
        batch.verify(path, manifest)
        settings = tuple(manifest[k] for k in ('category', 'level', 'model', 'representation', 'decision_policy',
                                                'max_rounds', 'max_sol_images', 'max_jev_requests'))
        if settings != ('lift', level, a.MODEL, 'operations', 'gpt_only', 3, 16, 0):
            raise ValueError(f'Unexpected experiment settings in {path}.')
        batches.append((path, manifest))
    if len(set(config['batches'])) != len(batches) or sum(m['samples'] for _, m in batches) != 8:
        raise ValueError('The stage must contain eight distinct design slots.')
    return batches


def prepare(run):
    source = a.read(run/'loop.json')
    source_batches = batches_for(run, source, 'medium')
    folder = run/'l3'
    if (folder/'transfer.json').is_file():
        return
    folder.mkdir(exist_ok=True)
    pins = dict(source_batches[0][1]['implementation_hashes'])
    pins[str(Path(__file__).resolve())] = a.digest(__file__)
    pins[str(Path(game_profile.__file__).resolve())] = a.digest(game_profile.__file__)
    names, budget = [], Decimal(0)
    for size in (5, 3):
        path, manifest = batch.plan(samples=size, category='lift', level='hard', decision_policy='gpt_only',
                                    max_rounds=3, max_tokens=source_batches[0][1]['max_tokens'],
                                    output_store=folder, update_latest=False, compact_directory=True)
        manifest['implementation_hashes'].update(pins)
        batch.save(path, manifest)
        names.append(path.name)
        budget += Decimal(batch.estimate(manifest)['all_generation_and_review_allowance_usd'])
    baseline = a.read(BASELINE)
    if (baseline['status'], baseline['model'], baseline['decision_policy'], baseline['repair_image_policy']) != (
            'finished', a.MODEL, 'gpt_only', 'expanded_context_v1'):
        raise ValueError('Unexpected direct-Sol historical reference.')
    a.write(folder/'transfer.json', dict(schema=1, status='planned', episodes=8, batches=names,
            max_model_calls=32, planning_usd=str(budget), baseline=dict(path=str(BASELINE),
            sha256=a.digest(BASELINE), passed=baseline['final_passes'], designs=baseline['completed'])))


def freeze(run, source, config):
    path = run/'l3'/'library.json'
    if config.get('snapshot_sha256'):
        if a.digest(path) != config['snapshot_sha256']:
            raise ValueError('The frozen L2 library changed.')
    else:
        if source['status'] != 'finished':
            raise ValueError('L2 must finish before the library is frozen.')
        with library_io.lock(Path(source['library'])):
            library = library_io.read_library(Path(source['library']))
            a.write(path, library)
        config['snapshot_sha256'] = a.digest(path)
        a.write(path.parent/'transfer.json', config)
    return a.read(path)


def write_summary(folder, config, batches, store, transfer):
    result = loop.summary(folder, config, batches, store)
    if transfer:
        for row in result['episodes']:
            manifest_path = Path(row['run'])/'manifest.json'
            reviews = a.read(manifest_path)['reviews'] if manifest_path.is_file() else []
            row['eligibility_checks'] = sum('transfer_check' in r for r in reviews)
        trials = [trial for row in result['episodes'] for trial in row['skill_trials']]
        scored = [t for t in trials if (t['outcome'] or {}).get('native_status') == 'evaluated']
        skill_passes = sum(t['outcome']['passed'] for t in scored)
        passes_by_status = {status: sum(t['outcome']['passed'] for t in scored
                                        if t['mode'] == 'transfer_'+status) for status in ('active', 'pending')}
        reference = config['baseline']
        baseline_rate = reference['passed']/reference['designs']
        result['transfer'] = dict(l2_snapshot_sha256=config['snapshot_sha256'],
                                  designs_checked=sum(row['eligibility_checks'] > 0 for row in result['episodes']),
                                  designs_with_skill=len(trials),
                                  physically_scored_trials=len(scored), immediate_skill_passes=skill_passes,
                                  skill_passes_by_l2_status=passes_by_status,
                                  historical_sol=reference, historical_pass_rate=baseline_rate,
                                  difference_from_historical_rate=result['success_rate']-baseline_rate
                                  if result['completed'] == 8 else None)
        a.write(folder/'summary.json', result)
    return result


def run_stage(run, folder, config, batches, store, key, library=None):
    transfer = library is not None
    config_path = folder/('transfer.json' if transfer else 'loop.json')
    config['status'] = 'running'
    a.write(config_path, config)
    try:
        for path, manifest in batches:
            for job in manifest['jobs']:
                a.ensure_not_stopped(run)
                a.ensure_not_stopped(folder)
                batch.stopped(path)
                if job['status'] in loop.DONE:
                    continue
                child = Path(job['run'])
                if not (child/'manifest.json').exists():
                    body = batch.request_initial(path, manifest, job, key)
                    a.ensure_not_stopped(run)
                    batch.initialize_child(path, manifest, job, body)
                if job['status'] != 'generation_failed':
                    result = (transfer_episode(child, library, key, run) if transfer
                              else loop.run_episode(child, store, key, run))
                    job['status'] = result['status']
                batch.save(path, manifest)
                stats = write_summary(folder, config, batches, store, transfer)
                print(f"Lift {manifest['level']}: {stats['completed']}/8 complete, {stats['passed']} passes.",
                      flush=True)
            manifest['status'] = 'finished'
            batch.save(path, manifest)
        config['status'] = 'finished'
    except BaseException:
        config['status'] = 'stopped_or_error'
        raise
    finally:
        a.write(config_path, config)
        write_summary(folder, config, batches, store, transfer)


def campaign(run, game_ready):
    folder = run/'l3'
    source, config = a.read(run/'loop.json'), a.read(folder/'transfer.json')
    if a.digest(config['baseline']['path']) != config['baseline']['sha256']:
        raise ValueError('Archived reference changed.')
    budget = Decimal(source['planning_usd']) + Decimal(config['planning_usd'])
    print(f"8 Lift L2 + 8 Lift L3, at most 64 Sol calls. Full-use estimate USD {budget}.", flush=True)
    if not game_ready:
        batches_for(run, source, 'medium')
        batches_for(folder, config, 'hard')
        game_root, _, _ = game_profile.read(game_profile.LOCAL_CONFIG)
        print(f'Configured Besiege installation: {game_root}', flush=True)
        return
    batch_lock = a.STORE/'batch_runner'
    (batch_lock/'physics_evaluation').mkdir(parents=True, exist_ok=True)
    with a.console.exclusive_runner(batch_lock):
        # Reload the durable states under the same lock used by the standalone L2 runner.
        source, config = a.read(run/'loop.json'), a.read(folder/'transfer.json')
        l2, l3 = batches_for(run, source, 'medium'), batches_for(folder, config, 'hard')
        if config['status'] == 'finished':
            freeze(run, source, config)
            write_summary(folder, config, l3, folder, True)
            return
        a.ensure_not_stopped(run)
        with game_profile.use(game_profile.LOCAL_CONFIG):
            batch.check_observer()
            key = loop.experiment_api.api_key('openai')
            store = Path(source['library'])
            if source['status'] != 'finished':
                if not library_io.read_library(store)['candidates'] and loop.construction.DEFAULT_SOURCE.is_file():
                    library_io.discover(store, loop.construction.DEFAULT_SOURCE, 1, 2)
                run_stage(run, run, source, l2, store, key)
            if any(j['status'] not in loop.DONE for _, m in l2 for j in m['jobs']):
                raise ValueError('L2 still has unfinished designs.')
            library = freeze(run, source, config)
            run_stage(run, folder, config, l3, folder, key, library)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare', action='store_true')
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--game-ready', action='store_true')
    args = parser.parse_args()
    run = args.run_dir.resolve()
    if args.prepare:
        prepare(run)
    campaign(run, args.game_ready)
