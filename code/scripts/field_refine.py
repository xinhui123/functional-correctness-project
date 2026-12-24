"""Development edits to improve forward throws, tractive contact and wall clearance."""
import argparse
from itertools import product
import field_extensions as e
from field_generation import Frame


def footed(springs,lip,feet,back,mass=2,anchor=3,spread=3,locked=0):
    """Support the pivot before release using columns descending from the base rails."""
    t=Frame(e.twin(2,3,anchor,springs,2,mass,1,spread,lip,locked))
    if feet not in (3,4,5) or back not in (0,1,2):
        raise ValueError('Bad frame')
    roots=[(0,5),(1,12),(3,12)]
    if back:
        roots += [(i,12) for i,b in enumerate(t.rows) if b.get('parent')==0
                  and b.get('bp_id') in (2,3) and b['id']=='63']
    pads=[]
    for parent,socket in roots:
        a=t.add(63,parent,socket)
        if feet>3:
            a=t.add({4:15,5:1}[feet],a,0)
        pads.append(a)
    if back==2:
        for a,b in [(0,1),(0,2),(1,3),(1,4),(2,3),(2,4)]:
            t.line(7,pads[a],0,pads[b],0)
    return t.rows


def braces():
    for feet in (5,4,3):
        for s,lip,back in [(8,1,1),(8,2,1),(8,1,2),(8,1,0),(8,2,0),(9,1,1),
                           (10,1,1),(7,1,1),(9,2,2),(8,3,1),(6,1,1),(10,2,0),
                           (11,1,1),(11,2,1),(9,1,2),(10,3,1)]:
            yield s,lip,feet,back


def turn():
    # The straight 5/4 drive with a rigid horizontal spacer sent the ball
    # furthest down the second straight. Keep the outer bank slightly faster.
    for layers,delta in [(6,-1),(6,-2),(7,-2),(7,-1),(8,-2),(5,-1)]:
        for ax,spacer,nose,tip in [(2,1,1,0),(2,1,1,2),(3,15,27,0),(3,16,16,0),
                                    (2,15,16,0),(2,1,27,0),(3,0,16,0),(2,16,27,0)]:
            yield (3,ax,layers,spacer,nose,delta,tip)


def rise():
    for layers,nose in product((6,7,5,8,4),(16,1,15,27)):
        for length,ax,spacer,pitch,lead in [(3,3,16,0,0),(3,3,0,0,0),(3,2,16,0,0),
                                             (3,3,15,0,layers-1),(2,3,16,0,0)]:
            yield length,ax,layers,spacer,nose,0,pitch,lead


def schedule(name):
    if name=='catapult/catapult_level1':
        return footed,braces(),'Compare measured trajectories with columns to reduce initial pivot drop.'
    if name=='delivery/delivery_level9':
        return e.road,turn(),'Measure the effect of turning radius and contact on the final approach.'
    if name in ('delivery/delivery_level4','delivery/delivery_level8'):
        return e.road,rise(),'Compare traction and approach velocity when pushing the ball uphill.'
    raise ValueError(name)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('series')
    cli.add_argument('--names',nargs='+',required=True)
    cli.add_argument('--limit',type=int,required=True)
    ar=cli.parse_args()
    cat=e.f.w.catalog()
    seen=e.f.historical()
    for key in ar.names:
        fn,params,intent=schedule(key)
        e.prepare(ar.series,key,e.tagged(fn,params),ar.limit,seen,cat,intent)
