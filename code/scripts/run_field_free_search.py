"""Free Build cohort with original events, scene-distance feedback and sealed A-E."""
from run_field_free import (PAIR, PROBE, SEARCH, SCRIPTS, Free, SCOPE, ROOT, FAST, contract,
    opened, inventory, remap, filehash, snapshot, check, write, load, digest, Ledger)
from field_autonomy.controller import curriculum, status
from field_autonomy.common import SCOPED
from field_autonomy.live import receipt_summary
from field_input_adapter import verify_adapter
from field_probes import retired
from field_grounded_designs import proposals, RNG_SEED
from field_proximity import update
import argparse
from tempfile import TemporaryDirectory
from pathlib import Path
import csv


def sources():
    return dict(policy=contract(),code={f:filehash(SCRIPTS/f) for f in
               ('run_field_free_search.py','field_proximity.py','field_grounded_designs.py')},
               scope=list(SCOPE),seed=RNG_SEED,pairs=filehash(PAIR/'offline.json'),
               probes=filehash(PROBE/'offline.json'))


def history():
    # Geometry exclusions only, with no measurement columns entering the generator.
    with (ROOT/'reports/field_autonomy_20261223/measurements.csv').open(encoding='utf8') as f:
        earlier=list(csv.DictReader(f))
    check(not any(int(a['native_win']) for a in earlier if a['setting'] in SCOPE),'Prior winner in scope')
    reject={x['geometry'] for x in earlier}
    with (ROOT/'reports/overnight_20261222/field.csv').open(encoding='utf-8-sig') as f:
        reject.update(x['geometry'] for x in csv.DictReader(f))
    reject.update(a['geometry'] for a in load(PROBE/'offline.json')['rows'])
    reject.update(a['geometry'] for a in load(PAIR/'offline.json')['plan']['machines'])
    return reject


def build():
    import besiegefield_windows_tasks as w
    import besiegefield_tasks as native
    reject=history()
    manifest=dict(sources=sources(),blocked=digest(sorted(reject)),pools={})
    check(not (SEARCH/'lock.json').exists(),'Existing sealed run')
    with remap(inventory()['bindings']), TemporaryDirectory() as tmp:
        cat=w.catalog()
        for name in SCOPE:
            i=SCOPED.index(name)
            folder=SEARCH/'pools'/str(i)
            if (folder/'seal.json').is_file() and load(folder/'seal.json')['source']==digest(manifest['sources']):
                groups=load(folder/'pool.json')
                check(load(folder/'seal.json')['hash']==digest(groups),'Unverified pool')
            else:
                groups=proposals(cat[name],reject,folder)
                write(folder/'seal.json',dict(source=digest(manifest['sources']),hash=digest(groups)))
            for group in groups:
                if not group['parent']:
                    continue
                for item in [group['parent'],*group['pool']]:
                    check(item['geometry'] not in reject and len(item['x'])==32,'Repeated geometry or invalid shape')
                    reject.add(item['geometry'])
            reps=next(([g['parent'],*g['pool'][:1]] for g in groups if g['parent']),[])
            for j,x in enumerate(reps):
                job=native.compile_candidate(x['tree'],cat[name],Path(tmp)/str(i),f'ms{i*100+j:012x}')
                verify_adapter(job,cat[name])
            count=sum(1+min(3,len(g['pool'])) for g in groups if g['parent'])
            check(len(groups)<=16 and count<=64,'Start budget')
            manifest['pools'][name]=dict(hash=digest(groups),slots=count)
            print('Offline',name,'slots',count,flush=True)
    snapshot(SEARCH/'proposals.json',manifest)


def read_pools():
    manifest=load(SEARCH/'proposals.json')
    check(manifest['sources']==sources() and manifest['blocked']==digest(sorted(history())),'Sources changed')
    pools={}
    for name in SCOPE:
        groups=load(SEARCH/'pools'/str(SCOPED.index(name))/'pool.json')
        check(manifest['pools'][name]['hash']==digest(groups),'Unexpected design pool')
        pools[name]=groups
    return pools


def test():
    pools=read_pools()
    with TemporaryDirectory() as tmp:
        for readonly in (False,True):
            ledger=Ledger(Path(tmp),readonly)
            try:
                result=curriculum(ledger,pools)
                check(result['solved']==0 and result['retained']=='U0' and
                      len(ledger.all('end/'))==7,'Synthetic run or replay')
            finally:
                ledger.db.close()
    snapshot(SEARCH/'offline.json',dict(seal=filehash(SEARCH/'proposals.json'),synthetic=result))
    print('Synthetic training and deterministic replay complete',result['starts'],flush=True)


class Guided(Free):
    def finish(self,key,name,result):
        obs=super().finish(key,name,result)
        if obs is None:
            return obs
        scores=update(self.engine.run,key,self.engine.cat[name],obs)
        # The physics outcome is immutable. Keep both labels for the postmortem.
        check(obs['score']==scores['score'] and obs['win']==scores['win'],'Result changed')
        write(self.engine.run/'trials'/key/'feedback.json',scores)
        return scores


def lock():
    check(load(SEARCH/'offline.json')['seal']==filehash(SEARCH/'proposals.json'),'No offline proof')
    solved=retired(PAIR)|retired(PROBE/'controls')
    # Diagnostic-only rejections have their own ledger and cannot retire a level.
    proof=dict(retired=sorted(solved),inputs=[filehash(SEARCH/'offline.json'),filehash(PAIR/'controls.json'),
                     filehash(PROBE/'controls/results.json')])
    snapshot(SEARCH/'lock.json',proof)
    return {k:v for k,v in read_pools().items() if k not in solved}


def run():
    pools=lock()
    db=Ledger(SEARCH)
    try:
        db.stop()
        if not db.read('complete'):
            with opened(SEARCH) as engine:
                curriculum(db,pools,Guided(engine))
    finally:
        write(SEARCH/'progress.json',status(db))
        db.db.close()
    db=Ledger(SEARCH,True)
    try:
        result=curriculum(db,pools)
        print('Verified decision replay',result['starts'],result['solved'],result['retained'])
    finally:
        db.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['offline','run','test'])
    mode=parser.parse_args().mode
    if mode=='offline':
        build()
    if mode!='run':
        test()
    else:
        run()
