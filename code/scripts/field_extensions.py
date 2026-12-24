"""Additional, separately charged series for development on the supplied BesiegeField levels.

Every recipe still goes through the released program validator, native compiler, and
the same Windows observer. Plans are immutable after compilation.
"""
from pathlib import Path
import argparse
from collections import defaultdict
import itertools
import math
import numpy as np

import field_generation as g
import field_study as f

ROOT=f.ROOT
read=f.read


def catalog_history(task):
    history=[]
    for p in sorted(ROOT.glob('*/plan.json')):
        plan=read(p)
        if plan['task']!=task:
            continue
        for e in plan['entries']:
            path=p.parent/str(e['index'])/'receipt.json'
            r=read(path)
            if r['status']!='scored':
                continue
            j=r['job']
            cap=Path(j['capture_dir'])
            if (e['sha']!=f.native.digest(j['prepared_bsg']) or
                e['geometry']!=f.m.car_features(j['program'])[0] or
                read(cap/'analysis.json')!=j['analysis'] or read(cap/'outcome.json')['token']!=j['id']):
                raise ValueError('Inconsistent source '+str(path))
            a=j['analysis']
            history.append(dict(source=path.relative_to(ROOT).as_posix(),hash=f.native.digest(path),
                geometry=e['geometry'],params=e['params'],trial=e['index'],parts=e['parts'],
                score=a['score'],won=a['native_scene_win'],series=plan.get('series','initial')))
    return history


def program(row):
    if f.native.digest(ROOT/row['source'])!=row['hash']:
        raise ValueError('Changed parent receipt')
    return read(ROOT/row['source'])['job']['program']


def prepare(series,task,proposals,budget,seen,cat,context,*,repeat=False):
    s=cat[task]
    hist=catalog_history(task)
    exclude=set() if repeat else {q['geometry'] for q in hist}
    path=f.folder(task,series)
    plan=f.plan(s,seen,budget,series=series,proposals=proposals,excluded=exclude,source=__file__,
                context=dict(decision=context,prior=hist,repeat=repeat))
    if read(path/'screen.json').get('context',{}).get('decision')!=context:
        raise ValueError('Choose a fresh label for a different decision')
    print(path.name,len(plan['entries']),'ready',plan['errors'],'rejected',
          sum(bool(e['historical_matches']) for e in plan['entries']),'archive matches',flush=True)


def twin(arm,front,anchor,springs,stop,mass=1,h=2,spread=3,lip=1,lock=0):
    """Symmetric outboard springs, rear reaction mass and an open centreline."""
    if not (1<=arm<=2 and 1<=front<=6 and 1<=anchor<=9 and 1<=springs<=11 and
            0<=stop<=4 and 1<=h<=4 and 0<=mass<=3 and spread in (2,3)):
        raise ValueError('Bad launcher layout')
    t=g.Frame()
    aft=t.chain(arm,63,0,1)
    fore=t.add(63,0,0)
    if front>3:
        fore=t.add(63,fore,0)
    if mass:
        t.chain(mass,35,aft,0)
        t.chain(mass,35,fore,0)
    axle=t.chain(h,15,0,4)
    hinge=t.add(5,axle,3)
    lever=[]
    for i in range(arm):
        lever.append(t.add(63,hinge if not i else lever[-1],0))
    cup=t.add(30,lever[-1],9)
    t.add(36,cup,0)
    if stop:
        post=t.chain(stop,15,axle,0)
        # One short stopper over the hinge. No block ahead of the boulder path.
        stop_arm=t.add({1:15,2:1,3:63}[lip],post,3)
    # All attachments and spring endpoints are native sockets. Position the anchor
    # symmetrically on the two posts. Keep lines on the same lateral side.
    for sign in [0,1]:
        branch=t.add(63,fore,(front-1)%3+1+sign*3)
        weight=t.add(35,branch,0) if mass else branch
        lateral=t.add(63,0,sign+2)
        t.line(7,weight,0,lateral,0)
        t.line(7,lateral,0,aft,0)
        t.line(7,lateral,0,axle,0)
        tower=t.add(63,branch,6+spread)
        upper=t.add(63,tower,0) if anchor>3 else tower
        if anchor>6:
            upper=t.add(63,upper,0)
        t.line(7,lateral,0,upper,0)
        t.line(7,aft,1+(1-sign)*3,upper,0)
        t.line(7,fore,0,upper,0)
        if stop:
            t.line(7,lateral,0,post,0)
            if lock:
                t.line(7,lateral,0,stop_arm,lip+lip*sign)
                t.line(7,upper,0,post,0)
        for n in range(springs):
            i=n%(3*arm)
            a=lever[-1-i//3]
            b=3-i%3+(1-sign)*3
            # Cycle through distinct anchor sockets to avoid duplicate links.
            end=(anchor-1)%3+1+sign*3
            if (n//(3*arm))%2:
                end=7+(anchor-1)%3
            if n//(3*arm)>=2:
                end=(anchor-1)%3+1+(1-sign)*3
            if n>=9*arm:
                raise ValueError('Duplicate springs')
            t.line(9,a,b,upper,end)
    return t.rows


def twins():
    # The released validator imposes a 9.5-high volume. Linear links and the
    # initial build height constrain the geometry, so use the bottom three sockets.
    return [(arm,z,3,count,stop,mass,1,3) for arm,z,count,stop,mass in [
        (2,3,5,0,2),(2,3,8,2,2),(2,4,6,2,1),(1,2,5,0,3),
        (2,2,10,0,1),(2,5,10,2,1),(1,2,7,2,2),(2,3,3,2,2),
        (2,3,6,2,2),(2,1,7,0,2),(2,3,8,0,2),(1,2,3,0,1),
        (2,4,8,0,2),(1,4,6,2,3),(2,2,2,0,1),(2,4,4,2,2)]]


def tall_rejected_proposals():
    """Earlier candidates retained for reproducing the failed size screen."""
    return [(arm,z,anchor,count,stop,mass,h,3) for arm,z,anchor,count,stop,mass,h in [
        (2,3,6,5,0,2,2),(2,3,6,8,3,2,2),(2,4,9,6,2,1,3),(1,2,6,5,0,3,2),
        (2,2,8,10,0,1,2),(2,5,6,10,2,3,2),(1,2,6,7,3,2,2),(2,3,6,3,2,2,2),
        (2,3,6,6,4,2,2),(2,1,6,7,0,2,2),(2,3,8,8,0,2,2),(1,2,7,3,0,1,2),
        (2,4,7,8,0,2,3),(1,4,6,6,2,3,2),(2,2,6,2,0,1,2),(2,4,5,4,2,2,1)]]


def road(length,axles,layers,spacer,nose,difference=0,pitch=0,front_layers=0):
    """Low vehicle with load spread across axles and optional suspension in the axle."""
    if not (length in (2,3) and axles in (2,3) and 1<=layers<=10 and
            spacer in (0,1,15,16,41) and nose in (0,1,15,16,27,35,63) and min(layers,layers+difference)>0):
        raise ValueError('Vehicle dimensions')
    t=g.Frame()
    front=t.add(1 if length==2 else 63,0,0)
    rear=t.add(1 if length==2 else 63,0,1)
    # The rear end points in -Z, so its two sockets exchange left and right.
    ax=[(front,length,length*2),(rear,length*2,length)]
    if axles==3:
        ax.append((0,2,3))
    for root,left,right in ax:
        for socket,delta in ((left,0),(right,difference)):
            post=t.add(spacer,root,socket) if spacer else root
            count=front_layers if front_layers and root==front else layers
            if count+delta<1:
                raise ValueError('At least one wheel is required per station')
            t.chain(count+delta,2,post,0 if spacer else socket)
    end=front
    if nose:
        end=t.add(nose,front,0)
    if pitch==1:
        t.add(15,end,{1:6,15:3,16:3,35:3,63:9}[nose])
    if pitch==2:
        t.add(27,end,0)
    return t.rows


def roads(turn=False):
    if turn:
        # Differential drive with inner right wheels. Test both signs because tyre slip
        # can matter as much as the ideal rolling radius.
        return [(length,axles,layers,spacer,nose,delta,0) for length,axles,layers,spacer,nose,delta in [
            (3,3,5,16,16,-2),(3,3,5,15,27,-1),(2,2,5,16,16,-2),(3,2,5,1,1,-1),
            (3,3,5,16,27,-1),(3,2,5,0,16,-1),(2,3,4,16,1,-2),(3,3,4,15,16,1),
            (3,3,6,16,15,-2),(2,3,5,16,16,-2),(2,3,4,1,27,-1),(3,2,5,15,1,-2)]]
    return [(3,3,5,16,16),(3,3,4,16,16),(3,3,5,1,16),(3,3,4,15,1),
            (3,3,5,0,16),(3,3,5,16,27),(3,3,4,1,15,0,1),(3,2,5,16,16),
            (3,3,6,16,16),(3,3,4,16,1,0,2),(3,3,4,0,1,0,1),(2,3,4,15,27),
            (3,3,5,16,16,0,1),(2,3,5,16,16),(2,3,4,41,16),(2,2,6,15,16),
            (3,3,4,16,0),(3,3,4,16,35),(3,3,5,15,16,0,0,4)]


def tagged(fn,params):
    for p in params:
        yield dict(mechanism=fn.__name__,values=p),fn(*p)


def transfer(source,ids,targets,series):
    cat=f.w.catalog()
    seen=f.historical()
    rows={q['trial']:q for q in catalog_history(source[1]) if q['series']==source[0]}
    selected=[rows[i] for i in ids]
    for target in targets:
        if source[1].split('/')[0]!=target.split('/')[0]:
            raise ValueError('Transfer only between compatible family levels')
        def inputs():
            for row in selected:
                yield dict(mechanism='transfer',parent=row),program(row)
        prepare(series,target,inputs(),len(selected),seen,cat,dict(method='cross-level transfer',parents=selected))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=('twins','transfer','roads'))
    ap.add_argument('series')
    ap.add_argument('--source',nargs=2)
    ap.add_argument('--indices',type=int,nargs='+')
    ap.add_argument('--names',nargs='+')
    ap.add_argument('--limit',type=int,default=12)
    args=ap.parse_args()
    if args.mode=='roads':
        cat=f.w.catalog()
        seen=f.historical()
        for name in (args.names or ['delivery/delivery_level3','delivery/delivery_level9']):
            prepare(args.series,name,tagged(road,roads(name.endswith('level9'))),args.limit,seen,cat,
                    'Test axle spacing, suspension, wheel layers and the geometry of contact with the ball.')
    if args.mode=='twins':
        cat=f.w.catalog()
        seen=f.historical()
        for name in (args.names or ['catapult/catapult_level1']):
            prepare(args.series,name,tagged(twin,twins()),args.limit,seen,cat,
                    'Test paired outboard towers against the early loss of the boulder and rotation of the base.')
    if args.mode=='transfer':
        if not (args.source and args.indices and args.names):
            ap.error('Use --source SERIES TASK, --indices 0 1 and --names TASK ...')
        transfer(args.source,args.indices,args.names,args.series)
