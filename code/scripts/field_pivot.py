"""Change stop rigidity and arrest point without changing the released input protocol."""
import field_extensions as e
import argparse


def pivot(count,lip,rear,stage,shift,anchor,front=3):
    """Triangulate both sides of an arrest bar and sample different cup offsets."""
    tree=e.g.Frame(e.twin(2,front,anchor,count,2,2,1,3,lip,0))
    rows=tree.rows
    idx=lambda kind:[b['order_id'] for b in rows if b['id']==str(kind)]
    bucket,=idx(30)
    rows[bucket]['bp_id']=9-shift
    stop=bucket+4
    post=stop-1
    hinge,=idx(5)
    pivot=hinge-1
    if rows[stop]['parent']!=post:
        raise ValueError('Unexpected pivot construction')
    sides=[b['order_id'] for b in rows if b.get('parent')==0 and b['id']=='63' and b['bp_id'] in (2,3)]
    for sign,side in enumerate(sides):
        hook=lip+sign*lip
        leg=tree.add(63,side,9)
        tree.line(7,leg,0,stop,hook)
        tree.line(7,leg,0,post,1+sign)
        tree.line(7,leg,0,1,3+(1-sign)*3)
        if stage>=1:
            tree.line(7,leg,0,pivot,1+sign)
            tree.line(7,side,0,stop,hook)
            tree.line(7,side,0,2,3+(1-sign)*3)
        if stage>=2:
            tree.line(7,leg,0,2,1+(1-sign)*3)
            tree.line(7,1,3+(1-sign)*3,stop,hook)
        if rear:
            tree.add(35,2,3+(1-sign)*3)
    return tree.rows


def choices():
    for shift,lip,stage in [(0,1,1),(0,2,1),(1,1,1),(0,1,2),(0,2,0),(1,2,1),(0,1,0),(1,1,0)]:
        for n,rear,anchor in [(8,1,3),(6,0,3),(10,0,3),(8,0,2)]:
            yield n,lip,rear,stage,shift,anchor


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('series')
    cli.add_argument('--limit',type=int,default=16)
    a=cli.parse_args()
    e.prepare(a.series,'catapult/catapult_level1',e.tagged(pivot,choices()),a.limit,e.f.historical(),
              e.f.w.catalog(),'Stiffen the arrest bar or shift the boulder seat to change the angle at release.')
