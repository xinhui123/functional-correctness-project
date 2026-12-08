"""Offline preparation of ONE explicit retry of an interrupted first generation.

No API/game call. Archive the unknown attempt instead of deleting it. The user
must launch Run, which prints its allowance and sends one new initial request.
"""
import argparse
import copy
from contextlib import ExitStack
from datetime import datetime
import json
from pathlib import Path
import shutil

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_gpt_matrix as campaign

PATCHES={
    'buildarena_adaptive_batch.py':('f4194133298d227eb4043d05ef63fca6d421525f5782e73bd13fcebecc1a0ffc','d3532d38a64b9f525c8740f29d35d08ba10685d398527c28d2e7a6b8b983ff9b'),
    'buildarena_adaptive.py':('94468d44e9cafeb6f39ac03beeea7c2650615f6933e762f6d35c7baef217e786','b7bdf0d2e8154a6e88d9dc12f5c6cc40fffc3f8acde696e690101b4562c20168'),
    'buildarena_gpt_matrix.py':('a0afca1922d02abf3722ba84c674d877c6a0cdb509aefb9abb5f28570c7374fc','2db846364527b7da654473cdd1265e3bd52fef6ff146efd6e6925f88cbc6d4a0'),
}


def migrated(m):
    result=copy.deepcopy(m)
    for field in ('source_hashes','implementation_hashes'):
        for name,expected in result.get(field,{}).items():
            path=Path(name).resolve();patch=PATCHES.get(path.name)
            if a.digest(path)==expected:continue
            if path.parent==Path(__file__).resolve().parent and patch:
                old,new=patch
                if expected not in (old,new) or a.digest(path)!=new:
                    raise ValueError('Unrecognized recovery patch: '+name)
                result[field][name]=new
            elif a.digest(path)!=expected:
                raise ValueError('Unrelated pinned source changed: '+name)
    return result


def validate_attempt(parent_run,directory,m,job):
    child=Path(job['run']).resolve()
    if child!=directory.resolve()/f"design_{job['design']:02}" or not child.is_relative_to(parent_run.resolve()/'settings'):
        raise ValueError('Unexpected design directory.')
    if (child/'manifest.json').exists():raise ValueError('A child already exists; never replace its generation.')
    if job.get('initial_request_history'):raise ValueError('An explicit retry was already prepared; no further automatic reset.')
    root=child/'initial_generation'
    if any((root/name).exists() for name in ('response.json','response.txt')):
        raise ValueError('Response exists; recover it instead of buying another request.')
    info=job.get('initial_request',{})
    if info.get('status') not in ('attempted','unresolved_or_invalid') or info.get('http_status') is not None:
        raise ValueError('Not a recognised interrupted request with unknown outcome.')
    if info.get('usage') is not None:raise ValueError('Usage exists; inspect returned request instead.')
    request=a.read(root/'request.json');started=a.read(root/'started.json')
    if a.digest(root/'request.json')!=info.get('request_sha256'):
        raise ValueError('Saved request changed.')
    if (request.get('model')!=a.model_for(m) or info.get('model')!=a.model_for(m)
            or started.get('model')!=a.model_for(m) or request.get('max_tokens')!=m['max_tokens']
            or request.get('messages')!=[dict(role='user',content=(directory/'combined_prompt.txt').read_text(encoding='utf-8'))]):
        raise ValueError('Saved request no longer matches this experiment.')
    return root


def recover(run,apply=False):
    run=Path(run).resolve()
    with ExitStack() as stack:
        for lock in (a.STORE/'gpt_matrix_runner',a.STORE/'batch_runner',a.STORE):
            (lock/'physics_evaluation').mkdir(parents=True,exist_ok=True)
            stack.enter_context(a.console.exclusive_runner(lock))
        parent=migrated(a.read(run/'campaign.json'))
        if (parent['model']!='openai/gpt-5' or parent['decision_policy']!='gpt_only'
                or [(g['category'],g['level']) for g in parent['groups']]!=list(campaign.SETTINGS)):
            raise ValueError('Expected the prepared GPT-5 campaign.')
        batches=[];unknown=[]
        for n,g in enumerate(parent['groups'],1):
            directory=Path(g['run']).resolve()
            if g['mode']!='fresh' or not directory.is_relative_to(run/'settings'):
                raise ValueError('Expected fresh campaign settings.')
            m=migrated(a.read(directory/'batch.json'));batch.verify(directory,m)
            if a.model_for(m)!=parent['model']:raise ValueError('Setting model changed.')
            batches.append((n,directory,m))
            for job in m['jobs']:
                if (Path(job['run'])/'manifest.json').exists():
                    raise ValueError('This recovery is limited to an unstarted campaign with one interrupted generation.')
                if job.get('initial_request'):
                    root=validate_attempt(run,directory,m,job);unknown.append((directory,m,job,root))
                elif (Path(job['run'])/'initial_generation/started.json').exists():
                    raise ValueError('Started marker lacks accounting; inspect instead of resetting.')
        if len(unknown)!=1:raise ValueError('Expected exactly one interrupted generation; do not reset another attempt.')
        directory,m,job,root=unknown[0]
        if (m['category'],m['level'],job['design'])!=('lift','soft',1):
            raise ValueError('This recovery is limited to the first Lift/soft design.')
        proof=dict(campaign=str(run),design=1,model=parent['model'],old_request=copy.deepcopy(job['initial_request']),
                   billing='Unknown: the interrupted request may already have been charged.',
                   action='Archive unknown attempt and permit ONE new initial request only when user launches Run.',
                   api_calls=0,physics_runs=0)
        if not apply:print(json.dumps(dict(validated=True,apply=False,**proof),indent=2));return
        backup=run/'recovery'/('initial_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'));backup.mkdir(parents=True)
        shutil.copyfile(run/'campaign.json',backup/'campaign.json')
        for n,d,_ in batches:shutil.copyfile(d/'batch.json',backup/f'batch_{n:02}.json')
        # Verify both absolute directory targets before the atomic local move.
        archive=root.with_name('initial_generation_attempt_01').resolve()
        if root.resolve().parent!=archive.parent or not archive.is_relative_to(run/'settings') or archive.exists():
            raise ValueError('Unsafe or existing archive destination.')
        sealed={p.name:a.digest(p) for p in root.iterdir() if p.is_file()}
        a.write(backup/'receipt.json',dict(at=a.now(),archive=str(archive),sealed_files=sealed,**proof))
        root.rename(archive)
        info=job.pop('initial_request')
        info.update(original_status=info['status'],status='interrupted_no_response',archive=str(archive),billing_status='unknown')
        job.setdefault('initial_request_history',[]).append(info);job['status']='pending'
        migration=dict(at=a.now(),backup=str(backup),patches=PATCHES,reason='Explicit interrupted-generation recovery and elapsed progress; no automatic HTTP retry.')
        for _,d,bm in batches:
            bm.setdefault('implementation_migrations',[]).append(migration)
            if bm['status']=='stopped_or_error':bm['status']='planned'
            batch.save(d,bm)
        parent.setdefault('implementation_migrations',[]).append(migration)
        parent['status']='planned';campaign.save(run,parent);campaign.verify(run,parent)
        if any(a.digest(archive/name)!=expected for name,expected in sealed.items()):
            raise RuntimeError('Archived request bytes changed; inspect backups.')
        print(json.dumps(dict(prepared=True,run=str(run),backup=str(backup),archived_files=len(sealed),
                              api_calls=0,physics_runs=0,unknown_billing_attempts=1,
                              next='User launches Run on the same campaign; one new generation request will be made.'),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-dir',required=True);p.add_argument('--apply',action='store_true')
    args=p.parse_args();recover(args.run_dir,args.apply)
