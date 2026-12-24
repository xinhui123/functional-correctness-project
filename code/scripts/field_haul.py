"""Delivery development. Search lateral stability and pushing contact across obstacle types."""
import field_generation as g
import field_extensions as e
import argparse


def truck(front,back,layers,axles,mount,nose,lead=0,trail=0):
    """A low beam, inboard or terminal powered wheels and a common push surface."""
    if not (front in (2,3) and back in (2,3) and axles in (2,3,4,5)):
        raise ValueError('Axle spacing')
    t=g.Frame()
    f=t.add(1 if front==2 else 63,0,0)
    b=t.add(1 if back==2 else 63,0,1)
    stations=[(f,front,lead),(b,back,trail)]
    if axles in (3,5):
        stations.append((0,0,0))
    if axles>=4:
        stations.extend([(f,1,0),(b,1,0)])
    for beam,i,delta in stations:
        for pos in ((i,i+(front if beam==f else back)) if beam else (2,3)):
            a=t.add(mount,beam,pos) if mount else beam
            t.chain(layers+delta,2,a,0 if mount else pos)
    if nose:
        if nose<0:
            tip=t.add(15,f,0)
            for side in (1,2):
                t.add(-nose,tip,side)
        else:
            t.add(nose,f,0)
    return t.rows


def variants():
    # First compare minimal changes to the strongest approach. Then raise power
    # with more driven axles. A horizontal suspension never raises the chassis.
    for p in [(3,3,5,3,16,16,1,0),(3,3,5,3,16,16,0,1),(3,3,5,3,16,16,-1,0),
              (3,3,5,3,16,16,0,-1),(3,3,5,3,16,-15),(3,3,5,3,16,1),
              (3,3,5,3,16,15),(3,2,5,3,16,16),(2,3,5,3,16,16)]:
        yield p
    for layers in (5,6,4,7,3):
        for axles,spacer,nose in [(4,16,16),(4,0,16),(4,15,16),(4,16,1),(3,0,16),
                                  (4,0,-15),(3,16,-16),(3,16,15),(4,16,27),(2,16,16)]:
            yield 3,3,layers,axles,spacer,nose


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('series')
    ap.add_argument('--limit',type=int,default=24)
    ap.add_argument('--levels',nargs='+',type=int,default=[4,8])
    args=ap.parse_args()
    cat=e.f.w.catalog()
    seen=e.f.historical()
    for lv in args.levels:
        e.prepare(args.series,'delivery/delivery_level'+str(lv),e.tagged(truck,variants()),args.limit,
                    seen,cat,'Vary wheel count by axle, beam length and pusher width around the L4 near miss.')
