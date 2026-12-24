"""A–D. Pure local prediction from matched developmental observations only."""
from collections import Counter
import math
import numpy as np
from .common import CFG, check, digest, seed

BASE = dict(penalty=8.,focus=0.,explore=.3,mix=.5)
EPS=1.e-8


def value(r):
    return 1. if r['win'] else .85*r['progress']


def history_safe(rows):
    check(all(r['wave'] in ('A','B','C','D') for r in rows),'Held-out outcomes in training')
    return [r for r in rows if r['p'] and len(r['kids'])==3]


def feature_length():
    return 32


def vec(row):
    return row['x']


def operation(row):
    return [float(i==row['action']) for i in range(10)]


def repair_vector(parent,candidate,trace):
    dif=np.subtract(vec(candidate),vec(parent)).tolist()
    op=operation(candidate)
    return [*vec(parent),*dif,*op,*trace,*np.outer(op,trace).ravel().tolist()]


def fit(x,y,groups,policy,tag):
    """Same weighted, grouped bootstrap ridge routine for edits and meta-edits."""
    a=np.asarray(x,float)
    y=np.asarray(y,float)
    center=a.mean(axis=0)
    scale=a.std(axis=0)
    scale[scale<1.e-6]=1.
    a=np.clip((a-center)/scale,-5.,5.)
    unique,inv=np.unique(groups,return_inverse=True)
    rng=np.random.default_rng(seed(CFG['model_seed'],tag))
    prior=1+policy['focus']*np.abs(y-y.mean())*4
    coefs=[]
    for _ in range(CFG['model']['bootstrap_members']):
        draws=rng.integers(len(unique),size=len(unique))
        weights=np.bincount(draws,minlength=len(unique))[inv]*prior
        shift=np.average(y,weights=weights)
        q=a.T*weights
        beta=np.linalg.solve(q@a+policy['penalty']*np.eye(a.shape[1]),q@(y-shift))
        coefs.append([float(shift),*beta.tolist()])
    return dict(center=center.tolist(),scale=scale.tolist(),members=coefs)


def predict(model,x):
    matrix=np.asarray(model['members'])
    z=np.clip((np.array(x)-model['center'])/model['scale'],-5.,5.)
    pred=matrix[:,1:]@z.T+matrix[:,0,None]
    return pred.mean(0),pred.std(0)


def arm_vector(c,trace):
    return np.array([*operation(c),*trace,*np.outer(operation(c),trace).ravel(),c['prior']],float)


def train(rows,policy=BASE):
    h=history_safe(rows)
    minimum=CFG['model']
    refs=[r['key'] for r in h]
    trained=dict(policy=policy,groups=refs,supported=False)
    if (len(h)<minimum['minimum_complete_training_groups'] or
        len({r['template'] for r in h})<minimum['minimum_distinct_parent_families']):
        return trained
    bx,by,bg,rx,ry,rg,dx=[],[],[],[],[],[],[]
    for g in h:
        p=g['p']
        for c in [p]+g['kids']:
            bx.append(vec(c))
            by.append(value(c))
            bg.append(g['key'])
        for c in g['kids']:
            rx.append(repair_vector(p,c,p['trace']))
            ry.append(value(c)-value(p))
            rg.append(g['key'])
            dx.append(arm_vector(c,p['trace']))
    if np.ptp(by)<EPS:
        return trained
    b=fit(bx,by,bg,policy,'b')
    c=fit(rx,ry,rg,policy,'c')
    matrix=np.array(dx)
    inv=np.linalg.inv(np.eye(matrix.shape[1])*policy['penalty']+matrix.T@matrix)
    theta=inv@matrix.T@np.array(ry)
    trained.update(supported=True,b=b,c=c,precision=inv.tolist(),theta=theta.tolist(),
                   trace_bank=[g['p']['trace'] for g in h],training_digest=digest(h))
    return trained


def scores(trained,p,children,key):
    a=np.array([item['prior'] for item in children])
    if not trained['supported']:
        return dict(A=a,B=a,C=a,D=a,permuted=a,uncertainty=np.zeros_like(a))
    recipe=trained['policy']
    mu,sd=predict(trained['b'],[vec(c) for c in children])
    trace=p['trace']
    repair,rs=predict(trained['c'],[repair_vector(p,c,trace) for c in children])
    same=[t for t in trained['trace_bank'] if t!=trace]
    alt=same[seed(key,'shuffle')%len(same)] if same else [0.]*len(trace)
    perm,_=predict(trained['c'],[repair_vector(p,c,alt) for c in children])
    x=np.array([arm_vector(c,trace) for c in children])
    optimistic=x@trained['theta']+recipe['explore']*np.sqrt(np.maximum(0.,np.sum((x@trained['precision'])*x,axis=1)))
    d=recipe['mix']*repair+(1-recipe['mix'])*optimistic+recipe['explore']*rs
    return dict(A=a,B=mu,C=repair,D=d,permuted=perm,uncertainty=sd)


def order(arr,key,items):
    return sorted(range(len(items)),key=lambda j:(-round(float(arr[j]),10),
                  seed(CFG['assignment_seed'],key,items[j]['geometry'])))


def decisions(models, parent, options, key, wave, ordinal):
    # Candidates carry no outcome values or trace data.
    check(all(set(c)=={'action','prior','x','geometry'} and len(c['x'])==feature_length()
              for c in options),'Unexpected query fields')
    check(len(options)>0,'No edits')
    z=scores(models['U0'],parent,options,key)
    for label,model in sorted(models.items()):
        z[label]=scores(model,parent,options,key)['D'] if label!='U0' else z['D']
    z['uniform']=np.zeros(len(options))
    ranking={label:order(arr,key,options) for label,arr in z.items() if label!='uncertainty'}
    if wave in ('A','B','C','D'):
        available=set(range(len(options)))
        choices=[]
        for slot in range(min(3,len(options))):
            explore=(ordinal*3+slot)%4==0
            arm='uniform' if explore else wave
            pick=next(j for j in ranking[arm] if j in available)
            choices.append(dict(index=pick,via=arm,probability=1/len(available) if explore else 1.))
            available.remove(pick)
    else:
        # Qualification and audit slates are independent of all ranks.
        choices=[dict(index=j,via='fixed',probability=1.) for j in range(min(3,len(options)))]
    ids={item['index'] for item in choices}
    picks={k:next(j for j in indices if j in ids) for k,indices in ranking.items()}
    ties={k:sum(abs(float(z[k][i]-z[k][best]))<EPS for i in ids) for k,best in picks.items()}
    schedule=sorted(ids,key=lambda j:seed(CFG['assignment_seed'],key,'physical',j))
    return dict(picks=picks,choices=choices,order=schedule,ties=ties,
                supported=models['U0']['supported'],scores={k:np.round(v,10).tolist() for k,v in z.items()})
