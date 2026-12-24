"""Two families with triangulation across the span and support from the authored banks."""
from mechanism_search import Tree, GAPS


def box(p):
    # Two full-span longitudinal chords with a shorter internal chord under the load.
    # End the under-deck chord before the banks and keep the floor clear.
    r,h,extent,pattern,w,lanes,step,spacing,chord=p
    if not (1<=h<=2 and 1<=extent<r and 1<=lanes<=w and 1<=step<=3):
        raise ValueError('Box dimensions')
    t=Tree()
    deck={0:t.rail(1,r)}
    for side,sign in (('east',1),('west',-1)):
        tip=1
        for x in range(1,w+1):
            tip=t.add(tip,side)
            deck[sign*x]=t.rail(tip,r)
    below={}
    rows=range(-lanes,lanes+1) if pattern==5 else (-lanes,lanes)
    for x in rows:
        upper=deck[x]
        centre=upper[0]
        for _ in range(h):
            centre=t.add(centre,'down')
        lower=below[x]=t.rail(centre,extent)
        face='west' if x<0 else 'east'
        for sign in (-1,1):
            for lo in range(0,extent,step):
                hi=min(lo+step,extent)
                t.brace(lower[sign*lo],upper[sign*hi],face)
                t.brace(lower[sign*hi],upper[sign*lo],face)
            t.brace(lower[sign*extent],upper[sign*r],face)
            t.brace(lower[0],upper[sign*r],face)
            t.brace(lower[sign*extent],upper[sign*(r-1)],face)
            if chord:
                t.brace(lower[sign*extent],upper[0],face)
        t.brace(lower[-extent],lower[extent],'down')
        t.brace(upper[-r],upper[r],'up')
    for y in sorted(set([-extent,0,extent])):
        t.brace(below[-lanes][y],below[lanes][y],'down')
        t.brace(below[-lanes][y],deck[w][y],'north')
        t.brace(below[lanes][y],deck[-w][y],'south')
    for y in range(-(r//spacing)*spacing,r+1,spacing):
        t.brace(deck[-w][y],deck[w][y],'up')
    return dict(name='support',summary='Shallow box girder with crossed webs and clear bearings',checks=[],nodes=t.nodes)


def suspension(p):
    # The centre is open. All vertical posts are seated above the two banks.
    r,h,count,pattern,w,lanes,bearing,spacing,chord=p
    if not 1<=bearing<=r or lanes>w:
        raise ValueError('Bearing location')
    t=Tree()
    deck={0:t.rail(1,r)}
    for side,sign in (('east',1),('west',-1)):
        tip=1
        for x in range(1,w+1):
            tip=t.add(tip,side)
            deck[sign*x]=t.rail(tip,r)
    top={}
    for x in range(-lanes,lanes+1):
        side='west' if x<0 else 'east'
        for end in (-1,1):
            y=end*bearing
            post=deck[x][y]
            for _ in range(h):
                post=t.add(post,'up')
            top[x,end]=post
            t.brace(post,deck[x][end*r],side)
            t.brace(post,deck[x][0],side)
            for k in range(1,count+1):
                i=round(k*(bearing-1)/count)
                t.brace(post,deck[x][end*i],side)
            if pattern==8:
                # Reinforce the load region without a high central tower.
                for offset in (-1,1):
                    if abs(x+offset)<=w:
                        t.brace(post,deck[x+offset][0],side)
        # Keep the top tie outside the drop path.
        if abs(x)>=2:
            t.brace(top[x,-1],top[x,1],'up')
        if chord:
            t.brace(deck[x][-r],deck[x][r],'down')
    for end in (-1,1):
        t.brace(top[-lanes,end],top[lanes,end],'up')
        for side in (-1,1):
            t.brace(top[side*lanes,end],deck[-side*w][end*bearing],'north')
    for y in range(-(r//spacing)*spacing,r+1,spacing):
        t.brace(deck[-w][y],deck[w][y],'down')
    return dict(name='support',summary='Symmetric stayed deck with two braced bearing lines',checks=[],nodes=t.nodes)


def proposals(level):
    half=GAPS[level]//2
    extent=half-1
    options=[
        (5,2,1,1,2,1,0),(8,4,2,2,3,2,1),(6,2,2,1,1,1,1),(7,3,2,2,4,1,1),
        (5,1,2,1,2,2,1),(8,5,3,2,4,1,1),(6,2,3,2,2,1,1),(7,4,3,3,3,1,1),
        (5,2,2,1,3,2,0),(8,3,1,1,2,1,1),(6,1,1,1,2,1,1),(7,2,1,1,3,1,1)]
    for style,h,w,lanes,step,spacing,chord in options:
        if style in (5,6):
            p=[half+2,h,extent,style,w,lanes,min(step,3),spacing,chord]
            d=box(p)
        else:
            p=[half+3,h,min(step,half),style,w,lanes,half+1,spacing,chord]
            d=suspension(p)
        if len(d['nodes'])<=400:
            yield p


def prepare(level):
    from search_extensions import prepare_ordered, BASE
    props=[dict(params=p,priority=24.-i) for i,p in enumerate(proposals(level))]
    print(level,len(props),'candidates',flush=True)
    prepare_ordered(BASE/'n7'/('girder'+level[0]),'support_'+level,props,count=8)


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('levels',nargs='+',choices=('hard','medium','soft'))
    for level in cli.parse_args().levels:
        prepare(level)
