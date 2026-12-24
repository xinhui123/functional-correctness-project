"""Transfer flight edits across the two lift objectives using only local, measured outcomes."""
from local_search import DEST, BASE, read_observations, frozen, prepare_ordered


def prepare(target):
    # Crossing the task boundary makes this a guided transfer result.
    source='medium' if target=='hard' else 'hard'
    prefix=[2,2,1,-1 if source=='medium' else 1]
    key='n7/gp'+source[0]
    measured=read_observations([(key+'f',8),(key+'a',4)],prefix,'lift_'+source)
    parents=sorted((r for r in measured if r['outcome']['eligible'] and r['spread']<6),
                   key=lambda r:r['outcome']['score'],reverse=True)[:2]
    root=DEST/('transfer'+target[0])
    root.mkdir(exist_ok=True,parents=True)
    prefix[3]=-1 if target=='medium' else 1
    target_groups=[('n7/gp'+target[0]+arm,n) for arm,n in [('f',8),('a',4)]]
    known=read_observations(target_groups,prefix,'lift_'+target)
    seen={tuple(r['params']) for r in known}
    props=[]
    for dh,ds,dc in [(0,0,0),(.2,0,0),(-.2,0,0),(0,.4,0),(0,-.4,0),
                     (0,0,.03),(0,0,-.03),(-.6,0,0),(.6,0,0)]:
        for r in parents:
            h,s,c=r['params'][4:]
            p=prefix+[round(h+dh,3),round(s+ds,3),round(c+dc,3)]
            if tuple(p) in seen:
                continue
            seen.add(tuple(p))
            props.append(dict(params=p,parent=r['path'],priority=100.-len(props)))
    frozen(root/'origin.json',dict(parents=parents,history=measured,operation='shared engine offsets'))
    frozen(root/'exclude.json',dict(keys=[r['design'] for r in known],geometries=[r['geometry'] for r in known]))
    prepare_ordered(root,'lift_'+target,props,exclusions=root/'exclude.json')


if __name__=='__main__':
    prepare('hard')
    prepare('medium')
