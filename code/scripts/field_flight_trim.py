"""Bounded follow-up for a high flyer that misses a native gate laterally.

Only development and independent refinement scores may influence the design.
Do not run if a verified flight win already exists.
"""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse

from field_autonomy.common import load,write,snapshot,check,filehash,digest,seed
from field_ground import FAST, Ledger, measure, opened, inventory, remap
from field_input_adapter import verify_adapter
from field_probes import FLY, retired
from run_field_free import PAIR, PROBE, SEARCH
from run_field_surface import LiveSearch
from run_field_goal_refine import RUN as REFINE, blocked, proof
from run_field_study_continuation import guarded
from machine_estimator import car_features
from field_goal_refine import disk

RUN=FAST/'free6'
BUDGET=20
SEED=41920


def reference(records):
    # Require release-height traversal and a near miss. Never query a holdout.
    tries=[]
    for k,r in records.items():
        if r['setting']!=FLY or r['wave']!='refinement' or r.get('missing') or r['win']:
            continue
        if r['score']>=140 and r['diag']['root_gap']<=10:
            tries.append((r['diag']['root_gap'],-r['score'],k,r['geometry']))
    return min(tries)[-1] if tries else None


def changes(origin):
    # Keep arm lengths, wing orientation, stage count and symmetry of the
    # closest observed flight. Vary only the vertical distribution and thrust.
    rows=[]
    for keel,space,center,mass,density in product(range(1,6),(2,3,4),(0,1),(0,1,2),(0,1)):
        q=origin.copy()
        q[2],q[4],q[6],q[7],q[5]=keel,space,center,mass,density
        if q==origin or keel+(q[3]-1)*space+mass>7:
            continue
        distance=sum(a!=b for a,b in zip(origin,q))
        score=distance+.24*abs(space-origin[4])+.13*abs(keel-origin[2])+.33*mass+.4*(not density)-.2*center
        rows.append((score,seed(SEED,q),q))
    return [q for _,_,q in sorted(rows)]


def offline():
    import besiegefield_windows_tasks as w
    import besiegefield_tasks as native
    db=Ledger(REFINE,True)
    try:
        records=db.all('out/')
    finally:
        db.db.close()
    if any(obs['win'] and obs['setting']==FLY for obs in records.values()):
        print('Previously solved')
        return
    source=reference(records)
    check(source is not None,'No qualifying near miss')
    dest=RUN/'banks'/source
    rows=load(REFINE/'pools/2/plan.json')['items']
    ref=next(row for row in rows if row['geometry']==source)
    seen=blocked()|{r['geometry'] for r in rows}
    plan=dict(seed=SEED,budget=BUDGET,source=source,params=ref['params'],policy=proof(),script=filehash(__file__),cases=[])
    with remap(inventory()['bindings']),TemporaryDirectory() as d:
        s=w.catalog()[FLY]
        for q in changes(ref['params']):
            tree=disk(q)
            geo=car_features(tree)[0]
            if geo in seen:
                continue
            seen.add(geo)
            try:
                native.validate(tree,s)
            except ValueError:
                continue
            i=len(plan['cases'])
            job=native.compile_candidate(tree,s,Path(d)/str(i),f'ms{i:012x}')
            verify_adapter(job,s)
            plan['cases'].append(dict(params=q,tree=tree,geometry=geo))
            if i+1==BUDGET:
                break
    check(plan['cases'],'No new flight designs')
    snapshot(dest/'offline.json',plan)
    print('Verified near-flight alternatives',ref['params'],len(plan['cases']),flush=True)


def run():
    for root in (PAIR,PROBE/'controls',SEARCH,REFINE):
        check((root/'ledger.sqlite').exists(),'Earlier stage incomplete')
        if FLY in retired(root):
            print('Fly already solved, skipped')
            return
    db=Ledger(REFINE,True)
    try:
        source=reference(db.all('out/'))
    finally:
        db.db.close()
    if not source:
        return
    path=RUN/'banks'/source/'offline.json'
    if not path.exists():
        offline()
    plan=load(path)
    check(plan['script']==filehash(__file__) and plan['source']==source
          and plan['policy']==proof() and len(plan['cases'])<=BUDGET,'Stale flight plan')
    snapshot(RUN/'lock.json',dict(bank=source,hash=digest(plan)))
    ledger=Ledger(RUN)
    try:
        ledger.stop()
        if ledger.read('complete'):
            return
        with opened(RUN) as engine:
            for i,c in enumerate(plan['cases']):
                r=measure(ledger,LiveSearch(engine),FLY,'trim',f'trim-{i:02d}',c)
                check(not r.get('missing'),'Lost flight observation')
                if r['win']:
                    break
        ledger.put('complete',dict(count=len(ledger.all('out/'))))
    finally:
        write(RUN/'results.json',dict(training=False,observations=ledger.all('out/')))
        ledger.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['offline','run'])
    if parser.parse_args().mode=='offline':
        offline()
    else:
        guarded(run,RUN)
