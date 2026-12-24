"""Trace features for a verified parent. Proxies never determine a win."""
import math
from pathlib import Path
from .common import CFG, check


def clip(z):
    return min(1.,max(0.,z))


def xyz(s):
    return [s[k] for k in 'xyz']


def delta_angle(a,b):
    # Relative twist around world Y, corrected for board motion by the caller.
    ay,ax,az,aw=[a[k] for k in ('qy','qx','qz','qw')]
    by,bx,bz,bw=[b[k] for k in ('qy','qx','qz','qw')]
    sine=by*aw-bw*ay+bx*az-bz*ax
    cosine=ax*bx+ay*by+az*bz+aw*bw
    return math.remainder(2*math.atan2(sine,cosine),2*math.pi)


def turn(points):
    # Monotone path coordinates on the centerline with local continuity.
    path=[(0,15),(0,20),(2,25),(7,30),(14,31),(21,30),(28,28),(33,24),
          (33,18),(31,12),(29,7),(28.28,2)]
    next_gate=1
    best=0.
    for x,y,z in points:
        if y>7 or y<-1:
            continue
        if next_gate<len(path) and math.dist((x,z),path[next_gate])<=6:
            next_gate+=1
        if next_gate<len(path):
            best=max(best,(next_gate-1+clip(1-math.dist((x,z),path[next_gate])/12))/(len(path)-1))
        else:
            best=1.
    return best


def extract(samples,s):
    kind=CFG['family_adapters'][s['id']]
    parts={}
    ball={}
    for r in samples:
        if not r['alive']:
            continue
        tick=r['tick']
        if r['kind']=='part':
            parts.setdefault(r['index'],{})[tick]=r
        elif r['entity_id'] in s['score_targets']:
            ball[tick]=xyz(r)
    root=list(parts[0].values())
    shift=math.dist(xyz(root[0]),xyz(root[-1]))
    diag={'motion':shift,'root_y':root[-1]['y']}
    if kind=='turn':
        points=list(ball.values())
        frac=turn(points)
        closest=min(math.dist(pt,[28.285,3,2]) for pt in points)
        carry=math.dist(xyz(root[-1]),points[-1])
        zmax=max(p[2] for p in points)
        v=[frac,clip(1-closest/38),clip(zmax/35),clip(1-carry/15)]
        progress=.8*frac+.15*v[1]+.05*v[3]
        diag.update(route=frac,goal_gap=closest,remaining_contact_gap=carry)
    elif kind=='extract':
        grip=next((m for m in parts.values() if next(iter(m.values()))['block_type']==27),{})
        gaps=[(t,math.dist(ball[t],xyz(r))) for t,r in grip.items() if t in ball]
        gap=min((d for t,d in gaps),default=50.)
        together=sum(d<=3 and t>=1100 for t,d in gaps)/max(1,sum(t>=1100 for t,d in gaps))
        rise=max(v[1] for v in ball.values())-next(iter(ball.values()))[1]
        end=list(ball.values())[-1][1]
        alignment=min((math.hypot(r['x'],r['z']-16) for t,r in grip.items() if 80<=t<=1100),default=30.)
        v=[clip(rise/12.4),clip(1-gap/19),clip(1-alignment/15),together]
        progress=.55*v[0]+.2*v[1]+.1*v[2]+.1*v[3]+.05*clip((end-3.6)/12.4)
        diag.update(ball_rise=rise,grip_distance=gap,alignment=alignment,retention=together)
    elif kind=='ascent':
        y0=parts[0].get(100,root[0])['y']
        active=[r for r in root if r['tick']>=100] or [root[-1]]
        target=160 if s['level']==1 else 140
        gain=max(r['y'] for r in active)-y0
        approach=max(clip(1-math.dist(xyz(r),(0,target,0))/target) for r in active)
        drift=math.hypot(root[-1]['x'],root[-1]['z'])
        fraction=sum(r['y']>y0+.2 for r in active)/len(active)
        v=[clip(gain/target),clip(drift/10),fraction,clip((root[-1]['y']-y0)/target)]
        progress=clip(gain/.1)*(.55*v[0]+.2*approach+.1*fraction+.1*v[3]+.05*(1-v[1]))
        diag.update(rise=gain,drift=drift,airborne=fraction)
    else:
        def twist(tid):
            idx=next(i for i,b in enumerate(s['base_program']) if b['id']==str(tid))
            joint=parts[idx]
            ticks=sorted(set(joint)&set(parts[0]))
            increments=[delta_angle(joint[i],joint[j])-delta_angle(parts[0][i],parts[0][j])
                        for i,j in zip(ticks,ticks[1:]) if i>=12]
            return sum(increments),sum(map(abs,increments))
        drive,_=twist(39)
        target,abs_turn=twist(51)
        pole,_=twist(41)
        v=[clip(abs(drive)/12),clip(abs(target)/6),clip(abs(pole)/6),
           clip(abs(target)/max(.1,abs_turn))]
        progress=.7*clip(abs(target)/2)+.2*clip(abs(pole)/2)+.1*v[3]
        diag.update(drive=drive,rotation=target,pole=pole)
    trace=[clip(shift/60),clip(max(r['speed'] for r in root)/40),*v]
    check(all(math.isfinite(q) for q in [*trace,*diag.values()]),'Nonfinite trace')
    return dict(progress=progress,trace=trace,diag=diag)
