"""Resume incomplete pairs. Treat native pre-start rejections as unavailable."""
import field_ground as fg
from field_ground import ROOT, FAST, SCOPE, load, write, check, filehash, digest, snapshot, Ledger, measure, opened
from unittest.mock import patch
from pathlib import Path
import numpy as np

class Outside(RuntimeError):
    pass


def red_grid(image):
    # The native editor hashes the build-volume face bright red after a failed fit.
    rgb=np.asarray(image.convert('RGB'))
    r,g,b=rgb[100:975,240:1680,:].transpose((2,0,1))
    mask=(r>205)&(g<120)&(b>58)&(b<200)
    return int(mask.sum()),int((mask.sum(axis=0)>4).sum())


class Placement(fg.Grounded):
    def launch(self,key,item,name,charge):
        engine=self.engine
        game=engine.game
        bridge=game.bridge
        orig=bridge.command
        folder=engine.run/'trials'/key
        def prearm(action,**kw):
            if action=='arm' and self.ground:
                game.ui.check(recover=False)
                after=game.ui.gui.screenshot()
                from PIL import Image
                with Image.open(folder/'before_tool.png') as im:
                    old,cols=red_grid(im)
                count,width=red_grid(after)
                write(folder/'bounds.json',dict(initial=old,final=count,width=width))
                if count>old+2500 and width>230:
                    after.save(folder/'outside.png')
                    write(folder/'rejected.json',dict(reason='native build bounds',token=kw['token'],charged=False))
                    engine.current=None
                    raise Outside('Native ground action left bounds')
            return orig(action,**kw)
        with patch.object(bridge,'command',prearm):
            return super().launch(key,item,name,charge)


def run():
    run=fg.RUN
    plan=fg.spec()
    check(load(run/'lock.json')==plan,'Original pair conditions changed')
    snapshot(run/'recovery.json',dict(source=filehash(__file__),prior=digest(plan)))
    ledger=Ledger(run)
    try:
        ledger.stop()
        with opened(run) as e:
            for i,item in enumerate(plan['machines']):
                name=item['name']
                for j,g in enumerate(plan['order'][i%2]):
                    key=f'check-{i}-{j}'
                    if ledger.read('skip/'+key):
                        continue
                    record=ledger.read('out/'+key)
                    if record:
                        if record.get('win'):
                            break
                        continue
                    if ledger.read('start/'+key):
                        job=load(run/'trials'/key/'receipt.json')['job']
                        outcome=load(Path(job['capture_dir'])/'outcome.json')
                        if not outcome['complete'] and outcome['ticks']==0 and not outcome['won'] and not outcome['control_log']:
                            check(outcome['token']==job['id'],'Token mismatch')
                            ledger.put('out/'+key,dict(setting=name,wave='control',geometry=item['geometry'],
                                grounded=g,missing=True,win=False,token=job['id'],reason='no physics, '+outcome['reason']))
                            print('Excluded zero-tick start',key,flush=True)
                            continue
                    try:
                        obs=measure(ledger,Placement(e,g),name,'control',key,item)
                    except Outside as exc:
                        check(not ledger.read('start/'+key),'Late rejection')
                        ledger.put('skip/'+key,dict(reason=str(exc),setting=name,grounded=g,charged=False))
                        print('Native placement rejected before arming',key,flush=True)
                        continue
                    if not obs.get('missing'):
                        print('PLACEMENT',key,g,obs['pose'],flush=True)
                    if obs['win']:
                        break
            ledger.put('complete',dict(count=len(ledger.all('out/')),skipped=ledger.all('skip/')))
    finally:
        write(run/'controls.json',ledger.all('out/'))
        ledger.db.close()


def offline():
    from PIL import Image
    values=[]
    for file in [fg.RUN/'trials/check-2-1/before_tool.png',fg.RUN/'captures/ms6d277191322c/before_screen.png']:
        with Image.open(file) as im:
            values.append(red_grid(im))
    print('Bounds guard',values)
    check(values[1][0]>values[0][0]+2500 and values[1][1]>230,'Bounds not recognized')
    for path in (fg.RUN/'trials').glob('*/receipt.json'):
        job=load(path)['job']
        if job.get('analysis'):
            with Image.open(Path(job['capture_dir'])/'before_screen.png') as im:
                count,width=red_grid(im)
                check(count<2500 or width<=230,'False positive on '+path.parent.name)


if __name__=='__main__':
    import sys
    offline()
    if sys.argv[1:]==['run']:
        run()
