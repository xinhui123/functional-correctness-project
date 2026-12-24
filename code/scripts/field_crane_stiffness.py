"""Check deflection by replacing collinear joints while keeping the crane endpoints."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
from itertools import product

from field_autonomy.common import load,write,snapshot,digest,check,filehash
from field_ground import Ledger, measure, opened, inventory, remap
from field_input_adapter import verify_adapter
from field_probes import FETCH, retired
from field_generation import Frame
from run_field_free import PAIR,PROBE,SEARCH
from run_field_surface import LiveSearch
from run_field_goal_refine import RUN as REFINE, blocked, proof
from run_field_study_continuation import guarded
from machine_estimator import car_features
import field_crane_clearance as shorter

RUN=shorter.RUN/'rigid'


def rigid_variant(params,base,mast,boom):
    # Preserve the whole chassis and head, both winches and all endpoints.
    reach,h,front,rear,power,balance,weight,twin,offset=params
    check(weight and twin and not offset and sum(mast)==h and sum(boom)==reach and boom[-1]==3,'Geometry')
    f=Frame(base[:3+4*power+balance])
    kinds={1:15,2:1,3:63}
    for i,length in enumerate(mast):
        post=f.add(kinds[length],0 if i==0 else post,4 if i==0 else 0)
    for i,length in enumerate(boom):
        tip=f.add(kinds[length],post if i==0 else tip,4*mast[-1] if i==0 else 0)
    release=f.add(4,tip,12)
    head=f.add(weight,release,0)
    f.add(27,head,0)
    f.line(45,tip,3,head,1)
    f.line(45,tip,6,head,2)
    return f.rows


def lengths(n):
    if n==0:
        yield ()
    for k in (3,2,1):
        if k<=n:
            for tail in lengths(n-k):
                yield (k,)+tail


def endpoints(program):
    import besiegefield_core as core
    poses=core.upstream()[1].get_3Dinfos_from_json(deepcopy(program))
    return [(int(p['tid']),p['abs']['center'],p['abs']['orient']) for p in poses
            if int(p['tid']) in (0,2,4,27,35)]


def prepare():
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    p=load(shorter.RUN/'offline.json')
    key=p['reference']
    prior=dict(script=filehash(__file__),short=filehash(shorter.RUN/'offline.json'),policy=proof(),cases=[])
    if key and len(p['cases'])<p['limit']:
        wave,index,i,slot=key.split('-')
        group=load(SEARCH/'pools'/index/'pool.json')[int(i)]
        source=group['parent'] if slot=='p' else group['pool'][int(slot[1:])]
        params=source['params']
        n,h=params[:2]
        if params[6] and params[7] and not params[8]:
            tip=endpoints(source['tree'])
            seen=blocked()|{q['geometry'] for q in p['cases']}
            for path in (REFINE/'pools').glob('*/plan.json'):
                seen.update(q['geometry'] for q in load(path)['items'])
            options=sorted(product(lengths(h),lengths(n-3)),key=lambda z:(len(z[0])+len(z[1]),len(z[0]),z))
            with remap(inventory()['bindings']),TemporaryDirectory() as d:
                s=w.catalog()[FETCH]
                for mast,prefix in options:
                    boom=prefix+(3,)
                    tree=rigid_variant(params,source['tree'],mast,boom)
                    geom=car_features(tree)[0]
                    if geom in seen:
                        continue
                    seen.add(geom)
                    try:
                        native.validate(tree,s)
                    except ValueError:
                        continue
                    if endpoints(tree)!=tip:
                        continue
                    idx=len(prior['cases'])
                    job=native.compile_candidate(tree,s,Path(d)/str(idx),f'ms{idx:012x}')
                    verify_adapter(job,s)
                    prior['cases'].append(dict(mast=list(mast),boom=list(boom),tree=tree,geometry=geom))
                    if len(prior['cases'])+len(p['cases'])==p['limit']:
                        break
    snapshot(RUN/'offline.json',prior)
    print('Endpoint-matched cranes',len(prior['cases']),'combined budget',len(prior['cases'])+len(p['cases']))


def run():
    for root in (PAIR,PROBE/'controls',SEARCH,REFINE,shorter.RUN):
        if root==shorter.RUN and not load(root/'offline.json')['cases']:
            continue
        check((root/'ledger.sqlite').is_file(),'Earlier stage missing')
        if FETCH in retired(root):
            print('Fetch retired, no stiffness trials')
            return
    plan=load(RUN/'offline.json')
    check(plan['script']==filehash(__file__) and plan['short']==filehash(shorter.RUN/'offline.json')
          and plan['policy']==proof(),'Sources changed')
    if not plan['cases']:
        return
    snapshot(RUN/'lock.json',dict(plan=digest(plan)))
    ledger=Ledger(RUN)
    try:
        ledger.stop()
        if ledger.read('complete'):
            return
        with opened(RUN) as engine:
            for idx,q in enumerate(plan['cases']):
                obs=measure(ledger,LiveSearch(engine),FETCH,'stiffness',f'rigid-{idx:02d}',q)
                check(not obs.get('missing'),'Missing stiffness observation')
                if obs['win']:
                    break
        ledger.put('complete',dict(count=len(ledger.all('out/'))))
    finally:
        write(RUN/'results.json',dict(training=False,observations=ledger.all('out/')))
        ledger.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['offline','run'])
    if parser.parse_args().mode=='offline':
        prepare()
    else:
        guarded(shorter.run,shorter.RUN)
        guarded(run,RUN)
