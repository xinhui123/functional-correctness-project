"""Combine two measured edits for a higher first flight."""
import argparse
from itertools import product
import field_extensions as e
from field_generation import Frame
from field_pivot import pivot


def struts(count,lip,stage,front,pads,extension,anchor=3):
    """Brace the arm arrest bar and fit deep undercarriage columns."""
    if extension not in (0,1,2) or not 1<=pads<=3:
        raise ValueError('Unsupported arrangement')
    t=Frame(pivot(count,lip,0,stage,0,anchor,front))
    indices=[0,1,3] if pads==3 else [0,1] if pads==2 else [0]
    for i in indices:
        a=t.add(63,i,5 if i==0 else 12)
        t.add(35 if extension==1 else 15,a,0)
    if extension==2:
        for k in (3,6):
            t.add(35,2,k)
    return t.rows


def inputs():
    for n,h,stage,front in [(8,2,1,3),(8,1,1,3),(9,1,1,3),(8,2,0,3),
                            (9,2,1,3),(7,1,1,3),(8,1,1,2),(8,2,1,2),
                            (10,1,0,3),(7,2,0,3),(6,2,1,3),(8,1,2,3)]:
        for pads,ext in [(3,0),(3,1),(1,0),(2,2)]:
            yield n,h,stage,front,pads,ext


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('series')
    ap.add_argument('--limit',type=int,default=24)
    args=ap.parse_args()
    e.prepare(args.series,'catapult/catapult_level1',e.tagged(struts,inputs()),args.limit,e.f.historical(),
              e.f.w.catalog(),'Favor release angle. Combine the arrest bar from pivot1 with the frame1 undercarriage.')
