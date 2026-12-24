"""Small deterministic construction grammars for the authored BesiegeField tasks.

Each proposal uses just task geometry and the released parent / socket vocabulary.
All structures must separately pass the original validator before export.
"""
from itertools import product
import math
import copy

from mechanism_search import movement_program


class Frame:
    def __init__(self,prefix=None):
        self.rows=copy.deepcopy(prefix) if prefix else [dict(id="0",order_id=0,parent=-1,bp_id=-1)]

    def add(self,kind,parent,socket):
        i=len(self.rows)
        self.rows.append(dict(id=str(kind),order_id=i,parent=parent,bp_id=socket))
        return i

    def line(self,kind,a,i,b,j):
        self.rows.append(dict(id=str(kind),order_id=len(self.rows),parent_a=a,bp_id_a=i,parent_b=b,bp_id_b=j))

    def chain(self,n,kind,root,socket):
        for i in range(n):
            root=self.add(kind,root,socket if not i else 0)
        return root


def wheels(frame,axle,length,layers,kind=2,delta=0):
    for i,socket in enumerate((length,2*length)):
        frame.chain(layers+(delta if i else 0),kind,axle,socket)


def delivery(length,f,r,middle,pusher,delta=0):
    t=Frame()
    front=t.add(1 if length==2 else 63,0,0)
    rear=t.add(1 if length==2 else 63,0,1)
    wheels(t,front,length,f,delta=delta)
    # Side sockets reverse at the rear axle.
    wheels(t,rear,length,r+delta,delta=-delta)
    for side in (2,3):
        t.chain(middle,2,0,side)
    if pusher:
        t.add(pusher,front,0)
    return t.rows


def jet(size,arms=2,stations=1,cap=False):
    t=Frame()
    if cap:
        t.add(15,0,4)
    if not size:
        for i in range(arms):
            t.add(56,0,i)
        return t.rows
    for side in range(arms):
        arm=t.add(63 if size==3 else 1,0,side)
        for pos in range(size-stations+1,size+1):
            for s in (pos,pos+size):
                t.add(56,arm,s)
        t.add(56,arm,0)
    return t.rows


def rotor(size,arms,extra):
    t=Frame()
    t.add(14,0,4)
    for side in range(arms):
        beam=t.add(63 if size==3 else 1,0,side)
        for s in range(2*size+1,3*size+1):
            t.add(14,beam,s)
        if extra:
            for s in (size,2*size):
                a=t.add(1,beam,s)
                for top in (5,6):
                    t.add(14,a,top)
    return t.rows


def piston_cart(length,layers,height,ext):
    t=Frame()
    front=t.add(63 if length==3 else 1,0,0)
    rear=t.add(63 if length==3 else 1,0,1)
    for a in (front,rear):
        wheels(t,a,length,layers,46)
    nose=t.chain(ext,1,front,0)
    cross=t.add(15,nose,0)
    for k in (1,2):
        branch=t.add(1,cross,k)
        for up in (5,6):
            t.chain(height,181,branch,up)
    return t.rows


def fishing(length,reach,post,wheels_each):
    t=Frame()
    for end in (0,1):
        shaft=t.add(63 if length==3 else 1,0,end)
        wheels(t,shaft,length,wheels_each)
        if end==1:
            weight=t.add(35,shaft,0)
            t.add(35,weight,0)
    mast=t.chain(post,1,0,4)
    tip=t.chain(reach,63,mast,0 if not post else 1)
    release=t.add(4,tip,12)
    head=t.add(35,release,0)
    grip=t.add(27,head,0)
    t.line(45,tip,12,head,1)
    return t.rows


def launcher(height,arm,extension,mast,springs,mass):
    # Rearward lever with a vertical cup. A pair of spring fans contracts towards
    # the high post ahead of the fulcrum. The outrigger keeps the base on the floor.
    t=Frame()
    rear=t.chain(arm,63,0,1)
    front=t.chain(extension,63,0,0)
    for side in (2,3):
        beam=t.add(63,0,side)
        if mass:
            end=t.add(35,beam,0)
            t.add(35,end,3)
        t.line(7,beam,0,rear,0)
        t.line(7,beam,0,front,0)
    pivot=t.chain(height,15,0,4)
    # Find the rearward socket of the vertical post using the released transform.
    from besiegefield_core import upstream
    _,compiler,_=upstream()
    def direction(parent,kind,vec):
        bp=compiler.BLOCKPROPERTY[str(kind)]['bc_bp']
        probe=Frame(t.rows)
        for i in range(len(bp)):
            probe.add(15,parent,i)
        info=compiler.get_3Dinfos_from_json(probe.rows)
        p=info[parent]['abs']['center']
        return max(range(len(bp)),key=lambda i:sum((u-v)*w for u,v,w in zip(info[len(t.rows)+i]['abs']['center'],p,vec)))
    hinge=t.add(5,pivot,direction(pivot,15,(0,.1,-1)))
    levers=[t.add(63,hinge,0)]
    for _ in range(arm-1):
        levers.append(t.add(63,levers[-1],0))
    cup=t.add(30,levers[-1],9)
    t.add(36,cup,0)
    wall=t.chain(mast,63,front,9)
    for a,b in ((1,4),(4,1)):
        foot=t.add(1,front,a)
        t.line(7,foot,0,wall,0)
    for side in (1,2):
        t.line(7,front,side,pivot,0)
        t.line(7,rear,side,pivot,0)
    for j in range(springs):
        for sign in (0,1):
            t.line(9,levers[(j//3)%arm],1+j%3+3*sign,wall,1+((j//2)%3)+3*sign)
    return t.rows


def gears(setting):
    """Rank candidate gear chains by pitch-circle agreement on a fixed board."""
    from besiegefield_core import upstream
    _,compiler,_=upstream()
    prefix=setting['base_program']
    t=Frame(prefix)
    sockets=[]
    for i,b in enumerate(prefix):
        k=int(b['id'])
        if k not in (0,1,63):
            continue
        for m in ({0:[4],1:[5,6],63:[7,8,9]})[k]:
            sockets.append((i,m))
            t.add(38,i,m)
    info=compiler.get_3Dinfos_from_json(t.rows)
    pos=lambda r:tuple(round(r['abs']['center'][i],4) for i in [0,2])
    start=pos(next(r for r in info if r['tid']==39))
    end=pos(next(r for r in info if r['tid']==51))
    locations={pos(r):s for r,s in zip(info[len(prefix):],sockets) if r['abs']['orient']=='y+'}
    candidates=[]
    for route in ([(38,38)] if setting['level']==0 else [(38,38,38),(38,51),(51,38),(38,38,38,38)]):
        def visit(chain,error):
            x,k=(chain[-1] if chain else (start,38))
            if len(chain)==len(route):
                delta=abs(math.dist(x,end)-(3.5 if k==38 else 5.))
                if delta<=.85:
                    candidates.append((error+delta,chain))
                return
            kind=route[len(chain)]
            for y in locations:
                if y in (start,end) or y in [p[0] for p in chain]:
                    continue
                expected=(2 if k==kind==38 else 5 if k==kind==51 else 3.5)
                delta=abs(math.dist(x,y)-expected)
                if delta>.56 or math.dist(y,end)>math.dist(x,end)+.25:
                    continue
                if any(math.dist(y,z)<(1 if w==38 else 2.2)+(1 if kind==38 else 2.2)-.18
                       for z,w in [(start,38),(end,51)]+chain):
                    continue
                visit(chain+[(y,kind)],error+delta)
        visit([],0.)
    for error,chain in sorted(candidates):
        trial=Frame(prefix)
        for pos2,kind in chain:
            trial.add(kind,*locations[pos2])
        yield dict(pitch_error=error,chain=chain),trial.rows


def proposals(s):
    family=s['family']
    lv=int(s['level'])
    if family=='cogplate':
        yield from gears(s)
        return
    if family=='catapult':
        fn=launcher
        args=[(1,1,1,1,k,b) for k,b in [(3,True),(5,True),(2,False),(4,True),(1,True),(2,True),(3,False)]]
    elif family=='car':
        for i in (2,3,4,5):
            for k in (1,63):
                m=2+int(k==63)
                p=(k,k,1,1,m,m,i,i,0,0)
                yield p,movement_program(p)
        return
    elif family=='delivery':
        fn=delivery
        args=[(2,3,3,3,27),(2,4,4,0,27),(3,3,3,3,27),(2,3,4,0,27),
              (3,4,4,4,27),(3,4,4,0,27),(2,3,3,0,15),(3,3,3,0,15)]
        if lv==9:
            args=[(2,3,3,0,27,v) for v in [1,-1,2,-2]]+args
    elif family=='fetch':
        fn=fishing
        args=list(product([3,2],[3,2,4],[1,2],[1,2]))
    elif family=='fly':
        fn=rotor
        args=list(product([3,2],[4,2],[False,True]))
    elif family=='lift' and lv==5:
        fn=piston_cart
        args=list(product([3,2],[1,2],[3,2,4],[1,2]))
    elif family in ('lift','jump'):
        fn=jet
        args=[(3,2,3,True),(2,2,2,False),(3,4,2,True),(3,2,1,False),
              (2,4,1,True),(0,4,1,True),(0,2,1,False),(3,2,3,False)]
    else:
        raise ValueError(s['id'])
    for a in args:
        yield a,fn(*a)
