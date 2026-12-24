"""Retrospective target ablation on frozen development histories, no new game calls.

Keep exactly the same features, ridge regularizer and pre-n6 trial budget for
both targets. Compare the old unflagged labels to utility including failures.
Both fits omit the initial visibility diagnostics. This is a proposal screen.
"""
from collections import defaultdict
from itertools import combinations
from statistics import mean

from scipy.stats import spearmanr
import numpy as np
import geometry_learning as learn
from search_results import FAST, REPORT, read, csv_text, write
from teacher_screen import choose
from package_study import as_csv
from edit_review import forecasts


def training(task):
    original=defaultdict(list)
    utility=defaultdict(list)
    params={}
    count=0
    plans={}
    for row in as_csv('trials'):
        group=row['group']
        if group.split('/')[0] not in ('n1','n2','n3') or row['setting']!=task+'_hard':
            continue
        if row['status']!='scored' or row['tracking_seed']!='20261222':
            raise ValueError('Missing scores or wrong tracker')
        if group not in plans:
            plans[group]={v['slot']:v for v in read(FAST/group/'plan.json')['entries'] if 'skip' not in v}
        q=plans[group][row['slot']]
        if q['prepared_sha256']!=row['blueprint_sha256']:
            raise ValueError('Export does not match')
        geom=q['geometry']
        if geom in params and params[geom]!=q['params']:
            raise ValueError('Inconsistent geometry')
        params[geom]=q['params']
        count+=1
        if row['flagged']=='False':
            bonus=5*min(2.,float(row['hold_s'])) if task=='support' else 0.
            original[geom].append(float(row['raw'])+bonus)
        utility[geom].append(float(row['eligible'] or 0.))
    if count!=44:
        raise ValueError('Unexpected development budget')
    def grouped(labels):
        return [dict(geometry=g,params=params[g],y=mean(v)) for g,v in sorted(labels.items())]
    return {'unflagged':grouped(original),'utility':grouped(utility)}


def compare(task):
    train=training(task)
    _,rows=forecasts(task)
    if set(q['geometry'] for q in rows) & set(q['geometry'] for q in train['utility']):
        raise ValueError('Seen in previous development rounds')
    pool=[dict(value=q['utility'],geometry=q['geometry'],receipts=q['receipts']) for q in rows]
    params=[q['params'] for q in rows]
    # Recreate the original pre-launch fit with its diagnostic flight labels.
    # This provides a reference. Only the other two models share the 44 starts.
    original=read(FAST/'n6'/(task+'_fit.json'))
    train={'frozen_n6':original['train'],**train}
    models={name:learn.fit(task,sample) for name,sample in train.items()}
    scores={name:learn.predict(task,params,model) for name,model in models.items()}
    if not np.allclose(scores['frozen_n6'],[q['predicted_log'] for q in rows],atol=1e-8,rtol=0):
        raise ValueError('Reconstructed fit differs from saved forecasts')
    summary=[]
    for method,predictions in scores.items():
        target=[q['value'] for q in pool]
        diagnostic_n=4 if task=='lift' and method=='frozen_n6' else 0
        summary.append(dict(task=task,method=method,early_attempts=44+diagnostic_n,extra_diagnostic_labels=diagnostic_n,
                            fit_geometries=len(train[method]),
                            pool_n=len(pool),rank_correlation=float(spearmanr(predictions,target).statistic),
                            **choose(pool,predictions),uniform_two=mean(max(a,b) for a,b in combinations(target,2)),
                            best_available=max(target)))
    return summary


def report():
    results=[r for task in ('lift','support') for r in compare(task)]
    write(REPORT/'label_replay.csv',csv_text(results))
    for r in results:
        print(r['task'],r['method'],r['fit_geometries'],'on',r['pool_n'],'rank',round(r['rank_correlation'],3),
              'best of 2',round(r['two'],2),'random',round(r['uniform_two'],2),'max',round(r['best_available'],2))


if __name__=='__main__':
    report()
