"""Prospective common measurement pools for search-updater swaps.

No time deadline. Use the finite, fixed group schedule and the existing STOP,
observer, saved-state and foreground guards. Do not edit historical plans.
"""
from __future__ import annotations
import argparse
import csv
from contextlib import redirect_stdout
import io
import hashlib
from pathlib import Path
import random
import time

import machine_campaign as m
import field_study as field
from field_haul import truck
from search_comparison import frozen, TRACKING, PROPOSALS
from search_results import ROOT, FAST, read, sha, csv_text, write
from run_search_group import preserve_camera_failure, LoaderError

LAB=FAST/'rsitest'
DOC=ROOT/'reports/rsi_20261223'
HISTORY=ROOT/'reports/overnight_20261222'
WIDTH=8
SEED=312907
ALLOWED=('lift','delivery')
LEVELS={'lift':('hard','medium','hard','medium','hard','medium','hard','medium','hard','medium','hard','medium'),
        'delivery':(1,3,1,3,2,4,8,2,4,8,4,8)}


def folder(family,i):
    if not 0<=i<len(LEVELS[family]):
        raise ValueError('Bad group')
    if family=='lift':
        return LAB/('lift%02d'%i)
    return LAB/'field'/('rsi%02d__delivery_level%d'%(i,LEVELS[family][i]))


def stable_seed(name):
    return int(hashlib.sha256((str(SEED)+name).encode()).hexdigest()[:12],16)


def proposals(i):
    # Calibration and query rails have disjoint half-lengths. The query
    # additionally permits a radial layout. No earlier measured controls.
    level=LEVELS['lift'][i]
    hard=level=='hard'
    rng=random.Random(stable_seed('lift'+str(i)))
    if i<4:
        frames=[(1,2,1),(2,2,1),(2,4,3),(3,2,3)]
    else:
        frames=[(1,2,0),(2,2,2),(3,2,2),(0,1,0)]
        if i in (6,7,10,11):
            frames[1:3]=[(2,4,2),(3,4,4)]
    for repetition in range(7):
        block=[]
        for index,(n,stride,radius) in enumerate(frames):
            for side in (0,1):
                ties=1 if not n or not radius else (rng.choice((1,3)) if hard else rng.choice((-1,-2)))
                if n and not hard and radius==0:
                    ties=-1
                if side==0:
                    gap=rng.uniform(168,192) if hard else rng.uniform(166,180)
                    tilt=rng.choice((0.,-.05,.05,.15,-.15))
                    shift=rng.uniform(-.36,.36)
                else:
                    gap=rng.uniform(159,202) if hard else rng.uniform(161,199)
                    tilt=rng.choice((-5.,-2.,-.5,0.,.5,2.,5.))
                    shift=rng.uniform(-5.,5.)
                if not n:
                    # Small offsets of the cardinal stations are legal edits.
                    radius_value=round(rng.uniform(.001,.065),4)
                else:
                    radius_value=radius
                params=[n,stride,radius_value,ties,round(gap,2),round(shift,2),tilt]
                block.append(dict(params=params,priority=1.))
        rng.shuffle(block)
        yield from block


def vehicles(i):
    # Use front and rear beam length together as the layout split.
    rng=random.Random(stable_seed('delivery'+str(i)))
    lengths=[(3,3),(2,2)] if i<4 else [(3,2),(2,3)]
    seen=set()
    for _ in range(22):
        batch=[]
        for front,back in lengths:
            for axles in (2,3,4,5):
                w=rng.choice((3,4,5,6,7))
                attach=rng.choice((0,15,16,16))
                nose=rng.choice((1,15,16,16,-15,-16,27))
                lead,trail=rng.choice(((0,0),(0,1),(1,0),(-1,0),(0,-1)))
                p=(front,back,w,axles,attach,nose,lead,trail)
                if p not in seen:
                    seen.add(p)
                    batch.append((list(p),truck(*p)))
        rng.shuffle(batch)
        yield from batch


def archive():
    seen=set()
    with (HISTORY/'overlap.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            seen.add(r['geometry'])
    seen.update(r['geometry'] for r in read(FAST/'fit1/observations.json'))
    seen.update(field.historical())
    for p in [*FAST.glob('n8/*/plan.json'),*(FAST/n/'plan.json' for n in ('sky1','sky17','r1','flight','cars'))]:
        seen.update(r['geometry'] for r in read(p)['entries'] if r.get('geometry'))
    from machine_estimator import geometry
    for p in (FAST/'all1').glob('*/receipt.json'):
        seen.add(geometry(read(p)['job']['machine_bsg'])[0])
    for n in ['xbrace','chiral']:
        seen.add(geometry(FAST/n/'source.bsg')[0])
    return seen


def task(i):
    return 'delivery/delivery_level'+str(LEVELS['delivery'][i])


def schedule(family,i):
    group=folder(family,i)
    if family=='lift':
        plan=m.verified(group)
        entries=[r for r in plan['entries'] if 'skip' not in r]
        if plan['request']['settings']!=['lift_'+LEVELS['lift'][i]] or plan['request']['seed']!=TRACKING:
            raise ValueError('Tracking or setting mismatch')
    else:
        field.ROOT=LAB/'field'
        plan=field.verify(field.w.catalog()[task(i)],'rsi%02d'%i)
        entries=plan['entries']
    if len(entries)!=WIDTH or len({r['geometry'] for r in entries})!=WIDTH:
        raise ValueError('Unexpected pool width')
    out=[]
    for e in entries:
        slot=str(e['slot'] if family=='lift' else e['index'])
        receipt=group/slot/'receipt.json'
        info=read(receipt)
        uid=info['job']['prepared_sha256']
        if uid!=e.get('prepared_sha256',e.get('sha')) or sha(info['job']['prepared_bsg'])!=uid:
            raise ValueError('Blueprint changed')
        out.append(dict(family=family,block=i,level=LEVELS[family][i],slot=slot,
                        receipt=receipt.relative_to(ROOT).as_posix(),geometry=e['geometry'],params=e['params'],
                        blueprint=uid,parts=e['parts']))
    return out


def plan(family,last):
    LAB.mkdir(exist_ok=True)
    seen=archive()
    field.ROOT=LAB/'field'
    cat=field.w.catalog() if family=='delivery' else None
    for i in range(last):
        group=folder(family,i)
        group.mkdir(exist_ok=True,parents=True)
        if not (group/'plan.json').exists():
            if family=='lift':
                exclusion=group/'blocked.json'
                frozen(exclusion,dict(keys=[],geometries=sorted(seen)))
                with redirect_stdout(io.StringIO()):
                    m.plan(group,['lift_'+LEVELS[family][i]],WIDTH,TRACKING,'ranked',FAST/'fit1/observations.json',
                           proposal_seed=PROPOSALS,exclusions=exclusion,expanded=True,proposals=list(proposals(i)))
            else:
                field.plan(cat[task(i)],{},WIDTH,series='rsi%02d'%i,proposals=vehicles(i),
                          excluded=seen,source=__file__,context={'group':i,'seed':SEED})
        entries=schedule(family,i)
        if {r['geometry'] for r in entries} & seen:
            raise ValueError('Overlap at '+str(group))
        seen.update(r['geometry'] for r in entries)
        frozen(group/'roster.json',entries)
        print('Ready',family,i,len(entries),[e['parts'] for e in entries],flush=True)


def stop(group):
    for p in (FAST,LAB,group):
        m.native.ensure_not_stopped(p)


def record(msg):
    text=m.native.now()+' '+msg
    with (LAB/'progress.txt').open('a',encoding='utf8') as f:
        f.write(text+'\n')
    print(text,flush=True)


def run_lift(group,entry):
    path=ROOT/entry['receipt']
    for attempt in range(2):
        stop(group)
        if read(path)['status']!='prepared':
            raise RuntimeError('Check existing launch at '+str(path))
        try:
            m.run_trials(group,'buildarena',[entry['slot']])
        except (LoaderError,TimeoutError):
            if attempt==0 and read(path)['status']=='prepared':
                time.sleep(3)
                continue
            raise
        except RuntimeError as exc:
            if not preserve_camera_failure(path,exc):
                raise
            from types import SimpleNamespace as NS
            r=read(path)
            j=r['job']
            m.adapter.evaluate(group,path.parent,NS(task=j['category'],level=j['level'],limit=400),
                               NS(key=r['design_key']),r['tracking_seed'],None)
        return


def run_delivery(game,cat,group,entry):
    path=ROOT/entry['receipt']
    r=read(path)
    j=r['job']
    if r['status']!='prepared' or game.bridge.command('ping')['simulating']:
        raise RuntimeError('Check existing launch at '+str(path))
    original=game.ui.click
    def logged(key,*,hold=None):
        if key=='POS_START_SIMU' and r['status']=='prepared':
            if 'capture_dir' not in j or not (Path(j['capture_dir'])/'before_screen.png').exists():
                raise RuntimeError('No pre-start evidence')
            stop(group)
            r.update(status='pending',started_at=m.native.now())
            m.native.write(path,r)
        original(key,hold=hold)
    game.ui.click=logged
    try:
        game.evaluate(j,cat[r['task']])
    finally:
        game.ui.click=original
    if r['status']!='pending':
        raise RuntimeError('No Field launch')
    r.update(status='scored',scored_at=m.native.now())
    m.native.write(path,r)


def measure(family,first,last):
    from contextlib import ExitStack
    if not 0<=first<last<=12 or first<4<last:
        raise ValueError('Run calibration and frozen queries separately')
    field.ROOT=LAB/'field'
    with m.native.console.exclusive_runner(FAST),m.keep_desktop_awake(),m.scenes.automatic(True),ExitStack() as stack:
        session=None
        log=stack.enter_context((LAB/'engine.txt').open('a',encoding='utf8'))
        for i in range(first,last):
            group=folder(family,i)
            stop(group)
            entries=schedule(family,i)
            if entries!=read(group/'roster.json'):
                raise ValueError('Roster changed')
            if first>=4:
                from recursive_experiment import verify_commit
                verify_commit(family,i,entries)
            for row in entries:
                path=ROOT/row['receipt']
                status=read(path)['status']
                if status=='scored':
                    continue
                if status!='prepared':
                    raise RuntimeError('Review before resuming '+str(path))
                stop(group)
                record(f"Starting {family} {i} {row['slot']}")
                with redirect_stdout(log):
                    if family=='lift':
                        run_lift(group,row)
                    else:
                        if not session:
                            cat=field.w.catalog()
                            config=read(m.profile.LOCAL_CONFIG)
                            cal=dict(screen=config['screen'],positions={k:config['positions'][k] for k in field.suite.UI_CONTROLS})
                            manifest=dict(game_root=config['game_root'],ui_calibration=cal,capture_profile=field.w.CAPTURE_PROFILE)
                            (field.ROOT/'physics_evaluation').mkdir(exist_ok=True,parents=True)
                            session=stack.enter_context(field.online.Game(field.ROOT,manifest))
                            m.checked_movement_input(session)
                        run_delivery(session,cat,group,row)
                log.flush()
                if read(path)['status']!='scored':
                    raise RuntimeError('Unscored launch '+str(path))
                record(f"Recorded {family} {i} {row['slot']}")
    record(f'Completed {family} blocks {first} to {last-1}')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['plan','run'])
    cli.add_argument('family',choices=ALLOWED)
    cli.add_argument('first',type=int)
    cli.add_argument('last',type=int)
    a=cli.parse_args()
    if a.mode=='plan':
        plan(a.family,a.last)
    else:
        measure(a.family,a.first,a.last)
