"""Small independent follow-up on the open vehicle, flight and crane mechanisms.

No sealed-wave outcomes are used for fitting or selection. The retirement flag
uses all eligible native wins. The follow-up cannot change the frozen A-E run.
"""
from pathlib import Path
import argparse
from tempfile import TemporaryDirectory
from field_autonomy.common import check, FAST, filehash, snapshot, load, digest, write
from field_autonomy.controller import Ledger, measure, status
from field_input_adapter import remap, verify_adapter
from field_ground import opened, inventory
from field_goal_refine import ACTIVE, BUDGET, SEED, candidates, vector, pick
from field_probes import retired
from run_field_free import SEARCH, PROBE, PAIR, SCRIPTS, contract
from run_field_free_search import history as exclusions,read_pools
from run_field_surface import LiveSearch, PLACEMENT

RUN=FAST/'free4'
DEV=('A','B','C','D')


def sources():
    return dict(contract=contract(),settings=ACTIVE,limit=BUDGET,seed=SEED,
                earlier=filehash(SEARCH/'proposals.json'),placement=PLACEMENT,
                files={name:filehash(SCRIPTS/name) for name in (
                'field_goal_refine.py','run_field_goal_refine.py','run_field_free_search.py',
                'field_proximity.py','field_grounded_designs.py','run_field_surface.py')})


def proof():
    # JSON round-trip converts tuples to lists.
    return digest(sources())


def blocked():
    seen=exclusions()
    for pool in read_pools().values():
        for group in pool:
            if group['parent']:
                seen.update(q['geometry'] for q in [group['parent'],*group['pool']])
    return seen


def offline():
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    check(not (RUN/'lock.json').is_file(),'Run already sealed')
    seen=blocked()
    meta=dict(sources=proof(),blocked=digest(sorted(seen)),pool={})
    with remap(inventory()['bindings']),TemporaryDirectory() as d:
        cat=w.catalog()
        for i,name in enumerate(ACTIVE):
            dest=RUN/'pools'/str(i)
            p=dest/'plan.json'
            if p.exists() and load(p)['source']==meta['sources']:
                row=load(p)
                items=row['items']
            else:
                items,denied=candidates(cat[name],seen)
                row=dict(source=meta['sources'],items=items,rejected=denied)
                write(p,row)
            check(all(q['geometry'] not in seen and len(q['x'])==44 for q in items)
                  and len(items)==len({q['geometry'] for q in items}),'Duplicate or invalid candidate')
            check(len(items)>=BUDGET and {q['arm'] for q in items}=={0,1,2},'Coverage')
            seen.update(q['geometry'] for q in items)
            for arm in range(3):
                item=next(v for v in items if v['arm']==arm)
                job=native.compile_candidate(item['tree'],cat[name],Path(d)/f'{i}-{arm}',f'ms{100*i+arm:012x}')
                verify_adapter(job,cat[name])
            trial=[]
            for j in range(BUDGET):
                a,rec=pick(items,trial,j)
                check(pick(items,trial,j)[1]==rec,'Unstable nomination')
                trial.append(dict(x=a['x'],geometry=a['geometry'],progress=(3*j%13)/13))
            check(len({x['geometry'] for x in trial})==BUDGET,'Repeated proposal')
            meta['pool'][name]=dict(hash=filehash(p),count=len(items),dryrun=digest(trial))
            print('Simulated decisions and replay',name,len(items),len(trial),flush=True)
    snapshot(RUN/'offline.json',meta)


def development(name,records):
    examples=[]
    for full,r in records.items():
        if r['wave'] not in DEV or r['setting']!=name or r.get('missing'):
            continue
        check(full[4:].split('-')[0]==r['wave'] and r['free_build'] and not r['win'],'Invalid development case')
        receipt=load(SEARCH/'trials'/full[4:]/'receipt.json')
        check(receipt['status']=='scored' and receipt['geometry']==r['geometry']
              and receipt['task']==name and r['grounded']==PLACEMENT[name],'Different study conditions')
        examples.append(dict(x=vector(receipt['job']['program']),geometry=r['geometry'],progress=r['progress']))
    return examples


def inputs():
    plan=load(RUN/'offline.json')
    check(plan['sources']==proof() and plan['blocked']==digest(sorted(blocked())),'Follow-up sources changed')
    solved=set()
    for run in (PAIR,PROBE/'controls',SEARCH):
        check((run/'ledger.sqlite').exists(),'Earlier run missing')
        solved.update(retired(run))
    db=Ledger(SEARCH,True)
    try:
        records=db.all('out/')
    finally:
        db.db.close()
    pools={}
    dev={}
    for i,name in enumerate(ACTIVE):
        if name in solved:
            continue
        p=RUN/'pools'/str(i)/'plan.json'
        check(filehash(p)==plan['pool'][name]['hash'],'Changed pool')
        pools[name]=load(p)['items']
        dev[name]=development(name,records)
    snapshot(RUN/'lock.json',dict(settings=list(pools),retired=sorted(solved),dev=digest(dev),
                                   preflight=filehash(RUN/'offline.json')))
    return pools,dev


def loop(ledger,pools,dev,evaluator=None):
    for i,name in enumerate(ACTIVE):
        if name not in pools:
            continue
        seen=dev[name].copy()
        for j in range(BUDGET):
            ledger.stop()
            key=f'refine-{i}-{j:02d}'
            case,decision=pick(pools[name],seen,j)
            ledger.put('choose/'+key,dict(decision,history=digest(seen)))
            obs=measure(ledger,evaluator,name,'refinement',key,case)
            if obs['win']:
                break
            if obs.get('missing'):
                raise RuntimeError('Missing follow-up evidence, no retry')
            seen.append(dict(geometry=case['geometry'],x=case['x'],progress=obs['progress']))
    result=status(ledger)
    ledger.put('complete',result)
    return result


def run():
    pools,dev=inputs()
    db=Ledger(RUN)
    try:
        db.stop()
        if not db.read('complete'):
            if pools:
                with opened(RUN) as engine:
                    loop(db,pools,dev,LiveSearch(engine))
            else:
                loop(db,pools,dev)
    finally:
        write(RUN/'progress.json',status(db))
        db.db.close()
    db=Ledger(RUN,True)
    try:
        final=loop(db,pools,dev)
        print('Verified refinement replay',final['starts'],final['solved'],flush=True)
    finally:
        db.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['offline','run'])
    (offline if parser.parse_args().mode=='offline' else run)()
