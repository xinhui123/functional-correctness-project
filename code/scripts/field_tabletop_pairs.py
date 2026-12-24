"""Complete the two-condition comparison for all remaining eligible L0 pairs.

Each previously measured geometry has one missing ungrounded condition, except
the original paired control. Only the missing conditions may launch.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse

from field_ground import Ledger, measure, opened, load, write, snapshot, filehash, check, physical, FAST
from field_ground import inventory, remap
from field_input_adapter import verify_adapter
from field_probes import L0,retired
from run_field_free import PAIR, PROBE, SEARCH, Free, contract
from run_field_study_continuation import guarded
from run_field_goal_refine import RUN as EXTENSION

RUN=FAST/'free7'


def stored(run):
    db=Ledger(run,True)
    try:
        check(db.read('complete') is not None,'Earlier stage not closed')
        return {k[4:]:v for k,v in db.all('out/').items() if v['setting']==L0}
    finally:
        db.db.close()


def plan():
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    base=PROBE/'controls'
    prior=stored(PAIR)
    candidates=stored(base)
    if any(r.get('win') for r in (*prior.values(),*candidates.values())):
        return None
    observed={(e['geometry'],e['grounded']) for e in (*prior.values(),*candidates.values())}
    check(len(observed)==12 and len(candidates)==10,'Unexpected initial ground tests')
    cases=[]
    with remap(inventory()['bindings']),TemporaryDirectory() as tmp:
        setting=w.catalog()[L0]
        for i,(key,r) in enumerate(candidates.items()):
            check(not r.get('missing') and r['grounded'] and r['free_build'] and
                  (r['geometry'],False) not in observed,'Comparison already covered')
            ref=load(base/'trials'/key/'receipt.json')
            check(ref['status']=='scored' and ref['geometry']==r['geometry'] and ref['task']==L0,'Reference')
            old=ref['job']
            check(filehash(old['prepared_bsg'])==r['blueprint'],'Changed blueprint')
            item=dict(tree=old['program'],geometry=ref['geometry'],physical=physical(old),key=key)
            new=native.compile_candidate(item['tree'],setting,Path(tmp)/key,f'ms{i:012x}')
            verify_adapter(new,setting)
            check(physical(new)==item['physical'],'Paired control changed')
            cases.append(item)
    proof=dict(sources=contract(),controller=filehash(__file__),items=cases)
    snapshot(RUN/'offline.json',proof)
    print('Verified identical L0 pairs for remaining placement tests',len(cases),flush=True)
    return proof


def run():
    for stage in (PAIR,PROBE/'controls',SEARCH,EXTENSION):
        check((stage/'ledger.sqlite').exists(),'Earlier stage missing')
        if L0 in retired(stage):
            print('L0 already solved')
            return
    p=plan()
    if not p:
        return
    snapshot(RUN/'lock.json',p)
    db=Ledger(RUN)
    try:
        db.stop()
        if db.read('complete'):
            return
        with opened(RUN) as e:
            for item in p['items']:
                r=measure(db,Free(e,False),L0,'paired-tabletop',item['key'],item)
                check(not r.get('missing') and r['grounded'] is False,'Missing ungrounded observation')
                if r['win']:
                    break
        db.put('complete',dict(count=len(db.all('out/'))))
    finally:
        write(RUN/'results.json',dict(training=False,observations=db.all('out/')))
        db.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['offline','run'])
    if parser.parse_args().mode=='offline':
        plan()
    else:
        guarded(run,RUN)
