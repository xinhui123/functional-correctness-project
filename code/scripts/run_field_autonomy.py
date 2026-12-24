"""One local campaign. Execute offline first. Live never imports a text generation policy."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import argparse
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from field_autonomy.common import ROOT, FAST, SCOPED, CFG, check, contract, load, write, digest, snapshot
from field_autonomy.controller import Ledger, curriculum, histories, status

RUN=FAST/'fa1'
os.environ.setdefault('MPLCONFIGDIR',str(RUN/'cache'))


def offline(run,inventory,pools,seal):
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    from field_autonomy.signals import extract
    from field_autonomy.live import receipt_summary
    from field_autonomy.designs import archived
    cat=w.catalog()
    seen,won=archived()
    check(digest(sorted(seen))==inventory['blocked'],'History changed since preparation')
    reps={}
    with (ROOT/'reports/overnight_20261222/field.csv').open(encoding='utf-8-sig') as stream:
        for r in csv.DictReader(stream):
            if r['task'] in SCOPED:
                reps.setdefault(r['task'],r['receipt'])
    raw={}
    for n,task in enumerate(SCOPED):
        if task in won:
            check(task not in pools,'Already solved task scheduled')
            continue
        check(digest(cat[task])==inventory['settings'][task]['signature'],'Settings mismatch')
        raw[task]=receipt_summary(load(ROOT/reps[task])['job'],cat[task])
        print('TRACE',task,raw[task]['diag'],flush=True)
        for g in pools[task]:
            if not g['parent']:
                continue
            for item in [g['parent']]+g['pool']:
                check(item['geometry'] not in seen,'Duplicate design')
                seen.add(item['geometry'])
    with TemporaryDirectory(prefix='field-check-') as temp:
        for n,task in enumerate(SCOPED):
            if not pools.get(task):
                continue
            g=next(g for g in pools[task] if g['parent'])
            for i,r in enumerate(([g['parent']]+g['pool'])[:2]):
                job=native.compile_candidate(r['tree'],cat[task],Path(temp)/str(n),f'preview{n}{i}')
                check(len(job['program'])==job['parts'],'Compiler mismatch')
        print('Round trips completed. Simulating the decision pipeline with synthetic outcomes.',flush=True)
        l=Ledger(Path(temp))
        try:
            out=curriculum(l,pools)
            check(out['solved']==0 and out['retained']=='U0','All-zero controls were promoted')
            check(out['starts']==out['finished']<=CFG['max_starts_total'],'Accounting')
            check(len(l.all('end/'))==7,'Incomplete waves')
            check(len(l.read('lineage/E2')['trace'])==2,'No second nomination')
        finally:
            l.db.close()
        audit=Ledger(Path(temp),replay=True)
        try:
            check(curriculum(audit,pools)==out,'Synthetic decision replay disagreed')
        finally:
            audit.db.close()
    check(contract()==seal['contract'],'Source changed during preflight')
    write(run/'offline.json',dict(seal=digest(seal),trace_checks=raw,synthetic=out))
    print('OFFLINE PASSED',len(raw),'recorded trace checks',out['starts'],'synthetic outcomes replayed',flush=True)


def report(run,ledger):
    result=ledger.read('complete') or status(ledger)
    write(run/'summary.json',result)
    with (run/'trials.csv').open('w',encoding='utf8',newline='') as stream:
        fields=['key','setting','wave','geometry','win','score','metric','progress','simulated','token','raw','blueprint','missing','diag']
        csvout=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore')
        csvout.writeheader()
        for k,r in ledger.all('out/').items():
            csvout.writerow(dict(r,key=k[4:],diag=json.dumps(r.get('diag'))))
    print(json.dumps(result['settings'],indent=2),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','offline','run','report','replay','status'])
    action=parser.parse_args().command
    run=RUN.resolve()
    if action=='prepare':
        from field_autonomy.prepare import prepare
        prepare(run)
        return
    if action in ('status','report'):
        ledger=Ledger(run,replay=True)
        if action=='status':
            print(json.dumps(status(ledger),indent=2))
        else:
            report(run,ledger)
        ledger.db.close()
        return
    inventory=load(run/'inventory.json')
    pools=histories(run,inventory)
    seal=dict(contract=contract(),inventory=digest(inventory))
    if action=='offline':
        offline(run,inventory,pools,seal)
        return
    check(load(run/'offline.json')['seal']==digest(seal),'Offline proof does not match these sources or pools')
    if action=='run':
        from field_autonomy.live import session
        from field_autonomy.designs import archived
        seen,won=archived()
        check(digest(sorted(seen))==inventory['blocked'] and not set(won).intersection(pools),'Archive changed or setting solved')
        snapshot(run/'lock.json',seal)
        ledger=Ledger(run)
        try:
            ledger.stop()
            if not ledger.read('complete'):
                with session(run,inventory) as evaluator:
                    curriculum(ledger,pools,evaluator)
        finally:
            report(run,ledger)
            ledger.db.close()
    check(digest(load(run/'lock.json'))==digest(seal),'Run contract changed')
    ledger=Ledger(run,replay=True)
    try:
        result=curriculum(ledger,pools)
        print('REPLAY VERIFIED',result['starts'],'charged',result['solved'],'solved',result['retained'],'retained')
    finally:
        ledger.db.close()


if __name__=='__main__':
    main()
