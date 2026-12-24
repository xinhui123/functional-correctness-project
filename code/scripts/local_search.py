"""Bounded local search on observed physical designs. Compare frozen choices and feedback.

The acquisition is a regularized Gaussian process on scaled geometric distances.
A batch is selected without replacement with a soft penalty near recent selections.
No benchmark task, basic physics, tracking or scoring parameters can be proposed.
"""
import argparse
from pathlib import Path
import csv
import numpy as np
from scipy.spatial.distance import cdist

from search_extensions import BASE, TRACKING, native, frozen, campaign, prepare_ordered

DEST=BASE/"n7"


def acquire(x,y,pool,n,noise=.3,exploration=.45):
    x,y,pool=np.asarray(x,float),np.asarray(y,float),np.asarray(pool,float)
    if n<1 or len(pool)<n or len(x)<2 or len(x)!=len(y) or not np.all(np.isfinite(y)):
        raise ValueError('Need enough verified outcomes and untested candidates')
    # The prior mean uses development measurements only. No target heights enter selection.
    def kernel(a,b):
        r=cdist(a,b,'euclidean')*np.sqrt(3.)
        return (1.+r)*np.exp(-r)
    k=kernel(x,x)+noise*np.eye(len(x))
    between=kernel(pool,x)
    mean=y.mean()+between@np.linalg.solve(k,y-y.mean())
    sd=np.sqrt(np.maximum(0.,1.-np.einsum('ij,ji->i',between,np.linalg.solve(k,between.T))))*max(.01,y.std())
    scale=max(.01,y.std())
    upper=mean+exploration*sd
    chosen=[]
    for i in range(n):
        j=int(np.argmax(upper))
        chosen.append((j,float(mean[j]),float(sd[j]),float(upper[j])))
        d=cdist(pool,pool[j:j+1]).ravel()
        upper-=.7*scale*np.exp(-d**2/.42)
        upper[j]=-np.inf
    return chosen


def read_observations(groups,prefix,setting):
    rows=[]
    for group,limit in groups:
        run=BASE/group
        plan=campaign.verified(run)
        for e in [e for e in plan['entries'] if 'skip' not in e][:limit]:
            if e['setting']!=setting or e['params'][:len(prefix)]!=prefix:
                continue
            file=run/e['slot']/'receipt.json'
            receipt=native.read(file)
            if receipt['tracking_seed']!=TRACKING or receipt['status']!='scored':
                raise ValueError('Awaiting verified measurements at '+str(file))
            job=receipt['job']
            if (job['scene_proof']['environment']!='barren_expanse' or
                    native.digest(job['csv_path'])!=job['csv_sha256']):
                raise ValueError('Scene or telemetry drift')
            out=campaign.observed(receipt)
            # Only tiny, rigid geometries in this study. A separation of over 6 m between
            # monitored blocks certifies damage. Missing evidence of damage is inconclusive.
            bytime={}
            with Path(job['csv_path']).open(encoding='utf8',newline='') as stream:
                for r in csv.reader(stream):
                    if len(r)==5:
                        bytime.setdefault(r[0],[]).append([float(v) for v in r[2:5]])
            xyz=np.asarray(list(bytime.values()),float)
            spread=float(np.linalg.norm(xyz-xyz[:,:1],axis=2).max())
            drift=float(np.linalg.norm(xyz[-1,:,::2],axis=1).mean())
            rows.append(dict(path=file.relative_to(BASE).as_posix(),hash=native.digest(file),
                design=e['design_key'],geometry=e['geometry'],params=e['params'],
                spread=spread,drift=drift,outcome=out))
    return rows


def lift_features(params):
    return np.array([[(p[4]-175)/1.2,p[5]/.8,p[6]/.085] for p in params],float)


def lift_proposals(observed,base):
    train=[r for r in observed if not r['outcome']['flagged']]
    if len(train)<4:
        raise ValueError('Insufficient local measurements')
    x=lift_features([r['params'] for r in train])
    # Target height with a modest penalty for detached components and lateral displacement.
    y=[(r['outcome']['score']*(.7 if r['spread']>6 else 1.)-.04*r['drift'])
       if r['outcome']['passed'] else 0. for r in train]
    old={tuple(r['params']) for r in observed}
    pool=[base+[h/10,s/10,c/100] for h in range(1710,1791) for s in range(-12,13,2)
          for c in range(-17,18) if tuple(base+[h/10,s/10,c/100]) not in old]
    choices=acquire(x,y,lift_features(pool),16)
    props=[dict(params=pool[i],priority=score,predicted_utility=mu,posterior_sd=sd) for i,mu,sd,score in choices]
    return props,len(pool)


def prepare(level,feedback):
    if level=='hard':
        sources=[('n1/lr',8),('n2/lr',8),('n7/compacth',8),('n7/fineh',8),('n7/height',8)]
        prefix=[2,2,1,1]
    else:
        sources=[('n7/shorter',8)]
        prefix=[2,2,1,-1]
    stem='gp'+level[0]
    if feedback:
        sources.append(('n7/'+stem+'f',4))
    folder=DEST/(stem+('a' if feedback else 'f'))
    folder.mkdir(exist_ok=True,parents=True)
    dataset=read_observations(sources,prefix,'lift_'+level)
    suggestions,volume=lift_proposals(dataset,prefix)
    # The frozen and adaptive continuations can overlap. They are tested separately.
    origin=dict(setting='lift_'+level,prefix=prefix,train=dataset,candidates=volume,feedback=feedback,
                algorithm='Matern 3/2 kernel, mean plus 0.45 sd, Gaussian batch penalty',
                proposals=[p['params'] for p in suggestions])
    frozen(folder/'origin.json',origin)
    frozen(folder/'exclude.json',dict(keys=[r['design'] for r in dataset],geometries=[r['geometry'] for r in dataset]))
    return prepare_ordered(folder,'lift_'+level,suggestions,
                           count=4 if feedback else 8,exclusions=folder/'exclude.json')


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("levels",choices=('medium','hard'),nargs='+')
    cli.add_argument('--feedback',action='store_true')
    args=cli.parse_args()
    for level in args.levels:
        prepare(level,args.feedback)
