"""Fresh Free Build cohort. The native level, clock and validator stay unchanged."""
import field_ground as fg
from field_ground import (SCOPE, ROOT, FAST, opened, Ledger, measure, load, write, digest, filehash,
                          check, snapshot, remap, inventory)
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import field_probes as probes
import support_bounds
import argparse

PAIR=FAST/'free0'
PROBE=FAST/'free1'
SEARCH=FAST/'free2'
SCRIPTS=Path(__file__).resolve().parent


def contract():
    return dict(mode='editor-free-build',probe=probes.pins(),
                files={f:filehash(SCRIPTS/f) for f in
                ['run_field_free.py','matrix_physics_console.py','support_bounds.py','field_input_adapter.py']},
                enabled_screenshot=filehash(PAIR/'free_build_enabled.png'))


def bounds_proof(folder):
    record=load(folder/'receipt.json')
    job=record['job']
    check(job['editor_free_build']['enabled_after'] is True,'Free Build missing at import')
    screen=Path(job['capture_dir'])/'before_screen.png'
    with Image.open(screen) as im:
        check(support_bounds.selected(im),'Free Build missing after arming')
    return dict(mode='editor-free-build',after_import=True,at_start=True,screen=filehash(screen))


class Free(fg.Grounded):
    def launch(self,key,item,name,charge):
        check(name in SCOPE,'Out of scope')
        folder=self.engine.run/'trials'/key
        def before_start(info):
            proof=bounds_proof(folder)
            write(folder/'free_build.json',proof)
            charge(dict(info,free_build=proof))
        return super().launch(key,item,name,before_start)

    def finish(self,key,name,result):
        out=super().finish(key,name,result)
        if out is not None:
            folder=self.engine.run/'trials'/key
            check(bounds_proof(folder)==load(folder/'free_build.json'),'Free Build evidence changed')
            out.update(free_build=True)
        return out


def prepare():
    with Image.open(PAIR/'free_build_enabled.png') as im:
        check(support_bounds.selected(im),'Selected control not recognized')
    with Image.open(fg.TOOL) as im:
        check(not support_bounds.selected(im),'Inactive control not recognized')
    old=load(fg.RUN/'offline.json')
    check(old==fg.spec(),'Changed ground conditions')
    source=load(probes.ROOT/'offline.json')
    check(source['source']==probes.pins(),'Probe source changed')
    snapshot(PAIR/'offline.json',dict(plan=old,policy=contract()))
    snapshot(PROBE/'offline.json',source)
    print('Offline Free Build checks passed. Five pairs, four planned launches each.',flush=True)


def pairs():
    plan=fg.spec()
    lock=dict(plan=plan,policy=contract())
    check(lock==load(PAIR/'offline.json'),'Changed offline policy')
    snapshot(PAIR/'lock.json',lock)
    ledger=Ledger(PAIR)
    try:
        if ledger.read('complete'):
            return
        ledger.stop()
        with opened(PAIR) as engine:
            for i,item in enumerate(plan['machines']):
                name=item['name']
                for k,ground in enumerate(plan['order'][i%2]):
                    key=f'check-{i}-{k}'
                    obs=measure(ledger,Free(engine,ground),name,'control',key,item)
                    check(not obs.get('missing'),'Missing paired observation')
                    print('FREE BUILD',key,'auto-ground',ground,'start',round(obs['pose']['y0'],3),
                          'early drop',round(obs['pose']['drop_first_half_second'],3),flush=True)
                    if obs['win']:
                        break
            ledger.put('complete',dict(count=len(ledger.all('out/'))))
    finally:
        write(PAIR/'controls.json',ledger.all('out/'))
        ledger.db.close()


def controls():
    check(load(PAIR/'lock.json')['policy']==contract(),'Controller changed')
    snapshot(PROBE/'policy.json',contract())
    with patch.object(probes,'PAIRS',PAIR),patch.object(probes,'ROOT',PROBE),patch.object(probes,'Grounded',Free):
        probes.run()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['offline','run','pairs','controls'])
    mode=ap.parse_args().mode
    if mode=='offline':
        prepare()
    if mode in ('run','pairs'):
        pairs()
    if mode in ('run','controls'):
        controls()
