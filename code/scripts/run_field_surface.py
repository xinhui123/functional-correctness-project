"""Free Build continuation after checking paired placement against the authored scene.

Run this entry point for the mechanism controls and the search. The editor tool
puts a crane on the world floor below the elevated deck. Preserve its original
import on Fetch. A shifted control is a separate, unscored diagnostic only.
"""
import argparse
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
import run_field_free as native_free
import run_field_free_search as search
from field_ground import (Ledger, measure, opened, check, load, filehash, inventory, remap,
                          snapshot, write, SCOPE)
from field_probes import FETCH, retired
from run_field_free import PAIR, PROBE, SEARCH, Free

DIAGNOSTIC=PROBE/'elevated'
PLACEMENT={name:name!=FETCH for name in SCOPE}
HANDOFF='Phase handoff after free0 for elevated deck placement on Fetch. No valid probe launches here yet.'


def deck():
    # Use the top of the horizontal collider under the origin, not the build zone.
    scene=load(PAIR/'scene_inventory/bf30_fetch_fetch_level1.json')
    planes=[e for e in scene if e['prefab']==7000 and all(e['min_'+k]<=0<=e['max_'+k] for k in 'xz')]
    y=max(e['max_y'] for e in planes)
    check(abs(y-14.6)<.01,'Unexpected Fetch deck')
    return round(y,2)


def reference():
    machine,=[m for m in load(PAIR/'offline.json')['plan']['machines'] if m['name']==FETCH]
    return machine


def adjustment():
    """Diagnostic Y translation only. Never used by probes or the search."""
    base=load(PAIR/'trials/check-2-0/receipt.json')
    check(base['task']==FETCH and base['geometry']==reference()['geometry'],'Wrong pair for deck diagnostic')
    return round(deck()+1.0-load(PAIR/'controls.json')['out/check-2-0']['pose']['y0'],2)


def diagnostic_compiler(compiler):
    def shifted(program,setting,directory,token,*,ground=0.):
        check(DIAGNOSTIC.resolve() in Path(directory).resolve().parents,'Diagnostic folder required')
        check(setting['id']==FETCH and program==reference()['tree'] and ground==0,'Calibration control only')
        job=compiler(program,setting,directory,token,ground=adjustment())
        job.update(eligible=False,diagnostic_y_shift=adjustment())
        return job
    return shifted


def validate_control():
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    from field_input_adapter import verify_adapter
    from field_ground import physical
    ref=reference()
    with remap(inventory()['bindings']), TemporaryDirectory(dir=DIAGNOSTIC) as tmp:
        s=w.catalog()[FETCH]
        job=diagnostic_compiler(native.compile_candidate)(ref['tree'],s,tmp,'ms000000012345')
        verify_adapter(job,s)
        source=load(PAIR/'trials/check-2-0/receipt.json')['job']
        y=float(ET.parse(source['prepared_bsg']).find('./Global/Position').get('y'))
        tree=ET.parse(job['prepared_bsg'])
        pos=tree.find('./Global/Position')
        check(abs(float(pos.get('y'))-y-adjustment())<1.e-6,'Wrong placement offset')
        pos.set('y',str(y))
        undo=Path(tmp)/'restored.bsg'
        tree.write(undo,encoding='utf-8',xml_declaration=True)
        check(physical(dict(job,prepared_bsg=undo))==ref['physical'],'Changed geometry or controls')


def evidence():
    check(load(PAIR/'lock.json')['policy']==native_free.contract(),'Changed Free Build contract')
    done=retired(PAIR)
    pairs=load(PAIR/'controls.json')
    check({v['setting'] for v in pairs.values()}==set(SCOPE),'Missing setting')
    for name in SCOPE:
        rows=[v for v in pairs.values() if v['setting']==name]
        check(all(v.get('free_build') and not v.get('missing') for v in rows),'Missing evidence')
        if name not in done:
            check(sorted(v['grounded'] for v in rows)==[False,False,True,True],'Pair incomplete')
            if name==FETCH:
                check(all((v['pose']['y0']<deck())==v['grounded'] for v in rows),'Fetch placement changed')
    return dict(source=filehash(__file__),pairs=filehash(PAIR/'controls.json'),planes=deck(),
                search=search.sources(),settings=PLACEMENT,prior_solved=sorted(done),
                preflight=filehash(SEARCH/'offline.json'))


def preflight():
    proof=evidence()
    DIAGNOSTIC.mkdir(parents=True,exist_ok=True)
    if FETCH not in proof['prior_solved']:
        validate_control()
    pools=search.read_pools()
    check(set(pools)==set(SCOPE),'Wrong search scope')
    snapshot(PROBE/'placement.json',proof)
    print('Verified Free Build pairs and platform-aware placement',proof['settings'],flush=True)


def diagnostic():
    import besiegefield_tasks as native
    if FETCH in retired(PAIR):
        return
    ledger=Ledger(DIAGNOSTIC)
    try:
        if ledger.read('complete'):
            return
        ledger.stop()
        with opened(DIAGNOSTIC) as engine, patch.object(native,'compile_candidate',diagnostic_compiler(native.compile_candidate)):
            item={k:v for k,v in reference().items() if k!='physical'}
            for i in range(2):
                obs=measure(ledger,Free(engine,False),FETCH,'excluded_y_offset',f'elevated-{i}',item)
                check(not obs.get('missing'),'Calibration missing')
                print('ELEVATED, unscored',obs['pose'],flush=True)
                if obs['win'] or abs(obs['pose']['y0']-(deck()+1.0))>.15:
                    break
        ledger.put('complete',dict(eligible=False,count=len(ledger.all('out/'))))
    finally:
        write(DIAGNOSTIC/'results.json',dict(eligible=False,observations=ledger.all('out/')))
        ledger.db.close()


class ByScene:
    def launch(self,key,item,name,charge):
        self.ground=PLACEMENT[name]
        return super().launch(key,item,name,charge)

    def recover(self,key,item,name):
        self.ground=PLACEMENT[name]
        return super().recover(key,item,name)

    def finish(self,key,name,result):
        out=super().finish(key,name,result)
        if out is not None:
            check(out['grounded']==PLACEMENT[name],'Wrong placement rule')
            if name==FETCH:
                check(out['pose']['y0']>deck(),'Crane below platform')
        return out


class LiveControls(ByScene,Free):
    pass


class LiveSearch(ByScene,search.Guided):
    pass


def run():
    preflight()
    # Preserve the specific handoff marker. Do not clear an operator's stop request.
    stop=PROBE/'STOP'
    if stop.is_file() and stop.read_text(encoding='utf8')==HANDOFF and not (PROBE/'handoff.txt').exists():
        stop.rename(PROBE/'handoff.txt')
    if stop.exists() or (PROBE.parent/'STOP').exists():
        raise InterruptedError('STOP requested')
    diagnostic()
    with patch.object(native_free,'Free',LiveControls):
        native_free.controls()
    snapshot(SEARCH/'placement.json',evidence())
    with patch.object(search,'Guided',LiveSearch):
        search.run()


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['offline','run'])
    (run if cli.parse_args().mode=='run' else preflight)()
