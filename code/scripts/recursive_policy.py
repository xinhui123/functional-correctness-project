"""Bounded self-application for physical search. No scorer, file or game access.

For an action (builder or updater), evidence is a table of measured outcomes
on acquisition challenges. The SAME executable graph ranks both kinds of
action. Each child rewrites exactly one operator. Only offline held-out
probes can qualify a proposal. Experimental descendants may be run in shadow.
"""
from copy import deepcopy
import math
import numpy as np
from scipy.stats import rankdata
import rsi_improver as graph


OPS = {
    "merit": ("balanced", "goal", "immediate", "best_two", "quality", "early_goal"),
    "focus": ("uniform", "contrast", "rescale", "vote", "hard", "regret"),
    "reduce": ("mean", "guard", "median", "optimistic", "worst", "trim"),
}
MODELS = ('mechanical','reuse','nearest3','ridge','ridge_goal','ridge_quality',
          'ridge_strong','kernel','kernel_goal','quadratic','prior_ridge','diverse')
COLUMNS = ('success1','quality1','success2','quality2')


def init():
    return {'schema':1,'output':'nominate','nodes':{
        'merit':{'op':'balanced','input':'cases'},
        'focus':{'op':'uniform','input':'merit'},
        'reduce':{'op':'mean','input':'focus'},
        'nominate':{'op':'take','input':'reduce','limit':1}}}


def transform(cases,op):
    """Each case represents one action. Columns of a merit matrix are probes."""
    if not cases:
        raise ValueError('No probes supplied')
    if op in OPS['merit']:
        a=np.array([c['scores'] for c in cases],float)
        if a.ndim!=3 or a.shape[-1]!=4 or a.shape[1]<2 or not np.isfinite(a).all() or np.any((a<0)|(a>1)):
            raise ValueError('Invalid or incomplete probe evidence')
        w={'balanced':(.30,.20,.30,.20),'goal':(.4,0,.6,0),'immediate':(.65,.35,0,0),
           'best_two':(0,0,.65,.35),'quality':(0,.35,0,.65),'early_goal':(.7,0,.3,0)}[op]
        u=a@w
    else:
        u=np.asarray([c['value'] for c in cases],float)
        if op in OPS['focus']:
            span=np.ptp(u,axis=0)
            if op=='contrast':
                u=u*(span+.05)
            elif op=='rescale':
                u=(u-u.min(0))/(span+.05)
            elif op=='vote':
                u=(rankdata(u,axis=0,method='average')-1)/max(1,len(u)-1)
            elif op=='hard':
                u=u*(1.05-u.mean(0))
            elif op=='regret':
                u=-np.square(u.max(0)-u)
        elif op in OPS['reduce']:
            if op=='mean':
                y=u.mean(1)
            elif op=='median':
                y=np.median(u,axis=1)
            elif op=='guard':
                y=u.mean(1)-.45*u.std(1)
            elif op=='optimistic':
                y=u.mean(1)+.45*u.std(1)
            elif op=='worst':
                y=u.min(1)
            elif op=='trim':
                ordered=np.sort(u,axis=1)
                y=(ordered[:,1:-1] if u.shape[1]>2 else u).mean(1)
            return sorted([dict(c,merit=round(float(s),12)) for c,s in zip(cases,y)],
                          key=lambda c:(-c['merit'],c['order']))
        else:
            raise ValueError('Unknown bounded operation')
    return [dict(c,value=v.tolist()) for c,v in zip(cases,u)]


def _register():
    # Extend only the in-process interpreter. Retain its cycle and argument checks.
    for family in OPS.values():
        for op in family:
            if op in graph.OPERATIONS:
                raise ValueError('Operation collision')
            graph.OPERATIONS[op]=lambda cases,k=op:transform(cases,k)


_register()


def validate(actor):
    if graph.execution_order(actor)!=['merit','focus','reduce','nominate']:
        raise ValueError('Invalid policy shape')
    if actor['nodes']['nominate']!=init()['nodes']['nominate']:
        raise ValueError('Nomination limit is immutable')
    for node,allowed in OPS.items():
        if actor['nodes'][node]['op'] not in allowed:
            raise ValueError('Invalid rewrite in '+node)


def signature(actor):
    validate(actor)
    return '/'.join(actor['nodes'][n]['op'] for n in OPS)


def rank(actor, cases):
    validate(actor)
    ordered=cases
    for node in OPS:
        ordered=transform(ordered,actor['nodes'][node]['op'])
    return [[r['id'],r['merit']] for r in ordered]


def as_cases(table):
    return [dict(id=k,order=i,scores=v) for i,(k,v) in enumerate(table.items())]


def select(actor, table, kind='builder'):
    validate(actor)
    cases=as_cases(table)
    selected,log=graph.propose(actor,{'kind':kind},cases,lambda _target,rows: rows[0]['id'])
    log.update(operations=signature(actor),ranking=rank(actor,cases),evidence=graph.digest(cases))
    return selected,log


def edits(parent):
    validate(parent)
    for node,options in OPS.items():
        for op in options:
            if op==parent['nodes'][node]['op']:
                continue
            successor=deepcopy(parent)
            successor['nodes'][node]['op']=op
            validate(successor)
            yield node+'='+op,successor


def propose_edit(parent,table,qualify):
    """The current executable chooses its replacement from the measured probe table."""
    menu=dict(edits(parent))
    if list(menu)!=list(table):
        raise ValueError('Every legal edit must have evidence in canonical order')
    cases=as_cases(table)
    def emit(target,shortlist):
        key=shortlist[0]['id']
        node=key.split('=')[0]
        return dict(base_sha256=target['base_sha256'],put_nodes={node:menu[key]['nodes'][node]})
    provisional,log=graph.self_edit(parent,cases,emit,qualify)
    chosen=log['selected_cases'][0]
    candidate=menu[chosen]
    if log['candidate_sha256']!=graph.digest(candidate):
        raise ValueError('The child differs from the proposed program')
    log.update(operations=signature(parent),ranking=rank(parent,cases),evidence=graph.digest(cases),
               child=signature(candidate),retained=graph.digest(provisional))
    return candidate,log


def ablate(parent,child,candidate_table):
    """Disable only the introduced branch. Hold target, proposals and evidence fixed."""
    changed=[n for n in OPS if parent['nodes'][n]!=child['nodes'][n]]
    if len(changed)!=1:
        raise ValueError('Expected exactly one exercised edit')
    replay=deepcopy(child)
    replay['nodes'][changed[0]]=deepcopy(parent['nodes'][changed[0]])
    key,log=select(replay,candidate_table,'policy')
    log.update(disabled=changed[0],target_sha256=graph.digest(child),
               candidate_sha256=graph.digest(dict(edits(child))[key]))
    return key,log


def features(family,p,level,parts):
    """Numeric descriptors of construction, computed without simulator outputs."""
    if family=='lift':
        n,d,r,t,h,z,c=p
        a=math.radians(c)
        gap=h/100.
        off=z/100.-.75*math.sin(a)
        dy=gap-1-.75*math.cos(a)
        efficiency=math.exp(-(off**2+dy**2)/.09)
        motors=4 if not n else 2*n
        lever=max(0,d*(n-1))/2
        power=motors*(1.6+12.16*efficiency)*math.cos(a)
        flex=r/(1+abs(t))
        prior=power/max(parts,1)/(1+.025*flex**2)
        return [parts,n,d,r,t,h,z,c,abs(c),abs(dy),abs(off),efficiency,motors/parts,
                float(not n),lever*math.sin(a),flex,level=='hard',prior],prior
    if family=='delivery':
        a,b,w,axles,mount,nose,lead,trail=p
        count=2*(axles*w+lead+trail)
        prior=-(.12*(w-5)**2+.15*abs(axles-3)+.14*(mount!=16)+.12*(nose!=16)
                +.08*abs(a-b)+.08*abs(lead-trail))
        return [parts,a,b,a-b,a+b,w,axles,mount==16,mount==0,nose==16,nose<0,nose==27,
                lead,trail,abs(lead-trail),count/parts,w/(a+b),int(level),prior],prior
    if family=='support':
        r,h,n,pattern,w,lanes,top,step,chord=p
        prior=lanes*n*min(h,5)/max(1,parts*(1+step*.15))
        return [parts,*p,lanes-w,n*h/parts,prior],prior
    if family=='transport':
        a,b,ax,stop,angle,drive,*tail=p
        back,reverse,steer=tail if len(tail)==3 else (0,tail[0],0)
        prior=-abs(angle-45)-abs(drive-143)*.05
        return [parts,a,b,ax,stop,angle,drive,back,reverse,steer,len(tail),
                level=='hard',level=='medium',abs(steer),prior],prior
    if family=='movement':
        k,l,n,m,a,b,w,v,mid,top,track=(list(p)+[0])[:11]
        prior=-abs(w+v-11)-abs(n*a-m*b)
        return [parts,k,l,n,m,a,b,w,v,mid,top,track,abs(w-v),n*a+m*b,int(level),prior],prior
    raise ValueError(family)


def descriptor(row):
    x,prior=features(row['family'],row['params'],row['level'],row['parts'])
    return np.array(x,float),prior


def encoded(rows):
    x,p=zip(*(descriptor(row) for row in rows))
    return np.stack(x),np.array(p,float)


def merit(train):
    return np.asarray([[r['ok'],r['quality']] for r in train],float)


def standardize(v):
    return (v-np.mean(v))/max(np.std(v),1e-6)


def order(scores,x,diverse=False):
    s=np.array(scores,float)
    if not np.isfinite(s).all():
        raise ValueError('Invalid prediction')
    indices=[]
    while len(indices)<len(s):
        idx=int(np.argmax(s))
        indices.append(idx)
        if diverse:
            distance=np.mean((x-x[idx])**2,axis=1)
            s-=.25*np.exp(-distance)
        s[idx]=-np.inf
    return indices


def rankings(training,query):
    """All candidate policies have the same geometry and label budget."""
    train=[v for group in training for v in group]
    if len({r['geometry'] for r in train+query})!=len(train)+len(query):
        raise ValueError('Repeated geometry in fitting or deployment')
    x,_=encoded(train)
    z,p=encoded(query)
    center=x.mean(0)
    scale=x.std(0)
    scale[scale<1.e-6]=1.
    x,z=(np.clip((q-center)/scale,-4.,4.) for q in (x,z))
    y=merit(train)
    u=.65*y[:,0]+.35*y[:,1]
    def ridge(a,b,labels,penalty=4.):
        return b@np.linalg.solve(a.T@a+penalty*np.eye(a.shape[1]),a.T@(labels-labels.mean()))
    def d2(a,b):
        return np.mean(np.square(a[:,None,:]-b[None,:,:]),axis=2)
    d=d2(z,x)
    kernel=np.exp(-d2(x,x))+.25*np.eye(len(x))
    prediction=np.exp(-d)@np.linalg.solve(kernel,y-y.mean(0))
    nn=np.argsort(d,axis=1,kind='stable')[:,:3]
    wt=np.exp(-d[np.arange(len(z))[:,None],nn])
    base=ridge(x,z,u)
    best=np.flatnonzero(np.isclose(u,u.max()))
    linear_mix=standardize(base)+.4*standardize(p)
    preds=dict(mechanical=p,reuse=-d[:,best].min(1),nearest3=(u[nn]*wt).sum(1)/wt.sum(1),
               ridge=base,ridge_goal=ridge(x,z,y[:,0]),ridge_quality=ridge(x,z,y[:,1]),
               ridge_strong=ridge(x,z,u,35.),kernel=prediction@np.array([.65,.35]),
               kernel_goal=prediction[:,0],quadratic=ridge(np.c_[x,x*x],np.c_[z,z*z],u,8.),
               prior_ridge=linear_mix,diverse=standardize(base))
    if tuple(preds)!=MODELS:
        raise ValueError('Policy list mismatch')
    return {k:order(v,z,k=='diverse') for k,v in preds.items()}


def outcomes(test,indices):
    if sorted(indices)!=list(range(len(test))) or len(test)<2:
        raise ValueError('Expected a full ordering')
    scores=merit(test)[indices]
    return np.concatenate([scores[0],scores[:2].max(0)]).tolist()


def acquisition(groups):
    if len(groups)<3:
        raise ValueError('Not enough calibration blocks')
    evidence={k:[] for k in MODELS}
    for i,test in enumerate(groups):
        orders=rankings(groups[:i]+groups[i+1:],test)
        for k,arr in orders.items():
            evidence[k].append(outcomes(test,arr))
    return evidence
