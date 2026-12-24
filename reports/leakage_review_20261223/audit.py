"""Read-only experiment audit. Writes only under the explicitly named output directory.
Run with the BuildArena venv. Use a new directory to retain an older snapshot.
"""
from collections import Counter, defaultdict
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs'
FAST = OUT / 'fast'
BF = OUT / 'bf30/20261202_172036_647e6e'
OLD = ROOT / 'reports/task_leakage_20261222'
sys.path.insert(0, str(ROOT / 'code/scripts'))
from machine_estimator import geometry, car_features

def read(p):
    return p.read_text(encoding='utf-8-sig')

def load(p):
    return json.loads(read(p))

def rel(p):
    return p.relative_to(ROOT).as_posix()

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def key(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def write_table(p, rows):
    with p.open('x', encoding='utf-8', newline='') as fp:
        w = csv.DictWriter(fp, list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def join(rows):
    return '|'.join(sorted(set(map(str, rows))))

def table_counts(rows, *fields):
    return dict(Counter(' / '.join(str(r[k]) for k in fields) for r in rows))

def historical(dest, sol):
    # The prompt audit re-parses all requests and checks against the specific skill version.
    import importlib.util
    spec = importlib.util.spec_from_file_location('prior_audit', OLD / 'audit.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    history = mod.audit()
    with (OLD / 'requests.csv').open(encoding='utf-8-sig', newline='') as fp:
        archived = {r['request']: r for r in csv.DictReader(fp)}
    assert len(archived) == len(history)
    assert all({k:str(v) for k,v in r.items()} == archived[r['request']] for r in history)
    by_job = {(r['job'],r['revision']):r for r in history if r['campaign']=='BF30'}
    outcomes = []
    for j in sol['jobs']:
        for rev in j['revisions']:
            row = by_job[j['id'],rev['index']]
            a = rev.get('analysis')
            if not a:
                continue
            outcomes.append(dict(task=j['task'],job=j['id'],revision=rev['index'],
                won=int(a['native_scene_win']),metric=a['score_name'],score=a['score'],
                exposed=row['same_task_in_this_or_prior_request'],
                skill_sources=row['same_task_sources'],request=row['request']))
    write_table(dest/'sol_outcomes.csv',outcomes)
    native = {r['task'] for r in outcomes if r['won']}
    without = {r['task'] for r in outcomes if r['won'] and not r['exposed']}
    only_exposed = sorted(native - without)
    result = dict(verified_requests=len(history), direct=sum(r['same_task_count']>0 for r in history),
        through_episode=sum(r['same_task_in_this_or_prior_request'] for r in history),
        exact_source_outputs=sum(bool(r['identical_to_skill_source']) for r in history),
        sol_scored=len(outcomes), sol_scored_with_previous_or_current_same_skill=sum(r['exposed'] for r in outcomes),
        sol_levels_with_win=len(native), sol_levels_with_win_before_any_direct_exposure=len(without),
        sol_wins_only_seen_in_exposed_episodes=only_exposed)
    for name in ('BA_L3','BF30','BF_RSI'):
        for stage in ('initial','repair'):
            rows=[r for r in history if r['campaign']==name and r['stage']==stage]
            result[name+'_'+stage]=dict(total=len(rows),same=sum(r['same_task_count']>0 for r in rows),
                matched=sum(bool(r['identical_to_skill_source']) for r in rows),
                comparable=sum(r['same_task_count']>0 and r['has_program'] for r in rows),
                through_episode=sum(r['same_task_in_this_or_prior_request'] for r in rows))
    return result

def check_archives(sol):
    programs=defaultdict(list)
    trees=defaultdict(list)
    counts=Counter()
    def add(name,task,rev):
        if not rev.get('program') or not rev.get('analysis'):
            return
        tree=car_features(rev['program'])[0]
        trees[tree].append((name,task))
        programs[key(rev['program'])].append((name,task))
        counts[name]+=1
    prior={j['id']:j for j in sol['jobs']}
    for j in sol['jobs']:
        for v in j['revisions']:
            add('Sol',j['task'],v)
    for c in load(OUT/'bf_rsi30/manifest.json')['cycles']:
        for j in c['trials'].values():
            for v in j['revisions']:
                add('RSI',j['task'],v)
    for name in ('bf_jev45','bf_jev45_text'):
        jobs=load(OUT/name/'manifest.json')['jobs']
        for j in jobs:
            if j['source_run']==BF.name:
                origin=prior[j['source_design']]
                assert origin['task']==j['task']
                assert origin['revisions'][j['source_revision']]['program']==j['program']
            else:
                assert j['source_run']=='sol25_20261119_180638_da3e6'
                if name=='bf_jev45':
                    add('Sol25_seed',j['task'],dict(program=j['program'],analysis=j['original_analysis']))
            add(name,j['task'],j['repair'])
        counts[name+'_seeded']=len(jobs)
    folder=OUT/'bf_astra_first_batch'
    for j in load(folder/'manifest.json')['jobs']:
        for v in j['revisions']:
            add('Astra',j['task'],v)
            counts['astra_requests']+=1
            assert (folder/'designs'/j['id']/'requests'/str(v['index'])/'request.json').is_file()
            counts['astra_retrievals']+=bool(v['retrieved_skills'])
    return programs,trees,counts

def run(dest, cutoff):
    dest.mkdir(parents=True,exist_ok=True)
    sol=load(BF/'manifest.json')
    results={'cutoff':cutoff.isoformat()}
    programs, trees, results['historical_bf']=check_archives(sol)
    old_ba=defaultdict(list)
    for r in load(FAST/'fit1/observations.json'):
        if r['task']!='movement':
            old_ba[r['geometry']].append(('fit1',r['task']+'_'+r['level']))
    for label in ('chiral','xbrace'):
        g=geometry(FAST/label/'source.bsg')[0]
        old_ba[g].append((label,'lift_hard'))
    for p in (FAST/'n8').glob('*/plan.json'):
        for e in load(p)['entries']:
            if e.get('geometry') and not e.get('skip'):
                old_ba[e['geometry']].append(('Sol',e['setting']))
    results['historical_ba']=dict(Counter(label for group in old_ba.values() for label,_ in group))
    studies=defaultdict(list)
    for task in ['lift','support']:
        fit=load(FAST/'n6'/(task+'_fit.json'))['train']
        for row in fit:
            for obs in row['observations']:
                p=FAST/obs['source']/'receipt.json'
                j=load(p)['job']
                studies['n6_'+task].append((row['geometry'],j['category']+'_'+j['level'],obs['source']))
    revs={rev['id']:(j['task'],rev) for j in sol['jobs'] for rev in j['revisions'] if rev.get('analysis')}
    for row in load(FAST/'n4/train.json'):
        task='car/car_level'+str(row['level'])
        source=row['id']
        if source.startswith(task+'-'):
            same,rev=revs[source[len(task)+1:]]
            assert task==same and row['y']==rev['analysis']['score']
            assert car_features(rev['program'])[0]==row['geometry']
        studies['n4'].append((row['geometry'],task,source))
    results['n4_sol_labels']=sum('bf30_' in v[2] for v in studies['n4'])
    records=[]
    excluded=Counter()
    metadata=Counter()
    seen_plans=[]
    for path in sorted([*FAST.glob('n[1-9]/*/plan.json'),*FAST.glob('field/*/plan.json')]):
        plan=load(path)
        d=path.parent
        family=d.parent.name
        isfield=family=='field'
        group=d.relative_to(FAST).as_posix()
        series=plan.get('series') or 'initial' if isfield else group
        context={}
        if isfield and (d/'screen.json').is_file():
            context=load(d/'screen.json').get('context') or {}
        origin=load(d/'origin.json') if (d/'origin.json').is_file() else {}
        if isfield and series in ('roadlearn','roadprior'):
            fit=context['fit']
            for r in fit:
                file=FAST/r['source']
                assert digest(file)==r['hash']
                assert load(file)['job']['analysis']['score']==r['y']
            studies[group]=[(r['geometry'],'car/car_level'+str(r['level']),r['source']) for r in fit]
        used=False
        for e in plan['entries']:
            if e.get('skip'):
                continue
            slot=str(e['index'] if isfield else e['slot'])
            file=d/slot/'receipt.json'
            if not file.exists():
                continue
            rc=load(file)
            if rc.get('status')!='scored' or datetime.fromisoformat(rc['scored_at'])>cutoff:
                continue
            if family in ('n8','n9') or (isfield and series.startswith('confirm')) or group in (
                    'n3/bridgecheck','n3/softcheck','n3/bridgebox','n7/ranges'):
                excluded[series if isfield else family]+=1
                continue
            used=True
            j=rc['job']
            a=j['analysis']
            geom=e['geometry']
            target=plan['task'] if isfield else e['setting']
            kind='BF' if isfield or family=='n4' else 'BA'
            if family=='n4':
                target='car/car_level'+target.split('_')[-1]
            program=''
            win=''
            inside=''
            if kind=='BF':
                program=key(j['program'])
                assert car_features(j['program'])[0]==geom
                arch=trees[geom]
                exact=programs[program]
                if isfield:
                    assert bool(e['historical_matches'])==any(v[0]=='Sol' for v in arch)
                win=int(a['native_scene_win'])
                score=a['score']
                metric=a['score_name']
            else:
                # Use the pre-instrumentation export to match the project geometry calculation.
                raw=d/e['raw']
                assert geometry(raw)[0]==geom,(file,raw)
                arch=old_ba[geom]
                exact=[]
                metric={'lift':'effective_propulsion_force' if target=='lift_soft' else 'max_height',
                        'transport':'max_transport_distance','support':'ballast_max_weight_at_threshold'}[j['category']]
                score=a[metric] if a['pass'] and not a.get('hacked') else ''
                if j['category']=='support':
                    inside=int(a['ballast_min_height']>=4)
            train_key=('n4' if family=='n4' else 'n6_'+target.split('_')[0] if family=='n6'
                       else group if group in studies else None)
            train=studies.get(train_key,[])
            parent=e.get('params',{}).get('parent') if isinstance(e.get('params'),dict) else None
            same_parent=''
            parent_task=''
            src=''
            if isinstance(parent,dict) and parent.get('source'):
                par=FAST/'field'/parent['source']
                parent_rc=load(par)
                if parent.get('hash'):
                    assert digest(par)==parent['hash']
                src=rel(par)
                same_parent=int(key(parent_rc['job']['program'])==program)
                parent_task=parent_rc['task']
                assert parent_rc['scored_at'] < rc['scored_at']
            rows=context.get('prior',[]) if isfield else origin.get('prior',{})
            records.append(dict(benchmark=kind,task=target,group=group,series=series,slot=slot,
                 time=rc['scored_at'],metric=metric,score=score,game_win=win,full_support=inside,
                 geometry=geom,ordered_program=program,archive_geometry=join(v[0] for v in arch),
                 same_task_archive_geometry=join(n for n,t in arch if t==target),
                 archive_program=join(v[0] for v in exact),same_task_archive_program=join(n for n,t in exact if t==target),
                 train_set=train_key or '',same_task_training_rows=sum(t==target for g,t,s in train),
                 training_geometry_match=int(any(g==geom for g,_,_ in train)) if train else '',
                 prior_entries=len(rows or []),same_program_as_parent=same_parent,parent_task=parent_task,
                 parent_receipt=src,receipt=rel(file),receipt_sha256=digest(file)))
        if used:
            seen_plans.append(dict(path=rel(path),sha256=digest(path)))
            for field in ('split','partition','dataset_split','qualification','sealed_test'):
                if field in plan or field in plan.get('request',{}):
                    metadata[field]+=1
    records.sort(key=lambda r:r['time'])
    prior_same={}
    prior_cross=defaultdict(dict)
    for r in records:
        for field in ['geometry','ordered_program']:
            h=r[field]
            task=r['task']
            prior=prior_same.get((field,task,h))
            other=next((path for k,path in prior_cross[field,h].items() if k!=task),None)
            r['earlier_same_task_'+field]=prior or ''
            r['earlier_other_task_'+field]=other or ''
            if h:
                prior_same.setdefault((field,task,h),r['receipt'])
                prior_cross[field,h].setdefault(task,r['receipt'])
    ba=[r for r in records if r['benchmark']=='BA']
    bf=[r for r in records if r['benchmark']=='BF']
    assert len(set(r['task'] for r in ba))==9
    assert {r['task'] for r in bf}==set(sol['settings'])
    results['included_plans']=len(seen_plans)
    results['plan_split_markers']=dict(metadata)
    results['excluded_scored']=dict(excluded)
    results['scored_by_batch']=dict(Counter(r['series'] if r['benchmark']=='BF' else r['group'].split('/')[0] for r in records))
    for label,rows in [('BA',ba),('BF',bf)]:
        results[label]=dict(count=len(rows),settings=len({r['task'] for r in rows}),
            unique_shapes=len({r['geometry'] for r in rows}),
            unique_task_shapes=len({(r['task'],r['geometry']) for r in rows}),
            **{field:sum(bool(r[field]) for r in rows) for field in ['archive_geometry','same_task_archive_geometry',
              'archive_program','same_task_archive_program','earlier_same_task_geometry',
              'earlier_other_task_geometry','earlier_same_task_ordered_program','earlier_other_task_ordered_program']})
    results['training']={}
    for name,train in studies.items():
        rows=[r for r in records if r['train_set']==name]
        if not rows:
            continue
        results['training'][name]=dict(n_observations=len(train),n_unique=len({x[0] for x in train}),
            labels_by_setting=dict(Counter(x[1] for x in train)),n_scored=len(rows),
            same_setting=sum(r['same_task_training_rows']>0 for r in rows),
            exact_overlap=sum(r['training_geometry_match'] for r in rows))
    results['teacher']={}
    for letter in ('l','s'):
        for g in (0,1):
            train={r['geometry'] for r in ba if r['group'] in [f'n{g+1}/{letter}u',f'n{g+1}/{letter}r']}
            test={r['geometry'] for r in ba if r['group'] in [f'n6/{letter}{g}a',f'n6/{letter}{g}b']}
            results['teacher'][letter+str(g)]=[len(train),len(test),len(train&test)]
    cap=[r for r in ba if r['task'].startswith('support') and r['score']==1500]
    results['cap']=table_counts(cap,'task','full_support')
    results['parent_reuse']=table_counts([r for r in bf if r['parent_receipt']],'series','same_program_as_parent')
    results['archive_flags']=table_counts([r for r in records if r['archive_geometry']],'task','archive_geometry')
    results['historical']=historical(dest,sol)
    leaders=[]
    for task in sorted({r['task'] for r in records}):
        pool=[r for r in records if r['task']==task and r['score']!='']
        fn=min if pool[0]['metric']=='terminal_boulder_trigger_separation' else max
        best=fn(r['score'] for r in pool)
        tied=[r for r in pool if r['score']==best]
        leaders.append(dict(task=task,best=best,tied=len(tied),first_peak=tied[0]['receipt'],
            groups=join(r['group'] for r in tied),
            any_archive_geom=int(any(r['archive_geometry'] for r in tied)),
            any_archive_program=int(any(r['archive_program'] for r in tied)),
            any_explicit_parent_copy=int(any(r['same_program_as_parent']==1 for r in tied)),
            any_repeated_program_across_levels=int(any(r['earlier_other_task_ordered_program'] for r in tied))))
    write_table(dest/'runs.csv',records)
    write_table(dest/'peaks.csv',leaders)
    write_table(dest/'plans.csv',seen_plans)
    with (dest/'summary.json').open('x',encoding='utf-8') as fp:
        json.dump(results,fp,indent=2)
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions are required')
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path,help='New directory for audit tables')
    parser.add_argument('--through',default='2026-12-23T04:14:00+00:00')
    args=parser.parse_args()
    when=datetime.fromisoformat(args.through)
    if when.tzinfo is None:
        parser.error('Specify an offset')
    run(args.output,when)
