"""Replay repairs on the archived failed Transport starts and carry forward passes."""

import argparse
from contextlib import nullcontext
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import shutil
from statistics import mean, median
import uuid

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_game_profile as profile
import buildarena_gpt_matrix as matrix
import buildarena_strategy_rerun as rerun
import experiment_api
import jev_frame_selection as frames


DEFAULT_SOURCE = matrix.STORE / 'sol_transport_jf_20261127_130506_55cb'
LEVELS = ('soft', 'medium', 'hard')


def plan(source):
    source = Path(source).resolve()
    historical = a.read(source / 'campaign.json')
    if (historical['status'] != 'finished' or historical['model'] != a.MODEL
            or historical.get('representation') != 'operations'
            or [(g['category'], g['level']) for g in historical['groups']] != [('transport', level) for level in LEVELS]):
        raise ValueError('Select a completed Sol operation-list campaign for Transport L1–L3.')
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:4]
    run = rerun.STORE / ('trf_' + stamp)
    run.mkdir(parents=True)
    manifest = dict(status='planned', source=str(source), source_sha256=a.digest(source/'campaign.json'),
                    implementation_sha256=a.digest(__file__), decision_policy=frames.RICH_POLICY, groups=[])
    if historical.get('game_profile_sha256'):
        src = source / profile.SAVED_PROFILE
        if a.digest(src) != historical['game_profile_sha256']:
            raise ValueError('Archived game calibration changed.')
        shutil.copyfile(src, run / profile.SAVED_PROFILE)
        manifest['game_profile_sha256'] = historical['game_profile_sha256']
    for number, group in enumerate(historical['groups'], 1):
        child, _ = rerun.plan(group['run'], decision_policy=frames.RICH_POLICY,
                              run_dir=run / f'l{number}', update_latest=False)
        manifest['groups'].append(dict(level=group['level'], run=str(child)))
    a.write(run/'campaign.json', manifest)
    verify(run, manifest)
    report(run, manifest)
    print_estimate(manifest)
    print('PLANNED TRANSPORT REPLAY:', run, flush=True)
    return run, manifest


def group_manifests(manifest):
    for group in manifest['groups']:
        directory = Path(group['run'])
        yield directory, a.read(directory/'batch.json')


def verify(run, manifest):
    if a.digest(__file__) != manifest['implementation_sha256']:
        raise ValueError('Replay runner changed since plan.')
    if a.digest(Path(manifest['source'])/'campaign.json') != manifest['source_sha256']:
        raise ValueError('Archived campaign changed.')
    if manifest.get('game_profile_sha256') and a.digest(run/profile.SAVED_PROFILE) != manifest['game_profile_sha256']:
        raise ValueError('Replay game calibration changed.')
    groups = list(group_manifests(manifest))
    if (tuple(group['level'] for _, group in groups) != LEVELS
            or manifest.get('decision_policy') != frames.RICH_POLICY):
        raise ValueError('Invalid Transport replay scope.')
    for number, (child, group) in enumerate(groups, 1):
        if (child != run/f'l{number}' or group['category'] != 'transport'
                or group.get('decision_policy') != frames.RICH_POLICY):
            raise ValueError('Invalid replay setting.')
        rerun.verify(child, group)


def print_estimate(manifest):
    estimates = [rerun.estimate(group) for _, group in group_manifests(manifest)]
    result = {key: sum(row[key] for row in estimates) for key in
              ('designs', 'active_designs', 'initial_generation_calls', 'max_gpt_repair_calls',
               'max_new_physics_tests', 'max_jev_calls')}
    result['estimated_full_allowance_usd'] = str(sum(
        Decimal(row['estimated_full_rerun_usd']) for row in estimates))
    result['note'] = 'Conservative planning allowance. Early benchmark passes stop repairs.'
    print(json.dumps(result, indent=2), flush=True)


def report(run, manifest):
    settings = []
    decisions = []
    for child, group in group_manifests(manifest):
        settings.append(matrix.group_summary(child))
        for job in group['jobs']:
            design_dir = Path(job['run'])
            design = a.read(design_dir/'manifest.json')
            for review in design['reviews']:
                selection = review.get('jev_evidence', {})
                if selection.get('status') != 'jev_selected':
                    continue
                number = review['round']
                packet = a.read(design_dir/'reviews'/f'review_{number:02}'/'frame_candidates.json')
                available = packet['request']['state']['frames']
                gpt_request_saved = (design_dir/'requests'/f'review_{number:02}_sol'/'request.json').is_file()
                revised = next((r for r in design['revisions'] if r['index'] == number), {})
                for key, choice in selection['choices'].items():
                    decisions.append(dict(level=group['level'], design=job['design'], repair=number,
                                          input_revision=review['input_revision'], frame_id=key,
                                          **available[key], choice=choice,
                                          confidence=selection.get('confidence_by_frame', {}).get(key),
                                          included_in_saved_gpt_request=gpt_request_saved and key in selection['selected_ids'],
                                          repair_passed=revised.get('analysis', {}).get('pass')))
    by_choice = {}
    for choice in ('INCLUDE', 'SKIP'):
        rows = [row for row in decisions if row['choice'] == choice]
        measured = [row['confidence'] for row in rows if row['confidence'] is not None]
        by_choice[choice] = dict(count=len(rows), confidence_reported=len(measured),
                                 mean_confidence=mean(measured) if measured else None,
                                 median_confidence=median(measured) if measured else None)
    a.write(run/'jev_confidence.json', dict(summary=by_choice, decisions=decisions))
    result = dict(status=manifest['status'], initial_generation_calls=0, settings=settings, jev_confidence=by_choice)
    a.write(run/'summary.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('plan', 'check', 'run', 'status'))
    parser.add_argument('--source-run', default=str(DEFAULT_SOURCE))
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--game-ready', action='store_true')
    args = parser.parse_args()
    if args.stage == 'plan':
        plan(args.source_run)
        return
    if args.run_dir is None:
        parser.error('--run-dir is required')
    run = args.run_dir.resolve()
    manifest = a.read(run/'campaign.json')
    if args.stage == 'status':
        print(json.dumps(report(run, manifest), indent=2))
        return
    verify(run, manifest)
    context = profile.use(run/profile.SAVED_PROFILE) if manifest.get('game_profile_sha256') else nullcontext()
    with context:
        if args.stage == 'check':
            print('Observer:', batch.check_observer())
            print_estimate(manifest)
            return
        if not args.game_ready:
            parser.error('Put Besiege in stopped build mode and supply --game-ready.')
        lock = a.STORE/'gpt_matrix_runner'
        (lock/'physics_evaluation').mkdir(parents=True, exist_ok=True)
        with a.console.exclusive_runner(lock):
            batch.check_observer()
            for provider in ('openai', 'openrouter'):
                experiment_api.api_key(provider)
            print_estimate(manifest)
            manifest.update(status='running', started=manifest.get('started', a.now()))
            a.write(run/'campaign.json', manifest)
            try:
                for child, _ in group_manifests(manifest):
                    a.ensure_not_stopped(run)
                    rerun.run_batch(child)
                    report(run, manifest)
                manifest.update(status='finished', finished=a.now())
            except BaseException:
                manifest['status'] = 'stopped_or_error'
                raise
            finally:
                a.write(run/'campaign.json', manifest)
                report(run, manifest)


if __name__ == '__main__':
    main()
