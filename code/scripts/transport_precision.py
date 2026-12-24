"""Matched controller probes. Optimize the destination and distinguish the distance-only indicator."""
from transport_study import FAST, read, stats, check_aligned
from search_extensions import prepare_ordered,campaign,native,frozen


def studies():
    # Keep fixed steering. Pair a braking command with continued motion through the target.
    soft=[[2,3,2,0,angle,hold,0,0,-4] for angle,hold in [(48.8,142),(49.2,141),(49.0,140),(49.1,143)]]
    yield 'steers','soft',soft
    yield 'ranges','soft',[q[:5]+[1000]+q[6:] for q in soft]
    yield 'preciseh','hard',[[4,4,4,2,angle,forward,back,0,0] for angle,forward,back in [
             (44.8,146,143),(44.3,146,144),(44.1,148,147),(45.0,149,147),
             (44.6,147,143),(44.7,148,145),(44.4,146,146),(44.5,145,145)]]


def prepare():
    for key,level,params in studies():
        parent=FAST/'n7'/('brake'+level[0])
        evidence=[]
        for q in campaign.verified(parent)['entries']:
            if q.get('skip'):
                continue
            path=parent/q['slot']/'receipt.json'
            r=read(path)
            if r['status']!='scored':
                raise ValueError('Unobserved controller')
            check_aligned(r['job'])
            evidence.append(dict(params=q['params'],source=path.relative_to(FAST).as_posix(),
                                 sha=native.digest(path),stats=stats(r['job'])))
        dest=FAST/'n7'/key
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest/'intent.json',dict(parents=evidence,diagnostic=key=='ranges',goal=(
            'Drive through the waypoint. Measure overshoot sensitivity of the native displacement metric.'
            if key=='ranges' else 'Stop at target, including final return on the hard task.')))
        plan=prepare_ordered(dest,'transport_'+level,
             [dict(params=p,priority=12.-i) for i,p in enumerate(params)],count=len(params))
        for q in plan['entries']:
            if not q.get('skip'):
                check_aligned(read(dest/q['slot']/'receipt.json')['job'])


if __name__=='__main__':
    prepare()
