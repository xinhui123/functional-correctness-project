"""Sequential, user-launched GPT-only campaigns over all nine BuildArena settings.

Plan is offline. Run uses one starting response and at most three repairs per
design, early success stopping, the existing camera/physics adapters and scorers.
"""
import argparse
from contextlib import nullcontext, redirect_stdout
from datetime import datetime
from decimal import Decimal
import io
import json
from pathlib import Path
import shutil
import statistics
import traceback
import uuid
import benchmark_scenes as scenes

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_game_profile as game_profile
import buildarena_tree as tree
import experiment_api
import jev_frame_selection as frames
import phase_evidence as phase

STORE = a.STORE / 'gpt_matrix'
COMPLETED_LIFT = a.STORE / 'strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76'
SETTINGS = tuple((task, level) for task in ('lift', 'support', 'transport') for level in a.generation.LEVELS)
LEVEL3_SETTINGS = tuple((task, level) for task, level in SETTINGS if level == 'hard')
SCOPES = {'all': SETTINGS, 'level3': LEVEL3_SETTINGS,
          'transport': tuple(setting for setting in SETTINGS if setting[0] == 'transport'),
          'transport_level2': (('transport', 'medium'),)}


def indicator(task, level):
    return ('ballast_max_weight_at_threshold' if task == 'support' else
            'max_transport_distance' if task == 'transport' else
            'effective_propulsion_force' if level == 'soft' else 'max_height')


def group_summary(directory):
    """Read authoritative manifests only; never update a source/active batch."""
    directory = Path(directory)
    m = a.read(directory / 'batch.json')
    rows, requests = [], []
    metric = indicator(m['category'], m['level'])
    for job in m['jobs']:
        path = Path(job['run']) / 'manifest.json'
        child = a.read(path) if path.exists() else {}
        last = child.get('revisions', [{}])[-1] if child.get('revisions') else {}
        first_win = next((r['index'] for r in child.get('revisions', [])
                          if r.get('analysis', {}).get('pass') is True), None)
        analysis = last.get('analysis', {})
        status = child.get('status', job['status'])
        complete = status in batch.TERMINAL
        scored = last.get('status') == 'evaluated'
        rows.append(dict(design=job['design'], status=status, complete=complete,
                         final_pass=bool(analysis.get('pass')) if complete else None, first_pass_revision=first_win,
                         final_parts=last.get('parts', 0) if complete and scored else 0 if complete else None,
                         final_indicator=analysis.get(metric, 0) if complete else None,
                         final_physics_scored=scored, repairs=child.get('reviews_used', 0), run=job['run']))
        requests.extend(job.get('initial_request_history', []))
        if job.get('initial_request'): requests.append(job['initial_request'])
        requests.extend(child.get('requests', []))
    complete = sum(row['complete'] for row in rows)
    settled = [Decimal(str(q['usage']['cost'])) for q in requests
               if isinstance(q.get('usage'), dict) and q['usage'].get('cost') is not None]
    estimates = [Decimal(q['estimated_cost_usd']) for q in requests if q.get('estimated_cost_usd') is not None]
    done = complete == len(rows)
    return dict(category=m['category'], level=m['level'], model=a.model_for(m), requested=len(rows), completed=complete,
                metric=metric, mean_final_parts=statistics.mean(r['final_parts'] for r in rows) if done else None,
                success_percent=100 * sum(r['final_pass'] is True for r in rows) / len(rows) if done else None,
                mean_indicator=statistics.mean(r['final_indicator'] for r in rows) if done else None,
                mean_repairs=statistics.mean(r['repairs'] for r in rows) if done else None,
                final_physics_scored=sum(r['final_physics_scored'] for r in rows), api_attempts=len(requests),
                jev_attempts=sum(q.get('model') == a.DECIDER for q in requests),
                reported_cost_usd=str(sum(settled, Decimal(0))), estimated_openai_cost_usd=str(sum(estimates, Decimal(0))),
                missing_cost_records=len(requests)-len(settled)-len(estimates),
                passes_by_revision=[sum(r['first_pass_revision'] is not None and r['first_pass_revision'] <= i for r in rows)
                                   for i in range(4)] if done else None, designs=rows)


def seal_completed_lift(source, model, samples, max_rounds):
    """Import outcomes as a historical row, never as another design's memory."""
    source = Path(source).resolve()
    m = a.read(source / 'batch.json')
    if (model != a.MODEL or a.model_for(m) != model or m['category'] != 'lift' or m['level'] != 'hard'
            or m.get('decision_policy') != 'gpt_only' or m['max_rounds'] != max_rounds or m['samples'] != samples
            or m.get('prompt_version') != a.generation.prompts.VERSION):
        raise ValueError('Completed Lift/hard must match the Sol GPT-only five-design/three-repair protocol.')
    hashes = {}
    def pin(path, expected=None):
        path = Path(path).resolve()
        actual = a.digest(path)
        if expected is not None and actual != expected: raise ValueError('Historical evidence changed: ' + str(path))
        hashes[str(path)] = actual
    pin(source / 'batch.json')
    pin(source / 'combined_prompt.txt', m['prompt_sha256'])
    with a.chdir(a.BASE): current_prompt = a.generation.task_prompt('lift', 'hard')[0]
    if (source / 'combined_prompt.txt').read_text(encoding='utf-8') != current_prompt:
        raise ValueError('Historical Lift/hard uses a different prompt; do not silently pool it.')
    for path, expected in m['source_hashes'].items(): pin(path, expected)
    for job in m['jobs']:
        child = Path(job['run']); cm = a.read(child / 'manifest.json')
        if (cm.get('decision_policy') != 'gpt_only' or a.model_for(cm) != model
                or cm['status'] not in batch.TERMINAL or cm['reviews_used'] > max_rounds):
            raise ValueError('Historical design is incomplete or uses another controller.')
        pin(child / 'manifest.json')
        pin(child / 'seed_design.json', cm['seed_design_sha256'])
        for rev in cm['revisions']:
            pin(rev['design_path'])
            if rev['status'] == 'evaluated':
                pin(Path(rev['capture_dir']) / 'raw_telemetry.txt', rev['raw_sha256'])
                pin(rev['csv_path'], rev['csv_sha256'])
    result = group_summary(source)
    if result['completed'] != samples or result['jev_attempts']:
        raise ValueError('Historical Lift/hard is not a completed GPT-only batch.')
    return dict(category='lift', level='hard', mode='historical_reuse', run=str(source),
                sealed_hashes=hashes, new_api_cost_usd='0', historical_summary=result)


def plan(model=a.MODEL, samples=5, max_rounds=3, reuse_completed_lift=False, completed_lift=COMPLETED_LIFT,
         level3_only=False, construction_tree=False, transport_level2=False, all_levels_tree=False, jev_evidence=False,
         *, transport_only=False, jev_frames=False):
    a.model_for({'model': model})
    if jev_frames and jev_evidence:
        raise ValueError('Choose one Jev evidence policy.')
    decision_policy = frames.RICH_POLICY if jev_frames else phase.POLICY if jev_evidence else 'gpt_only'
    if decision_policy != 'gpt_only' and reuse_completed_lift:
        raise ValueError('Jev evidence campaigns require fresh designs.')
    if samples != 5 or max_rounds != 3: raise ValueError('This campaign uses exactly five designs and at most three repairs.')
    if all_levels_tree and (level3_only or transport_level2 or construction_tree):
        raise ValueError('The all-level tree campaign already specifies the scope and representation.')
    if sum((level3_only, transport_level2, transport_only, all_levels_tree)) > 1:
        raise ValueError('Choose a single campaign scope.')
    if transport_only and reuse_completed_lift:
        raise ValueError('Transport-only plans do not include Lift.')
    construction_tree = construction_tree or transport_level2 or all_levels_tree
    if construction_tree and reuse_completed_lift:
        raise ValueError('The tree campaign uses five fresh tree designs per setting.')
    if level3_only and reuse_completed_lift:
        raise ValueError('The Level 3 campaign uses fresh starting designs.')
    reused = seal_completed_lift(completed_lift, model, samples, max_rounds) if reuse_completed_lift else None
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:4]
    representation = tree.VERSION if construction_tree else 'operations'
    scope = 'all'
    if transport_only:
        scope = 'transport'
    elif transport_level2:
        scope = 'transport_level2'
    elif level3_only or (construction_tree and not all_levels_tree):
        scope = 'level3'
    slug = 'sol' if model == a.MODEL else 'gpt5'
    if scope == 'level3':
        slug += '_level3_tree' if construction_tree else '_level3_operations'
    elif scope == 'transport':
        slug += '_transport_tree' if construction_tree else '_transport'
    elif scope == 'transport_level2':
        slug += '_transport_l2_tree'
    elif construction_tree:
        slug += '_all_tree'
    if jev_frames:
        slug += '_jf'
    elif jev_evidence:
        slug += '_j'
    run = STORE / (slug + '_' + stamp)
    run.mkdir(parents=True)
    groups = []
    for task, level in SCOPES[scope]:
        if reused and (task, level) == ('lift', 'hard'):
            groups.append(reused); continue
        # The campaign owns these plans; don't replace existing batch pointers.
        with redirect_stdout(io.StringIO()):
            child, _ = batch.plan(samples, task, level, max_rounds, model=model, decision_policy=decision_policy,
                                  output_store=run / 'settings', update_latest=False,
                                  http_total_timeout=900, representation=representation, compact_directory=True)
        groups.append(dict(category=task, level=level, mode='fresh', run=str(child)))
    manifest = dict(schema='buildarena-gpt-only-matrix-v1', created=a.now(), status='planned', run=str(run),
                    model=model, samples_per_setting=samples, max_rounds=max_rounds, decision_policy=decision_policy,
                    api_provider='openai', scope=scope, representation=representation,
                    cross_design_memory=False, groups=groups,
                    implementation_hashes={str(Path(__file__).resolve()): a.digest(__file__)})
    if game_profile.LOCAL_CONFIG.is_file():
        game_profile.read(game_profile.LOCAL_CONFIG)
        profile = run / game_profile.SAVED_PROFILE
        shutil.copyfile(game_profile.LOCAL_CONFIG, profile)
        manifest['game_profile_sha256'] = a.digest(profile)
        manifest['implementation_hashes'][str(Path(game_profile.__file__).resolve())] = a.digest(game_profile.__file__)
    save(run, manifest)
    a.write(STORE / ('latest_' + slug + '.json'), dict(run=str(run), model=model))
    print_estimate(manifest)
    print('PLANNED CAMPAIGN:', run, flush=True)
    return run, manifest


def verify(run, manifest):
    if manifest['decision_policy'] not in ('gpt_only', phase.POLICY, *frames.FRAME_POLICIES) or manifest['samples_per_setting'] != 5 or manifest['max_rounds'] != 3:
        raise ValueError('Campaign protocol changed.')
    a.model_for(manifest)
    provider = experiment_api.provider_for(manifest)
    scope = manifest.get('scope','all')
    representation = manifest.get('representation','operations')
    if scope not in SCOPES or representation not in ('operations',tree.VERSION):
        raise ValueError('Unexpected campaign scope or construction representation.')
    if representation == tree.VERSION and provider != 'openai':
        raise ValueError('The construction-tree campaign requires direct OpenAI.')
    if scope == 'transport_level2' and representation != tree.VERSION:
        raise ValueError('The Transport Level 2 campaign requires the construction-tree protocol.')
    if [(g['category'],g['level']) for g in manifest['groups']] != list(SCOPES[scope]):
        raise ValueError('Unexpected campaign task/level settings.')
    for path, expected in manifest['implementation_hashes'].items():
        if a.digest(path) != expected: raise ValueError('Campaign implementation changed: ' + path)
    if manifest.get('game_profile_sha256') and a.digest(run / game_profile.SAVED_PROFILE) != manifest['game_profile_sha256']:
        raise ValueError('Campaign game calibration changed. Prepare a new campaign for a different setup.')
    for group in manifest['groups']:
        if group['mode'] == 'historical_reuse':
            if manifest['decision_policy'] != 'gpt_only' or scope != 'all' or representation != 'operations' or a.model_for(manifest) != a.MODEL or (group['category'], group['level']) != ('lift', 'hard'):
                raise ValueError('Only the completed Sol Lift/hard condition can be reused.')
            for path, expected in group['sealed_hashes'].items():
                if a.digest(path) != expected: raise ValueError('Historical evidence changed: ' + path)
            continue
        if group['mode'] != 'fresh' or not Path(group['run']).resolve().is_relative_to(run.resolve() / 'settings'):
            raise ValueError('Unexpected campaign batch directory.')
        m = a.read(Path(group['run']) / 'batch.json'); batch.verify(Path(group['run']), m)
        if (m.get('decision_policy') != manifest['decision_policy'] or a.model_for(m) != a.model_for(manifest)
                or m['samples'] != 5 or m['max_rounds'] != 3
                or m.get('representation','operations') != representation or experiment_api.provider_for(m) != provider
                or (m['category'], m['level']) != (group['category'], group['level'])):
            raise ValueError('A campaign setting no longer matches the planned protocol.')


def estimate(manifest):
    groups = [g for g in manifest['groups'] if g['mode'] == 'fresh']
    estimates = [batch.estimate(a.read(Path(g['run']) / 'batch.json')) for g in groups]
    incomplete = [e for g, e in zip(groups, estimates) if group_summary(g['run'])['completed'] != 5]
    return dict(new_designs=5 * len(groups), historical_designs=5 * (len(manifest['groups'])-len(groups)),
                max_new_initial_calls=sum(e['max_initial_generation_calls'] for e in estimates),
                max_new_repair_calls=sum(e['max_repair_calls'] for e in estimates), max_jev_calls=sum(e['max_jev_calls'] for e in estimates),
                max_new_model_calls=sum(e['max_total_calls'] for e in estimates),
                max_new_physics_tests=sum(e['max_physics_tests'] for e in estimates),
                full_new_campaign_allowance_usd=str(sum((Decimal(e['all_generation_and_review_allowance_usd']) for e in estimates), Decimal(0))),
                unfinished_settings_full_allowance_usd=str(sum((Decimal(e['all_generation_and_review_allowance_usd']) for e in incomplete), Decimal(0))),
                note='Planning allowance, not an enforced dollar cap or guaranteed price. Full caps, generous text/image allowances; unfinished groups include already-spent attempts. Early passes reduce usage. No HTTP retries.')


def print_estimate(manifest):
    print('CAMPAIGN API ESTIMATE BEFORE INFERENCE', flush=True)
    print(json.dumps(estimate(manifest), indent=2), flush=True)
    first = next(g for g in manifest['groups'] if g['mode'] == 'fresh')
    rate = a.read(Path(first['run']) / 'batch.json')['prices'][a.model_for(manifest)]
    print('Pricing source:', rate['source'], 'checked:', rate['checked'], flush=True)


def summary(manifest):
    rows = []
    for g in manifest['groups']:
        result = dict(g['historical_summary']) if g['mode'] == 'historical_reuse' else group_summary(g['run'])
        result.update(origin=g['mode'], run=g['run'])
        rows.append(result)
    new = [r for r in rows if r['origin'] == 'fresh']
    return dict(model=a.model_for(manifest), status=manifest['status'], new_requested=sum(r['requested'] for r in new),
                api_provider=experiment_api.provider_for(manifest), representation=manifest.get('representation','operations'),
                new_completed=sum(r['completed'] for r in new), historical_completed=sum(r['completed'] for r in rows if r['origin'] != 'fresh'),
                new_reported_cost_usd=str(sum((Decimal(r['reported_cost_usd']) for r in new), Decimal(0))),
                new_estimated_openai_cost_usd=str(sum((Decimal(r.get('estimated_openai_cost_usd','0')) for r in new),Decimal(0))),
                new_missing_cost_records=sum(r['missing_cost_records'] for r in new), settings=rows)


def save(run, manifest):
    manifest['updated'] = a.now()
    a.write(run / 'campaign.json', manifest)
    result = summary(manifest)
    a.write(run / 'summary.json', result)
    lines = ['# BuildArena repair campaign', '',
             f"Model {result['model']} via {result['api_provider']}. Representation {result['representation']}. Policy {manifest['decision_policy']}. Status {result['status']}.",
             f"New designs complete: {result['new_completed']}/{result['new_requested']}; historical designs reused: {result['historical_completed']}.",
             f"New reported API cost: USD {result['new_reported_cost_usd']}. Estimated OpenAI token cost: USD {result['new_estimated_openai_cost_usd']}. Missing cost records: {result['new_missing_cost_records']}.", '',
             '| Task | Level | Origin | Complete | Initial passes | By repair 1 | By repair 2 | By repair 3 | Mean final parts | Final success (%) | Mean indicator | Indicator | Mean repairs |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for row in result['settings']:
        values = [row['category'], row['level'], row['origin'], f"{row['completed']}/{row['requested']}",
                  *([f"{n}/{row['requested']}" for n in row['passes_by_revision']] if row.get('passes_by_revision') else ['pending']*4),
                  *[round(row[k], 3) if row[k] is not None else 'pending' for k in ('mean_final_parts','success_percent','mean_indicator')],
                  row['metric'], row['mean_repairs'] if row['mean_repairs'] is not None else 'pending']
        lines.append('| ' + ' | '.join(map(str, values)) + ' |')
    evidence_description = {
        'gpt_only': 'GPT receives up to sixteen repair images.',
        phase.POLICY: 'Jev selects one evidence bundle using event timing, frame metadata, and preview images. GPT receives up to four originals.',
        frames.POLICY: 'Jev receives text metadata only and selects individual screenshots. GPT receives up to four originals. No repair prediction or verdict call.',
        frames.RICH_POLICY: 'Jev receives scored outcome, trace samples, scheduled controls and capture metadata as text. GPT receives every Jev-approved original. Jev confidence is logged per frame.',
    }[manifest['decision_policy']]
    lines += ['', 'Five requested designs per setting. Metrics appear only after the entire setting is terminal. Generation or final construction failures contribute zero parts/indicator and a failed outcome; infrastructure errors remain pending. final_physics_scored in summary.json identifies measured final outcomes.',
              'Indicators have different meanings/units and are never averaged across tasks/levels. Lift soft uses the upstream effective_propulsion_force (TWR) metric.',
              'Historical reuse is labelled separately: zero NEW calls, not zero historical cost; its archived request cost excludes the original shared generation. No previous design or repair enters another design as memory.',
              'One generation plus at most THREE repairs. Stop on first official pass. Each physical test saves six before/six after views and available timed frames.',
              evidence_description,
              'Nested settings/design folders retain complete prompts, responses, traces, scores, telemetry, image-selection logs and captures. Console logs are in outputs/buildarena_observer/console_logs. Small n=5 is not the paper n=64 reproduction.']
    (run / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return result


def run_campaign(run, game_ready=False):
    if not game_ready: raise ValueError('Confirm stopped calibrated Besiege before Run.')
    manifest = a.read(run / 'campaign.json'); verify(run, manifest)
    current = summary(manifest)
    if current['new_completed'] == current['new_requested']:
        print('All new designs already complete; no API or physics started.'); return
    a.ensure_not_stopped(run)
    lock = a.STORE / 'gpt_matrix_runner'
    (lock / 'physics_evaluation').mkdir(parents=True, exist_ok=True)
    with a.console.exclusive_runner(lock), scenes.automatic():
        try:
            batch.check_observer()  # Reject an unavailable/running game before billing.
            import httpx
            if experiment_api.provider_for(manifest) == 'openrouter':
                try:
                    rate = a.generation.prices_for(a.generation.api_catalog(), a.model_for(manifest))
                    for g in manifest['groups']:
                        if g['mode'] != 'fresh': continue
                        path = Path(g['run']); m = a.read(path / 'batch.json')
                        m['prices'][a.model_for(manifest)] = rate; batch.save(path, m)
                except (httpx.HTTPError, OSError, ValueError, KeyError):
                    print('Public price refresh unavailable; retaining visible dated planning rates.', flush=True)
            print_estimate(manifest)
            manifest.update(status='running', started=manifest.get('started', a.now())); save(run, manifest)
            for number, group in enumerate(manifest['groups'], 1):
                a.ensure_not_stopped(run)
                if group['mode'] != 'fresh':
                    print(f"SETTING {number}/{len(manifest['groups'])}: lift/hard historical result retained; no new run.", flush=True); continue
                if group_summary(group['run'])['completed'] == 5: continue
                manifest['active_setting'] = dict(category=group['category'], level=group['level'], run=group['run'])
                save(run, manifest)
                print(f"SETTING {number}/{len(manifest['groups'])}: {group['category']}/{group['level']}; model {manifest['model']}; policy {manifest['decision_policy']}.", flush=True)
                batch.run_batch(Path(group['run']), game_ready=True)
                if group_summary(group['run'])['completed'] != manifest['samples_per_setting']:
                    raise RuntimeError('Setting returned with incomplete designs; inspect before advancing.')
                save(run, manifest)
            manifest.update(status='finished', finished=a.now(), active_setting=None); save(run, manifest)
            print('FINISHED CAMPAIGN:', run / 'report.md', flush=True)
        except BaseException:
            manifest.update(status='stopped_or_error', error=traceback.format_exc()); save(run, manifest)
            raise


def stop(run):
    m = a.read(run / 'campaign.json')
    (run / 'STOP').write_text(a.now(), encoding='utf-8')
    for group in m['groups']:
        if group['mode'] == 'fresh': batch.stop(Path(group['run']))
    print('Campaign stopped; historical source untouched. In-flight requests may still be billed.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=('plan','check','api-check','run','status','stop'))
    p.add_argument('--model', choices=a.SUPPORTED_MODELS, default=a.MODEL)
    p.add_argument('--run-dir')
    p.add_argument('--samples', type=int, default=5)
    p.add_argument('--max-rounds', type=int, default=3)
    p.add_argument('--reuse-completed-lift-hard', action='store_true')
    p.add_argument('--completed-lift-dir', default=str(COMPLETED_LIFT))
    p.add_argument('--game-ready', action='store_true')
    p.add_argument('--level3-only', action='store_true')
    p.add_argument('--construction-tree', action='store_true')
    p.add_argument('--transport-level2', action='store_true', help='Plan five Transport Level 2 construction-tree designs.')
    p.add_argument('--transport-only', action='store_true', help='Plan Transport L1, L2, and L3 only.')
    p.add_argument('--all-levels-tree', action='store_true', help='Plan construction-tree designs for all nine settings.')
    p.add_argument('--jev-evidence', action='store_true', help='Use Jev for phase-aligned repair evidence selection.')
    p.add_argument('--jev-frames', action='store_true', help='Use text-only Jev to select individual repair screenshots.')
    args = p.parse_args()
    if (args.jev_evidence or args.jev_frames or args.transport_only) and args.stage != 'plan':
        p.error('--jev-evidence, --jev-frames and --transport-only are selected when planning.')
    if args.stage == 'plan':
        plan(args.model, args.samples, args.max_rounds, args.reuse_completed_lift_hard, args.completed_lift_dir,
             args.level3_only, args.construction_tree, args.transport_level2, args.all_levels_tree,
             args.jev_evidence, transport_only=args.transport_only, jev_frames=args.jev_frames); return
    if args.stage == 'api-check':
        model = args.model
        if args.run_dir:
            m = a.read(Path(args.run_dir)/'campaign.json')
            if experiment_api.provider_for(m) != 'openai':
                p.error('This campaign was planned for OpenRouter.')
            model = a.model_for(m)
        experiment_api.check_model(model); return
    if not args.run_dir: p.error('--run-dir is required: use the saved campaign path, not a new Plan.')
    run = Path(args.run_dir).resolve()
    if args.stage == 'stop': stop(run); return
    m = a.read(run / 'campaign.json')
    if args.stage == 'status': print(json.dumps(summary(m), indent=2)); return
    verify(run, m)
    profile = game_profile.use(run / game_profile.SAVED_PROFILE) if m.get('game_profile_sha256') else nullcontext()
    with profile:
        if args.stage == 'run': run_campaign(run, args.game_ready)
        else:
            print('Observer:', batch.check_observer()); print_estimate(m)
            print('Source/prompt/protocol verified. No inference or physics started.')


if __name__ == '__main__': main()
