"""A paired development study of frozen rankers, trained only on previous native observations.

Separate selection from evaluation. A proxy never changes a physics outcome. Use a
paired original/expanded candidate grid and exclude previously measured geometries.
"""
import argparse
import math
from collections import defaultdict
from statistics import mean
import numpy as np
from scipy.stats import spearmanr

import mechanism_search as grid
from search_extensions import (BASE, STUDY, TRACKING, ARCHIVE, PROPOSALS, native, campaign, frozen,
                               lift_priority, bridge_priority, diverse)

# Keep the archived n6 comparison and its selection order immutable.
DEST=BASE/'n6_matched'


def features(task, params):
    p=np.asarray(params,dtype=float)
    if p.ndim==1:
        p=p[None,:]
    if task=='lift':
        pairs,stride,radius,ties,h,s,c=p.T
        lever=stride*(pairs-1)*.5
        angle=np.radians(c)
        offset=(s-75*np.sin(angle))/30
        separation=(h-100-75*np.cos(angle))/30
        mass=.5+1.2*radius+5*pairs+.5*ties
        heat=np.exp(-offset**2-separation**2)
        force=2*pairs*(1.6+12.16*heat)*np.cos(angle)
        roll=lever*abs(np.sin(angle))
        values=[pairs,radius/(1+ties),stride,lever,heat,abs(offset),abs(separation),
                np.sign(c),abs(c),c!=0,roll,force/mass,force/mass*(1-np.exp(-roll/.12)),
                1/(1+roll),ties==2,pairs%2]
    else:
        radius,h,n,pattern,w,lanes,top,spacing,chord=p.T
        rows=np.minimum(2*lanes,2*w+1)
        count=(2*w+1)*(2*radius+1)+rows*(h+2*n+chord)+1+2*np.floor(radius/spacing)
        # Central supports transfer load differently from the visually similar outer posts.
        values=[radius,h,n,pattern,w,lanes,top,spacing,chord,rows,count,lanes>w,
                lanes>=w, (1-top)*h,top*h,rows*n*h/np.hypot(10,h),
                (1-top)*np.minimum(3,lanes),np.maximum(h-4,0)**2]
    return np.column_stack(values)


def read_training(task):
    data=defaultdict(list)
    seen=native.read(STUDY/'exclude.json')
    # Visibility probes are excluded from training. Their geometry is still
    # blocked by n1/exclude.json, independent of their scores.
    inputs=[n+'/'+task[0]+a for n,arms in [('n1','ur'),('n2','urv'),('n3','ab')] for a in arms]
    omitted=defaultdict(int)
    for name in inputs:
        root=BASE/name
        for row in campaign.verified(root)['entries']:
            if 'skip' in row or row['setting']!=task+'_hard':
                continue
            receipt=native.read(root/row['slot']/'receipt.json')
            if receipt.get('tracking_seed')!=TRACKING:
                raise ValueError('Unexpected tracking seed at '+name+'/'+row['slot'])
            if receipt['status'] not in ('scored','unscored'):
                raise ValueError('Unfinished source '+name)
            seen['keys'].append(row['design_key'])
            seen['geometries'].append(row['geometry'])
            outcome=campaign.observed(receipt)
            if outcome is None or outcome['flagged']:
                omitted['flagged' if outcome else 'missing']+=1
                continue
            job=receipt['job']
            expected='barren_expanse' if task=='lift' else 'support_hard'
            if (job['scene_proof']['environment']!=expected or native.digest(job['csv_path'])!=job['csv_sha256']
                or job['analysis']['category']!=task or job['analysis']['level']!='hard'):
                raise ValueError("Mislabelled source")
            hold=job['analysis'].get('hold_time_above_threshold',0.)
            # A continuous auxiliary term breaks ties among collapsed bridges.
            label=outcome['score'] if task=='lift' else outcome['score']+5*min(2.,hold)
            data[row['geometry']].append(dict(source=name+'/'+row['slot'],params=row['params'],
                                              outcome=outcome,hold=hold,y=label))
    train=[dict(geometry=g,params=rows[0]['params'],y=mean(r['y'] for r in rows),observations=rows)
           for g,rows in data.items()]
    if len(train)<6 or len({r['y'] for r in train})<3:
        raise ValueError('Too little trustworthy variation to train a development model')
    return train,{k:sorted(set(v)) for k,v in seen.items()},dict(omitted)


def fit(task,train):
    x=features(task,[r['params'] for r in train])
    y=np.log1p([max(0.,r['y']) for r in train])
    center=x.mean(0)
    scale=x.std(0)
    scale[scale<1e-6]=1.
    z=(x-center)/scale
    w=np.linalg.solve(z.T@z+8*np.eye(z.shape[1]),z.T@(y-y.mean()))
    return dict(center=center.tolist(),scale=scale.tolist(),coef=w.tolist(),intercept=float(y.mean()))


def predict(task,params,model):
    x=features(task,params)
    z=np.clip((x-model['center'])/model['scale'],-2.5,2.5)
    return np.einsum('ij,j->i',z,model['coef'])+model['intercept']


def cv(task,rows):
    # Leave one layout family out. Predictions on relatives cannot certify transfer.
    groups=defaultdict(list)
    for r in rows:
        p=r['params']
        group=p[0] if task=='lift' else (p[3],p[6])
        groups[group].append(r)
    records=[]
    for g,held in groups.items():
        train=[r for other in groups if other!=g for r in groups[other]]
        if len(train)<4:
            continue
        preds=predict(task,[r['params'] for r in held],fit(task,train))
        for r,pred in zip(held,preds):
            records.append(dict(geometry=r['geometry'],held_group=str(g),predicted_log=float(pred),target=r['y']))
    pred=[r['predicted_log'] for r in records]
    actual=[r['target'] for r in records]
    rho=float(spearmanr(actual,pred).statistic) if len(set(actual))>1 and len(set(pred))>1 else None
    return dict(layouts=len(groups),n=len(records),spearman=rho,records=records)


def grid_batches(task,expanded):
    if task=='lift':
        for prefix,cols,_ in grid.lift_grid('hard',expanded=expanded):
            yield np.column_stack([*[np.full(len(cols[0]),v) for v in prefix],*cols]),lift_priority(prefix,cols,'hard')
        return
    params=[]
    for p,_ in grid.support_grid('hard',expanded=expanded):
        params.append(p)
        if len(params)==8192:
            yield np.array(params),np.array([bridge_priority(p,'hard') for p in params])
            params=[]
    if params:
        yield np.array(params),np.array([bridge_priority(p,'hard') for p in params])


def rank(task,expanded,model,blocked):
    by_arm={'a':{},'b':{}}
    total=0
    used=0
    for p,prior in grid_batches(task,expanded):
        total+=len(p)
        if task=='lift':
            prefix=p[0,:4].tolist()
            allowed=np.ones(len(p),dtype=bool)
            for q in blocked:
                if q[:4]==prefix:
                    allowed &= ~np.all(p[:,4:]==q[4:],axis=1)
            p,prior=p[allowed],prior[allowed]
        else:
            seen=set(map(tuple,blocked))
            allowed=[tuple(row) not in seen for row in p]
            p,prior=p[allowed],prior[allowed]
        if not len(p):
            continue
        used+=len(p)
        prediction=predict(task,p,model)
        combined=prior*np.exp(.35*np.clip(prediction-model['intercept'],-2.,2.))
        for arm,priority in [('a',prior),('b',combined)]:
            best=by_arm[arm]
            if task=='lift':
                i=int(np.argmax(priority))
                best[tuple(p[i,:4])]=(float(priority[i]),tuple(p[i].tolist()))
            else:
                for row,q in zip(p.tolist(),priority):
                    key=(row[3],row[4],row[6])
                    if key not in best or q>best[key][0]:
                        best[key]=float(q),tuple(row)
    key=(lambda p:p[0]) if task=='lift' else (lambda p:(p[3],p[6]))
    return {arm:diverse(pool.values(),key) for arm,pool in by_arm.items()},total,used


def prepare(task):
    DEST.mkdir(exist_ok=True)
    train,seen,omitted=read_training(task)
    blocked=[r['params'] for r in train]
    # Exclude every previously proposed parameter tuple including missing and flagged sources.
    for header in sorted(BASE.glob("n[12367]/*/plan.json")):
        for row in native.read(header)['entries']:
            if row['setting']==task+'_hard':
                if 'params' in row and len(row['params'])==(7 if task=='lift' else 9):
                    blocked.append(row['params'])
                if 'geometry' in row:
                    seen['geometries'].append(row['geometry'])
                if 'design_key' in row:
                    seen['keys'].append(row['design_key'])
    seen={k:sorted(set(v)) for k,v in seen.items()}
    model=fit(task,train)
    exclude=DEST/(task+'_exclude.json')
    frozen(exclude,seen)
    frozen(DEST/(task+'_fit.json'),dict(train=train,model=model,cv=cv(task,train),omitted=omitted,
            code=native.digest(__file__),tracker=TRACKING,purpose="development only",
            order="a fixed mechanical, b same prior times a regularized learned correction before pruning"))
    for expanded in (False,True):
        arms,total,eligible=rank(task,expanded,model,blocked)
        for arm,choices in arms.items():
            folder=DEST/(task[0]+str(int(expanded))+arm)
            folder.mkdir(exist_ok=True)
            prediction=predict(task,[p['params'] for p in choices],model)
            frozen(folder/'screen.json',dict(expanded=expanded,arm=arm,proposed=total,after_exact_blocks=eligible,
                    choices=[dict(c,log_prediction=float(v)) for c,v in zip(choices,prediction)]))
            if not (folder/'plan.json').exists():
                campaign.plan(folder,[task+'_hard'],8,TRACKING,'ranked',ARCHIVE,
                              proposal_seed=PROPOSALS,exclusions=exclude,expanded=expanded,proposals=choices)
            result=campaign.verified(folder)
            if (result['request']['proposals_sha256']!=campaign.digest(choices) or
                    result['request'].get('expanded',False)!=expanded or
                    sum('skip' not in r for r in result['entries'])!=8):
                raise ValueError('Plan diverged: '+str(folder))
            print("READY",folder,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task",choices=("lift","support"))
    args=cli.parse_args()
    prepare(args.task)
