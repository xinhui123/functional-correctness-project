"""Offline, audited recovery for the specific pre-load bridge publication race.

No game commands, generation, construction or inference. Completed evidence is
never retried. Refuse uncertain captures or any unrelated implementation change.
"""
import argparse
from contextlib import ExitStack
from datetime import datetime
import json
from pathlib import Path
import re
import shutil

import adaptive_game as game
import buildarena_adaptive as a
import buildarena_adaptive_batch as batch

OLD_BRIDGE_SHA='94877d29e3a06a19f45bfff63fcf3ac748fc27f167d29bb09ea80a2ba32d486a'
NEW_BRIDGE_SHA='15965a25d86b97537611f7cf32b03d00be70b485a2253bcd5430b96c815a7334'


def assert_unstarted(child, revision, observer_root=game.OBSERVER_ROOT):
    error=revision.get('error','')
    if revision['status']!='infrastructure_error' or not re.search(r"in load\s+self\.bridge\.command\('release'\)",error):
        raise ValueError('Not the recognized initial load/release failure.')
    if 'PermissionError' not in error or 'os.replace' not in error or '.pending' not in error or 'request.json' not in error:
        raise ValueError('Not a failed atomic observer command publication.')
    if revision.get('capture_dir') or revision.get('physics_wall_seconds') is not None or revision.get('during_capture'):
        raise ValueError('Physics/capture may have started; recover saved evidence instead.')
    for directory in (Path(child)/'captures'/revision['id'],Path(observer_root)/'captures'/revision['id']):
        if directory.exists() and any(directory.iterdir()):
            raise ValueError('Existing capture evidence must not be overwritten: '+str(directory))
    if a.digest(revision['prepared_bsg'])!=revision['prepared_sha256']:
        raise ValueError('Prepared candidate changed.')


def check_pins(manifest, bridge):
    for group in ('source_hashes','implementation_hashes'):
        for name,expected in manifest[group].items():
            actual=a.digest(name)
            if Path(name).resolve()==bridge:
                if expected!=OLD_BRIDGE_SHA or actual!=NEW_BRIDGE_SHA:
                    raise ValueError('Unrecognized bridge migration.')
            elif actual!=expected:
                raise ValueError('Unrelated pinned source change: '+name)
    if str(bridge) not in manifest['implementation_hashes']:
        raise ValueError('Batch does not pin the observer adapter.')


def recover(run,apply=False):
    run=Path(run).resolve();bridge=Path(game.__file__).resolve()
    with ExitStack() as stack:
        for lock in (a.STORE/'batch_runner',a.STORE):
            (lock/'physics_evaluation').mkdir(parents=True,exist_ok=True)
            stack.enter_context(a.console.exclusive_runner(lock))
        manifest=a.read(run/'batch.json');check_pins(manifest,bridge)
        if a.digest(run/'combined_prompt.txt')!=manifest['prompt_sha256']:raise ValueError('Batch prompt changed.')
        children=[];failed=[]
        for job in manifest['jobs']:
            if job.get('initial_request',{}).get('status') not in (None,'returned'):
                raise ValueError('Unresolved initial API attempt; no recovery performed.')
            child=Path(job['run']).resolve()
            if child!=run/f"design_{job['design']:02}":raise ValueError('Unexpected child directory.')
            if not (child/'manifest.json').exists():continue
            saved=a.read(child/'manifest.json');check_pins(saved,bridge)
            if a.digest(child/'combined_prompt.txt')!=saved['prompt_sha256'] or a.digest(child/'seed_design.json')!=saved['seed_design_sha256']:
                raise ValueError('Saved prompt/seed changed.')
            if any(r['status']!='returned' for r in saved['requests']):raise ValueError('Unresolved paid attempt.')
            for revision in saved['revisions']:
                if revision['status']=='infrastructure_error':
                    assert_unstarted(child,revision);failed.append((job,child,saved,revision))
                elif revision['status'] in ('running','construction_pending','preparation_error'):
                    raise ValueError('Another unresolved stage exists.')
            children.append((child,saved))
        if len(failed)!=1:raise ValueError('Expected exactly one known unstarted physical test.')
        job,child,saved,revision=failed[0]
        proof=dict(batch=str(run),design=job['design'],revision=revision['index'],prepared_sha256=revision['prepared_sha256'],
                   old_bridge_sha256=OLD_BRIDGE_SHA,new_bridge_sha256=NEW_BRIDGE_SHA,
                   reason='Initial load release command could not be published; no captures or physical start. Reuse saved paid repair.')
        if not apply:
            print(json.dumps(dict(validated=True,apply=False,**proof),indent=2));return
        backup=run/'recovery'/('observer_publish_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
        backup.mkdir(parents=True)
        shutil.copyfile(run/'batch.json',backup/'batch.json')
        for directory,_ in children:
            (backup/directory.name).mkdir()
            shutil.copyfile(directory/'manifest.json',backup/directory.name/'manifest.json')
        sealed={str(p):a.digest(p) for p in run.rglob('*') if p.is_file() and ('requests' in p.parts or 'initial_generation' in p.parts)}
        a.write(backup/'recovery.json',dict(at=a.now(),sealed_paid_artifacts=sealed,**proof))
        revision.setdefault('recovered_errors',[]).append(dict(at=a.now(),error=revision.pop('error'),recovery=str(backup)))
        revision['status']='prepared';saved['status']='planned';job['status']='adaptive_ready'
        for directory,m in children:
            m['implementation_hashes'][str(bridge)]=NEW_BRIDGE_SHA
            m.setdefault('implementation_migrations',[]).append(dict(at=a.now(),backup=str(backup),**proof))
            a.save(directory,m);a.verify(directory,m)
        manifest['implementation_hashes'][str(bridge)]=NEW_BRIDGE_SHA
        manifest.setdefault('implementation_migrations',[]).append(dict(at=a.now(),backup=str(backup),**proof))
        manifest['status']='planned';batch.save(run,manifest);batch.verify(run,manifest)
        if any(a.digest(p)!=expected for p,expected in sealed.items()):raise RuntimeError('Paid artifact changed during recovery.')
        a.event(child,'observer_publication_recovered',revision=revision['index'],backup=str(backup))
        print(json.dumps(dict(recovered=True,backup=str(backup),api_calls=0,physics_runs=0,**proof),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch-dir',required=True);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();recover(args.batch_dir,args.apply)
