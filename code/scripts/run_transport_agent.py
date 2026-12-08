"""Versioned Transport L3 pilot. Prepare locally; launch or resume with --game-ready."""
import argparse
import difflib
import json
import secrets
import shutil
from contextlib import nullcontext
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import bounded_openrouter as http
import experiment_api
import run_sol_lift_skills as runner
import transport_agent_policy as policy
import transport_agent_review as meta

DEFAULT_ROOT = a.STORE/'rsi'/'m'/'t3pilot'
SEED = a.STORE/'rsi'/'st'/'d5db5346'/'th_7abc7369'
LIFT_SEED = a.STORE/'rsi'/'gpt5'/'lh_69574e41'
BUILDER = 'openai/gpt-5'
VALIDATION = 2
TASK_SEQUENCE = ['transport']*5 + ['lift']*5
HOST = [Path(x.__file__) for x in (runner,runner.skills,runner.strategy,batch,meta,policy,experiment_api)] + [Path(__file__)]


def keep(root,version):
    vid=meta.version_id(version)
    path=root/'versions'/(vid+'.json')
    if not path.exists():
        a.write(path,version)
    elif a.read(path)!=version:
        raise ValueError('Version archive integrity error')
    return vid


def load_version(root,vid):
    value=a.read(root/'versions'/(vid+'.json'))
    if meta.version_id(value)!=vid:
        raise ValueError('Version contents changed')
    return value


def prepare_task_libraries(root,m):
    if 'library_seeds' in m:
        return m
    if m['status']!='planned' or m['history'] or (root/'c01').exists() or any(root.glob('main[0-9][0-9].json')):
        raise ValueError('Cannot change the skill sources after a design has started.')
    seeds={}
    for category,source,folder in [('transport',root/'seed','seed'),('lift',LIFT_SEED,'seed_lift')]:
        batch_info=a.read(source/'batch.json')
        library=a.read(source/'library.json')
        result=a.read(source/'skill_results.json')
        digest=a.digest(source/'library.json')
        if ((batch_info['category'],batch_info['status'])!=(category,'finished')
                or len(library['skills'])!=result['skill_count'] or len(library['pairs'])!=result['learned_pairs']
                or (category=='transport' and digest!=m['seed_hash'])):
            raise ValueError('Invalid seed library for '+category)
        if source!=root/folder:
            (root/folder).mkdir(exist_ok=True)
            for name in ('batch.json','library.json','skill_results.json','summary.json'):
                shutil.copyfile(source/name,root/folder/name)
        if a.digest(root/folder/'library.json')!=digest:
            raise ValueError('Skill snapshot changed during preparation.')
        seeds[category]=dict(directory=folder,source=m['historical_source'] if category=='transport' else str(source),
                             sha256=digest,skills=len(library['skills']),pairs=len(library['pairs']))
    for file in (Path(__file__).resolve(),Path(runner.__file__).resolve()):
        m['host'][str(file)]=a.digest(file)
        shutil.copyfile(file,root/'host_transport_lift'/file.name)
    m['library_seeds']=seeds
    a.write(root/'campaign.json',m)
    return m


def prepare_sequence(root):
    """Extend the unstarted transfer-prompt plan once, retaining its seed and versions."""
    path=root/'campaign.json'
    m=a.read(path)
    if m.get('tasks')==TASK_SEQUENCE:
        return prepare_task_libraries(root,m)
    if (m['status']!='planned' or m['history'] or m['designs']!=5 or
            any(root.glob('main[0-9][0-9].json')) or (root/'c01').exists()):
        raise ValueError('Only the unstarted five-design transfer plan can be extended.')
    lineage=m['continuation']
    original=load_version(root,m['active'])
    prompt=Path(lineage['prompt_source'])
    version=dict(original,prompts=dict(original['prompts'],review=prompt.read_text(encoding='utf-8').strip()))
    if a.digest(root/'seed/library.json')!=m['seed_hash']:
        raise ValueError('Prepared skill seed changed.')
    for name,h in m['host'].items():
        if a.digest(root/'host'/Path(name).name)!=h:
            raise ValueError('Archived original host snapshot changed: '+name)
    snapshot=root/'host_transport_lift'
    snapshot.mkdir(exist_ok=True)
    files=[*HOST,Path(http.__file__)]
    for f in files:
        shutil.copyfile(f,snapshot/f.name)
    saved=root/'transport_only_plan.json'
    if not saved.exists():
        shutil.copyfile(path,saved)
    vid=keep(root,version)
    m.update(tasks=TASK_SEQUENCE,designs=len(TASK_SEQUENCE),active=vid,base=vid,
             host={str(f.resolve()):a.digest(f) for f in files},
             estimated_usd=round(m['estimated_usd']*2,2),
             timeout_backoff_seconds=list(http.TIMEOUT_BACKOFF_SECONDS))
    m['continuation']=dict(lineage,prompt_sha256=a.digest(prompt),previous_plan_version=meta.version_id(original))
    m['seeds'] += [[secrets.randbits(32) for _ in range(1+VALIDATION)] for _ in range(5)]
    a.write(path,m)
    return prepare_task_libraries(root,m)


def prepare(root,designs):
    if not 1<=designs<=50:
        raise ValueError('Choose 1 to 50 main designs')
    path=root/'campaign.json'
    if path.exists():
        m=a.read(path)
        if m['designs']!=designs:
            raise ValueError('Choose a fresh run directory for a different design count')
        return m
    source=a.read(SEED/'batch.json')
    if (source['category'], source['level'], source['status'])!=('transport','hard','finished'):
        raise ValueError('Expected a completed Transport L3 seed')
    root.mkdir(parents=True,exist_ok=True)
    for name in ('library.json','batch.json','summary.json','skill_results.json'):
        (root/'seed').mkdir(exist_ok=True)
        shutil.copyfile(SEED/name,root/'seed'/name)
    for host in HOST:
        (root/'host').mkdir(exist_ok=True)
        shutil.copyfile(host,root/'host'/host.name)
    initial=keep(root,policy.DEFAULT)
    m=dict(builder=BUILDER,improver=a.MODEL,designs=designs,validation_per_arm=VALIDATION,
           seeds=[[secrets.randbits(32) for _ in range(1+VALIDATION)] for _ in range(designs)],
           historical_source=str(SEED),base=initial,active=initial,history=[],
           host={str(h.resolve()):a.digest(h) for h in HOST},
           seed_hash=a.digest(root/'seed/library.json'),status='planned')
    prices=experiment_api.openai_prices(a.MODEL)
    # Full-use planning allowance; input volume, caching and actual early stops affect billing.
    gpt5=float(source['skill_budget']['estimated_total_usd'])/source['samples']
    sol=Decimal(prices['input'])*60000+Decimal(prices['output'])*8192
    m['estimated_usd']=round(designs*((1+2*VALIDATION)*gpt5+float(sol)*meta.LIMIT*3),2)
    a.write(path,m)
    return m


def stage(root,name,source,version,seeds):
    ledger=a.read(root/'campaign.json')
    cycle=int(name[-2:])
    tasks=ledger.get('tasks') or ['transport']*ledger['designs']
    category=tasks[cycle-1]
    marker=root/(name+'.json')
    if marker.is_file():
        run=Path(a.read(marker)['run'])
        manifest=a.read(run/'batch.json')
    else:
        run,manifest=batch.plan(samples=len(seeds),category=category,level='hard',model=BUILDER,
                                max_rounds=3, decision_policy='gpt_only',representation='operations',
                                cross_design_memory=True,compact_directory=True,output_store=root,update_latest=False,
                                http_retries=len(ledger.get('timeout_backoff_seconds',[])))
        a.write(marker,dict(run=str(run)))
    if manifest['category']!=category:
        raise ValueError('Stage task differs from the saved schedule')
    if 'agent_version' not in manifest:
        if manifest['status']!='planned':
            raise ValueError('Unversioned stage already started')
        runner.inherit_library(source,run,manifest)
        runner.set_budget(manifest,0,87905)
        for job,seed in zip(manifest['jobs'],seeds,strict=True):
            job['tracking_seed']=seed
        manifest['agent_version']=keep(root,version)
        for file in [*HOST,root/'versions'/(manifest['agent_version']+'.json')]:
            manifest['implementation_hashes'][str(file.resolve())]=a.digest(file)
        batch.save(run,manifest)
    if (manifest['agent_version']!=meta.version_id(version) or
        manifest['library_seed']['sha256']!=a.digest(source/'library.json') or
        [j['tracking_seed'] for j in manifest['jobs']]!=seeds):
        raise ValueError('Stage inputs differ from saved lineage')
    fallbacks=[]
    if name.startswith('main'):
        ancestors=dict.fromkeys([r['parent'] for r in reversed(ledger['history'])]+[ledger['base']])
        fallbacks=[load_version(root,v) for v in ancestors if v!=meta.version_id(version)]
    runner.experiment(run,policy=meta.hook(version,run,fallbacks))
    return run


def delta(parent,child):
    return ''.join(difflib.unified_diff(
        json.dumps(parent,indent=2,ensure_ascii=False).splitlines(True),
        json.dumps(child,indent=2,ensure_ascii=False).splitlines(True),
        fromfile='parent',tofile='child'))


def design_summary(run):
    s=a.read(run/'summary.json')
    r=a.read(run/'skill_results.json')
    m=a.read(run/'batch.json')
    rows=[]
    for row, job in zip(s['designs'],m['jobs'],strict=True):
        record={k:v for k,v in row.items() if k!='run'}
        if job.get('error'):
            record['error']=job['error'][:1500]
        rows.append(record)
    return dict(category=m.get('category'), designs=rows, initial_passes=s['initial_passes'],final_passes=s['final_passes'],
                skills=r['skill_count'],pairs=r['learned_pairs'],calls=r['builder_calls']+r['skill_model_calls'],
                estimated_usd=r['estimated_token_cost_usd'],created=m.get('created'))


def score(s):
    return s['final_passes'],s['initial_passes']


def exposure(run, versions):
    changed=set()
    inputs=sorted((run/'hook_inputs').glob('*/*.json'),key=lambda path:path.stat().st_mtime_ns)
    builder_seen=False
    for path in reversed(inputs):
        args=a.read(path)
        stage=args['stage']
        if stage in ('initial','repair'):
            builder_seen=True
        if builder_seen and policy.apply(versions[0],**args)!=policy.apply(versions[1],**args):
            changed.add(stage)
    return sorted(changed)


def run_campaign(root,m,stage_fn=stage,review_fn=meta.review,key=None):
    for file,expected in m['host'].items():
        if a.digest(file)!=expected:
            raise ValueError('Host changed since preparation: '+file)
    if a.digest(root/'seed/library.json')!=m['seed_hash']:
        raise ValueError('Historical seed changed')
    for category,seed in m.get('library_seeds',{}).items():
        directory=root/seed['directory']
        if a.digest(directory/'library.json')!=seed['sha256'] or a.read(directory/'batch.json')['category']!=category:
            raise ValueError('Task library seed changed: '+category)
    delays=m.get('timeout_backoff_seconds')
    if delays is not None and delays!=list(http.TIMEOUT_BACKOFF_SECONDS):
        raise ValueError('Unexpected timeout retry policy')
    retry_policy=http.retry_api_timeouts(lambda: a.ensure_not_stopped(root)) if delays else nullcontext()
    with retry_policy:
        _run_cycles(root,m,stage_fn,review_fn,key)


def _run_cycles(root,m,stage_fn,review_fn,key):
    if key is None:
        key=experiment_api.api_key('openai')
    for i in range(len(m['history']),m['designs']):
        a.ensure_not_stopped(root)
        tag=f'{i+1:02}'
        work=root/('c'+tag)
        work.mkdir(exist_ok=True)
        start_path=work/'start.json'
        if not start_path.exists():
            a.write(start_path,dict(started=a.now()))
        tasks=m.get('tasks') or ['transport']*m['designs']
        category=tasks[i]
        task_seed=root/(m['library_seeds'][category]['directory'] if 'tasks' in m else 'seed')
        source=next((Path(m['history'][j]['main_run']) for j in reversed(range(i))
                     if tasks[j]==category),task_seed)
        parent=load_version(root,m['active'])
        seeds=m['seeds'][i]
        print(f"MAIN DESIGN {i+1}/{m['designs']} | {category} L3 | active agent {m['active'][:12]}",flush=True)
        run=stage_fn(root,'main'+tag,source,parent,seeds[:1])
        result=design_summary(run)
        main_version=m['active']
        rollback=a.read(run/'policy_rollback.json') if (run/'policy_rollback.json').exists() else None
        if rollback:
            parent=load_version(root,rollback['active'])
        context=dict(baseline=design_summary(task_seed),design_number=i+1, latest=result,
                     history=[{k:r[k] for k in ('design','active','summary','reason','changes','comparison')}
                              for r in m['history']])
        try:
            decision=review_fn(work/'review',run,parent,context,key)
        except policy.PolicyError as exc:
            rollback=dict(stage='review',failed=meta.version_id(parent),active=m['base'],error=str(exc))
            parent=load_version(root,m['base'])
            context['rollback']=rollback
            decision=review_fn(work/'recovery',run,parent,context,key)
        child=decision['candidate']
        child_id=keep(root,child)
        diff=delta(parent,child)
        (work/'agent.diff').write_text(diff,encoding='utf-8')
        comparison={}
        promote=False
        if decision['submitted']:
            # A review-only change must demonstrate its downstream effect on an agent it produces.
            # The two reviewers see the same real evidence and have independent, equally sized call budgets.
            review_folder=work/('recovery' if (work/'recovery/decision.json').exists() else 'review')
            review_results=list(review_folder.glob('s*/replay.json'))
            tests=a.read(max(review_results,key=lambda f:int(f.parent.name[1:]))) if review_results else []
            targets=[parent,child]
            meta_only=bool(tests) and all(r['stage']=='review' for r in tests if r['changed'])
            if meta_only:
                targets=[review_fn(work/('probe'+label),run,v,context,key)['candidate']
                         for label,v in zip(('p','c'),targets)]
            comparison['target']='agents produced by the two reviewers' if meta_only else 'parent and child'
            comparison['tested_versions']=[keep(root,v) for v in targets]
            if targets[0]!=targets[1]:
                arms={}
                # Alternate execution order across cycles to avoid always running the child second.
                for index in ((0,1) if i%2==0 else (1,0)):
                    label=('parent','child')[index]
                    try:
                        test_run=stage_fn(root,label+tag,run,targets[index],seeds[1:])
                        changed_hooks=exposure(test_run,targets)
                    except policy.PolicyError as exc:
                        comparison['invalid_policy']=dict(arm=label,error=str(exc))
                        break
                    arms[label]=dict(run=str(test_run),changed_hooks=changed_hooks,**design_summary(test_run))
                comparison.update(arms)
                promote=(len(arms)==2 and bool(arms['child']['changed_hooks'])
                         and score(arms['child'])>score(arms['parent']))
        previous=meta.version_id(parent)
        m['active']=previous
        if promote:
            m['active']=child_id
        row=dict(design=i+1,main_run=str(run),main_version=main_version,rollback=rollback,parent=previous,candidate=child_id,active=m['active'],
                 promoted=promote,reason=decision['reason'],changes=diff[:3500],comparison=comparison,
                 summary=result,started=a.read(start_path)['started'],finished=a.now())
        usage=[a.read(path) for path in work.glob('*/s*/usage.json')]
        row['sol_calls']=len(usage)
        row['sol_estimated_usd']=str(sum(Decimal(u['estimated_cost_usd']) for u in usage))
        row['elapsed_seconds']=(datetime.fromisoformat(row['finished'])-datetime.fromisoformat(row['started'])).total_seconds()
        a.write(work/'outcome.json',row)
        m['history'].append(row)
        m['status']='finished' if len(m['history'])==m['designs'] else 'running'
        a.write(root/'campaign.json',m)
        print('DESIGN',i+1,result,'promoted:',promote,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',type=Path,default=DEFAULT_ROOT)
    parser.add_argument('--designs',type=int,default=5)
    parser.add_argument('--game-ready',action='store_true')
    parser.add_argument('--transport-then-lift',action='store_true',
                        help='Extend or resume the prepared transfer-prompt plan, five main designs per task.')
    args=parser.parse_args()
    root=(DEFAULT_ROOT.with_name('t3xfer') if args.transport_then_lift and args.run_dir==DEFAULT_ROOT else args.run_dir).resolve()
    (root/'physics_evaluation').mkdir(parents=True,exist_ok=True)
    with a.console.exclusive_runner(root):
        m=prepare_sequence(root) if args.transport_then_lift else prepare(root,args.designs)
        print('Campaign:',root,'main designs:',m['designs'],'estimated full-use USD:',m['estimated_usd'],flush=True)
        if args.game_ready and m['status']!='finished':
            run_campaign(root,m)


if __name__=='__main__':
    main()

