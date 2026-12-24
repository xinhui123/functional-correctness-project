"""Continue a prepared Free Build study, retaining every physical charge.

An invalid screenshot *before* the start can be retried at most twice, after
the monitor confirms release of the unstarted token. Never infer a physics
outcome, bypass the toolbar proof or delete a captured artifact.
"""
import argparse
import shutil
import time
from pathlib import Path
from PIL import Image
from field_ground import FAST, ROOT, load, check, Ledger, snapshot, filehash
from run_field_free import SEARCH
import field_origin_probe as origin
import field_autofit_probe as fit
import run_field_goal_refine as extension
import run_field_surface as surface


def unstarted(run,monitor):
    token=monitor['token']
    check(monitor.get('status')=='released' and monitor.get('simulating') is False and
          monitor.get('ticks')==0 and monitor.get('machine')==token,'Monitor cannot confirm zero-tick release')
    hits=[]
    for f in (run/'trials').glob('*/receipt.json'):
        r=load(f)
        if r['job']['id']==token:
            hits.append((r,f))
    check(len(hits)==1,'Ambiguous prelaunch receipt')
    rec,path=hits[0]
    key=path.parent.name
    cap=Path(rec['job']['capture_dir'])
    check(cap.resolve()==(run/'captures'/token).resolve() and rec['status']=='pending'
          and not (cap/'outcome.json').exists(),'Not an abandoned preflight')
    db=Ledger(run,True)
    try:
        check(db.read('start/'+key) is None and db.read('out/'+key) is None,'Potentially charged')
    finally:
        db.db.close()
    with Image.open(cap/'before_screen.png') as im:
        check(im.size==(1920,1080) and im.convert('L').histogram()[0]>.99*1920*1080,'Unrecognized screen')
    for f in path.parent.glob('*.json'):
        archive=cap/('prelaunch_'+f.name)
        if not archive.exists():
            shutil.copy2(f,archive)
        check(filehash(archive)==filehash(f),'Preflight record changed')
    snapshot(cap/'released_without_start.json',dict(key=key,ticks=0,token=token,charged=False))
    return key


def unarmed(run,monitor):
    token=monitor['machine']
    check(monitor.get('status')=='released' and monitor.get('simulating') is False and
          monitor.get('token')!=token,'Cannot confirm stopped and unarmed')
    hits=[f for f in (run/'trials').glob('*/receipt.json') if load(f)['job']['id']==token]
    check(len(hits)==1,'Ambiguous machine')
    path=hits[0]
    rec=load(path)
    # The importer creates an empty directory before it calls the arm hook.
    cap=run/'captures'/token
    empty=not cap.exists() or (cap.is_dir() and not any(cap.iterdir()))
    check(rec['status']=='prepared' and 'capture_dir' not in rec['job']
          and not (path.parent/'placement.json').exists() and empty,
          'Ground action may already have occurred')
    key=path.parent.name
    db=Ledger(run,True)
    try:
        check(db.read('start/'+key) is None and db.read('out/'+key) is None,'Already charged')
    finally:
        db.db.close()
    snapshot(path.parent/token/'unarmed.json',rec)
    return key


def guarded(task,folder):
    for attempt in range(3):
        for p in (FAST,folder.parent,folder):
            if (p/'STOP').exists():
                raise InterruptedError('STOP requested')
        try:
            task()
            return
        except (RuntimeError,ValueError) as error:
            if attempt==2:
                raise
            if str(error)=='Ground tool icon mismatch 0.000':
                confirm=unarmed
            elif 'Cannot verify the editor Free Build and information controls' in str(error):
                confirm=unstarted
            else:
                raise
            game=Path(load(ROOT/'buildarena.local.json')['game_root'])
            state=load(game/'Besiege_Data/Mods/BesiegeFieldMonitor/bridge/response.json')
            key=confirm(folder,state)
            print('Verified uncharged preflight failure, retrying preflight only',key,flush=True)
            time.sleep(3.)


def follow():
    ready=Ledger(SEARCH,True)
    try:
        check(ready.read('complete') is not None,'Complete the frozen study first')
    finally:
        ready.db.close()
    guarded(origin.run,origin.RUN)
    guarded(fit.run,fit.RUN)
    guarded(extension.run,extension.RUN)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stage',choices=['study','follow','all'])
    mode=cli.parse_args().stage
    if mode in ('study','all'):
        guarded(surface.run,SEARCH)
    if mode in ('follow','all'):
        follow()
