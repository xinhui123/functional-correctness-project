"""Retrospective student comparison on already measured development pools.

Use the same eight attempts to fit each model. The target is eligible utility,
so a failed or flagged attempt contributes zero utility, never its raw score.
Do not impute a physics outcome for unmeasured proposals. Students have the
same features and fit. This is a replay, not independent qualification.
"""
from collections import defaultdict
from itertools import combinations
from statistics import mean
import numpy as np

import geometry_learning as learn
from search_results import REPORT,FAST,read,write,csv_text
from search_extensions import lift_priority,bridge_priority,campaign,native,TRACKING


def load(task,arm):
    root=FAST/arm
    entries=[]
    for row in campaign.verified(root)['entries']:
        if row.get('skip'):
            continue
        path=root/row['slot']/'receipt.json'
        rec=read(path)
        if rec['status']!='scored' or row['setting']!=task+'_hard' or rec['tracking_seed']!=TRACKING:
            raise ValueError('Missing or mismatched student input '+str(path))
        job=rec['job']
        if (native.digest(job['csv_path'])!=job['csv_sha256'] or
            job['scene_proof']['environment']!=('barren_expanse' if task=='lift' else 'support_hard')):
            raise ValueError('Invalid development outcome')
        result=campaign.observed(rec)
        entries.append(dict(geometry=row['geometry'],params=row['params'],source=arm+'/'+row['slot'],
                            y=result['score'] if result['eligible'] else 0.,eligible=bool(result['eligible'])))
    if len(entries)!=8 or len({e['geometry'] for e in entries})!=8:
        raise ValueError('Expected eight distinct measured inputs per arm '+arm)
    return entries


def combine(trials,blocked):
    by_geom=defaultdict(list)
    for t in trials:
        if t['geometry'] in blocked:
            raise ValueError('Training/test geometry overlap')
        by_geom[t['geometry']].append(t)
    return [dict(geometry=k,params=g[0]['params'],value=mean(r['y'] for r in g),
                 receipts='|'.join(v['source'] for v in g)) for k,g in sorted(by_geom.items())]


def choose(pool,scores):
    # Integrate over all tied choices. Constant fits have exactly uniform performance.
    if len(scores)!=len(pool) or len(pool)<2 or not np.isfinite(scores).all():
        raise ValueError('Invalid predictions')
    keys=sorted(range(len(pool)),key=lambda i:(-scores[i],pool[i]['geometry']))
    tied=[i for i in keys if scores[i]==scores[keys[0]]]
    if len(tied)>1:
        pairs=combinations(tied,2)
        runner=tied
    else:
        runner=[i for i in keys[1:] if scores[i]==scores[keys[1]]]
        pairs=[(tied[0],k) for k in runner]
    one=mean(pool[k]['value'] for k in tied)
    two=mean(max(pool[a]['value'],pool[b]['value']) for a,b in pairs)
    ids=lambda items:';'.join(pool[i]['receipts'] for i in items)
    return dict(one=one,two=two,first_ties=len(tied),first=ids(tied),second=ids(runner))


def compare(task,grid):
    t=task[0]
    seed='n'+str(grid+1)+'/'+t
    train={name:load(task,seed+suffix) for name,suffix in [('uniform','u'),('ranked','r')]}
    test='n6/'+t+str(grid)
    trials=load(task,test+'a')+load(task,test+'b')
    blocked={e['geometry'] for group in train.values() for e in group}
    pool=combine(trials,blocked)
    params=[q['params'] for q in pool]
    scores={name:learn.predict(task,params,learn.fit(task,rows)) for name,rows in train.items()}
    scores['mechanical']=[float(lift_priority(p[:4],np.asarray(p[4:]),'hard')) if task=='lift'
                           else bridge_priority(p,'hard') for p in params]
    records=[]
    for method,prediction in scores.items():
        selected=choose(pool,prediction)
        records.append(dict(task=task,grid=grid,method=method,train_n=len(train.get(method,[])),
                            train_eligible=sum(v['eligible'] for v in train.get(method,[])),pool_n=len(pool),
                            **selected,
                            expected_one_uniform=mean(r['value'] for r in pool),
                            expected_two_uniform=mean(max(a['value'],b['value']) for a,b in combinations(pool,2)),
                            max_available=max(r['value'] for r in pool)))
    return records


def report():
    rows=[r for task in ['lift','support'] for grid in [0,1] for r in compare(task,grid)]
    write(REPORT/'teacher_screen.csv',csv_text(rows))
    for r in rows:
        print(r['task'],r['grid'],r['method'],r['pool_n'],round(r['one'],1),round(r['two'],1),
              'pool max',round(r['max_available'],1))


if __name__=='__main__':
    report()
