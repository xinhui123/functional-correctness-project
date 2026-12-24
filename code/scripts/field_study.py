"""BesiegeField development sweep. Use original offline validation and the native Windows monitor."""
from pathlib import Path
import argparse
from datetime import datetime
from contextlib import ExitStack
from uuid import uuid4
import csv
import io
import json
import re
import time

import besiegefield_tasks as tasks
import besiegefield_windows_tasks as w
import besiegefield_online as online
import besiegefield_suite as suite
import machine_campaign as m
import field_generation
from search_comparison import BASE, frozen, native
from search_results import BFSOL, REPORT, write, csv_text
from run_search_group import check_deadline, record

ROOT=BASE/'field'
ARCHIVE=native.read
read=native.read


def historical():
    data=read(BFSOL)
    seen={}
    for job in data['jobs']:
        for rev in job['revisions']:
            if rev.get('analysis') and rev.get('program'):
                geom=m.car_features(rev['program'])[0]
                seen.setdefault(geom,[]).append(rev['id'])
    return seen


def folder(name,series=''):
    if not re.fullmatch(r'([a-z]+)_level[0-9]+',name.split('/')[-1]) or name.count('/')!=1:
        raise ValueError('Expected the catalog name of a supplied level')
    if series and not re.fullmatch('[a-z][a-z0-9]{0,11}',series):
        raise ValueError('Expected a short series name')
    return ROOT/((series+'__' if series else '')+name.split('/')[1])


def plan(setting,seen,budget,*,series='',proposals=None,excluded=(),source=None,context=None):
    task=setting['id']
    dest=folder(task,series)
    dest.mkdir(exist_ok=True,parents=True)
    if (dest/'plan.json').exists():
        return verify(setting,series)
    if proposals is None:
        proposals=field_generation.proposals(setting)
    if not 1<=budget<=64:
        raise ValueError('Invalid physical budget')
    choices=[]
    rejected=[]
    shapes=set()
    for i,(params,tree) in enumerate(proposals):
        if i>=320:
            break
        if not 2<=len(tree)<=80:
            rejected.append(dict(params=params,error='outside part limit',count=len(tree)))
            continue
        geom=m.car_features(tree)[0]
        if geom in shapes or geom in excluded:
            continue
        shapes.add(geom)
        try:
            tasks.validate(tree,setting)
        except ValueError as e:
            if not str(e).startswith('Original geometric validator:'):
                raise
            rejected.append(dict(params=params,geometry=geom,error=str(e)))
            continue
        choices.append(dict(params=params,tree=tree,geometry=geom,overlap=seen.get(geom,[])))
        if sum(not v['overlap'] for v in choices)>=budget:
            break
    chosen=sorted(choices,key=lambda v:bool(v['overlap']))[:budget]
    native.write(dest/'screen.json',dict(choices=choices,invalid=rejected,context=context))
    if not chosen:
        raise ValueError('No legal candidate '+task)
    entries=[]
    for i,c in enumerate(chosen):
        path=dest/str(i)/'receipt.json'
        if path.exists():
            r=read(path)
            if r['job']['program']!=c['tree'] or r['geometry']!=c['geometry']:
                raise ValueError('Partial build mismatch')
        else:
            job=tasks.compile_candidate(c['tree'],setting,path.parent,'ms'+uuid4().hex[:12],ground=0.)
            r=dict(status='prepared',job=job,task=task,geometry=c['geometry'])
            native.write(path,r)
        j=r['job']
        entries.append(dict(index=i,params=c['params'],geometry=c['geometry'],parts=j['parts'],
                            sha=j['prepared_sha256'],historical_matches=c['overlap']))
    native.write(dest/'plan.json',dict(entries=entries,task=task,asset=setting['level_sha256'],
                 series=series,settings=m.digest(setting),generator=native.digest(source or field_generation.__file__),
                 screening=native.digest(dest/'screen.json'),budget=budget,errors=len(rejected)))
    return verify(setting,series)


def verify(setting,series=''):
    name=setting['id']
    dest=folder(name,series)
    plan=read(dest/'plan.json')
    if (plan['task']!=name or plan.get('series','')!=series or plan['asset']!=setting['level_sha256'] or plan['settings']!=m.digest(setting)
        or plan['screening']!=native.digest(dest/'screen.json') or native.digest(setting['source_level'])!=plan['asset']):
        raise ValueError('Setting changed: '+name)
    if not 0<len(plan['entries'])<=plan['budget']:
        raise ValueError('Empty or over-budget plan')
    for index,entry in enumerate(plan['entries']):
        if index!=entry['index']:
            raise ValueError('Changed plan order')
        r=read(dest/str(entry['index'])/'receipt.json')
        j=r['job']
        if (r['task']!=name or r['geometry']!=entry['geometry'] or
            Path(j['prepared_bsg'])!=dest/str(index)/(j['id']+'.bsg') or j['machine_name']!=j['id'] or
            m.car_features(j['program'])[0]!=entry['geometry'] or
            j['prepared_sha256']!=entry['sha'] or native.digest(j['prepared_bsg'])!=entry['sha']):
            raise ValueError('Blueprint changed: '+name)
    return plan


def report():
    rows=[]
    for p in sorted(ROOT.glob('*/plan.json')):
        plan=read(p)
        for e in plan['entries']:
            path=p.parent/str(e['index'])/'receipt.json'
            r=read(path)
            j=r['job']
            a=j.get('analysis',{})
            if r['status']=='scored':
                f=Path(j['capture_dir'])
                o=read(f/'outcome.json')
                if (read(f/'analysis.json')!=a or o['token']!=j['id'] or o['machine']!=j['machine_name']
                    or o['capture_profile']!=w.CAPTURE_PROFILE or native.digest(j['prepared_bsg'])!=e['sha']
                    or not (f/'samples.jsonl').is_file()):
                    raise ValueError('Native evidence mismatch at '+str(path))
            rows.append(dict(task=plan['task'],series=plan.get('series') or 'initial',trial=e['index'],status=r['status'],parts=e['parts'],
                        historical_match=bool(e['historical_matches']),score=a.get('score'),
                        metric=a.get('score_name'),win=a.get('native_scene_win'),cause=a.get('terminal_reason'),
                        alive=a.get('parts_alive_at_end'),sim_s=a.get('simulated_seconds'),
                        asset=plan['asset'],geometry=e['geometry'],blueprint=e['sha'],
                        receipt=path.relative_to(m.ROOT).as_posix()))
    if rows:
        write(REPORT/'field.csv',csv_text(rows))
    return rows


def run(names,limit,until,series=''):
    cat=w.catalog()
    plans={name:verify(cat[name],series) for name in names}
    cfg=read(m.profile.LOCAL_CONFIG)
    calibration=dict(screen=cfg['screen'],positions={k:cfg['positions'][k] for k in suite.UI_CONTROLS})
    manifest=dict(game_root=cfg['game_root'],ui_calibration=calibration,capture_profile=w.CAPTURE_PROFILE)
    (ROOT/'physics_evaluation').mkdir(exist_ok=True,parents=True)
    (BASE/'physics_evaluation').mkdir(exist_ok=True)
    with (native.console.exclusive_runner(BASE),m.keep_desktop_awake(),m.scenes.automatic(True),
          online.Game(ROOT,manifest) as game):
        m.checked_movement_input(game)
        for index in range(limit):
            for name,plan_ in plans.items():
                if len(plan_['entries'])<=index:
                    continue
                check_deadline(until)
                native.ensure_not_stopped(ROOT)
                path=folder(name,series)/str(index)/'receipt.json'
                r=read(path)
                if r['status'] in ('scored','unscored'):
                    continue
                if r['status']!='prepared':
                    raise RuntimeError('Inspect previous capture at '+str(path))
                j=r['job']
                record(f"Field {name}/{index} {j['id']} series={series or 'initial'}")
                if game.bridge.command('ping')['simulating']:
                    raise RuntimeError('Expected stopped editor')
                # Mark only at the first possible start. Loader retries do not consume a trial.
                original=game.ui.click
                def logged(key,*,hold=None):
                    if key=='POS_START_SIMU' and r['status']=='prepared':
                        if 'capture_dir' not in j or not (Path(j['capture_dir'])/'before_screen.png').exists():
                            raise RuntimeError("Missing pre-start evidence")
                        check_deadline(until)
                        native.ensure_not_stopped(ROOT)
                        r.update(status='pending',started_at=native.now())
                        native.write(path,r)
                    original(key,hold=hold)
                game.ui.click=logged
                try:
                    game.evaluate(j,cat[name])
                finally:
                    game.ui.click=original
                if r['status']!='pending':
                    raise RuntimeError('No physical launch registered')
                r.update(status='scored',scored_at=native.now())
                native.write(path,r)
                record(f"Field {name}/{index} score {j['analysis']['score']} win {j['analysis']['native_scene_win']}")
                report()


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('prepare','run','report'))
    cli.add_argument('--names',nargs='+')
    cli.add_argument('--series',default='',help='Previously prepared extension batch to run')
    cli.add_argument('--limit',type=int,default=3)
    cli.add_argument('--until',type=datetime.fromisoformat)
    args=cli.parse_args()
    cat=w.catalog()
    names=args.names or [k for k in cat if not k.startswith('car/') or k.endswith('level5')]
    if args.series:
        if args.mode!='run':
            cli.error('Use the extension planner first. --series selects an existing run.')
        if not args.names:
            names=[k for k in cat if (folder(k,args.series)/'plan.json').exists()]
        if not names:
            cli.error('No plans found for this series')
    if args.mode=='prepare':
        seen=historical()
        for name in names:
            try:
                obj=plan(cat[name],seen,args.limit)
                print(name,len(obj['entries']),obj['errors'],flush=True)
            except ValueError as exc:
                if not str(exc).startswith('No legal candidate'):
                    raise
                print(exc,flush=True)
        report()
        if not all((folder(n)/'plan.json').is_file() for n in names):
            raise SystemExit(1)
    if args.mode=='report':
        print(len(report()),'records')
    if args.mode=='run':
        if not args.until:
            cli.error('Provide --until with a timezone')
        run(names,args.limit,args.until,args.series)
