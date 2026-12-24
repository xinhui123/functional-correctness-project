"""Compare the pinned-board export with upstream automatic centering on L1.

Use only originally valid designs. Never manufacture a translation. The upstream
compiler decides all coordinates. Keep this cohort out of frozen search results.
"""
from pathlib import Path
from copy import deepcopy
import argparse
import csv
import tempfile
import xml.etree.ElementTree as ET
from unittest.mock import patch

from field_ground import (ROOT, FAST, Ledger, load, write, snapshot, digest, filehash, check,
                          remap, inventory, opened, measure)
from field_input_adapter import verify_adapter
from field_probes import L0,L1,retired
from run_field_free import PAIR,PROBE,SEARCH,Free,contract

RUN=FAST/'free3'/'upstream'
REPORT=ROOT/'reports/field_free_20261224'


def generated(tree,setting,folder):
    import besiegefield_core as core
    return ET.fromstring(core.upstream()[1].json_to_xml(deepcopy(tree),str(folder/'raw.bsg'),setting))


def projections():
    for q in load(PAIR/'offline.json')['plan']['machines']:
        if q['name'] in (L1,L0):
            yield q['source'],q['name'],q['tree']
    for i,q in enumerate(load(PROBE/'offline.json')['rows']):
        if q['name'] in (L1,L0):
            yield f'probe-{i:02d}',q['name'],q['tree']
    for i,group in enumerate(load(SEARCH/'pools/5/pool.json')):
        for j,item in enumerate([group['parent'],*group['pool']]):
            yield f'group-{i}-{j}',L1,item['tree']


def compiler(standard):
    def original(program,s,directory,token,*,ground=0.):
        path=Path(directory)
        check(RUN.resolve() in path.resolve().parents and s['id']==L1 and not ground,'Upstream test only')
        job=standard(program,s,path,token,ground=ground)
        emitted=generated(program,s,path)
        final=ET.parse(job['prepared_bsg'])
        a=final.find('./Global/Position')
        b=emitted.find('./Global/Position')
        check((float(b.get('x')),float(b.get('z'))) in ((-.5,-.75),(-.75,-.5)),'Unexpected automatic fit')
        check(a.get('y')==b.get('y') and a.get('x')==a.get('z')=='-0.75','Unexpected reference placement')
        check(final.find('./Global/Rotation').attrib==emitted.find('./Global/Rotation').attrib,'Rotation')
        before=final.findall('./Blocks/Block')
        after=emitted.findall('./Blocks/Block')
        for old,new in zip(before,after,strict=True):
            check(old.get('id')==new.get('id') and ET.tostring(old.find('Transform'))==
                  ET.tostring(new.find('Transform')),'Local transforms differ')
        write(path/'centering.json',dict(reference=a.attrib,upstream=b.attrib,training=False))
        a.attrib.update(b.attrib)
        final.write(job['prepared_bsg'],encoding='utf-8',xml_declaration=True)
        job.update(prepared_sha256=filehash(job['prepared_bsg']),upstream_autofit=True)
        return job
    return original


def offline():
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    RUN.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    rows=[]
    items=[]
    with remap(inventory()['bindings']),tempfile.TemporaryDirectory(dir=RUN) as d:
        cat=w.catalog()
        for key,name,tree in projections():
            position=generated(tree,cat[name],Path(d)).find('./Global/Position')
            rows.append(dict(key=key,setting=name,geometry=digest(tree),**position.attrib))
            if name!=L1 or not key.startswith('probe-') or float(position.get('x'))==float(position.get('z')):
                continue
            ref=load(PROBE/'controls'/'trials'/key/'receipt.json')
            check(ref['status']=='scored' and ref['job']['program']==tree,'No eligible comparison')
            test=compiler(native.compile_candidate)(tree,cat[name],Path(d)/key,f'ms{len(items):012x}')
            verify_adapter(test,cat[name])
            items.append(dict(key=key,tree=tree,geometry=ref['geometry'],
                              expected=[float(position.get(k)) for k in 'xz']))
    check(len(items)==4,'Expected four authored mechanism controls')
    with (REPORT/'gear_autofit.csv').open('w',encoding='utf8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0].keys()))
        out.writeheader()
        out.writerows(rows)
    plan=dict(policy=contract(),script=filehash(__file__),items=items)
    snapshot(RUN/'offline.json',plan)
    print('Upstream automatic position audited',len(rows),'matched cases',len(items),flush=True)
    return plan


def run():
    import besiegefield_tasks as native
    for root in (PAIR,PROBE/'controls',SEARCH):
        check((root/'ledger.sqlite').exists(),'Earlier phase missing')
        if L1 in retired(root):
            print('Gearing L1 already solved, skipped')
            return
    plan=load(RUN/'offline.json')
    check(plan['policy']==contract() and plan['script']==filehash(__file__),'Stale comparison')
    db=Ledger(RUN)
    try:
        db.stop()
        if db.read('complete'):
            return
        with opened(RUN) as engine,patch.object(native,'compile_candidate',compiler(native.compile_candidate)):
            for item in plan['items']:
                expected=item['expected']
                ref=load(PROBE/'controls'/'trials'/item['key']/'receipt.json')
                check(ref['geometry']==item['geometry'] and ref['job']['program']==item['tree'],'Different machine')
                obs=measure(db,Free(engine),L1,'upstream_fit',item['key'],item)
                check(not obs.get('missing') and all(abs(a-b)<.05 for a,b in zip(obs['pose']['start_xz'],expected)),
                      'Wrong imported placement')
                if obs['win']:
                    break
        db.put('complete',dict(count=len(db.all('out/'))))
    finally:
        write(RUN/'results.json',dict(training=False,observations=db.all('out/')))
        db.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['offline','run'])
    (offline if parser.parse_args().mode=='offline' else run)()
