"""Prequential experiment on four development roads. Use fixed controls and one version of the official scorer.

Measured n4 outcomes are permitted development inputs. No solution code is retrieved
from the Sol archive. Exclude exact training inputs on all four roads. Train a GP
on relative displacement and predict before the initial materialization of new inputs.
"""
import itertools
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from search_results import FAST, REPORT, csv_text, write, sha, read
from field_extensions import f, g
import mechanism_search
import movement_study as prior

SERIES=('roadprior','roadlearn')


def pool():
    # A beam on either end. Wood, poles, and logs share compatible side sockets.
    for front,rear in itertools.product((1,41,63),repeat=2):
        a,b=(2+int(front==63),2+int(rear==63))
        for nf,nr in ((1,1),(2,1),(1,2),(2,2)):
            if abs(nf*a-nr*b)>3:
                continue
            for wheel,delta,mid,attachment in itertools.product(range(3,9),(0,-1,1),(0,1,2),(0,15,16)):
                if not 2<=wheel+delta<=8:
                    continue
                middle=0 if mid==0 else min(wheel+delta,wheel)+1-mid
                for track in (0,15,16,1):
                    p=(front,rear,nf,nr,a,b,wheel,wheel+delta,middle,attachment,track)
                    if estimate_size(p)<=78:
                        yield p


def estimate_size(p):
    fg,bg,nf,nr,a,b,w,v,mid,top,track=p
    return 1+nf+nr+2*(w+v+mid)+int(bool(top))+(4+2*int(bool(mid)))*int(bool(track))


def make(p):
    if not p[10]:
        return mechanism_search.movement_program(p[:10])
    front,rear,nf,nr,a,b,w,v,mid,extra,track=p
    t=g.Frame()
    first=t.chain(nf,front,0,0)
    last=t.chain(nr,rear,0,1)
    for end,axes,layers in ((first,(a,2*a),w),(last,(b,2*b),v),(0,(2,3),mid)):
        if layers:
            for side in axes:
                t.chain(layers,2,t.add(track,end,side),0)
    if extra:
        t.add(extra,0,4)
    if len(t.rows)!=estimate_size(p):
        raise ValueError('Part estimate mismatch')
    return t.rows


def descriptor(p):
    k,l,n,m,a,b,w,v,mid,top,track=p
    reach=(n*a,m*b)
    return [sum(reach)/2,(reach[0]-reach[1])/3,w/1.6,v/1.6,(v-w)/1.4,
            .9*bool(mid),mid/5.,.38*(top==15),.38*(top==16),.35*(k==41),.35*(l==41),
            .36*(k==63),.36*(l==63),.65*(track==16),.5*bool(track),
            estimate_size(p)/22.]


def priority(p,level):
    k,l,n,m,a,b,w,v,mid,top,track=p
    rough=level!=1
    layers={1:6.,2:5.,3:5.,4:6.}[level]
    reach=6. if rough else 5.
    speed=(w+v)/2
    loss=.09*(speed-layers)**2+.055*(n*a+m*b-reach)**2+.04*abs(n*a-m*b)+.1*abs(w-v)
    loss+=.04*(top!=0)+.12*(bool(mid)!=rough)+.08*(track!=(16 if rough else 0))
    return float(np.exp(-loss))


def training():
    rows=[]
    for level in range(1,5):
        for arm in ('h','l'):
            folder=FAST/'n4'/('m'+str(level)+arm)
            plan=read(folder/'plan.json')
            for e in plan['entries']:
                if 'skip' in e:
                    continue
                path=folder/e['slot']/'receipt.json'
                r=read(path)
                j=r['job']
                a=j.get('analysis')
                if r['status']!='scored' or j['program']!=make(e['params']+[0]):
                    raise ValueError('Incomplete or different source '+str(path))
                if (sha(j['prepared_bsg'])!=e['prepared_sha256'] or
                    read(Path(j['capture_dir'])/'analysis.json')!=a or a['score_name']!='root_endpoint_displacement'):
                    raise ValueError('Evidence mismatch')
                rows.append(dict(level=level,source=path.relative_to(FAST).as_posix(),hash=sha(path),
                            params=e['params']+[0],geometry=f.m.car_features(j['program'])[0],y=float(a['score'])))
    if len(rows)!=64:
        raise ValueError('Expected the full paired source data')
    return rows


def forecast(train,candidates,level):
    # Within-level centering prevents easy roads dominating the joint fit.
    norms={}
    for lv in sorted({row['level'] for row in train}):
        ys=[r['y'] for r in train if r['level']==lv]
        norms[lv]=(np.mean(ys),max(5.,np.std(ys)))
    y=np.array([(r['y']-norms[r['level']][0])/norms[r['level']][1] for r in train])
    x=np.array([descriptor(r['params']) for r in train])
    z=np.array([descriptor(p) for p in candidates])
    levels=np.array([r['level'] for r in train])
    kernel=lambda a,b: np.exp(-.5*cdist(a,b,'sqeuclidean'))
    K=kernel(x,x)*(.4+.6*(levels[:,None]==levels[None,:]))+.55*np.eye(len(train))
    B=kernel(z,x)*(.4+.6*(levels[None,:]==level))
    mu=B@np.linalg.solve(K,y)
    sd=np.sqrt(np.maximum(.0,1.-np.sum(B*np.linalg.solve(K,B.T).T,axis=1)))
    return mu,sd,norms[level][0]+mu*norms[level][1]


def ordered(candidates,level,mu,sd,pred,learn):
    top=[]
    for i,p in enumerate(candidates):
        value=priority(p,level)
        rank=value+(.62*mu[i]+.10*sd[i] if learn else 0.)
        top.append((float(rank),i))
    taken=set()
    for rank,i in sorted(top,key=lambda q:-q[0]):
        p=candidates[i]
        # The two arms use the same diversity constraints and the same pool.
        family=(p[4]*p[2]+p[5]*p[3],bool(p[8]),p[10],max(p[6:8]),p[9])
        if family in taken:
            continue
        taken.add(family)
        yield dict(mechanism='road',values=list(p),predicted=float(pred[i]),uncertainty=float(sd[i]),
                   mechanical=priority(p,level),priority=rank),make(p)


def plan():
    data=training()
    blocked={q['geometry'] for q in data}|{r['geometry'] for r in read(FAST/'n4/train.json')}
    seen=f.historical()
    cat=f.w.catalog()
    cand=list(pool())
    for lv in range(1,5):
        key='car/car_level'+str(lv)
        mu,sd,expected=forecast(data,cand,lv)
        for idx,series in enumerate(SERIES):
            stream=ordered(cand,lv,mu,sd,expected,idx)
            cfg=f.plan(cat[key],seen,8,series=series,proposals=stream,excluded=blocked|set(seen),
                      source=__file__,context=dict(fit=data,n=len(cand),pool_sha=f.m.digest(cand),selection=series))
            if len(cfg['entries'])!=8:
                raise ValueError('Too few distinct designs')
            print(series,key,'complete',len(cand),cfg['errors'],flush=True)


def report():
    from scipy.stats import spearmanr
    rows=[]
    for lv in range(1,5):
        key='car/car_level'+str(lv)
        for series in SERIES:
            path=f.folder(key,series)
            p=read(path/'plan.json')
            context=read(path/'screen.json')['context']
            labeled=[]
            for q in p['entries']:
                receipt=read(path/str(q['index'])/'receipt.json')
                if receipt['status']!='scored':
                    continue
                j=receipt['job']
                if q['geometry'] in {r['geometry'] for r in context['fit']} or q['historical_matches']:
                    raise ValueError('Training overlap')
                a=j['analysis']
                labeled.append([q['params']['predicted'],a['score'],a['root_final'][2]])
            if len(labeled)<2:
                continue
            x,y,z=np.asarray(labeled).T
            rows.append(dict(level=lv,series=series,n=len(labeled),average=float(y.mean()),
                best=float(y.max()),terminal_z=float(z.mean()),forward=int(np.sum(z>0)),
                rank_correlation=float(spearmanr(x,y).statistic),prediction_mae=float(np.abs(y-x).mean())))
    if rows:
        write(REPORT/'mobility.csv',csv_text(rows))
    for row in rows:
        print(row['level'],row['series'],row['n'],round(row['average'],2),row['best'],round(row['rank_correlation'],2))


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('plan','report'))
    if cli.parse_args().mode=='plan':
        plan()
    else:
        report()
