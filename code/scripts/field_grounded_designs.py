"""Deterministic whole-design edits for the remaining BesiegeField levels.

Templates are chosen by fixed strata, with no repair labels or past winning
programs in the generator. The first run on a template is the parent.
"""
from itertools import combinations
from random import Random
from collections import Counter
import math

from field_autonomy.common import seed, digest, check, CFG, load, write
from field_autonomy.designs import aircraft, crane, cart, features
from field_probes import L0, L1, FLY, DELIVERY, FETCH, gear_sites
from field_generation import Frame
from machine_estimator import car_features

RNG_SEED=115033
# Development is followed by two qualification waves and a locked audit.
FAMILIES={
    DELIVERY: [(3,2,0),(2,3,0),(3,3,0),(3,2,1),(3,3,1),(2,3,1),(2,2,0),(2,2,1)],
    FETCH: [(3,3,0),(2,3,0),(3,3,1),(2,3,1),(3,2,0),(3,2,1),(2,2,0),(2,2,1)],
    FLY: [(2,2),(2,1),(2,3),(2,0),(2,4),(0,2),(1,2),(0,1)]
}


def axes(kind,i):
    # The last three structural families are never assigned to A-D.
    slot=(i%5) if i<10 else 5+(i-10)//2
    family=FAMILIES[kind][slot]
    if kind==DELIVERY:
        f,b,third=family
        return cart,[[f],[b],[7,8,9,10,11,12,6],[-1,-2,0,-3,1],[0,15,16],[third],
                     [16,15,1,0,63],[15,0,1],[-1,0,1,2]]
    if kind==FETCH:
        f,b,twin=family
        return crane,[[9,10,11,12,13,8],[3,2,4],[f],[b],[3,4,5,6,7,8],
                      [0,1,2,3],[15,35,0],[twin],[0,1,2]]
    layout,stem=family
    return aircraft,[[1,2,3],[layout],[0],[1,0],[1,0],[0,1,2],[0,1],[stem],[0]]


def priority(name,p):
    if name==DELIVERY:
        f,b,n,d,m,k,tip,guide,lead=p
        # Aim for moderate right turn with enough tractive force to clear the final ramp.
        return 1-.055*abs(n-9)-.13*abs(d+1)-.042*abs(lead-1)-.045*(tip!=16)-.025*(guide!=15)-.03*k
    if name==FETCH:
        reach,h,f,b,l,m,w,t,off=p
        # Recentered initial front position and expected approach to the well.
        z=(reach+b+m)/2.-off+1.50*l
        return 1-.067*abs(z-16)-.065*abs(l-5)-.053*abs(h-3)-.03*abs(m-2)-.02*(w==35)
    size,layout,down,center,dense,wing,mass,stem,extra=p
    return 1-.10*(layout!=2)-.08*abs(size-2)-.044*abs(stem-2)-.13*(not dense)-.08*mass-.045*(not center)-.05*(not wing)


def grounded_paths(s):
    # Enumerate tabletop sites under the original box constraints. The final
    # validator is authoritative. Geometry uses the released integer sockets.
    sites=gear_sites(s)
    start=(-3,-3,38)
    finish=(3,3,51)
    def rad(p):
        return 1. if p[2]==38 else 2.5
    def fits(a,b):
        return max(abs(a[0]-b[0]),abs(a[1]-b[1]))>=rad(a)+rad(b)
    def miss(a,b):
        return abs(math.dist(a[:2],b[:2])-rad(a)-rad(b))
    all_sites=[(*z,t) for z in sorted(sites) for t in (38,51) if
               fits((*z,t),start) and fits((*z,t),finish)]
    ranked={}
    def expand(path,error):
        here=path[-1]
        if len(path)>2 and miss(here,finish)<1.45:
            marks=tuple(sorted(path[1:]))
            score=1/(1+(error+miss(here,finish))/len(path))
            ranked[marks]=max(ranked.get(marks,0),score)
        if len(path)>=7:
            return
        for candidate in all_sites:
            cost=miss(here,candidate)
            if cost>1.2 or not all(fits(candidate,p) for p in path):
                continue
            if math.dist(candidate[:2],finish[:2])>math.dist(here[:2],finish[:2])+1.25:
                continue
            expand(path+[candidate],error+cost)
    expand([start],0.)
    for path,q in sorted(ranked.items(),key=lambda a:(-a[1],a[0])):
        f=Frame(s['base_program'])
        params=[]
        for x,z,t in path:
            f.add(t,*sites[x,z])
            params.append([x,z,t])
        yield params,f.rows,q


def accept(tree,s,p,prior,edit,seen,denied):
    from besiegefield_tasks import validate
    if not 2<=len(tree)<=80:
        return
    geometry=car_features(tree)[0]
    if geometry in seen:
        return
    try:
        validate(tree,s)
    except ValueError as exc:
        denied.append([p,str(exc)[:160]])
        seen.add(geometry)
        return
    seen.add(geometry)
    prior=max(0.,min(1.,prior))
    kind=CFG['family_adapters'][s['id']]
    return dict(params=p,tree=tree,geometry=geometry,action=edit,prior=prior,x=features(kind,p,tree,prior))


def paths(s,seen,denied):
    # Preserve mixed-size alternatives instead of selecting only the shortest paths.
    source=grounded_paths(s)
    queues=[[],[]]
    for p,tree,q in source:
        slot=int(any(b[2]==51 for b in p))
        if len(queues[slot])<54:
            entry=accept(tree,s,p,q,0,seen,denied)
            if entry:
                queues[slot].append(entry)
        if min(map(len,queues))>=54:
            break
    groups=[]
    for i in range(16):
        pool=queues[i%2] or queues[1-i%2]
        if not pool:
            break
        root=pool.pop(0)
        def change(c):
            return len({tuple(k) for k in root['params']}^{tuple(k) for k in c['params']})
        # Prioritize a single relocation or addition. Reserve enough for later cohorts.
        for other in (pool,*queues):
            if len(pool)>=3:
                break
            if pool is not other:
                while other and len(pool)<3:
                    pool.append(other.pop())
        kids=sorted(pool,key=lambda c:(change(c),-c['prior']))[:(5 if i<10 and len(pool)>16 else 3)]
        for item in kids:
            pool.remove(item)
            item['action']=min(change(item),9)
        groups.append(dict(parent=root,pool=kids,template='mesh-'+str(len(root['params']))+'-'+
                           str(sum(int(t[2]==51) for t in root['params']))))
    return groups


def proposals(s,blocked,folder):
    name=s['id']
    denied=[]
    seen=set(blocked)
    groups=[]
    if name==L0:
        # No new placement exists if all of the 11 accepted pairs were measured.
        from field_autonomy.designs import gear_menu
        remaining=[]
        for p,tree,err in gear_menu(s):
            item=accept(tree,s,p,1/(1+err),0,seen,denied)
            if item:
                remaining.append(item)
        while remaining:
            parent=remaining.pop(0)
            groups.append(dict(parent=parent,pool=remaining[:3],template='tabletop'))
            remaining=remaining[3:]
    elif name==L1:
        groups=paths(s,seen,denied)
    else:
        for i in range(16):
            fn,domains=axes(name,i)
            rng=Random(seed(RNG_SEED,name,i))
            candidates={tuple(rng.choice(c) for c in domains) for _ in range(140)}
            ranking=sorted(candidates,key=lambda p:(-priority(name,p),seed(name,i,p)))
            best=None
            # Select validated alternatives before the first observation of the group.
            for params in ranking[:45]:
                p=list(params)
                parent=accept(fn(*p),s,p,priority(name,p),-1,seen,denied)
                if not parent:
                    continue
                moves=[]
                for j,choices in enumerate(domains):
                    for v in choices:
                        if v==p[j]:
                            continue
                        z=p.copy()
                        z[j]=v
                        moves.append((j,z))
                rng.shuffle(moves)
                moves.sort(key=lambda move:-priority(name,move[1]))
                # Cycle over edit types before considering a second variant of a type.
                first={}
                for j,z in moves:
                    first.setdefault(j,z)
                moves.sort(key=lambda x:first[x[0]]!=x[1])
                kids=[]
                for j,z in moves:
                    child=accept(fn(*z),s,z,priority(name,z),j,seen,denied)
                    if child:
                        kids.append(child)
                    if len(kids)>=(6 if i<10 else 3):
                        break
                if not best or len(kids)>len(best['pool']):
                    best=dict(parent=parent,pool=kids,template=name+':'+str(FAMILIES[name][i%5 if i<10 else 5+(i-10)//2]))
                if len(kids)>=3:
                    break
            groups.append(best or dict(parent=None,pool=[],template='exhausted'))
            print('Validated',name,i,len(groups[-1]['pool']),'alternatives',flush=True)
    write(folder/'rejected.json',denied)
    write(folder/'pool.json',groups)
    return groups
