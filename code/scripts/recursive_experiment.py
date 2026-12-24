"""Lock prospective deployment orders before any query can start.

The training functions see calibration labels, schemas and candidate parameters
only. The test controller checks hashes without computing any partial test scores.
"""
import argparse
import json
import math
import random
from functools import lru_cache
from pathlib import Path

from recursive_trials import (ROOT,FAST,LAB,DOC,HISTORY,WIDTH,LEVELS,ALLOWED,TRACKING,
                              folder,read,sha,write,frozen,m,field,task,stable_seed)
from recursive_lineage import HIST, SEEDS, clip
import recursive_policy as pol
from rsi_improver import digest
import recheck_search as check


CODE=ROOT/'code/scripts'
LOCKED=('recursive_policy.py','recursive_lineage.py','recursive_trials.py','recursive_experiment.py',
        'rsi_improver.py','machine_campaign.py','machine_estimator.py','mechanism_search.py',
        'field_haul.py','field_study.py','buildarena_mcts_physics.py','recheck_search.py',
        'besiegefield_windows_tasks.py','besiegefield_tasks.py','besiegefield_online.py',
        'benchmark_scenes.py','search_comparison.py','search_results.py','run_search_group.py')
ANCHOR=LAB/'contract.json'


def canonical(data):
    return json.loads(json.dumps(data,allow_nan=False))


def locked(path,content):
    frozen(path,canonical(content))
    return sha(path)


def files():
    paths=[CODE/p for p in LOCKED]+[DOC/'protocol.md',HIST/'evidence.json',DOC/'lineages.csv',
                                  ROOT/'baseline/BuildArena/analyze/sim_lift.py']
    for seed in SEEDS:
        paths.extend(HIST/str(seed)/f for f in ('split.json','episodes.json','fixed.json',
                      'M0.json','M1.json','M2.json','edit1.json','edit2.json','disabled.json'))
    paths.extend(HISTORY/p for p in ('overlap.csv','trials.csv','field.csv','recheck.csv','transport.csv'))
    for family in ALLOWED:
        for i in range(12):
            paths.extend(folder(family,i)/f for f in ('roster.json','plan.json'))
    return {p.relative_to(ROOT).as_posix():sha(p) for p in paths}


@lru_cache(maxsize=1)
def field_catalog():
    return field.w.catalog()


def calibration_input(row,raw_check=False):
    """Read one actual outcome and validate it. No call from the search policy."""
    path=ROOT/row['receipt']
    rec=read(path)
    j=rec['job']
    a=j.get('analysis')
    if rec['status']!='scored' or not a or not (row['blueprint']==sha(j['prepared_bsg'])==j['prepared_sha256']):
        raise ValueError('Unmeasured or altered input '+str(path))
    if row['family']=='lift':
        if rec['tracking_seed']!=TRACKING or j['category']!='lift' or j['level']!=row['level']:
            raise ValueError('Lift setting')
        proof=j['scene_proof']['observed']
        if j['scene_proof']['environment']!='barren_expanse' or proof['machine']!=j['machine_name']:
            raise ValueError('Lift environment')
        if proof['game_version']!='1.90-25333':
            raise ValueError('Different Windows build')
        if raw_check:
            trace,_=check.check_ba(j)
        else:
            trace=sha(Path(j['capture_dir'])/'raw_telemetry.txt')
        if trace!=j['raw_sha256'] or sha(j['csv_path'])!=j['csv_sha256']:
            raise ValueError('Changed Lift data')
        ok=bool(a['pass']) and not bool(a.get('hacked'))
        raw=float(a['max_height'])
        quality=int(ok)*clip(raw/15000)
    else:
        setting=task(row['block'])
        dest=Path(j['capture_dir'])
        outcome=read(dest/'outcome.json')
        if rec['task']!=setting or outcome['token']!=j['id'] or outcome['machine']!=j['machine_name']:
            raise ValueError('Delivery setting or launch')
        if rec['geometry']!=row['geometry'] or outcome['capture_profile']!=field.w.CAPTURE_PROFILE:
            raise ValueError('Delivery geometry or profile')
        if read(dest/'analysis.json')!=a or a['score_name']!='payload_endpoint_displacement':
            raise ValueError('Delivery evidence')
        trace=check.check_bf(j,field_catalog()[setting]) if raw_check else sha(dest/'samples.jsonl')
        ok=bool(a['native_scene_win'])
        raw=float(a['score'])
        quality=clip(raw/46)
    if not math.isfinite(raw):
        raise ValueError('Non-finite measurement')
    return dict(row,ok=int(ok),quality=float(quality),raw=raw,
                eligible_value=raw if ok else 0.,flagged=bool(a.get('hacked',False)),
                trace=trace,measured_sha=sha(path),when=rec.get('launched_at') or rec.get('started_at'),
                finished=rec['scored_at'])


def roster(family,i):
    x=read(folder(family,i)/'roster.json')
    if len(x)!=WIDTH or any(r['family']!=family or r['block']!=i or r['level']!=LEVELS[family][i] for r in x):
        raise ValueError('Improper block')
    return x


def seal():
    from recursive_trials import archive
    seen=archive()
    for fam in ALLOWED:
        for i in range(12):
            for row in roster(fam,i):
                if row['geometry'] in seen:
                    raise ValueError('Duplicate trial')
                seen.add(row['geometry'])
                if i>=4 and read(ROOT/row['receipt'])['status']!='prepared':
                    raise ValueError('A query was already launched')
    manifest=dict(files=files(),seeds=SEEDS,primary=SEEDS[0],calibration=list(range(4)),queries=list(range(4,12)),
                  width=WIDTH,primary_k=2,goal='equal family weighted success@2',primary_pair=['M2','M0'],
                  created=read(ANCHOR)['created'] if ANCHOR.exists() else m.native.now())
    print('Sealed',locked(ANCHOR,manifest),flush=True)


def policies(groups):
    evidence=pol.acquisition(groups)
    choices={}
    for seed in SEEDS:
        d=HIST/str(seed)
        fixed=read(d/'fixed.json')['model']
        actions={'mechanical':'mechanical','direct_reuse':'reuse','fixed_ridge':'ridge','history_fixed':fixed}
        trace={}
        for k in ('M0','M1','M2','disabled'):
            actor=read(d/(k+'.json'))
            name,t=pol.select(actor,evidence)
            if k in ('M1','M2') and t['actor_sha256']!=read(d/('edit'+k[-1]+'.json'))['candidate_sha256']:
                raise ValueError('Unexpected actor')
            actions[k]=name
            trace[k]=t
        choices[str(seed)]=dict(models=actions,traces=trace)
    return dict(evidence=evidence,selection=choices)


def order_block(groups,query,selections):
    if any(set(r) & {'raw','quality','score','ok','analysis','eligible_value','flagged','trace'} for r in query):
        raise ValueError('Labels not permitted in query')
    if len(query)!=WIDTH or len({(r['family'],r['block'],r['level']) for r in query})!=1:
        raise ValueError('Invalid query block')
    available=pol.rankings(groups,query)
    uniform=list(range(len(query)))
    name='uniform:'+query[0]['family']+':'+str(query[0]['block'])
    random.Random(stable_seed(name)).shuffle(uniform)
    programs={}
    for seed,choice in selections.items():
        orders={k:available[name] for k,name in choice['models'].items()}
        orders['uniform']=uniform.copy()
        programs[seed]=orders
    return programs


def decision_path(family):
    return LAB/(family+'_locked.json')


def commit(family):
    if files()!=read(ANCHOR)['files']:
        raise ValueError('Contract changed')
    check.m.native.bootstrap_core()
    groups=[[calibration_input(r,True) for r in roster(family,i)] for i in range(4)]
    learning=policies(groups)
    tests={}
    for i in range(4,12):
        query=roster(family,i)
        for r in query:
            if read(ROOT/r['receipt'])['status']!='prepared':
                raise ValueError('Cannot commit after a query starts')
        tests[str(i)]=dict(roster=digest(query),orders=order_block(groups,query,learning['selection']))
    path=decision_path(family)
    document=dict(family=family,contract=sha(ANCHOR),calibration=groups,learning=learning,blocks=tests,
                  time=read(path)['time'] if path.exists() else m.native.now())
    print('Orders locked',family,locked(path,document),flush=True)
    print('Acquisition successes', [sum(r['ok'] for r in group) for group in groups])
    print('Primary models',learning['selection'][str(SEEDS[0])]['models'],flush=True)


def release():
    # Both families must be committed before the first query. No target data.
    if read(ANCHOR)['files']!=files():
        raise ValueError('Contract changed')
    digests={}
    for fam in ALLOWED:
        path=decision_path(fam)
        if read(path)['contract']!=sha(ANCHOR):
            raise ValueError('Commit from another contract')
        digests[fam]=sha(path)
        for i in range(4,12):
            if any(read(ROOT/r['receipt'])['status']!='prepared' for r in roster(fam,i)):
                raise ValueError('Fresh queries required before release')
    path=LAB/'release.json'
    payload=dict(decisions=digests,contract=sha(ANCHOR),
                 time=read(path)['time'] if path.exists() else m.native.now())
    u=locked(path,payload)
    print('Query release hash',u,flush=True)


def verify_commit(family,i,entries):
    approved=read(LAB/'release.json')
    if approved['contract']!=sha(ANCHOR) or approved['decisions'][family]!=sha(decision_path(family)):
        raise ValueError('Altered decision')
    control=read(ANCHOR)
    if files()!=control['files']:
        raise ValueError('Altered setup')
    doc=read(decision_path(family))
    group=doc['blocks'][str(i)]
    if doc['contract']!=approved['contract'] or digest(entries)!=group['roster']:
        raise ValueError('Incorrect deployment pool')
    if set(group['orders'])!={str(k) for k in SEEDS}:
        raise ValueError('Incomplete seeds')
    for methods in group['orders'].values():
        if set(methods)!={'mechanical','direct_reuse','fixed_ridge','history_fixed','M0','M1','M2','disabled','uniform'}:
            raise ValueError('Incomplete methods')
        for choice in methods.values():
            if sorted(choice)!=list(range(WIDTH)):
                raise ValueError('Invalid ordering')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('seal','lift','delivery','release'))
    args=cli.parse_args()
    if args.mode=='seal':
        seal()
    elif args.mode=='release':
        release()
    else:
        commit(args.mode)
