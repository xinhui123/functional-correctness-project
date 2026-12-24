"""Read-only comparison of the old survey and the new run. No training input."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean
import json
import os
import sys
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'code/scripts'))
os.environ['OPENBLAS_NUM_THREADS']='1'
from field_autonomy.common import SCOPED, check, load, CFG
from field_autonomy.signals import extract
from campaign_report import TITLES, as_csv
import besiegefield_windows_tasks as windows


def table(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))


def details(rec,setting,previous):
    job=rec['job']
    analysis=job['analysis']
    with (Path(job['capture_dir'])/'samples.jsonl').open(encoding='utf-8-sig') as f:
        samples=[json.loads(line) for line in f if line.strip()]
    data=extract(samples,setting)
    info=data['diag']
    if not previous:
        check(info==rec['result']['diag'],'Stored diagnostic mismatch')
    more={}
    kind=CFG['family_adapters'][setting['id']]
    if kind=='ascent':
        trigger=ET.parse(setting['source_level']).find("./Objects/Object[@Prefab='9003']/Position")
        tx,ty,tz=[float(trigger.attrib[k]) for k in 'xyz']
        path=[r for r in samples if r['kind']=='part' and r['index']==0 and r['alive']]
        import math
        more['aim_distance']=min(math.dist((r['x'],r['y'],r['z']),(tx,ty,tz)) for r in path)
        more['cross_track']=min((math.hypot(r['x']-tx,r['z']-tz) for r in path if r['y']>=ty),default=None)
    if kind=='ascent':
        log=analysis['control_log']
        axes=[]
        for b in ET.parse(job['prepared_bsg']).iter('Block'):
            if b.get('id')=='14':
                q=b.find('./Transform/Rotation')
                x,y,z,w=[float(q.attrib[k]) for k in 'xyzw']
                axes.append(round(2*(y*z-x*w),3))
        more['axes_plus_y']=sum(a>.95 for a in axes)
        more['axes_minus_y']=sum(a<-.95 for a in axes)
        more['axes_other']=len(axes)-more['axes_plus_y']-more['axes_minus_y']
        more['start_logged']=(' O start 100' if previous else ' U start 100') in log
        more['root_y0']=next(r['y'] for r in samples if r['kind']=='part' and r['index']==0 and r['tick']==0)
    elif kind=='turn':
        track=[r for r in samples if r['entity_id'] in setting['score_targets'] and r['alive']]
        more.update({f'end_{k}':track[-1][k] for k in 'xyz'})
    elif kind=='extract':
        grip=[r for r in samples if r['kind']=='part' and r['block_type']==27 and r['alive']]
        more['grip_low']=min((r['y'] for r in grip),default=None)
    return dict(task=setting['id'],source='survey' if previous else 'pilot',
                key=rec.get('key',job['id']),score=analysis['score'],win=analysis['native_scene_win'],
                progress=data['progress'],**info,**more)


def compute():
    cat=windows.catalog()
    results=defaultdict(list)
    for row in table(HERE.parent/'overnight_20261222'/'field.csv'):
        if row['task'] in SCOPED:
            results[row['task']].append(details(load(ROOT/row['receipt']),cat[row['task']],True))
    for row in table(HERE/'measurements.csv'):
        results[row['setting']].append(details(load(ROOT/row['receipt']),cat[row['setting']],False))
    matched=[]
    for row in table(HERE/'measurements.csv'):
        if row['wave']!='A' or row['setting'] not in SCOPED[1:4]:
            continue
        old=load(ROOT/'outputs/fast/fa1/trials'/row['key']/'receipt.json')
        new=load(ROOT/row['receipt'])
        check(old['job']['program']==new['job']['program'] and old['geometry']==new['geometry'],'Not matched')
        check(old['scene']==new['scene'],'Different scenes')
        a,b=old['result'],new['result']
        matched.append(dict(key=row['key'],task=row['setting'],geometry=old['geometry'],
                            original=a['score'],corrected=b['score'],gain=b['score']-a['score'],
                            original_progress=a['progress'],corrected_progress=b['progress']))
    as_csv('paired_controls',matched)
    lines=['# What moved in Besiege','',
           'The historical survey and autonomous run use different machines, trial counts and input bindings. The original O and M controls did not match this laptop’s flight and unwind keys. Each pair of rows compares physical behavior on the same level. Diagnostic quantities are computed retrospectively from raw trajectories. Only the game can award a win. The groups were selected adaptively, so these descriptive numbers cannot establish statistical significance.',
           '', '| Level | Source | Runs | Wins | Mean score | Peak score | Mean progress | Best progress |',
           '|---|---|---:|---:|---:|---:|---:|---:|']
    sections=['','## Same machine and schedule with corrected key bindings','',
      'These [paired Stage A trials](paired_controls.csv) used identical construction programs on the same supplied level. The comparison uses the original and corrected measurements of those machines. No learned ranking chose these pairs. A single repeat per input also includes simulator variability.','',
      '| Level | Pairs | Mean before | Mean after | Higher | Equal | Lower |',
      '|---|---:|---:|---:|---:|---:|---:|']
    for idx in [1,2,3]:
        sub=[r for r in matched if r['task']==SCOPED[idx]]
        if sub:
            sections.append(f"| {TITLES[idx]} | {len(sub)} | {mean(r['original'] for r in sub):.2f} | {mean(r['corrected'] for r in sub):.2f} | {sum(r['gain']>0 for r in sub)} | {sum(r['gain']==0 for r in sub)} | {sum(r['gain']<0 for r in sub)} |")
    sections+=['','Distances for Fly use the supplied trigger position as a reference. A trigger has spatial extent. The game determines entry.']
    for n,task in enumerate(SCOPED):
        kind=CFG['family_adapters'][task]
        as_csv('trajectory_'+str(n),results[task])
        sections+=['',f'## [{TITLES[n]}](trajectory_{n}.csv)','']
        for src in ('survey','pilot'):
            q=[r for r in results[task] if r['source']==src]
            if not q:
                continue
            scores=[r['score'] for r in q]
            ps=[r['progress'] for r in q]
            lines.append(f"| {TITLES[n]} | {src} | {len(q)} | {sum(r['win'] for r in q)} | {mean(scores):.2f} | {max(scores):.2f} | {mean(ps):.4f} | {max(ps):.4f} |")
            if kind=='turn':
                high=max(q,key=lambda r:r['score'])
                d=min(q,key=lambda r:r['goal_gap'])
                body=(f"The highest displacement, {high['score']:.1f} m, ended at x {high['end_x']:.1f}, y {high['end_y']:.1f}, z {high['end_z']:.1f} m. "
                      f"The closest sampled approach to the approximate goal center was {d['goal_gap']:.2f} m ({d['key']}). "
                      f"The largest ordered route fraction was {max(r['route'] for r in q):.1%}. The route measure uses a tolerance around waypoints.")
            elif kind=='extract':
                d=min(q,key=lambda r:r['grip_distance'])
                low=[r['grip_low'] for r in q if r['grip_low'] is not None]
                body=(f"Maximum payload rise was {max(r['ball_rise'] for r in q):.3f} m. The closest gripper center came within {d['grip_distance']:.2f} m ({d['key']}). "
                      f"The lowest recorded gripper height was {min(low):.2f} m. "
                      f"{sum(r['retention']>0 for r in q)} trials had a gripper within 3 m of the payload at or after tick 1100.")
            elif kind=='ascent':
                d=max(q,key=lambda r:r['rise'])
                body=(f"The {'O' if src=='survey' else 'U'} command was logged at tick 100 in {sum(r['start_logged'] for r in q)}/{len(q)} trials. "
                      f"The maximum rise from that tick was {d['rise']:.4f} m ({d['key']}). "
                      f"{sum(r['airborne']>0 for r in q)} machines rose more than 20 cm. "
                      f"{sum(r['cross_track'] is not None for r in q)} reached the trigger elevation. "
                      f"The nearest sampled root was {min(r['aim_distance'] for r in q):.2f} m from the trigger position. "
                      f"{sum(r['axes_plus_y']>0 for r in q)} designs included a type 14 local +Z axis pointing up and {sum(r['axes_minus_y']>0 for r in q)} included one pointing down. "
                      "A logged command alone does not establish that a block generated thrust.")
            else:
                d=max(q,key=lambda r:abs(r['rotation']))
                body=(f"The largest net drive and target rotation magnitudes relative to the board were "
                      f"{max(abs(r['drive']) for r in q):.2f} and {abs(d['rotation']):.2f} rad. "
                      f"{sum(abs(r['rotation'])>1 for r in q)} trials turned the target more than 1 radian. "
                      f"The strongest target movement was {d['key']}. Angles measure motion only.")
            sections += [f"**{src.title()}** — {body}",'']
    (HERE/'diagnostics.md').write_text('\n'.join(lines+sections).rstrip()+'\n',encoding='utf-8')
    print('Analyzed',sum(map(len,results.values())),'trajectories including the historical survey.')


if __name__=='__main__':
    compute()
