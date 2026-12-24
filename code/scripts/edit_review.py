"""Do the pre-simulation n6 predictions get single-parameter edits right?"""
from collections import Counter, defaultdict
from itertools import combinations
import math
from statistics import mean

from scipy.stats import spearmanr
from package_study import as_csv
from search_results import FAST, REPORT, csv_text, read, write

FIELDS = {
    'lift': 'pairs stride radius ties height shift cant'.split(),
    'support': 'radius height stays pattern width lanes top spacing chord'.split(),
}


def edit(a, b):
    if len(a)!=len(b):
        raise ValueError('Mismatched schemas')
    changed=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    if len(changed)==1:
        return changed[0]
    return None


def forecasts(task):
    saved=read(FAST / 'n6' / (task+'_fit.json'))
    train={r['geometry'] for r in saved['train']}
    plans={}
    data=defaultdict(list)
    for r in as_csv('trials'):
        g=r['group']
        if not g.startswith('n6/'+task[0]):
            continue
        if g not in plans:
            screen=read(FAST/g/'screen.json')
            plans[g]=({tuple(q['params']):q['log_prediction'] for q in screen['choices']},
                      {q['slot']:q for q in read(FAST/g/'plan.json')['entries'] if 'skip' not in q})
        pred,plan=plans[g]
        entry=plan[r['slot']]
        x=tuple(entry['params'])
        if r['status']!='scored' or r['blueprint_sha256']!=entry['prepared_sha256'] or entry['geometry'] in train:
            raise ValueError('Plan mismatch or training overlap at '+r['receipt'])
        if x not in pred or len(x)!=len(FIELDS[task]):
            raise ValueError('Missing forecast '+str(x))
        data[entry['geometry']].append((x, pred[x], r))
    result=[]
    for geom,trials in data.items():
        params,log,_=trials[0]
        if not all(x==params and math.isclose(log,p,abs_tol=1.e-8) for x,p,r in trials):
            raise ValueError('Inconsistent frozen prediction')
        result.append(dict(task=task,geometry=geom,params=params,predicted_log=log,
                           trials=len(trials),eligible=sum(bool(r['eligible']) for _,_,r in trials),
                           utility=mean(float(r['eligible'] or 0.) for _,_,r in trials),
                           raw=mean(float(r['raw']) for _,_,r in trials),
                           receipts='|'.join(r['receipt'] for _,_,r in trials)))
    return saved['cv']['spearman'],result


def evaluate():
    pairs=[]
    forecast_rows=[]
    for task,fields in FIELDS.items():
        prior,rows=forecasts(task)
        forecast_rows.extend(rows)
        for a,b in combinations(rows,2):
            idx=edit(a['params'],b['params'])
            if idx is None:
                continue
            if a['params'][idx]>b['params'][idx]:
                a,b=b,a
            change=b['utility']-a['utility']
            prediction=b['predicted_log']-a['predicted_log']
            verdict=('equal utility' if abs(change)<1e-8 else 'no preference' if abs(prediction)<1e-8
                     else 'correct' if change*prediction>0 else 'incorrect')
            pairs.append(dict(task=task,parameter=fields[idx],before=a['params'],after=b['params'],
                              predicted_log_change=prediction,actual_utility_change=change,verdict=verdict,
                              before_receipts=a['receipts'],after_receipts=b['receipts']))
        rho=lambda metric:float(spearmanr([r['predicted_log'] for r in rows],[r[metric] for r in rows]).statistic)
        print(task,len(rows),'geometries',sum(r['trials'] for r in rows),'launches','train CV',round(prior,3),
              'selected raw',round(rho('raw'),3),'selected utility',round(rho('utility'),3),
              Counter(q['verdict'] for q in pairs if q['task']==task))
    write(REPORT/'forecast_check.csv',csv_text(forecast_rows))
    write(REPORT/'single_edits.csv',csv_text(pairs))


if __name__=='__main__':
    evaluate()
