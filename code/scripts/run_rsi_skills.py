"""Prepare and run the Lift L2 brace ablations and matched direct-Sol pilot."""

import argparse
from copy import deepcopy
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import shutil
import uuid

import adaptive_game
import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import experiment_api
import rsi_skills as skills
import strategy_evidence
import strategy_workflow


STORE = a.STORE / 'rsi'
DEFAULT_SOURCE = (a.STORE / 'gpt_matrix/sol_20261116_115402_365d/settings/'
                  'lift_medium_sol_20261116_115402_d910/design_04/manifest.json')
DONE = ('passed', 'round_limit')


def archived_path(value):
    """Resolve paths saved before the Windows workspace migration."""
    path = Path(value)
    if path.exists():
        return path.resolve()
    for i, component in enumerate(path.parts):
        if component.lower() in ('outputs', 'baseline', 'code'):
            relocated = a.ROOT.joinpath(*path.parts[i:])
            if relocated.exists():
                return relocated.resolve()
    raise FileNotFoundError('Missing archived artifact: ' + str(path))


def source_case(path, index):
    old = a.read(path)
    if ((old['category'], old['level']) != ('lift', 'medium')
            or a.model_for(old) != a.MODEL or old.get('decision_policy') != 'gpt_only'):
        raise ValueError('Select a saved direct GPT-6.1 Sol BuildArena Lift L2 design manifest.')
    revision = next((r for r in old['revisions'] if r['index'] == index), None)
    if not revision or revision['status'] != 'evaluated' or revision['analysis']['pass'] is not False:
        raise ValueError('Select a native-scored failed revision as the common start.')
    directory = path.parent / 'revisions' / f'r{index:02}'
    design = a.read(directory / 'design.json')
    if a.read(directory / 'analysis.json') != revision['analysis']:
        raise ValueError('The saved score differs from the source manifest.')
    prompt = path.parent / 'combined_prompt.txt'
    if a.digest(prompt) != old['prompt_sha256']:
        raise ValueError('The source task prompt differs from its manifest.')
    return old, revision, directory, design, prompt


def copy_seed(run, revision, directory):
    """Freeze one scored input for the two arms, including their visual evidence."""
    seed = run / 'seed'
    seed.mkdir()
    saved = seed / 'r00'
    shutil.copytree(directory, saved)
    capture = archived_path(revision['capture_dir'])
    target = seed / 'captures'
    shutil.copytree(capture, target)
    for metadata in target.glob('*.json'):
        record = a.read(metadata)
        if isinstance(record, dict) and 'images' in record:
            for item in record['images']:
                relative = archived_path(item['path']).relative_to(capture)
                item['path'] = str(target / relative)
            a.write(metadata, record)
    parent = deepcopy(revision)
    parent.update(index=0, original_index=revision['index'], directory=str(saved),
                  design_path=str(saved/'design.json'), capture_dir=str(target))
    for field, name in (('machine_bsg', 'original.bsg'), ('csv_path', 'scored.csv')):
        destination = seed / name
        shutil.copyfile(archived_path(revision[field]), destination)
        parent[field] = str(destination)
    raw = target / 'raw_telemetry.txt'
    if a.digest(raw) != parent['raw_sha256'] or a.digest(parent['csv_path']) != parent['csv_sha256']:
        raise ValueError('Archived telemetry differs from its recorded hashes.')
    _, coverage = a.original_physics.validate_and_extract(raw.read_text(encoding='utf-8'), parent)
    if coverage != parent['telemetry']:
        raise ValueError('Archived telemetry coverage differs from its recorded receipt.')
    during = parent.get('during_capture')
    if during:
        during['index_path'] = str(target/'during.json')
        for item in during['images']:
            item['path'] = str(target / archived_path(item['path']).relative_to(capture))
    parent['images'] = a.image_inventory(parent)
    strategy_evidence.inventory(parent)  # Includes hash checks for the timed views.
    for old, new in zip(revision['images'], parent['images'], strict=True):
        if (old['phase'], old['view'], old['sha256']) != (new['phase'], new['view'], new['sha256']):
            raise ValueError('Archived before/after evidence changed.')
    return parent


def new_arm(run, label, source, prompt, design, repairs, implementation, parent=None):
    directory = run / label
    directory.mkdir()
    shutil.copyfile(prompt, directory/'combined_prompt.txt')
    a.write(directory/'seed_design.json', design)
    manifest = dict(schema='buildarena-adaptive-v1', status='physics_ready_for_review' if parent else 'planned',
                    run=str(directory), category='lift', level='medium', task=source['task'],
                    model=a.MODEL, api_provider='openai', decision_policy='gpt_only',
                    representation=source.get('representation', 'operations'),
                    max_rounds=repairs, max_tokens=source['max_tokens'], tracking_seed=source['tracking_seed'],
                    seed_id=label, machine_project=str(a.BASE/'datacache'/f'rsi_{run.name}_{label}'),
                    initial_generation_reused=True, http_retries=0, reviews_used=0,
                    revisions=[deepcopy(parent)] if parent else [], reviews=[], requests=[],
                    source_hashes=a.sources(), implementation_hashes=implementation,
                    prompt_sha256=a.digest(directory/'combined_prompt.txt'),
                    seed_design_sha256=a.digest(directory/'seed_design.json'),
                    prices={a.MODEL: experiment_api.openai_prices(a.MODEL)},
                    planned_text_bytes=(directory/'combined_prompt.txt').stat().st_size
                    + (directory/'seed_design.json').stat().st_size + 30000,
                    **strategy_workflow.gpt_only_settings(repairs))
    a.save(directory, manifest)
    return directory, manifest


def build_variant(directory, manifest, index, design, parent_export, added, skill):
    revision = a.build_revision(directory, manifest, index, design)
    if revision['status'] == 'prepared':
        try:
            revision['rsi_export_check'] = skills.verify_export(
                parent_export, revision['machine_bsg'], added, skill['connector_type'])
        except ValueError as exc:
            revision.update(status='construction_failed', error=str(exc))
        a.save(directory, manifest)
    return revision


def plan(mode, source_path, source_index, repairs=None, variant='full'):
    source_path = Path(source_path).resolve()
    source, revision, directory, design, prompt = source_case(source_path, source_index)
    if mode == 'paired':
        available = min(a.MAX_ROUNDS, source['max_rounds']) - source_index
        repairs = available if repairs is None else repairs
        if not 1 <= repairs <= available:
            raise ValueError(f'This checkpoint has {available} remaining repairs under its original cap.')
        for name, digest in source['source_hashes'].items():
            if a.digest(archived_path(name)) != digest:
                raise ValueError('Original task, builder or scorer changed since the saved physics test.')
    else:
        repairs = 1  # The native manifest requires a positive cap; ablations run physics only.
    run = STORE / (datetime.now().strftime('%m%d%H%M') + uuid.uuid4().hex[:5])
    run.mkdir(parents=True)
    (run/'physics_evaluation').mkdir()
    library = run/'library.json'
    shutil.copyfile(skills.LIBRARY, library)
    skill = skills.load_library(library)
    paths = [Path(__file__), Path(skills.__file__), library, Path(a.__file__),
             Path(a.generation.__file__), Path(a.generation.single.__file__), Path(a.original_physics.__file__),
             Path(a.console.__file__), Path(adaptive_game.__file__), Path(strategy_workflow.__file__),
             Path(strategy_evidence.__file__), Path(experiment_api.__file__),
             Path(__file__).with_name('bounded_openrouter.py'), Path(skills.buildarena_tree.__file__),
             a.ROOT/'code/observer/BuildArenaObserver.cs', a.ROOT/'code/observer/Mod.xml',
             *a.generation.prompts.dependencies()]
    implementation = {str(p.resolve()): a.digest(p) for p in paths}
    campaign = dict(schema=1, mode=mode, arms=[], source=str(source_path), source_revision=source_index,
                    status='planned', variant=variant, repairs=repairs)
    parent_export = archived_path(revision['machine_bsg'])
    if mode == 'ablation':
        roles = skills.bind_roles(design, skill)
        for label in skills.VARIANTS:
            trial = skills.make_variant(design, skill, roles, label)
            arm, manifest = new_arm(run, label, source, prompt, trial, repairs, implementation)
            built = build_variant(arm, manifest, 0, trial, parent_export,
                                  trial['expected_parts']-design['expected_parts'], skill)
            if built['status'] != 'prepared':
                raise ValueError(f'Ablation {label} failed offline. Inspect {arm/"revisions/r00"}.')
            campaign['arms'].append(label)
        campaign['selection'] = dict(roles=roles, variant='all')
    else:
        parent = copy_seed(run, revision, directory)
        control, baseline = new_arm(run, 'sol', source, prompt, design, repairs, implementation, parent)
        arm, manifest = new_arm(run, 'skill', source, prompt, design, repairs, implementation, parent)
        campaign['arms'] = ['sol', 'skill']
        try:
            roles = skills.select(design, parent['analysis'], skill, source['category'], source['level'])
        except skills.Inapplicable as exc:
            campaign['selection'] = dict(status='abstained', reason=str(exc))
        else:
            trial = skills.make_variant(design, skill, roles, variant)
            manifest['reviews_used'] = 1
            manifest['reviews'].append(dict(round=1, input_revision=0, base_revision=0, started=a.now(),
                                            controller='rsi_skill', action='APPLY_RSI_SKILL'))
            built = build_variant(arm, manifest, 1, trial, parent['machine_bsg'],
                                  trial['expected_parts']-design['expected_parts'], skill)
            if built['status'] == 'preparation_error':
                raise ValueError('Preparation failed for the skill candidate. See its revision log.')
            manifest['reviews'][0]['completed'] = a.now()
            a.save(arm, manifest)
            campaign['selection'] = dict(status='applied', id=skill['id'], revision=skill['revision'],
                                         roles=roles, variant=variant, preparation=built['status'])
        # Exercise the existing full-context evidence path without invoking Sol.
        strategy_evidence.make_review_evidence(control, baseline, 1, include_previews=False)
    campaign['seed_hashes'] = {str(p): a.digest(p) for p in (run/'seed').rglob('*') if p.is_file()}
    a.write(run/'campaign.json', campaign)
    verify(run, campaign)
    report(run, campaign)
    a.write(STORE/f'latest_{mode}.json', {'run': str(run)})
    print_estimate(run, campaign)
    print('PLANNED:', run)
    return run


def arms(run, campaign):
    return [(run/name, a.read(run/name/'manifest.json')) for name in campaign['arms']]


def verify(run, campaign):
    expected = {'ablation': list(skills.VARIANTS), 'paired': ['sol', 'skill']}
    if campaign['schema'] != 1 or campaign['arms'] != expected.get(campaign['mode']):
        raise ValueError('Invalid RSI campaign structure.')
    for name, expected_hash in campaign['seed_hashes'].items():
        if a.digest(name) != expected_hash:
            raise ValueError('Frozen starting evidence changed: ' + name)
    for directory, manifest in arms(run, campaign):
        if (manifest['run'], manifest['max_rounds'], manifest['decision_policy'], manifest['api_provider']) != (
                str(directory), campaign['repairs'], 'gpt_only', 'openai'):
            raise ValueError('The matched arm configuration changed.')
        a.verify(directory, manifest)
        for rev in manifest['revisions']:
            if rev['status'] == 'prepared' and a.digest(rev['prepared_bsg']) != rev['prepared_sha256']:
                raise ValueError('Prepared machine changed: ' + rev['machine_name'])


def print_estimate(run, campaign):
    calls = 0
    cost = Decimal(0)
    if campaign['mode'] == 'paired':
        for _, manifest in arms(run, campaign):
            cap = manifest['max_rounds'] - sum(r.get('controller') == 'rsi_skill' for r in manifest['reviews'])
            calls += cap
            per_call = Decimal(a.estimate(manifest)['estimated_full_remaining_batch_usd'])/manifest['max_rounds']
            cost += cap * per_call
    print(json.dumps(dict(max_sol_calls=calls, estimated_full_api_allowance_usd=str(cost),
                          max_physics_trials=len(campaign['arms']) if campaign['mode']=='ablation'
                          else len(campaign['arms'])*campaign['repairs'],
                          note='Offline allowance using recorded rates and token caps; actual usage is logged.'),
                     indent=2), flush=True)


def report(run, campaign):
    results = {}
    for directory, manifest in arms(run, campaign):
        states = {r['index']: r for r in manifest['revisions']}
        passed = next((i for i, r in states.items() if r.get('analysis', {}).get('pass')), None)
        rows = [dict(index=i, status=r['status'], parts=r.get('parts'),
                     official_pass=r.get('analysis', {}).get('pass'),
                     max_height=r.get('analysis', {}).get('max_height'),
                     elevation_change=r.get('analysis', {}).get('elevation_change'),
                     export_check=r.get('rsi_export_check')) for i, r in states.items()]
        results[directory.name] = dict(status=manifest['status'], first_pass=passed,
                                       repair_attempts=manifest['reviews_used'], sol_calls=len(manifest['requests']),
                                       estimated_usage_usd=str(sum((Decimal(r['estimated_cost_usd'])
                                                                   for r in manifest['requests']
                                                                   if r.get('estimated_cost_usd') is not None), Decimal(0))),
                                       revisions=rows)
        if campaign['mode'] == 'paired':
            complete = {r['round'] for r in manifest['reviews'] if r.get('completed')
                        and (r['round'] not in states or states[r['round']]['status'] in
                             ('evaluated', 'construction_failed'))}
            results[directory.name]['pass_by_repair'] = {
                n: True if passed is not None and passed <= n else
                False if all(i in complete for i in range(1, n+1)) else None
                for n in range(1, campaign['repairs']+1)}
    summary = dict(mode=campaign['mode'], status=campaign['status'], source=campaign['source'],
                   source_revision=campaign['source_revision'], selection=campaign['selection'], arms=results)
    a.write(run/'summary.json', summary)
    return summary


def run_campaign(run):
    with a.console.exclusive_runner(run):
        campaign = a.read(run/'campaign.json')
        verify(run, campaign)
        if campaign['status'] == 'finished':
            return report(run, campaign)
        batch.check_observer()
        print_estimate(run, campaign)
        campaign['status'] = 'running'
        a.write(run/'campaign.json', campaign)
        try:
            for directory, manifest in arms(run, campaign):
                a.ensure_not_stopped(run)
                if manifest['status'] in DONE:
                    continue
                print('ARM:', directory.name, flush=True)
                physics_only = (campaign['mode'] == 'ablation'
                                or manifest['reviews_used'] >= manifest['max_rounds']
                                and all(r.get('completed') for r in manifest['reviews']))
                strategy_workflow.run_strategy(directory, game_ready=True, physics_only=physics_only)
                manifest = a.read(directory/'manifest.json')
                if physics_only and manifest['status'] == 'physics_ready_for_review':
                    manifest['status'] = 'round_limit'
                    a.save(directory, manifest)
                report(run, campaign)
            campaign['status'] = 'finished'
        except BaseException:
            campaign['status'] = 'stopped_or_error'
            raise
        finally:
            a.write(run/'campaign.json', campaign)
            summary = report(run, campaign)
        return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('plan', 'check', 'run', 'report'))
    parser.add_argument('--mode', choices=('ablation', 'paired'), default='ablation')
    parser.add_argument('--source-manifest', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--source-revision', type=int)
    parser.add_argument('--repairs', type=int)
    parser.add_argument('--variant', choices=skills.VARIANTS[1:], default='full')
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--game-ready', action='store_true')
    args = parser.parse_args()
    if args.stage == 'plan':
        index = args.source_revision
        if index is None:
            index = 1 if args.source_manifest.resolve() == DEFAULT_SOURCE.resolve() else 0
        plan(args.mode, args.source_manifest, index, args.repairs, args.variant)
        return
    if args.run_dir is None:
        parser.error('--run-dir is required')
    run = args.run_dir.resolve()
    campaign = a.read(run/'campaign.json')
    if args.stage == 'check':
        verify(run, campaign)
        print_estimate(run, campaign)
        print('Offline checks passed.')
    elif args.stage == 'run':
        if not args.game_ready:
            parser.error('Put calibrated Besiege in stopped build mode and supply --game-ready.')
        print(json.dumps(run_campaign(run), indent=2))
    else:
        print(json.dumps(report(run, campaign), indent=2))


if __name__ == '__main__':
    main()
