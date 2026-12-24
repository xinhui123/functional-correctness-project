"""Local lift-clearance check after the frozen study and independent extension.

Apply only to a development crane with a sustained grip that narrowly missed
the gate. Generate nearby siblings programmatically without repeating geometry.
This is design optimization on a known setting, outside the RSI audit.
"""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from field_ground import Ledger, FAST, check, load, snapshot, filehash, digest, measure, opened
from field_input_adapter import remap, verify_adapter
from field_autonomy.designs import crane
from field_autonomy.common import seed,write
from field_probes import FETCH, retired
from run_field_free import PROBE, PAIR, SEARCH
from run_field_surface import LiveSearch
from run_field_goal_refine import RUN as REFINE, blocked, proof, inventory
from machine_estimator import car_features
import argparse

RUN=FAST/'free5'
LIMIT=16
SEED=190125


def near(records):
    # No sealed examples or prior replay candidates. Require measured retention.
    eligible=[]
    for key,r in records.items():
        if (r['wave'] not in ('A','B','C','D') or r['setting']!=FETCH or r.get('missing') or r.get('win')):
            continue
        d=r['diag']
        if d['late_proximity']>=.75 and d['ball_gap']<=.5 and d['ball_rise']>=.9*d['needed_rise']:
            eligible.append((d['ball_gap'],-r['progress'],key[4:]))
    return min(eligible)[-1] if eligible else None


def variations(p):
    # Favor one additional unit of vertical clearance, then small changes
    # to ballast and travel while preserving the measured capture mechanism.
    seen=set()
    for lift,reach,weight,offset,power,balance,twin,axle in product(
            (1,2,0), (0,1,-1), (p[6],0,15), (p[8],0,1), (0,1,-1),
            (0,1,-1), (p[7],0,1), (0,1,2)):
        q=p.copy()
        q[0]+=reach
        q[1]+=lift
        q[4]+=power
        q[5]+=balance
        q[6:9]=[weight,twin if weight else 0,offset]
        if axle:
            q[axle+1]=5-q[axle+1]
        if q==p or tuple(q) in seen or not (6<=q[0]<=14 and 1<=q[1]<=7 and q[4]>=3 and 0<=q[5]<=4):
            continue
        seen.add(tuple(q))
        edits=sum(int(x!=y) for x,y in zip(q,p))
        if edits>3:
            continue
        clearance=lift+int(bool(p[6]))-int(bool(weight))
        if clearance<=0:
            continue
        displacement=.5*(reach+balance+q[3]-p[3])-offset+p[8]+1.35*power
        cost=edits+.18*abs(clearance-1)+.25*abs(displacement)+.45*(twin!=p[7])+.20*(weight!=p[6])
        yield (round(cost,6),seed(SEED,q)),q


def prepare():
    import besiegefield_windows_tasks as w
    import besiegefield_tasks as native
    db=Ledger(SEARCH,True)
    try:
        check(db.read('end/D') is not None,'Development still running')
        key=near(db.all('out/'))
    finally:
        db.db.close()
    plan=dict(reference=key,limit=LIMIT,source=filehash(__file__),policy=proof(),
              refinement=filehash(REFINE/'offline.json'),cases=[])
    if key:
        wave,index,ordinal,slot=key.split('-')
        group=load(SEARCH/'pools'/index/'pool.json')[int(ordinal)]
        parent=group['parent'] if slot=='p' else group['pool'][int(slot[1:])]
        rec=load(SEARCH/'trials'/key/'receipt.json')
        check(rec['task']==FETCH and rec['geometry']==parent['geometry'],'Wrong seed')
        seen=blocked()
        for path in sorted((REFINE/'pools').glob('*/plan.json')):
            seen.update(v['geometry'] for v in load(path)['items'])
        with remap(inventory()['bindings']),TemporaryDirectory() as d:
            s=w.catalog()[FETCH]
            for cost,q in sorted(variations(parent['params'])):
                tree=crane(*q)
                geometry=car_features(tree)[0]
                if geometry in seen:
                    continue
                seen.add(geometry)
                try:
                    native.validate(tree,s)
                except ValueError:
                    continue
                i=len(plan['cases'])
                job=native.compile_candidate(tree,s,Path(d)/str(i),f'ms{i:012x}')
                verify_adapter(job,s)
                plan['cases'].append(dict(tree=tree,geometry=geometry,params=q,estimated_cost=cost[0]))
                if i+1>=LIMIT:
                    break
    snapshot(RUN/'offline.json',plan)
    print('Qualified development seed',key,'untested alternatives',len(plan['cases']),flush=True)


def run():
    for root in (PAIR,PROBE/'controls',SEARCH,REFINE):
        check((root/'ledger.sqlite').is_file(),'Earlier study incomplete')
        if FETCH in retired(root):
            print('Fetch already solved, skipped')
            return
    plan=load(RUN/'offline.json')
    check(plan['source']==filehash(__file__) and plan['policy']==proof() and
          plan['refinement']==filehash(REFINE/'offline.json'),'Stale local plan')
    if not plan['cases']:
        print('No close development candidate')
        return
    snapshot(RUN/'lock.json',dict(plan=digest(plan)))
    db=Ledger(RUN)
    try:
        db.stop()
        if db.read('complete'):
            return
        with opened(RUN) as e:
            for i,item in enumerate(plan['cases']):
                obs=measure(db,LiveSearch(e),FETCH,'clearance',f'clearance-{i:02d}',item)
                check(not obs.get('missing'),'Unconfirmed trial')
                if obs['win']:
                    break
        db.put('complete',dict(count=len(db.all('out/'))))
    finally:
        write(RUN/'results.json',dict(training=False,observations=db.all('out/')))
        db.db.close()


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['offline','run'])
    if cli.parse_args().mode=='offline':
        prepare()
    else:
        from run_field_study_continuation import guarded
        guarded(run,RUN)
