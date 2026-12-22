"""One local BuildArena run across Lift, Transport and Support, with no model calls."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import time
from types import SimpleNamespace

import adaptive_game
import benchmark_scenes as scenes
import buildarena_adaptive as native
import buildarena_game_profile as profile
import buildarena_mcts_physics as adapter
import install_buildarena_observer as installer
from besiege_machine_import import keep_desktop_awake
from machine_campaign import clone_trial

ROOT = native.ROOT
EXAMPLE = ROOT/'code/configs/buildarena_replay.json'
ORDER = tuple(f'{t}_{l}' for t in ('lift','transport','support') for l in ('soft','medium','hard'))


def inputs(job):
    """Pin the exported machine, scoring sidecars, Lua and controls, excluding results."""
    sim, work = Path(job['simulation_dir']), Path(job['directory'])
    name = job['machine_name']
    files = [Path(job[k]) for k in ('machine_bsg','machine_json','prepared_bsg')]
    files += [sim/(name+'.json'), sim/('block_id_'+name+'.json')]
    files += [work/f for f in ('instrumented.lua','original.lua','design.json')]
    if job['category'] == 'transport':
        files.append(Path(job['control_path']))
    return files


def signature(run, receipt):
    job = receipt['job']
    keys = ('category','level','parts','id','machine_name','duration_seconds','environment',
            'tracked_ids','boolean_ids','mass_ids','prepared_sha256','csv_path')
    files = {str(f.resolve().relative_to(run)):native.digest(f) for f in inputs(job)}
    return dict(job={k:job[k] for k in keys}, files=files, design_key=receipt['design_key'],
                tracking_seed=receipt['tracking_seed'], reference=receipt['reference'])


def plan(run, paths):
    """Use one or more native search receipts per setting. Preserve order within a setting."""
    run = run.resolve()
    if not isinstance(paths, list) or not paths:
        raise ValueError('Supply a JSON list of saved receipt.json paths.')
    sources = []
    for name in paths:
        path = (ROOT/name).resolve()
        if path.name != 'receipt.json' or not path.is_relative_to(ROOT/'outputs'):
            raise ValueError('Expected a saved native receipt.json below outputs.')
        job = native.read(path)['job']
        setting = job['category']+'_'+job['level']
        sources.append((ORDER.index(setting),path))
    if {ORDER[i].split('_')[0] for i,_ in sources} != {'lift','transport','support'}:
        raise ValueError('The suite requires at least one input for each of the three tasks.')
    run.mkdir(exist_ok=False, parents=True)
    rows = []
    for number, (index,path) in enumerate(sorted(sources,key=lambda x:x[0]),1):
        slot = f'{number:03d}'
        receipt = clone_trial(ROOT/'outputs',path.parent,run,slot)
        rows.append(dict(slot=slot, setting=ORDER[index], source=str(path.relative_to(ROOT)),
                         signature=signature(run, receipt)))
    native.write(run/'suite.json', dict(sources=native.sources(), entries=rows))
    return verified(run)


def verify_input(run, row, receipt, expected):
    job = receipt['job']
    scenes.check_job(job)
    if (receipt['status'] not in ('prepared','launched','scored') or
            job['category']+'_'+job['level'] != row['setting'] or
            signature(run,receipt) != expected):
        raise ValueError('Changed input or unexpected state at '+row['slot'])
    origin = receipt['reference']
    restored = Path(job['prepared_bsg']).read_bytes().replace(job['id'].encode(),origin['id'].encode())
    if job['id'] == origin['id'] or sha256(restored).hexdigest() != origin['sha256']:
        raise ValueError('Re-keyed export differs from source at '+row['slot'])


def require_missing(receipt):
    if receipt['status'] != 'launched':
        raise ValueError('Only a recorded launch without a trace can be retried.')
    if (Path(receipt['native_raw']).exists() or
            (Path(receipt['job']['directory'])/'raw_telemetry.txt').exists()):
        raise ValueError('A trace exists for the earlier launch. Inspect it before any further trial.')


def verified(run):
    data = native.read(run/'suite.json')
    if data['sources'] != native.sources():
        raise ValueError('BuildArena source or scorer changed after planning.')
    rows = data['entries']
    for number,row in enumerate(rows,1):
        if row['slot'] != f'{number:03d}':
            raise ValueError('Missing or reordered suite receipt.')
        row['folder'] = row['slot']
        row['prior_launches'] = []
        path = run/row['folder']/'receipt.json'
        receipt = native.read(path)
        verify_input(run,row,receipt,row['signature'])
        history = run/row['slot']/'retries.json'
        for attempt,entry in enumerate(native.read(history) if history.exists() else [],2):
            require_missing(receipt)
            if native.digest(path) != entry['prior_receipt_sha256']:
                raise ValueError('Prior launch changed at '+row['slot'])
            row['prior_launches'].append(receipt['job']['id'])
            row['folder'] = f"retries/{row['slot']}_{attempt}"
            path = run/row['folder']/'receipt.json'
            receipt = native.read(path)
            verify_input(run,row,receipt,entry['signature'])
            if (receipt['job']['id'] in row['prior_launches'] or
                    any(receipt[k]!=row['signature'][k] for k in ('reference','tracking_seed','design_key'))):
                raise ValueError('Retry does not match the original design at '+row['slot'])
    return rows


def prepare_retry(run, slot):
    """Explicit, offline only. Keep every charged receipt and use a fresh telemetry ID."""
    (run/'physics_evaluation').mkdir(exist_ok=True)
    with native.console.exclusive_runner(run):
        row = next((r for r in verified(run) if r['slot']==slot),None)
        if row is None:
            raise ValueError('Unknown suite slot '+slot)
        previous = run/row['folder']/'receipt.json'
        require_missing(native.read(previous))
        source = (ROOT/row['source']).resolve()
        if source.name!='receipt.json' or not source.is_relative_to(ROOT/'outputs'):
            raise ValueError('Invalid original receipt path.')
        history = run/slot/'retries.json'
        past = native.read(history) if history.exists() else []
        folder = f'retries/{slot}_{len(past)+2}'
        if (run/folder/'receipt.json').exists():
            raise ValueError('Unregistered retry exists. Inspect '+folder)
        fresh = clone_trial(ROOT/'outputs',source.parent,run,folder)
        if any(fresh[k]!=row['signature'][k] for k in ('reference','tracking_seed','design_key')):
            raise ValueError('Original input changed. No retry registered.')
        sig = signature(run,fresh)
        verify_input(run,row,fresh,sig)
        require_missing(native.read(previous))
        past.append(dict(prior_receipt_sha256=native.digest(previous),signature=sig,
                         prepared_at=native.now(),reason='Missing native telemetry'))
        native.write(history,past)
        print('Prepared',folder,'offline. The previous launch remains unscored.')
        return verified(run)


def result(row, receipt):
    job = receipt['job']
    scene = job.get('scene_proof',{}).get('observed',{})
    out = dict(slot=row['slot'], setting=row['setting'], status=receipt['status'],
               environment=job['environment'], parts=job['parts'], seconds=job['duration_seconds'],
               observed_scene=scene.get('name'), game_version=scene.get('game_version'))
    if row.get('prior_launches'):
        out.update(attempt=len(row['prior_launches'])+1, prior_unscored_ids=row['prior_launches'])
    if receipt['status']=='scored':
        a = job['analysis']
        key = {'support':'ballast_max_weight_at_threshold','transport':'max_transport_distance',
               'lift':'effective_propulsion_force' if job['level']=='soft' else 'max_height'}[job['category']]
        out.update(metric=key, value=a[key], passed=a['pass'], flagged=bool(a.get('hacked')))
    return out


def save_status(run, entries):
    rows = [result(row,native.read(run/row['folder']/'receipt.json')) for row in entries]
    native.write(run/'status.json',rows)
    return rows


def status(run):
    rows = save_status(run, verified(run))
    for row in rows:
        print(row['slot'],row['setting'],row['environment'],row['status'],
              f"{row['metric']}={row['value']} pass={row['passed']} flagged={row['flagged']}"
              if 'metric' in row else f"{row['parts']} parts  {row['seconds']} s")
    print(sum(r['status']=='scored' for r in rows),'of',len(rows),'scored')
    return rows


def bridge_for(root, timeout=15):
    return adaptive_game.ObserverBridge(directory=root/'Besiege_Data/Mods/BuildArenaObserver/bridge',
                                        timeout=timeout)


def reuse_or_wait(root, timeout=300):
    """Check the live observer before deciding whether a restart is necessary."""
    if not installer.game_running():
        return False
    print('Besiege is open. Checking the running observer before setup.',flush=True)
    try:
        reply = bridge_for(root, timeout=8).command('ping')
    except (TimeoutError, ValueError) as exc:
        reason = str(exc)
    else:
        if str(reply.get('simulating')).lower() != 'false':
            raise RuntimeError('Stop the active simulation before starting a batch.')
        if reply.get('scene'):
            scene = scenes.state(reply)
            if scene.get('dirty') is not False:
                raise RuntimeError('Save pending level edits before starting a batch.')
            print('Reusing the stopped Besiege session in',scene['name'],flush=True)
            return True
        reason = 'The running observer does not report scene data.'
    print(reason,flush=True)
    print(f'Save your work and exit Besiege completely. Waiting up to {timeout} seconds. '
          'The runner will install the observer and reopen Besiege automatically. '
          'Press Ctrl+C to cancel.',flush=True)
    deadline = time.monotonic()+timeout
    while installer.game_running():
        if time.monotonic() >= deadline:
            raise SystemExit('Besiege is still open. No update installed. Exit the game and rerun the same command.')
        time.sleep(2)
    return False


def start_game(root):
    """Explicit --start only. Never close a running game or replace a loaded mod."""
    if reuse_or_wait(root):
        return
    installer.build(root)
    installer.install(root)
    bridge = bridge_for(root, timeout=3)
    subprocess.Popen([str(root/'Besiege.exe'), '+load_level', 'BARREN EXPANSE'],cwd=root)
    print('Waiting for Besiege and its observer. Keep the fullscreen game unobstructed.',flush=True)
    deadline = time.monotonic()+120
    consecutive = 0
    on_menu = 0
    while time.monotonic()<deadline:
        time.sleep(1)
        try:
            scene = scenes.state(bridge.command('ping'))
        except TimeoutError:
            consecutive = on_menu = 0
            continue
        consecutive = consecutive+1 if scenes.matches(scene,scenes.BARREN) else 0
        on_menu = on_menu+1 if scene['name']=='TITLE SCREEN' else 0
        if consecutive >= 3:
            return
        if on_menu >= 6:
            # A launcher can consume the command-line level argument and leave the title screen open.
            scenes.ensure_scene(bridge,scenes.BARREN,allow_switch=True,timeout=90)
            return
    raise TimeoutError('Barren Expanse did not become ready. Check the game and enabled mods.')


def check_scenes(bridge):
    """Exercise both transitions using only the two observer commands ping and switch_scene."""
    states = []
    for dest in (scenes.BARREN,'editor',scenes.BARREN):
        observed = scenes.ensure_scene(bridge,dest,allow_switch=True,timeout=90)
        print('Verified stopped scene', observed['name'], observed.get('game_version'),flush=True)
        states.append(observed)
    return states


def run_suite(run, *, start=False):
    (run/'physics_evaluation').mkdir(exist_ok=True)
    with native.console.exclusive_runner(run), scenes.automatic(), ExitStack() as stack:
        rows = verified(run)
        active = None

        def game():
            nonlocal active
            if active is None:
                root, _, _ = profile.read(profile.LOCAL_CONFIG)
                for env in {r['signature']['job']['environment'] for r in rows} & set(scenes.SUPPORT):
                    scenes.asset(env,root,install=True)
                stack.enter_context(keep_desktop_awake())
                if start:
                    start_game(root)
                stack.enter_context(profile.use(profile.LOCAL_CONFIG))
                active = stack.enter_context(adapter.PhysicsGame(run))
            return active

        for row in rows:
            directory = run/row['folder']
            receipt = native.read(directory/'receipt.json')
            if receipt['status']=='scored':
                continue
            native.ensure_not_stopped(run)
            task,level = row['setting'].split('_')
            print('Processing',row['slot'],row['setting'],receipt['job']['environment'],flush=True)
            try:
                receipt = adapter.evaluate(run,directory,SimpleNamespace(task=task,level=level,limit=400),
                                           SimpleNamespace(key=receipt['design_key']),receipt['tracking_seed'],game)
            finally:
                # A timeout can leave a charged launch even if evaluate never returns.
                save_status(run, rows)
            print(result(row,receipt),flush=True)
    return status(run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='command',required=True)
    prepare = cmds.add_parser('plan',help='Clone saved designs into fresh native inputs offline')
    prepare.add_argument('--inputs',type=Path,default=EXAMPLE,help='JSON list of receipt paths from project root')
    live = cmds.add_parser('run',help='Run pending trials in one foreground Besiege session')
    retry = cmds.add_parser('retry',help='Prepare one fresh attempt for a missing trace, without launching physics')
    retry.add_argument('directory',type=Path)
    retry.add_argument('slot',help='Original slot, for example 008')
    show = cmds.add_parser('status',help='Verify inputs and read results offline')
    check = cmds.add_parser('check-scenes',help='Stopped Barren to editor and back, without loading machines')
    for cmd in (prepare,live,show):
        cmd.add_argument('directory',type=Path)
    for cmd in (live,check):
        cmd.add_argument('--start',action='store_true',
                         help='Reuse a compatible stopped game or wait for exit, install the observer and open Besiege')
    live.add_argument('--require-paper-build',action='store_true',
                      help='Require game version 1.75 build 23370 before physics')
    args = parser.parse_args()
    if args.command=='check-scenes':
        root,_,_ = profile.read(profile.LOCAL_CONFIG)
        (adaptive_game.STORE/'physics_evaluation').mkdir(parents=True,exist_ok=True)
        with native.console.exclusive_runner(adaptive_game.STORE):
            if args.start:
                start_game(root)
            results = check_scenes(bridge_for(root))
            native.write(ROOT/'outputs/last_scene_check.json',results)
        return
    run = args.directory.resolve()
    if args.command=='plan':
        plan(run,native.read(args.inputs))
    elif args.command=='retry':
        prepare_retry(run,args.slot)
    if args.command=='run':
        if args.require_paper_build:
            os.environ['BUILDARENA_REQUIRE_PAPER_BUILD']='1'
        run_suite(run,start=args.start)
    else:
        status(run)


if __name__=='__main__':
    main()
