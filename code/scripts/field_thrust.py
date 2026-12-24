"""Measure the effect of thrust layout on payload lift with the supplied H action."""
import field_extensions as e
import argparse


def array(length,arms,layers,tip,piston):
    if length not in (0,1,2,3) or arms not in (2,4) or not 1<=layers<=3:
        raise ValueError('Invalid lift array')
    t=e.g.Frame()
    # Keep the block's local vertical parallel to gravity by mounting nozzles horizontally.
    if piston:
        t.chain(piston,182,0,5)
    post=0
    for j in range(layers):
        if j:
            post=t.add(15,post,4 if j==1 else 0)
        for side in range(arms):
            socket=side if not j else [4,3,1,2][side]
            if length==0:
                t.add(56,post,socket)
                continue
            end=t.add({1:15,2:1,3:63}[length],post,socket)
            t.add(56,end,0)
            for i in range(1,length+1):
                t.add(56,end,i)
                t.add(56,end,i+length)
    if tip:
        base=t.add(15,post,0 if layers>1 else 4)
        if tip>1:
            for k in [1,2,3,4]:
                t.add(15,base,k)
    return t.rows


def options():
    for shape in [(3,2,1,2,0),(3,2,1,0,0),(2,2,1,2,0),(2,2,1,1,0),
                  (1,2,1,1,0),(1,2,1,2,0),(3,4,1,2,0),(2,4,1,2,0),
                  (0,4,1,2,0),(0,2,1,2,0),(0,4,2,1,0),(0,4,2,2,0),
                  (0,4,3,2,0),(0,4,3,1,0),(3,2,2,2,0),(3,2,2,1,0),
                  (3,2,1,1,1),(3,2,1,1,2),(3,2,1,1,3),(2,2,1,1,2),
                  (0,4,1,2,2),(0,4,1,2,3),(1,2,1,2,2),(2,2,1,2,2)]:
        yield shape


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('series')
    ap.add_argument('--limit',type=int,default=16)
    ar=ap.parse_args()
    e.prepare(ar.series,'lift/lift_level1',e.tagged(array,options()),ar.limit,e.f.historical(),
              e.f.w.catalog(),'Test dense symmetric jet banks and contact area on payload height. Preserve H timing.')
