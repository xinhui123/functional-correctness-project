"""Seeded legal graph families and one-coordinate edits. No outcome inputs."""
from collections import Counter
from itertools import combinations, product
from random import Random
from copy import deepcopy
import csv
import math

from .common import ROOT, CFG, SCOPED, check, load, encode, digest, seed, write
from field_generation import Frame


def cart(front, rear, layers, diff, mount, third, nose, guide, lead):
    f = Frame()
    stations = []
    for side, length in enumerate((front,rear)):
        beam = f.add(63 if length == 3 else 1, 0, side)
        if not side:
            tip = beam
        sockets = (length, 2*length)
        stations.append((beam, sockets[::-1] if side else sockets))
    if third:
        stations.append((0, (2,3)))
    for n,(beam,sockets) in enumerate(stations):
        for right,bp in enumerate(sockets):
            axle = f.add(mount,beam,bp) if mount else beam
            count = layers + (lead if n == 0 else 0) + right*diff
            if count < 1:
                return []
            f.chain(count,2,axle,0 if mount else bp)
    if nose:
        end = f.add(nose,tip,0)
        if guide:
            width = {15:1,1:2,16:1,63:3}[nose]
            for side in (0,1):
                bp = 1+side if nose == 16 else width*(1+side)
                f.add(guide,end,bp)
    return f.rows


def crane(reach, height, front, rear, layers, ballast, weight, twin, offset):
    f = Frame()
    for side, size in enumerate((front,rear)):
        beam = f.add(63 if size==3 else 1,0,side)
        for socket in (size,2*size):
            f.chain(layers,2,beam,socket)
        if side:
            f.chain(ballast,35,beam,0)
    mast = f.chain(height,15,0,4)
    tip = mast
    if reach%3:
        tip = f.add(15 if reach%3==1 else 1,mast,4)
    tip = f.chain(reach//3,63,tip,4 if tip==mast else 0)
    release = f.add(4,tip,12-offset)
    if weight:
        head = f.add(weight,release,0)
        f.add(27,head,0)
    else:
        head = f.add(27,release,0)
    lines = [(3,1),(6,2)] if twin and weight else [(12-offset,1 if weight else 0)]
    for bp,s in lines:
        f.line(45,tip,bp,head,s)
    return f.rows


def aircraft(size, layout, down, center, dense, wing, ballast, stem, extra):
    f = Frame()
    root = f.chain(stem,15,0,4)
    if center:
        f.add(14,root,4 if stem==0 and not down else 5 if stem==0 else 0)
    sides = [(0,1),(2,3),(0,1,2,3),(0,1,2),(0,2,3)][layout]
    for side in sides:
        socket = side if not stem else (4,3,1,2)[side]
        arm = f.add({1:15,2:1,3:63}[size],root,socket)
        for pos in range(1 if dense else size,size+1):
            f.add(14,arm,(3 if down else 2)*size+pos)
            if extra:
                f.add(14,arm,(2 if down else 3)*size+pos)
        if wing and side in ((2,3) if wing==1 else (0,1)):
            f.add(25,arm,0)
    if ballast:
        f.add(35,0,5)
    return f.rows


def gear_menu(setting):
    """Enumerate L0 sockets and bounded simple L1 paths including diagonal contacts."""
    import besiegefield_core as core
    _,cc,_ = core.upstream()
    prefix = setting['base_program']
    probe = Frame(prefix)
    sockets = []
    for i,b in enumerate(prefix):
        if b['id'] in ('0','1','63'):
            for bp in range(len(cc.BLOCKPROPERTY[b['id']]['bc_bp'])):
                sockets.append((i,bp))
                probe.add(38,i,bp)
    info = cc.get_3Dinfos_from_json(probe.rows)
    def xy(obj):
        return tuple(round(obj['abs']['center'][i],5) for i in (0,2))
    src,dst = [xy(next(o for o in info if o['tid']==k)) for k in (39,51)]
    sites = {xy(o):s for o,s in zip(info[len(prefix):],sockets)
             if o['abs']['orient']=='y+' and xy(o) not in (src,dst)}
    options = {}
    def add(chain,err):
        key = tuple(sorted((sites[pt],k) for pt,k in chain))
        options[key] = min(err,options.get(key,math.inf))
    if setting['level']==0:
        for a,b in combinations(sites,2):
            for x,y in ((a,b),(b,a)):
                err = abs(math.dist(src,x)-2)+abs(math.dist(x,y)-2)+abs(math.dist(y,dst)-3.5)
                add([(a,38),(b,38)],err)
    else:
        rad = {38:1,51:2.5}
        def dfs(chain,err):
            x,k = chain[-1]
            delta = abs(math.dist(x,dst)-rad[k]-2.5)
            if len(chain)>1 and delta<=.62:
                add(chain[1:],err+delta)
            if len(chain)>6 or len(options)>3500:
                return
            for pt,t in product(sites,(38,51)):
                e = abs(math.dist(x,pt)-rad[k]-rad[t])
                if e>.33 or math.dist(pt,dst)>math.dist(x,dst)+.1:
                    continue
                if any(math.dist(pt,z)<rad[t]+rad[w]-.24 for z,w in chain+[(dst,51)]):
                    continue
                dfs(chain+[(pt,t)],err+e)
        dfs([(src,38)],0.)
    for key,err in sorted(options.items(),key=lambda item:(item[1],item[0])):
        f=Frame(prefix)
        for (parent,bp),tid in key:
            f.add(tid,parent,bp)
        yield [list((*s,k)) for s,k in key], f.rows, round(err,5)


# Parent families are reserved before observing outcomes. Coordinates controlling
# the topology stratum are fixed for siblings, including on the held-out waves.
def recipe(kind,group,level):
    if kind=='turn':
        domains = [[3,2],[3,2],[5,6,7,8,9,10],[-1,-2,0,-3],[15,16,0,1],[0,1],
                   [16,1,15,63],[0,15,1],[0,1,-1]]
        templates = [(3,3,0),(3,3,1),(3,2,0),(2,3,0),(3,2,1),(2,3,1),(2,2,0),(2,2,1)]
        fixed = dict(zip((0,1,5),templates[(group%4 if group<10 else 4+min(3,(group-10)//2))]))
        if group>=14:
            fixed={0:2,1:2,5:1}
        return cart,domains,fixed
    if kind=='extract':
        domains = [[11,12,13,10,9,14],[3,4,5,6],[2,3],[2,3],[5,6,7,8,9],[1,2,0,3],
                   [35,15,0],[0,1],[0,1]]
        tags = [(2,3,0),(2,3,1),(3,2,0),(3,2,1),(2,2,0),(2,2,1),(3,3,0),(3,3,1)]
        i = group%4 if group<10 else 4+(group-10)//2
        return crane,domains,dict(zip((2,3,7),tags[i]))
    domains = [[1,2,3],[0,1,2,3,4],[0,1],[0,1],[0,1],[0,1,2],[0,1],[0,1,2],[0,1]]
    frame = [(0,0),(1,0),(2,0),(2,1),(0,1),(1,1),(3,0),(4,0),
             (0,2),(1,2),(3,1),(4,1),(3,2),(4,2),(2,2),(2,2)][group]
    return aircraft,domains,{1:frame[0],7:frame[1]}


def prior(kind,p,rows):
    if kind=='turn':
        a,b,n,d,m,k,tip,guide,lead = p
        return 1-.11*abs(n-7)-.21*abs(d+1)-.09*(m not in (15,16))-.1*(tip!=16)-.04*abs(lead)-.02*k
    if kind=='extract':
        reach,h,f,b,l,m,w,t,off = p
        return 1-.08*abs(reach-off-12)-.10*abs(h-4)-.09*abs(l-7)-.06*abs(m-1)-.06*(w==0)
    return sum(r['id']=='14' for r in rows)/len(rows)+.08*(1-p[2])-.06*p[6]-.04*p[8]


def parent_stream(kind,group,level,rng):
    fn,domains,fixed = recipe(kind,group,level)
    for i in range(80):
        p = [fixed.get(j,rng.choice(x)) for j,x in enumerate(domains)]
        if kind=='turn':
            p[2],p[3],p[4],p[6],p[7],p[8] = rng.choice([6,7,8,9]),rng.choice([-1,-1,-2]),rng.choice([0,15,16]),rng.choice([15,1,16]),rng.choice([0,0,15]),rng.choice([0,0,1,-1])
        if kind=='extract':
            p[0],p[1],p[4],p[5],p[8] = rng.choice([10,11,12,13]),rng.choice([3,4,5]),rng.choice([5,6,7,8]),rng.choice([0,1,2]),0
        if kind=='ascent':
            p[0],p[2],p[3],p[4],p[5],p[6],p[8] = rng.choice([1,2,3]),rng.randrange(2),1,1,rng.choice([0,1,2]) if i<4 else 0,0,0
        yield p,fn(*p),fixed,domains,fn


def edits(p,fn,domains,fixed,tree,kind,rng):
    moves = [(i,x) for i,choices in enumerate(domains) if i not in fixed for x in choices if p[i]!=x]
    rng.shuffle(moves)
    # Cover a polarity or inner-wheel change before less diagnostic variants.
    key = {'turn':3,'ascent':2,'extract':0}[kind]
    moves.sort(key=lambda a:a[0]!=key)
    for i,x in moves:
        q = p.copy()
        q[i] = x
        yield q,fn(*q),i
    # A generic socket addition can escape the parameter grid.
    for i in range(10):
        f = Frame(tree)
        candidates = [b for b in tree if b['id'] in ('0','1','63','15')]
        arm = rng.choice(candidates)
        tid = rng.choice({'turn':[15,27,35], 'ascent':[14,25], 'extract':[15,35]}[kind])
        bp = rng.randrange({'0':6,'15':5,'1':9,'63':13}[arm['id']])
        f.add(tid,arm['order_id'],bp)
        yield p+[tid,arm['order_id'],bp],f.rows,9

def archived():
    root = ROOT / 'reports/overnight_20261222'
    with (root/'field.csv').open(encoding='utf-8-sig') as stream:
        rows=[r for r in csv.DictReader(stream) if r['task'] in SCOPED]
    from field_study import historical
    seen=set(historical()).union(r['geometry'] for r in rows)
    wins={r['task'] for r in rows if r['win']=='True'}
    for path in (ROOT/'outputs/fast/field').glob('*/*/receipt.json'):
        rec=load(path)
        if rec['task'] in SCOPED and rec['status']=='scored':
            seen.add(rec['geometry'])
            if rec['job']['analysis']['native_scene_win']:
                wins.add(rec['task'])
    return seen,wins


def features(kind,params,tree,prior_score):
    counts=Counter(r['id'] for r in tree)
    depths=[]
    for r in tree:
        parent = r['parent'] if 'parent' in r else r['parent_a']
        depths.append(0 if parent<0 else depths[parent]+1)
    coords = [v for c in params for v in c] if kind=='transmission' else list(params)
    # Goal-conditioned static features. Only the parent can contribute movement.
    n=len(tree)
    from .common import KINDS
    return [int(kind==a) for a in KINDS]+[prior_score,n,max(depths),sum(depths)/n]+[
        counts[str(t)]/n for t in (1,2,14,15,16,25,27,35,38,45,51,63)]+(coords+[0]*12)[:12]


def build_pool(setting,seen,folder):
    from machine_estimator import car_features
    import besiegefield_tasks as validator
    import besiegefield_core as core
    name=setting['id']
    kind=CFG['family_adapters'][name]
    groups=[]
    skips=[]
    pose_seen=set()
    def candidate(p,program,action,score):
        if not 2<=len(program)<=80:
            return None
        geom=car_features(program)[0]
        if geom in seen:
            return None
        try:
            validator.validate(program,setting)
        except ValueError as e:
            skips.append([p,str(e)[:160]])
            return None
        if kind!='extract':
            pos=core.upstream()[1].get_3Dinfos_from_json(program)
            pose=digest(sorted((int(s['tid']),tuple(round(float(x),4) for x in s['abs']['center']),s['abs']['orient']) for s in pos))
        else:
            pose=geom
        if pose in pose_seen:
            return None
        pose_seen.add(pose)
        seen.add(geom)
        return dict(params=p,tree=program,geometry=geom,pose=pose,action=action,
                    x=features(kind,p,program,score),prior=score)

    if kind=='transmission':
        legal=[]
        for i,(p,tree,err) in enumerate(gear_menu(setting)):
            if i>=CFG['proposal_limit_per_group'] or len(legal)>=64:
                break
            if setting['level']==0 and err>2.25 and len(legal)>=8:
                break
            item=candidate(p,tree,0,1/(1+err))
            if item:
                legal.append(item)
        while legal and len(groups)<16:
            root=legal.pop(0)
            def changes(t):
                return len({tuple(c) for c in t['params']} ^ {tuple(c) for c in root['params']})
            # Rewire a single connected path. Mark the number of altered sockets.
            children=sorted(legal,key=lambda t:(changes(t),-t['prior']))[:3]
            for t in children:
                legal.remove(t)
                t['action']=min(9,changes(t))
            groups.append(dict(parent=root,pool=children,template='path-'+str(len(groups))))
    else:
        for g in range(16):
            rng=Random(seed(CFG['candidate_seed'],name,g))
            width=8 if g<10 else 3
            attempts=0
            best=None
            for p,tree,fixed,domains,fn in parent_stream(kind,g,setting['level'],rng):
                attempts+=1
                if attempts >= CFG['proposal_limit_per_group']:
                    break
                parent=candidate(p,tree,-1,prior(kind,p,tree))
                if not parent:
                    continue
                pool=[]
                options=list(edits(p,fn,domains,fixed,tree,kind,rng))
                if g%2:
                    options=options[:2]+options[-3:]+options[2:-3]
                for q,t,action in options:
                    attempts+=1
                    if attempts>=CFG['proposal_limit_per_group']:
                        break
                    c=candidate(q,t,action,prior(kind,q[:9],t))
                    if c:
                        pool.append(c)
                    if len(pool)>=width:
                        break
                if not best or len(best['pool'])<len(pool):
                    best=dict(parent=parent,pool=pool,template=kind+':'+encode(fixed))
                if len(pool)>=min(width,5):
                    break
            if not best:
                best=dict(parent=None,pool=[],template='exhausted')
            groups.append(best)
            print('Pool',name,g,len(best['pool']),'edits',attempts,'attempted',flush=True)
    print('Prepared',name,len(groups),sum(len(g['pool']) for g in groups),'alternatives',len(skips),'rejected',flush=True)
    write(folder/'rejects.json',skips)
    write(folder/'pool.json',groups)
    return groups
