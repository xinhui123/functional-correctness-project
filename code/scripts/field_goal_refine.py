"""Post-study, goal-directed design exploration with frozen edit families.

New geometry is proposed before viewing qualification or audit outcomes.
Only A-D and new trials can supply continuous feedback. A verified win on
any accepted earlier run retires the setting. No previous solutions as input.
"""
from field_generation import Frame
from field_probes import FLY, DELIVERY, FETCH
from field_autonomy.common import seed,check
from field_autonomy.designs import crane
from machine_estimator import car_features
from collections import Counter
from random import Random
import numpy as np

SEED=356840
ACTIVE=(DELIVERY,FETCH,FLY)
BUDGET=24


def platform(frame,front,rear,power,imbalance,front_delta,middle):
    axles=[]
    for side,n in enumerate((front,rear)):
        beam=frame.add(63 if n==3 else 1,0,side)
        axles.append(beam)
        for j in (0,1):
            bp=n*(1+(j^side))
            layers=power+imbalance*j+front_delta*(1-side)
            frame.chain(layers,2,beam,bp)
    if middle:
        for j in (0,1):
            frame.chain(power+imbalance*j,2,0,2+j)
    return axles


def bumper(p):
    front,rear,power,diff,lead,middle,length,height,width,heel=p
    f=Frame()
    nose,tail=platform(f,front,rear,power,diff,lead,middle)
    cap=f.add(length,nose,0)
    if height:
        # Put the contact face closer to the ball's equator.
        post=f.chain(height,15,cap,{16:3,15:3,1:6,63:9}[length])
        for k in (1,2):
            f.chain(width,15,post,k)
    else:
        for k in ((1,2) if length in (15,16) else (2,4) if length==1 else (3,6)):
            f.chain(width,15,cap,k)
    if heel:
        f.add(heel,tail,0)
    return f.rows


def winch(p):
    # Separate the incoming line length, head mass and roll stability.
    reach,height,front,rear,power,balance,head,dual,offset,extra=p
    f=Frame(crane(reach,height,front,rear,power,balance,head,dual,offset))
    if extra==1:
        for j in (2,3):
            f.chain(power,2,0,j)
    if extra==2:
        # Counterweight above the rear axle, without changing longitudinal reach.
        rear_id=2+2*power
        f.add(35,rear_id,3*rear)
    if extra==3:
        # A second rear mass increases inertia without raising the anchor.
        rear_id=2+2*power
        a=f.add(35,rear_id,3*rear)
        f.add(35,a,0)
    return f.rows


def disk(p):
    a,b,keel,stages,spacer,density,central,mass,wing,bias=p
    f=Frame()
    hub=f.chain(keel,15,0,4)
    if mass:
        f.chain(mass,35,0,5)
    for layer in range(stages):
        if layer:
            hub=f.chain(spacer,15,hub,0)
        for side in (0,1,2,3):
            size=a if side in (0,1) else b
            if bias and side==1:
                size+=1
            arm=f.add({1:15,2:1,3:63}[size],hub,(4,3,1,2)[side])
            for pos in range(1 if density or layer==0 else size,size+1):
                f.add(14,arm,2*size+pos)
            if wing and side in ((2,3) if wing==1 else (0,1)) and layer==stages-1:
                f.add(25,arm,0)
    if central:
        f.add(14,hub,0)
    return f.rows


def recipe(name,arm,rng):
    if name==DELIVERY:
        # Compare side differential, pusher height and intermediate axle.
        p=[rng.choice(x) for x in ((2,3),(2,3),(5,6,7,8,9),(-2,-1,0,1),(-1,0,1,2),
                                   (0,1),(16,15,1,63),(0,1,2),(0,1,2),(0,0,0,15,35))]
        if arm==0:
            p[7]=rng.choice((1,2))
            p[5]=0
        elif arm==1:
            p[5]=1
        else:
            p[7]=0
            p[5]=0
        prior=1-.078*abs(p[2]-.5*abs(p[3])-7.5)-.04*abs(p[3]+1)-.035*abs(p[7]-1)-.02*abs(p[8]-1)
        return p,bumper(p),prior
    if name==FETCH:
        p=[rng.choice(x) for x in ((9,10,11,12,13),(3,4,5,6),(2,3),(2,3),(4,5,6,7,8,9),
                                   (0,1,2,3),(15,35,0),(0,1),(0,0,1),(1,2,3))]
        p[9]=arm+1
        p[7]=p[7] if p[6] else 0
        if sum([p[0],p[3],p[5]])>16:
            return p,[],0
        prior=1.-.06*abs(16.-(p[0]+p[3]+p[5])/2.-1.35*p[4]+p[8])-.04*abs(p[1]-4)-.025*(p[6]==35)
        return p,winch(p),prior
    p=[rng.choice(x) for x in ((1,2,3),(1,2,3),(1,2,3),(1,2),(2,3),(0,1),(0,1),(0,0,1,2),
                               (0,0,1,2),(0,0,0,1))]
    p[3]=2 if arm==0 else 1
    p[9]=int(arm==2)
    if p[9] and p[0]==3:
        return p,[],0
    if arm==1:
        p[7]=max(1,p[7])
    if p[3]==1:
        p[4:6]=[2,1]
    prior=1.-.038*abs(p[0]+p[1]-4)-.055*p[7]-.03*(not p[6])-.035*(not p[8])
    return p,disk(p),prior


def vector(rows):
    # Actual block inventory, extent, oscillator spacing and graph structure.
    import besiegefield_core as core
    cc=core.upstream()[1]
    from copy import deepcopy
    poses=cc.get_3Dinfos_from_json(deepcopy(rows))
    counts=Counter(int(b['id']) for b in rows)
    pos=np.array([d['abs']['center'] for d in poses if int(d['tid']) not in (9,45,7)],dtype=float)
    pts=[]
    for kind in (2,14,27,35):
        xyz=np.array([d['abs']['center'] for d in poses if int(d['tid'])==kind],dtype=float)
        if len(xyz):
            pts.extend([*np.mean(xyz,axis=0),*np.std(xyz,axis=0)])
        else:
            pts.extend([0.]*6)
    return [len(rows),*[counts[k] for k in (1,2,14,15,16,25,27,35,45,63)],*np.ptp(pos,axis=0).tolist(),
            *np.mean(pos,axis=0).tolist(),*np.std(pos,axis=0).tolist(),*map(float,pts)]


def candidates(s,blocked,limit=40):
    from besiegefield_tasks import validate
    items=[]
    denied=Counter()
    seen=set(blocked)
    for arm in range(3):
        rng=Random(seed(SEED,s['id'],arm))
        count=0
        for _ in range(limit*15):
            p,rows,est=recipe(s['id'],arm,rng)
            if not 2<=len(rows)<=80:
                continue
            geo=car_features(rows)[0]
            if geo in seen:
                continue
            seen.add(geo)
            try:
                validate(rows,s)
            except ValueError as e:
                denied[str(e).split(':')[-2][:30] if ':' in str(e) else str(e)[:30]]+=1
                continue
            items.append(dict(params=p,tree=rows,prior=max(0.,min(1.,est)),geometry=geo,arm=arm,x=vector(rows)))
            count+=1
            if count>=limit:
                break
        print('Valid designs',s['id'],'arm',arm,count,flush=True)
    return items,dict(denied)


def pick(roster,history,round_index):
    """Kernel ridge fit with a posterior variance bonus, recomputed after each trial."""
    seen={m['geometry'] for m in history}
    left=[q for q in roster if q['geometry'] not in seen]
    check(left,'Exhausted reservoir')
    x=np.asarray([q['x'] for q in roster+history],float)
    stdev=np.std(x,axis=0)
    sel=stdev>1.e-6
    x=np.clip((x[:,sel]-x[:,sel].mean(axis=0))/stdev[sel],-4,4)
    indices=[i for i,q in enumerate(roster) if q['geometry'] not in seen]
    a=x[indices]
    sigma=np.ones(len(left))
    mu=np.zeros(len(left))
    if history:
        b=x[len(roster):]
        def kernel(u,v):
            dist=((u[:,None,:]-v[None,:,:])**2).mean(axis=2)
            return .6*np.exp(-dist/.6)+.4*np.exp(-dist/3.)
        k=kernel(b,b)+.17*np.eye(len(history))
        cross=kernel(a,b)
        weights=np.linalg.solve(k,cross.T).T
        z=np.asarray([r['progress'] for r in history])
        mu=z.mean()+weights@(z-z.mean())
        sigma=np.sqrt(np.maximum(0,1.-np.sum(weights*cross,axis=1)))
    # Precommitted interleaving of operator coverage and global improvement.
    restrict=(round_index%3 if round_index<6 else (round_index//4)%3 if round_index%4==3 else None)
    avail=[i for i,p in enumerate(left) if p['arm']==restrict] or list(range(len(left)))
    ucb=mu+(.22 if round_index%4==3 else .08)*sigma+.13*np.asarray([q['prior'] for q in left])
    i=max(avail,key=lambda i:(round(float(ucb[i]),8),seed(SEED,left[i]['geometry'])))
    return left[i],dict(mean=round(float(mu[i]),8),sd=round(float(sigma[i]),8),n=len(history),
                        fingerprint=left[i]['geometry'],acquisition=round(float(ucb[i]),8))
