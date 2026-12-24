"""Mechanism comparisons using only allowed blocks, sockets and prescribed input schedules."""
import argparse
from itertools import product

import field_extensions as e
from field_generation import Frame


def vertical(kind,size,sides,down,count=1,core=0,full=False,cap=0):
    """Mirror propulsion about the centre, allowing an isolated polarity check."""
    t=Frame()
    if core:
        t.chain(count,kind,0,5 if down else 4)
    if cap:
        t.add(15,0,4 if down else 5)
    for side in sides:
        if size==0:
            t.add(kind,0,side)
            continue
        p=t.add({1:15,2:1,3:63}[size],0,side)
        for i in range(1 if full else size,size+1):
            t.chain(count,kind,p,(3 if down else 2)*size+i)
    return t.rows


def rotor_trials():
    for down in (True,False):
        yield (14,0,(),down,1,1)
        for size,sides,core,full in [(3,(0,1),1,1),(2,(0,1,2,3),1,1),(1,(2,3),1,1),
                                     (1,(0,1,2,3),1,1),(3,(2,3),1,1),(3,(0,1,2,3),1,1)]:
            yield (14,size,sides,down,1,core,full)


def launch_trials():
    # H actuates the supplied piston/cannon types. Compare compact jets against contact impulses.
    for sides in [(2,3),(0,1),(0,1,2,3)]:
        for cap in (0,1):
            yield (56,0,sides,True,1,0,False,cap)
    for size,n,full in [(1,1,False),(2,2,False),(3,2,True),(1,3,False),(2,4,True)]:
        yield (182,size,(0,1,2,3),True,n,1,full,0)
    for size,sides in product((1,2,3),((2,3),(0,1),(0,1,2,3))):
        yield (56,size,sides,True,1,0,False,0)
    for size,sides in product((1,2,3),((2,3),(0,1),(0,1,2,3))):
        yield (56,size,sides,False,1,0,False,0)


def stop_cart(nose,back,layers,pistons,reach,pitch,large):
    """Passive front bumper stops at the far wall. A crossbar puts vertical pistons under the load."""
    if not (7<=nose<=10 and 2<=back<=5 and reach in (3,6) and 1<=pitch<=3):
        raise ValueError('Cart dimensions')
    t=Frame()
    wheel=46 if large else 2
    for length,d in [(nose,0),(back,1)]:
        root=0
        left=length
        while left:
            k=min(3,left)
            root=t.add({1:15,2:1,3:63}[k],root,d if left==length else 0)
            if k>1 and (left==length or left<=3):
                for socket in (k,k*2):
                    t.chain(layers,wheel,root,socket)
            left-=k
    for side in (2,3):
        beam=0
        for i in range(reach//3):
            beam=t.add(63,beam,side if not i else 0)
            for s in range(3,0,-pitch):
                t.chain(pistons,181,beam,6+s)
    return t.rows


def stops():
    for reach,pitch,large in [(6,3,False),(6,2,False),(3,2,False),(6,3,True),(3,1,True)]:
        for nose,n in [(8,3),(8,2),(9,3),(7,3),(8,4)]:
            yield nose,3,1,n,reach,pitch,large


def create(series,name,limit,seen,cat):
    if name.startswith('fly/'):
        choices=e.tagged(vertical,rotor_trials())
        intent='Compare polarity and rotor coverage with no change to the O schedule.'
    elif name.startswith(('jump/','lift/lift_level1')):
        choices=e.tagged(vertical,launch_trials())
        intent='Compare impulse from a legal piston array and the high-thrust jet on the same fixed H schedule.'
    elif name.endswith('lift_level5'):
        choices=e.tagged(stop_cart,stops())
        intent='Use the back wall to set approach distance and keep the lifting bar under the cargo.'
    else:
        raise ValueError(name)
    e.prepare(series,name,choices,limit,seen,cat,intent)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('series')
    cli.add_argument('--names',nargs='+',default=['fly/fly_level1','jump/jump_level1','lift/lift_level1','lift/lift_level5'])
    cli.add_argument('--limit',type=int,default=12)
    args=cli.parse_args()
    catalog=e.f.w.catalog()
    old=e.f.historical()
    for name in args.names:
        create(args.series,name,args.limit,old,catalog)
