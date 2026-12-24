"""Non-scoring Fly L1 input diagnostic. Never imported by the learner or scorer."""
from pathlib import Path
import argparse
import json
import os
import sys
import time
from uuid import uuid4

os.environ['OPENBLAS_NUM_THREADS']='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'code/scripts'))
from field_autonomy.common import SCOPED, FAST, check, load, write, filehash
from field_autonomy.live import session

PILOT=FAST/'fa1'
TEST=FAST/'fa1_input_check'
REFERENCE='A-2-01-c5'
TASK=SCOPED[2]


def safe_to_press(reply,token,job):
    check(reply['token']==token and reply['simulating'] and reply['machine']==job['machine_name'],
          'Wrong machine or simulation stopped')
    check(185<=reply['ticks']<330,'Missed keypress window')


def physical_press(game,job,log):
    ui=game.ui
    token=job['id']
    def stop():
        for directory in (FAST,TEST):
            check(not (directory/'STOP').exists(),'Operator stop')
        ui.check(recover=False)
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        stop()
        state=game.bridge.command('ping')
        if state['ticks']>=185 and state['simulating']:
            break
    else:
        raise RuntimeError('No active diagnostic opportunity')
    safe_to_press(state,token,job)
    stop()
    log.append(state)
    # One short physical O press in the foreground game. Always release, including on interruption.
    try:
        ui.gui.keyDown('o',_pause=False)
        until=time.monotonic()+2.0
        while time.monotonic()<until:
            time.sleep(.04)
            stop()
    finally:
        # Key release must also work if the cursor has reached its fail-safe corner.
        try:
            ui.gui.keyUp('o',_pause=False)
        except ui.gui.FailSafeException:
            import ctypes
            ctypes.windll.user32.keybd_event(0x4F,0,2,0)  # Release O only.
            raise
    log.append(game.bridge.command('ping'))
    write(TEST/'key_events.json',log)


def compare(rec):
    root=[json.loads(s) for s in (Path(rec['capture_dir'])/'samples.jsonl').read_text().splitlines()]
    root=[r for r in root if r['kind']=='part' and r['index']==0 and r['alive']]
    y=next(r['y'] for r in root if r['tick']==100)
    on,off=[r['ticks'] for r in load(TEST/'key_events.json')]
    return dict(pre=max(r['y'] for r in root if 100<=r['tick']<on)-y,
                during=max(r['y'] for r in root if on<=r['tick']<=off)-y,
                peak=max(r['y'] for r in root if 100<=r['tick'])-y)


def main(live):
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    inventory=load(PILOT/'inventory.json')
    source=load(PILOT/'trials'/REFERENCE/'receipt.json')
    old=source['job']
    check(source['task']==TASK and source['status']=='scored' and not source['result']['win'],'Bad baseline')
    check(source['result']['diag']['rise']<.001 and old['prepared_sha256']==filehash(old['prepared_bsg']),'Bad reference')
    check(not load(PILOT/'progress.json')['settings'][TASK]['wins'],'Retired setting')
    setting=w.catalog()[TASK]
    test=dict(machine=old['machine_name'],simulating=True,ticks=200,token=old['id'])
    safe_to_press(test,old['id'],old)
    for invalid in (dict(test,ticks=360),dict(test,simulating=False),dict(test,machine='wrong'),dict(test,token='wrong')):
        try:
            safe_to_press(invalid,old['id'],old)
        except ValueError:
            continue
        raise AssertionError('Failed input guard')
    if not live:
        print('Offline control checks passed',old['parts'],'parts',old['analysis']['control_log'])
        return
    paused=PILOT/'STOP'
    check(paused.exists() and paused.read_text().strip()=='input-validation-break' and not (FAST/'STOP').exists(),'Need diagnostic boundary')
    check(not (TEST/'started.json').exists(),'Already started control validation')
    TEST.mkdir(exist_ok=True)
    token='ms'+uuid4().hex[:12]
    job=native.compile_candidate(old['program'],setting,TEST/token,token,ground=0.)
    log=[]
    with session(TEST,inventory) as evaluator:
        game=evaluator.game
        original=game.ui.click
        def click(action,*,hold=None):
            if action!='POS_START_SIMU' or (TEST/'started.json').exists():
                return original(action,hold=hold)
            check('capture_dir' in job and (Path(job['capture_dir'])/'before_screen.png').is_file(),'Missing hardware evidence')
            check(not (FAST/'STOP').exists() and not (TEST/'STOP').exists(),'User stop')
            scene=evaluator.verified_scene(setting)
            check(scene==source['scene'],'Environment mismatch')
            write(TEST/'started.json',dict(job=job,scene=scene,diagnostic_only=True))
            original(action,hold=hold)
            print('Confirmed Fly L1 diagnostic simulation',flush=True)
            physical_press(game,job,log)
        game.ui.click=click
        try:
            game.evaluate(job,setting)
        finally:
            game.ui.click=original
    report=dict(exclude_from_all_scores=True,task=TASK,reference=REFERENCE,physical_window=[r['ticks'] for r in log],
                lua_only=compare(old),physical_plus_lua=compare(job),native_win=job['analysis']['native_scene_win'])
    write(TEST/'diagnostic.json',dict(report=report,job=job))
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--physical',action='store_true')
    main(parser.parse_args().physical)
