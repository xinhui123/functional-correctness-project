"""Versioned native pre-grounding and matched controls. Leaves the pilot immutable."""
import os
for env in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[env]='1'
import math
from contextlib import contextmanager
from pathlib import Path
import time
import xml.etree.ElementTree as ET
from unittest.mock import patch
from tempfile import TemporaryDirectory

from field_autonomy.common import FAST, ROOT, SCOPED, check, load, digest, write, filehash, snapshot
from field_autonomy.controller import Ledger, measure
from field_autonomy.live import session
from field_input_adapter import remap, identity, verify_adapter

RUN=FAST/'g0'
REFERENCE=FAST/'fa2'
SCOPE=tuple(load(ROOT/'code/configs/besiegefield_focus_next.json')['settings'])
check(SCOPE==tuple(SCOPED[i] for i in (0,1,3,4,5)), 'Five-level scope changed')
CONTROL=('B-5-05-p','A-4-00-c0','audit-1-14-p','B-3-04-c5','A-0-02-c3')
TOOL=REFERENCE/'captures/msf12a6c9bb8c0/before_screen.png'


def inventory():
    inv=load(REFERENCE/'inventory.json')
    check(inv['bindings']==identity(),'Installed controls changed')
    inv['settings'][SCOPED[2]]={'retired':True}
    return inv


def physical(job):
    # Only the independent capture token, generated GUIDs and file name may differ.
    root=ET.parse(job['prepared_bsg']).getroot()
    old=job['id']
    root.set('name','capture')
    for b in root.findall('./Blocks/Block'):
        b.attrib.pop('guid',None)
    lua=root.find(".//StringArray[@key='lua_data']")
    lua.text=lua.text.replace(old,'capture')
    return digest(ET.tostring(root,encoding='unicode'))


def geometry_metrics(job):
    import besiegefield_tasks as native
    points=[r for r in native.jsonl(Path(job['capture_dir'])/'samples.jsonl')
            if r['kind']=='part' and r['index']==0 and r['alive']]
    start,end=points[0],points[-1]
    src=ET.parse(job['prepared_bsg']).find('./Global/Position')
    return dict(y0=start['y'],end_y=end['y'],start_xz=[start['x'],start['z']],
          exported_y=float(src.get('y')),drop=start['y']-end['y'],
          drop_first_half_second=start['y']-min(r['y'] for r in points if r['tick']<=50),
          drift=math.hypot(start['x']-end['x'],start['z']-end['z']))


def template_check(screen):
    import numpy as np
    from PIL import Image
    check(screen.size==(1920,1080),'Expected calibrated 1920 x 1080')
    def white(im):
        return np.asarray(im.convert('RGB')).min(axis=2)>180
    with Image.open(TOOL) as reference:
        a=white(reference.crop((937,22,981,67)))
    b=white(screen.crop((937,22,981,67)))
    ratio=float((a&b).sum()/max(1,(a|b).sum()))
    check(a.sum()>60 and ratio>.53,'Ground tool icon mismatch %.3f'%ratio)
    return ratio


class Grounded:
    """Call the native toolbar action after verified import and before monitor arm."""
    def __init__(self,engine,ground=True):
        self.engine,self.ground=engine,ground

    def launch(self,key,item,name,charge):
        check(name in SCOPE,'Setting retired or out of scope')
        e=self.engine
        game=e.game
        ui=game.ui
        bridge=game.bridge
        command=bridge.command
        folder=e.run/'trials'/key
        evidence={}
        def verified_arm(action,**kw):
            if action=='arm':
                check(not evidence,'Duplicate arm')
                game.stop_check()
                state=command('ping')
                check(not state['simulating'],'Ground tool requires a stopped game')
                rec=load(folder/'receipt.json')
                job=rec['job']
                check(rec['task']==name and job['id']==kw['token'],'Wrong request')
                verify_adapter(job,e.cat[name])
                body=physical(job)
                if 'physical' in item:
                    check(body==item['physical'],'Different control machine')
                ui.check(recover=False)
                before=ui.gui.screenshot()
                similarity=template_check(before)
                before.save(folder/'before_tool.png')
                if self.ground:
                    ui.check(recover=False)
                    ui.held_click(960,44)
                time.sleep(.8)
                ui.check(recover=False)
                ui.gui.moveTo(1150,160)
                time.sleep(.25)
                check(not command('ping')['simulating'],'Premature start')
                evidence.update(grounded=self.ground,template_match=similarity,
                                token=kw['token'],physical=body,tool='SET MACHINE ON GROUND')
                write(folder/'placement.json',evidence)
            return command(action,**kw)
        def reserve(info):
            check(evidence and info['token']==evidence['token'],'Start before placement')
            charge(dict(info,grounded=self.ground,physical=evidence['physical']))
        with patch.object(bridge,'command',verified_arm):
            result=e.launch(key,item,name,reserve)
        return self.finish(key,name,result)

    def finish(self,key,name,result):
        if result is None:
            return None
        folder=self.engine.run/'trials'/key
        rec=load(folder/'receipt.json')
        job=rec['job']
        verify_adapter(job,self.engine.cat[name])
        a=load(folder/'placement.json')
        check(a['grounded']==self.ground and a['physical']==physical(job) and a['token']==job['id'],'Arm evidence')
        return dict(result,grounded=self.ground,pose=geometry_metrics(job))

    def recover(self,key,item,name):
        return self.finish(key,name,self.engine.recover(key,item,name))


@contextmanager
def opened(run):
    inv=inventory()
    with remap(inv['bindings']), session(run,inv) as engine:
        yield engine


def controls():
    rows=[]
    for k in CONTROL:
        rec=load(REFERENCE/'trials'/k/'receipt.json')
        check(rec['task'] in SCOPE and not rec['result']['win'],'Not an unsolved machine')
        job=rec['job']
        check(filehash(job['prepared_bsg'])==job['prepared_sha256'],'Control hash')
        rows.append(dict(source=k,name=rec['task'],tree=job['program'],geometry=rec['geometry'],
                         physical=physical(job)))
    check({r['name'] for r in rows}==set(SCOPE),'Missing control')
    return rows


def spec():
    return dict(machines=controls(),bindings=inventory()['bindings'],icon=filehash(TOOL),
                script=filehash(__file__),order=[[False,True,True,False],[True,False,False,True]])


def offline():
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    from PIL import Image
    plan=spec()
    with TemporaryDirectory() as path, remap(plan['bindings']):
        cat=w.catalog()
        for i,item in enumerate(plan['machines']):
            name=item['name']
            old=load(REFERENCE/'trials'/item['source']/'receipt.json')['job']
            job=native.compile_candidate(item['tree'],cat[name],Path(path)/str(i),'ms00000000000'+str(i))
            verify_adapter(job,cat[name])
            with Image.open(Path(old['capture_dir'])/'before_screen.png') as im:
                overlap=template_check(im)
            check(physical(job)==item['physical'],'Offline machine differs '+name)
            print(name,'verified geometry, controls, tool',round(overlap,3),flush=True)
    snapshot(RUN/'offline.json',plan)


def run():
    plan=spec()
    check(plan==load(RUN/'offline.json'),'Rerun offline checks')
    snapshot(RUN/'lock.json',plan)
    ledger=Ledger(RUN)
    try:
        ledger.stop()
        with opened(RUN) as engine:
            for i,item in enumerate(plan['machines']):
                name=item['name']
                for k,ground in enumerate(plan['order'][i%2]):
                    key=f'check-{i}-{k}'
                    obs=measure(ledger,Grounded(engine,ground),name,'control',key,item)
                    check(not obs.get('missing'),'Missing matched trial')
                    print('PLACEMENT',key,'ground',ground,'start',round(obs['pose']['y0'],4),
                          'drop',round(obs['pose']['drop_first_half_second'],4),flush=True)
                    if obs['win']:
                        break
            ledger.put('complete',dict(count=len(ledger.all('out/'))))
    finally:
        write(RUN/'controls.json',ledger.all('out/'))
        ledger.db.close()


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['offline','run'])
    (offline if parser.parse_args().mode=='offline' else run)()
