"""Offline audited migration for the known pre-physics MAX_PATH screenshot error.

Never sends inference or game input. Reuses returned requests and prepared BSGs;
refuses to reset any revision that may have started physics or captured evidence.
"""
import argparse
import copy
from contextlib import ExitStack
from datetime import datetime
import json
from pathlib import Path
import shutil

import adaptive_game as game
import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_gpt_matrix as campaign

OLD_SHA = 'fa0984ad4dbe9de4595ee46c05a0d226e535b9291ad29831d984e0c4af9d4fde'
NEW_SHA = '2d283b54ac861675823d45d544e4d5f2aa986894eff6f2089587a813dd5ef7cf'
CONSOLE = Path(a.console.__file__).resolve()


def migrated(manifest):
    """Permit exactly this logging-only patch, no broad re-pinning."""
    result = copy.deepcopy(manifest)
    pins = result['implementation_hashes']
    if pins.get(str(CONSOLE)) not in (OLD_SHA, NEW_SHA) or a.digest(CONSOLE) != NEW_SHA:
        raise ValueError('Unrecognized screenshot implementation migration.')
    pins[str(CONSOLE)] = NEW_SHA
    return result


def assert_unstarted(child, revision, observer_root=game.OBSERVER_ROOT):
    error = revision.get('error', '')
    if (revision['status'] != 'infrastructure_error' or 'FileNotFoundError' not in error
            or 'matrix_physics_console.py' not in error or 'in screenshot' not in error
            or 'in load_level' not in error or '_loader.png' not in error):
        raise ValueError('Not the recognized level-loader screenshot failure.')
    if revision.get('capture_dir') or revision.get('physics_wall_seconds') is not None or revision.get('during_capture'):
        raise ValueError('Physics/capture may have started; do not reset this revision.')
    for owner in (Path(child), Path(observer_root)):
        directory = owner / 'captures' / revision['id']
        if directory.exists() and any(directory.iterdir()):
            raise ValueError('Existing capture evidence must not be overwritten.')
    if a.digest(revision['prepared_bsg']) != revision['prepared_sha256']:
        raise ValueError('Prepared candidate changed.')


def recover(run, apply=False):
    run = Path(run).resolve()
    with ExitStack() as stack:
        for lock in (a.STORE/'gpt_matrix_runner', a.STORE/'batch_runner', a.STORE):
            (lock/'physics_evaluation').mkdir(parents=True, exist_ok=True)
            stack.enter_context(a.console.exclusive_runner(lock))
        parent = a.read(run/'campaign.json')
        if [(g['category'],g['level']) for g in parent['groups']] != list(campaign.SETTINGS):
            raise ValueError('Unexpected campaign settings.')
        for path, expected in parent['implementation_hashes'].items():
            if a.digest(path) != expected: raise ValueError('Campaign implementation changed.')
        batches, children, failed, sealed = [], [], [], {}
        for number, group in enumerate(parent['groups'], 1):
            if group['mode'] == 'historical_reuse':
                for path, expected in group['sealed_hashes'].items():
                    if a.digest(path) != expected: raise ValueError('Historical source changed.')
                continue
            directory = Path(group['run']).resolve()
            if group['mode'] != 'fresh' or not directory.is_relative_to(run/'settings'):
                raise ValueError('Unexpected batch path.')
            m = migrated(a.read(directory/'batch.json')); batch.verify(directory,m)
            batches.append((number,directory,m))
            for job in m['jobs']:
                if job.get('initial_request',{}).get('status') not in (None,'returned'):
                    raise ValueError('Unresolved initial paid request.')
                child = Path(job['run']); path = child/'manifest.json'
                for root in (child/'initial_generation',child/'requests'):
                    if root.exists():
                        for artifact in root.rglob('*'):
                            if artifact.is_file(): sealed[str(artifact)] = a.digest(artifact)
                if not path.exists(): continue
                saved = migrated(a.read(path)); a.verify(child,saved)
                if any(q.get('status') != 'returned' for q in saved['requests']):
                    raise ValueError('Unresolved paid repair request.')
                for rev in saved['revisions']:
                    if rev['status'] == 'infrastructure_error':
                        assert_unstarted(child,rev); failed.append((job,child,saved,rev))
                    elif rev['status'] in ('running','construction_pending','preparation_error'):
                        raise ValueError('Unresolved stage; inspect instead of resetting.')
                children.append((number,job['design'],child,saved))
        if len(failed) > 1: raise ValueError('More than one interrupted physical test; inspect first.')
        proof = dict(campaign=str(run),old_console_sha256=OLD_SHA,new_console_sha256=NEW_SHA,
                     unstarted_revisions=[dict(design=j['design'],run=str(c),revision=r['index']) for j,c,s,r in failed],
                     reason='Long Windows screenshot filename; stream save changes logging only. No capture/physics start.',
                     api_calls=0,physics_runs=0,sealed_paid_artifacts=sealed)
        if not apply:
            print(json.dumps(dict(validated=True,apply=False,**proof),indent=2)); return
        backup = run/'recovery'/('screenshot_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        backup.mkdir(parents=True)
        shutil.copyfile(run/'campaign.json',backup/'campaign.json')
        for n,directory,_ in batches: shutil.copyfile(directory/'batch.json',backup/f'batch_{n:02}.json')
        for n,d,child,_ in children: shutil.copyfile(child/'manifest.json',backup/f'batch_{n:02}_design_{d:02}.json')
        a.write(backup/'receipt.json',dict(at=a.now(),**proof))
        for job,child,saved,rev in failed:
            rev.setdefault('recovered_errors',[]).append(dict(at=a.now(),error=rev.pop('error'),backup=str(backup)))
            rev['status']='prepared';saved['status']='planned';job['status']='adaptive_ready'
        migration=dict(at=a.now(),backup=str(backup),old_console_sha256=OLD_SHA,new_console_sha256=NEW_SHA)
        for _,_,child,saved in children:
            saved.setdefault('implementation_migrations',[]).append(migration)
            a.save(child,saved);a.verify(child,saved)
        for _,directory,m in batches:
            m.setdefault('implementation_migrations',[]).append(migration)
            if m['status']=='stopped_or_error':m['status']='planned'
            batch.save(directory,m);batch.verify(directory,m)
        parent.setdefault('implementation_migrations',[]).append(migration)
        if parent['status']=='stopped_or_error':parent['status']='planned'
        campaign.save(run,parent);campaign.verify(run,parent)
        if any(a.digest(path)!=expected for path,expected in sealed.items()):
            raise RuntimeError('Paid artifacts changed; inspect recovery backups.')
        print(json.dumps(dict(recovered=True,backup=str(backup),api_calls=0,physics_runs=0,
                              prepared_revisions=len(failed),preserved_paid_files=len(sealed)),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',required=True);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();recover(args.run_dir,args.apply)
