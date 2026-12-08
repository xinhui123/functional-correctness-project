"""Continue the 15 completed RSI cycles with five Lift and ten Support L3 cycles."""
import argparse
from functools import partial
from pathlib import Path
import secrets
import shutil
from unittest.mock import patch

import adaptive_game
import besiege_machine_import
import resume_cycle4_import as verified_import
import run_transport_agent as campaign

a = campaign.a
PILOT = campaign.DEFAULT_ROOT
TRANSFER = PILOT.with_name('t3xfer')
ROOT = PILOT.with_name('ls30')
SUPPORT = campaign.SEED.parent / 'sh_a31548d3'
TASKS = ['transport'] * 10 + ['lift'] * 10 + ['support'] * 10


def snapshot(root, source, folder, category):
    batch = a.read(source / 'batch.json')
    results = a.read(source / 'skill_results.json')
    library = a.read(source / 'library.json')
    if ((batch['category'], batch['level'], batch['status']) != (category, 'hard', 'finished')
            or (len(library['skills']), len(library['pairs'])) != (results['skill_count'], results['learned_pairs'])):
        raise ValueError(f'Incomplete or inconsistent {category} library at {source}')
    dest = root / folder
    dest.mkdir(exist_ok=True)
    for filename in ('library.json', 'batch.json', 'summary.json', 'skill_results.json'):
        shutil.copyfile(source / filename, dest / filename)
    digest = a.digest(dest / 'library.json')
    if digest != a.digest(source / 'library.json'):
        raise ValueError(f'{category} snapshot differs from source')
    return dict(directory=folder, source=str(source), sha256=digest,
                skills=len(library['skills']), pairs=len(library['pairs']))


def prepare(root):
    path = root / 'campaign.json'
    if path.exists():
        ledger = a.read(path)
        if ledger.get('tasks') != TASKS or ledger['designs'] != len(TASKS):
            raise ValueError('Existing ledger differs from the 30-cycle plan')
        return ledger
    pilot = a.read(PILOT / 'campaign.json')
    transfer = a.read(TRANSFER / 'campaign.json')
    if (transfer['continuation']['agent_version'] != pilot['active']
            or transfer['tasks'] != campaign.TASK_SEQUENCE
            or transfer['active'] != transfer['history'][-1]['active']):
        raise ValueError('Prior campaign lineage differs from the expected continuation')
    history, seeds = [], []
    for directory, old, expected_count in ((PILOT, pilot, 5), (TRANSFER, transfer, 10)):
        if old['status'] != 'finished' or len(old['history']) != expected_count:
            raise ValueError(f'Expected {expected_count} finished cycles at {directory}')
        for item, seed in zip(old['history'], old['seeds'], strict=True):
            cycle = len(history) + 1
            stage = a.read(Path(item['main_run']) / 'batch.json')
            if stage['category'] != TASKS[cycle - 1] or stage['status'] != 'finished':
                raise ValueError(f'Unexpected main-design task or status at cycle {cycle}')
            history.append(dict(item, design=cycle, source_cycle=item['design'],
                                source_campaign=str(directory), summary=dict(item['summary'], category=stage['category'])))
            seeds.append(seed)
        for file in (directory / 'versions').glob('*.json'):
            campaign.keep(root, campaign.load_version(directory, file.stem))
    libraries = {
        'lift': snapshot(root, Path(history[-1]['main_run']), 'seed', 'lift'),
        'support': snapshot(root, SUPPORT, 'seed_support', 'support'),
    }
    host = dict(transfer['host'])
    for file in (Path(__file__), Path(verified_import.__file__), Path(besiege_machine_import.__file__)):
        host[str(file.resolve())] = a.digest(file)
    for file, digest in host.items():
        if a.digest(file) != digest:
            raise ValueError(f'Unexpected change to the previous campaign host: {file}')
    new_cycles = len(TASKS) - len(history)
    seeds.extend([[secrets.randbits(32) for _ in range(1 + campaign.VALIDATION)] for _ in range(new_cycles)])
    ledger = dict(builder=transfer['builder'], improver=transfer['improver'], validation_per_arm=campaign.VALIDATION,
                  tasks=TASKS, designs=len(TASKS), history=history, seeds=seeds, status='planned',
                  base=transfer['base'], active=transfer['active'], host=host, library_seeds=libraries,
                  seed_hash=libraries['lift']['sha256'], timeout_backoff_seconds=transfer['timeout_backoff_seconds'],
                  previous_campaign=str(TRANSFER), inherited_cycles=len(history),
                  estimated_usd=round(transfer['estimated_usd'] * new_cycles / transfer['designs'], 2))
    a.write(path, ledger)
    return ledger


def stage(root, name, source, version, seeds):
    # Use the pinned final Lift snapshot on the first continuation design.
    if name == 'main16':
        source = root / 'seed'
    skills = campaign.runner.skills
    with patch.object(skills, 'ask', partial(allow_empty_selection, skills.ask)):
        return campaign.stage(root, name, source, version, seeds)


def allow_empty_selection(ask, directory, instruction, data, schema, key, **options):
    """A token-limited selector with zero output supplies no optional skill guidance."""
    try:
        return ask(directory, instruction, data, schema, key, **options)
    except ValueError as exc:
        if schema != campaign.runner.skills.SELECTION or str(exc) != f'Incomplete skill response at {directory}':
            raise
        response = directory / 'response.json'
        choice = a.read(response)['choices'][0]
        if (choice['finish_reason'] != 'length' or choice['message'].get('refusal')
                or (choice['message'].get('content') or '').strip()):
            raise
        a.write(directory / 'selection_fallback.json',
                dict(reason='length_limit_without_output', selected=[], response_sha256=a.digest(response)))
        print(f'{directory.name}: selection hit the output limit with no content; continuing with zero skills.', flush=True)
        return dict(selected=[])


def review(folder, run, parent, context, key):
    # Preserve the promoted agent verbatim, while supplying the current schedule to its reviewer.
    context = dict(context, current_campaign_schedule='Global cycles 1-10 Transport L3, 11-20 Lift L3, '
                   '21-30 Support L3. The original Transport-then-Lift schedule in the archived instructions '
                   'describes the previous campaign. Task skills are separate. The same agent evolves across tasks.')
    return campaign.meta.review(folder, run, parent, context, key)


def prepare_pending_import(root, ledger):
    """On an explicit resume, restore only a saved revision interrupted inside load()."""
    tag = f"{len(ledger['history']) + 1:02}"
    with a.console.exclusive_runner(a.STORE / 'batch_runner'), a.console.exclusive_runner(a.STORE):
        for arm in ('main', 'parent', 'child'):
            marker = root / (arm + tag + '.json')
            if not marker.exists():
                continue
            run = Path(a.read(marker)['run']).resolve()
            if run.parent != root:
                raise ValueError('Stage outside campaign')
            batch = a.read(run / 'batch.json')
            if batch['status'] == 'finished':
                continue
            campaign.batch.verify(run, batch)
            for job in batch['jobs']:
                child = Path(job['run']).resolve()
                if child != run / f"design_{job['design']:02}":
                    raise ValueError('Unexpected design directory')
                path = child / 'manifest.json'
                if not path.exists():
                    continue
                saved = a.read(path)
                if not saved['revisions']:
                    continue
                revision = saved['revisions'][-1]
                error = revision.get('error', '')
                if (revision['status'] != 'infrastructure_error' or 'self.load(revision)' not in error
                        or not any(f'{file}", line ' in error for file in
                                   ('resume_cycle4_import.py', 'besiege_machine_import.py'))):
                    continue
                a.verify(child, saved)
                ident = revision['id']
                game_root, _, _ = verified_import.profile.read(verified_import.profile.LOCAL_CONFIG)
                captures = (child / 'captures' / ident, Path(revision['csv_path']),
                            game_root / 'Besiege_Data/Mods/BuildArenaObserver/captures' / ident)
                if (any(p.exists() for p in captures)
                        or any(revision.get(k) is not None for k in ('capture_dir', 'physics_wall_seconds', 'during_capture'))
                        or any(r['status'] != 'returned' for r in saved['requests'])
                        or a.digest(revision['prepared_bsg']) != revision['prepared_sha256']):
                    raise ValueError(f'Cannot establish an unstarted physical test for {ident}.')
                backup = child / 'import_recovery' / (a.digest(path) + '.json')
                backup.parent.mkdir(exist_ok=True)
                if not backup.exists():
                    shutil.copyfile(path, backup)
                if a.digest(path) != a.digest(backup):
                    raise ValueError('Import recovery backup failed verification')
                revision.setdefault('recovered_errors', []).append(dict(error=revision.pop('error'), backup=str(backup)))
                revision['status'] = 'prepared'
                saved['status'] = 'planned'
                a.save(child, saved)
                print(f'Resuming saved {ident} at first physics test.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-ready', action='store_true')
    args = parser.parse_args()
    root = ROOT.resolve()
    (root / 'physics_evaluation').mkdir(parents=True, exist_ok=True)
    with a.console.exclusive_runner(root):
        ledger = prepare(root)
        print(f"{len(ledger['history'])}/30 cycles completed. Continuation estimate USD {ledger['estimated_usd']:.2f}.",
              flush=True)
        if args.game_ready and ledger['status'] != 'finished':
            prepare_pending_import(root, ledger)
            with (besiege_machine_import.keep_desktop_awake(),
                  patch.object(adaptive_game, 'BRIDGE_PUBLISH_ATTEMPTS', 160),
                  patch.object(verified_import.profile, 'CaptureObserver',
                               partial(verified_import.profile.CaptureObserver, timeout=60)),
                  patch.object(adaptive_game, 'AdaptiveGame', besiege_machine_import.ObserverVerifiedGame)):
                campaign.run_campaign(root, ledger, stage_fn=stage, review_fn=review)


if __name__ == '__main__':
    main()
