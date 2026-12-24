"""Bounded, two-step application of the learning rule to its own updates."""
import math
from collections import defaultdict
import numpy as np
from .common import CFG, digest, seed
from .learn import BASE, fit, predict, history_safe, train, scores, order, value

OPTIONS=dict(penalty=(1.,8.,36.),focus=(0.,1.,3.),explore=(0.,.3,.9),mix=(0.,.5,1.))


def neighbors(policy):
    return [dict(policy,**{k:z}) for k,menu in OPTIONS.items() for z in menu if policy[k]!=z]


def utility(actor,trainset,query):
    model=train(trainset,actor)
    out=[]
    for g in query:
        y=scores(model,g['p'],g['kids'],g['key'])['D']
        idx=order(y,g['key'],g['kids'])[0]
        out.append(dict(key=g['key'],pick=idx,y=value(g['kids'][idx]),family=g['kind']))
    return out


def propose(actor,history,round_no):
    # Folds withhold entire templates. No E1/E2 outcomes are readable here.
    groups=history_safe(history)
    menu=neighbors(actor)
    folds=defaultdict(list)
    for row in groups:
        folds[seed(row['template'],'fold')%4].append(row)
    probes=[]
    for i in ((0,1) if round_no==1 else (2,3)):
        query=folds[i]
        training=[row for k,v in folds.items() if k!=i for row in v]
        if not query or len(training)<4:
            continue
        baseline=utility(actor,training,query)
        for j,option in enumerate(menu):
            outcomes=utility(option,training,query)
            for before,after in zip(baseline,outcomes):
                probes.append(dict(index=j,fold=i,key=before['key'],gain=after['y']-before['y'],
                                   different=before['pick']!=after['pick']))
    if not probes:
        return actor,actor,actor,dict(round=round_no,reason='insufficient development evidence',probes=[])
    # Same grouped ridge, weighting and uncertainty machinery as the builder.
    # X has edit parameters only. Measured gains are labels, never features.
    x=[[math.log(m['penalty']),m['focus'],m['explore'],m['mix']] for m in menu]
    def choose(rule):
        model=fit([x[p['index']] for p in probes],[p['gain'] for p in probes],
                  [p['key'] for p in probes],rule,'updater-'+str(round_no))
        mean,spread=predict(model,x)
        s=mean+rule['explore']*spread
        top=np.flatnonzero(np.isclose(s,s.max(),atol=1e-10,rtol=0)).tolist()
        chosen=min(top,key=lambda j:seed('proposal',round_no,menu[j]))
        return chosen,dict(mean=mean.tolist(),spread=spread.tolist(),top=top,fit=model)
    j,meta=choose(actor)
    k,control=choose(BASE)  # Disable first edit for nomination only.
    simple=[float(np.mean([p['gain'] for p in probes if p['index']==idx])) for idx in range(len(menu))]
    h=min(range(len(menu)),key=lambda idx:(-simple[idx],seed('grid',round_no,menu[idx])))
    return menu[j],menu[k],menu[h],dict(round=round_no,parent=actor,menu=menu,probes=probes,
            selected=j,disabled=k,tuning=h,changed=j!=k,meta=meta,control=control,ordinary=simple)


def generations(history,stage):
    policies={'U0':BASE}
    lineage=[]
    if stage in ('E1','E2','audit'):
        u1,_,grid,trace=propose(BASE,history,1)
        policies.update(U1=u1,tuning1=grid)
        lineage.append(trace)
        if stage!='E1':
            u2,off,grid,trace=propose(u1,history,2)
            policies.update(U2=u2,disabled=off,tuning2=grid)
            lineage.append(trace)
    return policies,lineage


def comparison(groups,challenger,base):
    gains=defaultdict(list)
    changed=0
    unknown=0
    progress=[]
    for g in groups:
        p=g['picks']
        if challenger not in p or base not in p:
            continue
        i,j=p[challenger],p[base]
        by={str(c['idx']):c for c in g['kids']}
        a,b=by.get(str(i)),by.get(str(j))
        changed+=int(i!=j)
        if i==j:
            lo=hi=0
        else:
            lo=(int(a['win']) if a else 0)-(int(b['win']) if b else 1)
            hi=(int(a['win']) if a else 1)-(int(b['win']) if b else 0)
        if a and b:
            progress.append(a['progress']-b['progress'])
        unknown+=int(lo!=hi)
        gains[g['kind']].append([lo,hi,len(by)==3])
    d={k:dict(n=len(v),complete=sum(t[2] for t in v),low=sum(t[0] for t in v),high=sum(t[1] for t in v))
       for k,v in gains.items()}
    return dict(base=base,changed=changed,unresolved=unknown,by_kind=d,
                mean_progress_gain=sum(progress)/len(progress) if progress else None,
                passes=bool(changed and sum(q['complete']>=2 for q in d.values())>=2
                    and min(q['low'] for q in d.values())>=0 and sum(q['low'] for q in d.values())>0))


def qualify(stage,records,lineage,previous=False):
    challenger='U1' if stage=='E1' else 'U2'
    bases=['U0','tuning1'] if stage=='E1' else ['U0','U1','disabled','tuning2']
    results=[comparison(records,challenger,b) for b in bases]
    traces=all(len(t.get('meta',{}).get('top',[]))==1 for t in lineage)
    exercised=bool(stage=='E1' or (lineage and lineage[-1].get('changed')))
    accepted=bool(lineage and traces and exercised and (stage=='E1' or previous)
                  and all(t['passes'] for t in results))
    return dict(stage=stage,accepted=accepted,proposed=challenger,exercised=exercised,
                unique_proposals=traces,comparisons=results)
