"""Use the supplied Fetch terrain and immutable Up, V, M, N schedule."""
import itertools
import argparse
import field_extensions as e
from field_generation import Frame,wheels


def crane(reach,layers,track,cable,front,ballasts,grip=35,height=3):
    """Upright post with a forward boom and releasable vertical tip."""
    if not 6<=reach<=13 or front not in (2,3) or not 2<=height<=5:
        raise ValueError('Invalid crane dimensions')
    t=Frame()
    for i in (0,1):
        axle=t.add((1 if front==2 else 63) if i==0 else 63,0,i)
        length=front if i==0 else 3
        for socket in [length,length*2]:
            end=t.add(15,axle,socket) if track else axle
            t.chain(layers,2,end,0 if track else socket)
        if i:
            t.chain(ballasts,35,axle,0)
    # Socket 4 of this vertical block points towards +Z. Confirm using the
    # original compiler, since a side-facing gripper can miss the well entirely.
    mast=t.chain(height,15,0,4)
    tip=mast
    if reach%3:
        tip=t.add(15 if reach%3==1 else 1,mast,4)
    tip=t.chain(reach//3,63,tip,0 if tip!=mast else 4)
    pin=t.add(4,tip,12)
    if not grip:
        head=t.add(27,pin,0)
        t.line(45,tip,12,head,0)
        return t.rows
    weight=t.add(grip,pin,0)
    t.add(27,weight,0)
    if cable==0:
        t.line(45,tip,12,weight,1)
    else:
        for a,b in ((3,1),(6,2)):
            t.line(45,tip,a,weight,b)
    return t.rows


def validate_orientation(tree,length):
    from besiegefield_core import upstream
    _,compiler,_=upstream()
    info=compiler.get_3Dinfos_from_json(tree)
    head=info[next(i for i,r in enumerate(tree) if r['id']=='27')]['abs']
    x,y,z=head['center']
    if abs(z-length)>.01 or abs(x)>.01 or head['orient']!='y-':
        raise ValueError('Unexpected gripper location '+str(head))
    return tree


def proposals():
    for p in [(12,4,0,0,2,1),(11,5,1,1,2,1),(10,4,1,1,2,1),(10,5,0,0,3,2),
              (11,3,0,0,2,1),(12,6,0,1,2,1),(12,5,1,0,2,1),(11,4,1,1,3,2),
              (11,6,0,1,3,1),(12,5,0,0,2,0),(10,3,1,0,3,2),(11,5,0,1,2,1),
              (12,4,0,1,2,1,15),(10,4,0,0,2,2,15),(9,4,0,1,3,2),(9,3,1,1,2,2)]:
        yield dict(mechanism='forward crane',values=p),validate_orientation(crane(*p),p[0])


def raised():
    for reach,layers,back,grip,height in [
            (11,5,1,35,4),(11,6,1,15,4),(12,5,0,15,4),(11,6,1,0,3),(11,5,1,0,3),
            (11,7,1,0,3),(12,6,0,0,3),(12,7,0,0,3),(11,8,1,0,3),
            (10,7,2,0,3),(10,8,2,0,3),(11,6,1,15,3),(12,6,0,15,3),
            (10,7,2,15,3),(11,7,1,15,3),(11,8,1,15,3),(12,7,0,15,3),
            (10,5,2,0,3),(11,4,1,0,3),(11,7,1,35,3),(11,8,1,35,3)]:
        p=(reach,layers,0,0,2,back,grip,height)
        yield dict(mechanism='raised crane',values=p),validate_orientation(crane(*p),reach)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('series')
    cli.add_argument('--limit',type=int,default=12)
    cli.add_argument('--raised',action='store_true')
    args=cli.parse_args()
    e.prepare(args.series,'fetch/fetch_level1',raised() if args.raised else proposals(),args.limit,e.f.historical(),e.f.w.catalog(),
              'Reduce early ground contact and vary approach distance before release.' if args.raised else
              'Correct the measured lateral hook position. Vary reach and wheel layers for a fixed release at one second.')
