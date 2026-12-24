"""Relaunch the original six-level curriculum with validated local action bindings.

The first campaign stays immutable. Resume unaffected A trials one at a time at
their original request, never preloading future labels into training.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from field_autonomy.common import (CFG,FAST,SCOPED,ROOT,contract,check,digest,filehash,load,snapshot,write)
from field_autonomy.controller import Ledger, curriculum, histories, status
from field_autonomy.live import receipt_summary, session
from field_input_adapter import identity, remap, translated_inventory, verify_adapter
from run_field_autonomy import report

PILOT=FAST/'fa1'
RUN=FAST/'fa2'
AFFECTED=set(SCOPED[1:4])
# Preserve complete qualification and audit. Truncate development to charge
# even the invalid starts and the three separate diagnostic launches.
SKIP={0:[4],1:[0,1,5,7,9],2:[0,1,5,7,9],3:[0,1,5,7],4:[],5:[]}
os.environ.setdefault('MPLCONFIGDIR',str(RUN/'cache'))


def source_contract():
    pins=contract()
    for f in [Path(__file__),Path(__file__).with_name('field_input_adapter.py')]:
        pins['files'][f.relative_to(ROOT).as_posix()]=filehash(f)
    return pins


def make_inventory(profile):
    from field_autonomy.designs import archived
    import besiegefield_windows_tasks as w
    original=load(PILOT/'inventory.json')
    check(load(PILOT/'lock.json')==dict(contract=contract(),inventory=digest(original)),'Pilot sources changed')
    pools=histories(PILOT,original)
    seen,won=archived()
    check(not won.intersection(SCOPED) and digest(sorted(seen))==original['blocked'],'Archive changed')
    cat=w.catalog()
    ledger=Ledger(PILOT,True)
    try:
        old=ledger.all('out/')
        check(len(old)==len(ledger.all('start/'))==91 and not any(v.get('missing') or v['win'] for v in old.values()),
              'Check for pending or retired cases')
        check(ledger.read('end/A') is not None and not ledger.read('end/B'),'Unexpected stopping point')
    finally:
        ledger.db.close()
    previous=Counter(v['setting'] for v in old.values())
    probes=Counter({SCOPED[1]:1,SCOPED[2]:2})
    corrected=translated_inventory(original,profile)
    ref=load(FAST/'fa1_input_check'/'diagnostic.json')['report']
    check(not ref['native_win'],'Retired diagnostic')
    for key in ('A-2-01-c5','A-1-00-c0'):
        rec=load(FAST/'fa1_keycheck'/'trials'/key/'receipt.json')
        check(not rec['result']['win'] and rec['status']=='scored','Retired or missing diagnostic')
        with remap(profile):
            actual=w.catalog()[rec['task']]
            verify_adapter(rec['job'],actual)
            check(receipt_summary(rec['job'],actual)==rec['result'],'Diagnostic mismatch')
    reuse={}
    for k,r in old.items():
        key=k[4:]
        if r['wave']!='A' or r['setting'] in AFFECTED:
            continue
        path=PILOT/'trials'/key/'receipt.json'
        rec=load(path)
        check(rec['geometry']==r['geometry'] and rec['task']==r['setting'],'Stale trial')
        original_task=cat[rec['task']]
        verify_adapter(rec['job'],original_task)
        summary=receipt_summary(rec['job'],original_task)
        check(summary==rec['result'] and all(r[k]==v for k,v in summary.items()),'Cannot restore '+key)
        reuse[key]=dict(sha=filehash(path),setting=rec['task'],geometry=r['geometry'])
    check(len(reuse)==40,'Unexpected reuse count')
    print('Rechecked all 40 unaffected A receipts and both remapped controls.',flush=True)
    budgets={}
    for i,name in enumerate(SCOPED):
        groups=pools[name]
        for ordinal in SKIP[i]:
            groups[ordinal]=dict(parent=None,pool=[],template='previously-charged')
        count=sum(1+min(3,len(g['pool'])) for g in groups if g['parent'])
        total=sum(1+len(g['pool']) for g in groups if g['parent'])
        reused=sum(m['setting']==name for m in reuse.values())
        cost=count+previous[name]+probes[name]-reused
        check(cost<=CFG['max_starts_per_setting'],'Combined cap')
        budgets[name]=dict(first=previous[name],probes=probes[name],reused=reused,slots=count,combined=cost)
        snapshot(RUN/'pools'/str(i)/'pool.json',groups)
        corrected['settings'][name].update(candidate_count=total,sha=digest(groups))
    check(sum(v['combined'] for v in budgets.values())<=CFG['max_starts_total'],'Global cap')
    inv=dict(corrected,bindings=profile,carry=reuse,budgets=budgets)
    snapshot(RUN/'inventory.json',inv)
    return inv


def offline():
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    pins=source_contract()
    profile=identity()
    check(not (RUN/'lock.json').exists(),'Live campaign already sealed')
    inv=make_inventory(profile)
    pools=histories(RUN,inv)
    with TemporaryDirectory() as d,remap(profile):
        cat=w.catalog()
        for i,name in enumerate(SCOPED):
            group=next(g for g in pools[name] if g['parent'])
            for j,x in enumerate([group['parent'],group['pool'][0]]):
                job=native.compile_candidate(x['tree'],cat[name],Path(d)/str(i),f'probe{i}{j}',ground=0.)
                verify_adapter(job,cat[name])
        print('Validated all six compilers with local settings. Beginning synthetic run.',flush=True)
        l=Ledger(Path(d))
        try:
            result=curriculum(l,pools)
            check(result['starts']==sum(v['slots'] for v in inv['budgets'].values()),'Unexpected starts')
            check(result['solved']==0 and result['retained']=='U0' and len(l.all('end/'))==7,'Unexpected promotion')
            check(len(l.read('lineage/E2')['trace'])==2,'Missing second generation')
            for key,ref in inv['carry'].items():
                check(l.read('start/'+key)['geometry']==ref['geometry'],'Fixed A order changed')
        finally:
            l.db.close()
        l=Ledger(Path(d),True)
        try:
            check(curriculum(l,pools)==result,'Replay mismatch')
        finally:
            l.db.close()
    check(pins==source_contract() and identity()==profile,'Contract changed')
    write(RUN/'offline.json',dict(seal=digest(dict(contract=pins,inventory=digest(inv))),synthetic=result))
    print('BOUND OFFLINE PASSED',result['starts'],'decisions, 40 reused A observations, maximum',
          sum(v['combined'] for v in inv['budgets'].values()),'combined starts',flush=True)


class Bound:
    def __init__(self,engine,inv):
        self.engine=engine
        self.inv=inv

    def carried(self,key,item,name):
        meta=self.inv['carry'][key]
        path=PILOT/'trials'/key/'receipt.json'
        check(key.startswith('A-') and name not in AFFECTED and
              filehash(path)==meta['sha'] and meta['geometry']==item['geometry'] and
              name==meta['setting'],'Unsafe reuse')
        rec=load(path)
        snapshot(RUN/'trials'/key/'receipt.json',dict(rec,source='fa1',fresh_launch=False))
        return rec['result']

    def launch(self,key,item,name,charge):
        if key in self.inv['carry']:
            old=self.carried(key,item,name)
            charge(dict(token=old['token'],blueprint=old['blueprint'],source='fa1'))
            return old
        check(identity()==self.inv['bindings'],'Local controls changed')
        check(not (key.startswith('A-') and name not in AFFECTED),'Uncached fixed baseline')
        result=self.engine.launch(key,item,name,charge)
        verify_adapter(load(RUN/'trials'/key/'receipt.json')['job'],self.engine.cat[name])
        return result

    def recover(self,key,item,name):
        if key in self.inv['carry']:
            return self.carried(key,item,name)
        result=self.engine.recover(key,item,name)
        if result is not None:
            verify_adapter(load(RUN/'trials'/key/'receipt.json')['job'],self.engine.cat[name])
        return result


def run(live):
    inv=load(RUN/'inventory.json')
    pools=histories(RUN,inv)
    seal=dict(contract=source_contract(),inventory=digest(inv))
    check(load(RUN/'offline.json')['seal']==digest(seal),'Invalid offline proof')
    if live:
        from field_autonomy.designs import archived
        seen,won=archived()
        check(not won.intersection(SCOPED) and digest(sorted(seen))==inv['blocked'],'Archive changed')
        check(identity()==inv['bindings'],'Input bindings changed')
        snapshot(RUN/'lock.json',seal)
        ledger=Ledger(RUN)
        try:
            ledger.stop()
            if not ledger.read('complete'):
                with remap(inv['bindings']), session(RUN,inv) as e:
                    curriculum(ledger,pools,Bound(e,inv))
        finally:
            report(RUN,ledger)
            ledger.db.close()
    check(load(RUN/'lock.json')==seal,'Unexpected live seal')
    l=Ledger(RUN,True)
    try:
        result=curriculum(l,pools)
        print('REPLAY VERIFIED',result['starts'],'accounted for,',result['solved'],'solved,',result['retained'],'retained.')
    finally:
        l.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['offline','run','replay','status'])
    command=parser.parse_args().command
    if command=='offline':
        offline()
    elif command=='status':
        l=Ledger(RUN,True)
        try:
            print(json.dumps(status(l)['settings'],indent=2))
        finally:
            l.db.close()
    else:
        run(command=='run')
