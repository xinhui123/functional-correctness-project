"""Feedback for search only. Primary success remains the native event."""
import math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from field_autonomy.common import check, load
from field_autonomy.signals import clip, xyz, turn
from field_probes import FETCH, DELIVERY, FLY, L0, L1


def bounds(entities,prefab):
    e,=[x for x in entities if x['prefab']==prefab]
    low,high=[np.array([e[side+'_'+k] for k in 'xyz']) for side in ('min','max')]
    check(np.all(np.isfinite([low,high])) and np.all(high>low),'Invalid scene bounds')
    return low,high


def gaps(points,box,padding=0.):
    lo,hi=box
    sep=np.maximum(np.maximum(lo-points,points-hi),0)
    return np.linalg.norm(np.maximum(sep-padding,0),axis=-1)


def coords(rows):
    return np.array([xyz(r) for r in rows])


def axes(rows):
    return Rotation.from_quat([[r['q'+k] for k in 'xyzw'] for r in rows]).as_matrix()


def closest(gap):
    # A small initial gap must not itself be rewarded.
    return clip(1.-float(np.min(gap))/max(.01,float(gap[0])))


def evaluate_samples(rows,s,entities,base):
    name=s['id']
    goal=bounds(entities,9003)
    parts={}
    ball={}
    for row in rows:
        if row['alive']:
            if row['kind']=='part':
                parts.setdefault(row['index'],{})[row['tick']]=row
            elif row['entity_id'] in s['score_targets']:
                ball[row['tick']]=row
    root=parts[0]
    center=coords(root.values())
    diag=base['diag'].copy()
    drift=np.linalg.norm(center[:,(0,2)]-center[0,(0,2)],axis=1)
    if name in (L0,L1):
        pole=next(i for i,b in enumerate(s['base_program']) if str(b['id'])=='41')
        pin=parts[pole]
        rotation=axes(pin.values())
        cp=coords(pin.values())+rotation[:,:,2]
        ext=np.abs(rotation)@np.array([.5,.5,1.])
        g=gaps(cp,goal,ext)
        nearest=int(g.argmin())
        turn_rad=abs(diag['rotation'])
        angle=1.-math.exp(-turn_rad/math.pi)
        gain=closest(g)
        stable=math.exp(-float(drift.max())/1.5)
        agreement=math.exp(-abs(diag['pole']-diag['rotation']))
        progress=(.72*gain+.28*angle)*(.65+.35*stable)*agreement
        features=[gain,angle,stable,agreement]
        diag.update(pole_gap=float(g.min()),max_board_drift=float(drift.max()),
                    near_s=list(pin)[nearest]/100.,axis_turn_deg=math.degrees(turn_rad))
    elif name==FLY:
        g=gaps(center,goal)
        near=int(g.argmin())
        rise=clip((center[:,1].max()-center[0,1]) / max(1.,goal[0][1]-center[0,1]))
        gain=closest(g)
        sideways=float(np.linalg.norm(center[near,(0,2)]))
        aim=1./(1+(sideways/10)**2)
        progress=.65*gain+.22*rise+.13*aim*gain
        features=[gain,rise,aim,clip(sideways/60)]
        diag.update(root_gap=float(g.min()),near_s=list(root)[near]/100.,
                    lateral_at_nearest=sideways,at_nearest=center[near].tolist())
    elif name in (FETCH,DELIVERY):
        path=coords(ball.values())
        lo,hi=bounds(entities,7014)
        radius=float(min(hi-lo)/2.)
        g=np.maximum(0.,gaps(path,goal)-radius)
        nearest=int(g.argmin())
        diag.update(ball_gap=float(g.min()),near_s=list(ball)[nearest]/100.,
                    at_nearest=path[nearest].tolist())
        if name==DELIVERY:
            # Ignore large endpoint displacement away from the gate.
            route=turn(path.tolist())
            closing=1./(1.+float(g.min())/6.)
            approach=closest(g)
            finish=1./(1.+float(g[-1])/6.)
            progress=.46*route+.23*closing+.24*approach+.07*finish
            features=[route,closing,approach,finish]
        else:
            # A grabber pose is its attachment point. Estimate its working tip
            # along local Z, and compare to the surface of the authored ball.
            contacts={}
            for hand in parts.values():
                if next(iter(hand.values()))['block_type']!=27:
                    continue
                ticks=sorted(set(hand)&set(ball))
                if not ticks:
                    continue
                grips=[hand[t] for t in ticks]
                tips=coords(grips)+axes(grips)[:,:,2]
                gap=np.linalg.norm(tips-coords([ball[t] for t in ticks]),axis=1)-radius
                for t,q in zip(ticks,gap):
                    contacts[t]=min(contacts.get(t,math.inf),max(0.,float(q)))
            need=max(.1,goal[0][1]-radius-path[0,1])
            rise=clip((path[:,1].max()-path[0,1])/need)
            late=[q for t,q in contacts.items() if t>=1100]
            near=min(contacts.values(),default=100.)
            held=sum(q<=.6 for q in late)/max(1,len(late))
            contact=math.exp(-near/1.5)
            progress=.44*rise+.26*closest(g)+.15*contact+.15*held
            features=[rise,closest(g),contact,held]
            diag.update(contact_gap=near,late_proximity=held,needed_rise=float(need))
    else:
        raise ValueError('Setting outside the grounded search')
    trace=[clip(base['diag']['motion']/60.),float(base['trace'][1]),*map(float,features)]
    check(len(trace)==6 and all(math.isfinite(x) and 0<=x<=1 for x in trace),'Bad feedback')
    check(math.isfinite(progress) and 0<=progress<=1.000001,'Bad progress')
    return dict(progress=float(clip(progress)),diag=diag,trace=trace,
                prior_progress=base['progress'])


def update(run,key,setting,base):
    from besiegefield_tasks import jsonl
    job=load(run/'trials'/key/'receipt.json')['job']
    samples=jsonl(Path(job['capture_dir'])/'samples.jsonl')
    scene=load(run/'scene_inventory'/(setting['level_name']+'.json'))
    return dict(base,**evaluate_samples(samples,setting,scene,base))
