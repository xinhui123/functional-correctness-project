"""Recheck the Windows Free Build study without loading the game or starting a trial."""
from pathlib import Path
from statistics import mean
import argparse
import csv
import xml.etree.ElementTree as ET

from field_ground import (SCOPE, ROOT, load, filehash, check, physical, write, Ledger, digest,
                          geometry_metrics)
from field_autonomy.live import receipt_summary
from field_input_adapter import verify_adapter, mapped
from field_proximity import update
from run_field_free import PAIR, PROBE, SEARCH, bounds_proof
from run_field_surface import DIAGNOSTIC, PLACEMENT
from field_autofit_probe import RUN as AUTO
from field_origin_probe import RUN as ORIGIN
from run_field_goal_refine import RUN as REFINE
from field_crane_clearance import RUN as CLEARANCE
from field_crane_stiffness import RUN as STIFF
from field_flight_trim import RUN as TRIM
from field_tabletop_pairs import RUN as TABLETOP

DEST=ROOT/'reports/field_free_20261224'
RUNS={'pairs':PAIR,'deck':DIAGNOSTIC,'overlap':PROBE/'excluded','probes':PROBE/'controls','search':SEARCH,
      'origin':ORIGIN,'autofit':AUTO,'refinement':REFINE,'clearance':CLEARANCE,'stiffness':STIFF,'trim':TRIM,'paired_tabletop':TABLETOP}
DIAGNOSTICS=('deck','overlap','origin')


def output(name,rows):
    path=DEST/name
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        if rows:
            writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
            writer.writeheader()
            writer.writerows(rows)


def check_receipt(root,key,event,info,s,deep):
    folder=root/'trials'/key
    receipt=load(folder/'receipt.json')
    job=receipt['job']
    tool=load(folder/'placement.json')
    check(receipt['status']=='scored' and receipt['geometry']==event['geometry']==info['geometry'],'Bad trial')
    check(info['setting']==s['id']==receipt['task'],'Wrong setting')
    check(job['id']==event['token']==info['token']==tool['token'],'Bad token')
    check(event['free_build'] is True and info['free_build']==load(folder/'free_build.json'),'Evidence')
    check(physical(job)==tool['physical']==info['physical'],'Changed program')
    check(event['grounded']==tool['grounded']==info['grounded'],'Tool mismatch')
    check(filehash(job['prepared_bsg'])==job['prepared_sha256']==info['blueprint']==event['blueprint'],'Blueprint')
    check(event['score']==receipt['result']['score'] and event['win']==receipt['result']['win'],'Scoring')
    verify_adapter(job,s)
    result=receipt['result']
    if deep:
        check(bounds_proof(folder)==info['free_build'],'Free Build screenshot changed')
        check(digest(receipt_summary(job,s))==digest(result),'Cannot rederive result '+key)
        check(digest(geometry_metrics(job))==digest(event['pose']),'Placement mismatch')
    scored=update(root,key,s,result)
    if root in (SEARCH,REFINE,CLEARANCE,STIFF,TRIM):
        for k in ('progress','trace','diag','prior_progress'):
            check(digest(event[k])==digest(scored[k]),'Learned feedback differs '+key)
    return receipt,scored


def scan(cat,phase,deep):
    root=RUNS[phase]
    if not (root/'ledger.sqlite').is_file():
        return [],dict(launched=0,completed=0)
    db=Ledger(root,True)
    try:
        starts=db.all('start/')
        done=db.all('out/')
        final=db.read('complete')
        if final is not None:
            check(len(starts)==len(done),'Unresolved charge')
    finally:
        db.db.close()
    rows=[]
    for full,obs in done.items():
        key=full[4:]
        info=starts['start/'+key]
        name=obs['setting']
        check(name in SCOPE,'Unexpected level')
        if obs.get('missing'):
            continue
        rec,updated=check_receipt(root,key,obs,info,cat[name],deep)
        if phase in ('probes','search','refinement','clearance','stiffness','trim'):
            check(obs['grounded']==PLACEMENT[name],'Wrong surface')
        if phase=='pairs':
            ref,=[m for m in load(PAIR/'offline.json')['plan']['machines'] if m['name']==name]
            check(ref['physical']==info['physical'],'Changed pair')
        if phase=='autofit':
            check(rec['job'].get('upstream_autofit'),'Export mismatch')
        if phase=='paired_tabletop':
            ref=PROBE/'controls'/'trials'/key
            original=load(ref/'placement.json')
            check(original['grounded'] and not obs['grounded'] and original['physical']==info['physical'],
                  'Changed L0 paired machine')
        if phase in DIAGNOSTICS:
            check(rec['job']['eligible'] is False,'Missing diagnostic flag')
        row=dict(phase=phase,key=key,setting=name,wave=obs['wave'],token=obs['token'],
                 free_build=True,grounded=obs['grounded'],native_win=obs['win'],
                 design_trial=phase in ('probes','search','refinement'),metric=obs['metric'],score=obs['score'],
                 progress=updated['progress'],old_progress=obs.get('prior_progress',obs['progress']),
                 y0=obs['pose']['y0'],early_drop=obs['pose']['drop_first_half_second'],
                 end_y=obs['pose']['end_y'],parts=rec['job']['parts'],sim_seconds=obs['simulated'],
                 version=rec['scene']['game_version'],geometry=obs['geometry'],physical=info['physical'],
                 trace_sha=obs['raw'],bsg_sha=obs['blueprint'],start_screen_sha=info['free_build']['screen'],
                 receipt=(root/'trials'/key/'receipt.json').relative_to(ROOT).as_posix(),
                 machine=Path(rec['job']['prepared_bsg']).relative_to(ROOT).as_posix(),**updated['diag'])
        rows.append(row)
    return rows,dict(launched=len(starts),completed=len(rows),unfinished=len(starts)-len(rows),
                     closed=final is not None,wins=sum(r['native_win'] for r in rows))


def aggregate(rows):
    result=[]
    for phase in RUNS:
        for name in SCOPE:
            for ground in (False,True):
                rs=[r for r in rows if r['phase']==phase and r['setting']==name and r['grounded']==ground]
                if not rs:
                    continue
                top=max(rs,key=lambda r:(r['native_win'],r['progress']))
                summary=dict(phase=phase,setting=name,grounded=ground,n=len(rs),
                             wins=sum(r['native_win'] for r in rs),metric=top['metric'],
                             score_peak=max(r['score'] for r in rs),score_mean=mean(r['score'] for r in rs),
                             best_feedback=top['progress'],key=top['key'],
                             mean_start_y=mean(r['y0'] for r in rs),mean_early_drop=mean(r['early_drop'] for r in rs))
                for k in ('axis_turn_deg','ball_rise','rise','route','late_proximity'):
                    if k in top:
                        summary['peak_'+k]=max(r[k] for r in rs)
                for k in ('ball_gap','root_gap','pole_gap','contact_gap'):
                    if k in top:
                        summary['min_'+k]=min(r[k] for r in rs)
                result.append(summary)
    return result


def level_audit(catalog):
    rows=[]
    for name,s in sorted(catalog.items()):
        tree=ET.parse(s['source_level'])
        o,=[e for e in tree.findall('./Objects/Object') if e.get('Prefab')=='9001']
        bounds=tree.find('./LevelSettings/DisableBounds')
        rows.append(dict(setting=name,zone_y=float(o.find('Position').get('y')),
                         disable_bounds=bounds.get('Enabled'),locked=bounds.get('Locked'),
                         toggle=s['instructions'].count('ToggleSimulate:_'),
                         ticks=s['duration_ticks'],sha256=filehash(s['source_level'])))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--deep',action='store_true',help='Recompute raw scores and check all screenshots.')
    p.add_argument('--pairs',action='store_true')
    options=p.parse_args()
    import besiegefield_windows_tasks as w
    cat=mapped(w.catalog(),load(PAIR/'offline.json')['plan']['bindings'])
    levels=level_audit(cat)
    output('levels.csv',levels)
    rows=[]
    stats={}
    solved=set()
    for name in (['pairs'] if options.pairs else RUNS):
        cohort,stats[name]=scan(cat,name,options.deep)
        for row in cohort:
            check(row['setting'] not in solved,'Reran a retired level')
            if row['native_win'] and name not in DIAGNOSTICS:
                solved.add(row['setting'])
        print(name,stats[name],flush=True)
        rows.extend(cohort)
    check(len(rows)==len({r['token'] for r in rows}),'Duplicate token')
    output('measurements.csv',rows)
    output('summary.csv',aggregate(rows))
    output('diagnostic_events.csv',[r for r in rows if r['native_win'] and r['phase'] in DIAGNOSTICS])
    output('wins.csv',[r for r in rows if r['native_win'] and r['phase'] not in DIAGNOSTICS])
    write(DEST/'audit.json',dict(recomputed=options.deep,solved=sorted(solved),status=stats,
                                  seconds=sum(r['sim_seconds'] for r in rows),rows=digest(rows)))
    print('Verified',len(rows),'solved',sorted(solved),flush=True)


if __name__=='__main__':
    main()
