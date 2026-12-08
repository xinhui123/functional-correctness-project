"""Resume a pinned Transport pilot, preserving confirmed HTTP 504 attempts in its ledger."""
import argparse
from pathlib import Path

import run_transport_agent as campaign

a = campaign.a
batch = campaign.batch


def prepare_retry(run, manifest, job):
    child = Path(job['run']).resolve()
    if child != run / f"design_{job['design']:02}" or (child / 'manifest.json').exists():
        raise ValueError('Expected an initial generation with no constructed design')
    info = job['initial_request']
    history = job.get('initial_request_history', [])
    current = child / 'initial_generation'
    archive = child / f'initial_generation_504_{len(history) + 1:02}'
    # A restart between the directory rename and the atomic manifest save sees the archive.
    if current.exists() == archive.exists():
        raise ValueError('Expected exactly one copy of the failed HTTP attempt')
    evidence = current if current.exists() else archive
    if (job['status'] != 'generating' or info.get('status') != 'http_error'
            or info.get('http_status') != 504 or info.get('response_id') or info.get('usage')
            or (evidence / 'response.json').exists()
            or a.read(evidence / 'response_http.json').get('status') != 504
            or a.digest(evidence / 'request.json') != info['request_sha256']):
        raise ValueError('Attempt lacks a confirmed HTTP 504 or already has a model response')
    if evidence == current:
        current.rename(archive)
    job.setdefault('initial_request_history', []).append(dict(info, archive=str(archive)))
    del job['initial_request']
    job['status'] = 'pending'
    batch.save(run, manifest)
    print(f"Ready to resume {run.name} design {job['design']}; saved 504 in {archive.name}.", flush=True)


def recover(root, ledger):
    # The campaign lock is held by the caller. Take the ordinary batch lock as well
    # while updating its ledger, then release it before calling the regular runner.
    lock = a.STORE / 'batch_runner'
    (lock / 'physics_evaluation').mkdir(parents=True, exist_ok=True)
    with a.console.exclusive_runner(lock):
        cycle = len(ledger['history']) + 1
        for arm in ('main', 'parent', 'child'):
            marker = root / f'{arm}{cycle:02}.json'
            if not marker.is_file():
                continue
            run = Path(a.read(marker)['run']).resolve()
            if run.parent != root:
                raise ValueError('Stage outside this campaign')
            manifest = a.read(run / 'batch.json')
            if manifest['status'] == 'finished':
                continue
            batch.verify(run, manifest)
            for job in manifest['jobs']:
                info = job.get('initial_request', {})
                if job['status'] == 'generating' and info.get('http_status') == 504:
                    prepare_retry(run, manifest, job)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, default=campaign.DEFAULT_ROOT)
    parser.add_argument('--game-ready', action='store_true', help='Continue the live experiment after recovery')
    args = parser.parse_args()
    root = args.run_dir.resolve(strict=True)
    with a.console.exclusive_runner(root):
        ledger = a.read(root / 'campaign.json')
        if ledger['status'] == 'finished':
            print('Campaign already finished.')
            return
        recover(root, ledger)
        if args.game_ready:
            campaign.run_campaign(root, ledger)


if __name__ == '__main__':
    main()
