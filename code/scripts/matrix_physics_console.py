"""User-launched, foreground-only Besiege tests for the saved one-shot matrix.

No model imports or requests. Optional calibrated level loading allows one
user-launched invocation to cover every environment. Never deletes machines.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback
import xml.etree.ElementTree as ET

import evaluate_one_shot_matrix as physics
import benchmark_scenes as scenes

ENVIRONMENTS = (*scenes.SUPPORT, scenes.BARREN)
STOP_NAME = 'STOP_PHYSICS'
# Measured using the game's Level Editor loader on 2026-11-05, 1707x1067.
# Kept outside upstream config.py so the frozen baseline source is unchanged.
LEVEL_POSITIONS = dict(POS_LEVEL_EDITOR=(54/1707,189/1067),
                       POS_LEVEL_OPEN=(102/1707,248/1067),
                       POS_LEVEL_CLOSE=(310/1707,175/1067))
ALL_ENVIRONMENT_ORDER = ('support_hard','support_soft','support_medium',scenes.BARREN)


def evaluation_path(run):
    return run / 'physics_evaluation/evaluation.json'


def selected_records(evaluation, environment, *, task='all', model='all', identifier=None, limit=0, retry=False):
    if environment == 'all':
        records = []
        # Apply ID validation once after assembling the full selection.
        for env in ALL_ENVIRONMENT_ORDER:
            subset = dict(records=[r for r in evaluation['records'] if not identifier or r['id']==identifier])
            records.extend(selected_records(subset,env,task=task,model=model,retry=retry))
        if identifier:
            records = [r for r in records if r['id']==identifier]
            if not records and not any(r['id']==identifier and r['status']=='evaluated' for r in evaluation['records']):
                raise ValueError('Unknown or untestable design ID: '+identifier)
        return records[:limit] if limit else records
    expected = environment
    records = []
    for record in evaluation['records']:
        if record.get('environment') != expected and not (
                expected == scenes.BARREN and record.get('environment') == 'matrix_flat'):
            continue
        if task != 'all' and record['category'] != task:
            continue
        if model != 'all' and record['model'] != {'g5':'openai/gpt-5','sol':'openai/gpt-6.1-sol'}[model]:
            continue
        if identifier and record['id'] != identifier:
            continue
        if record['status'] == 'evaluated':
            continue
        if record['status'] not in ('prepared', 'telemetry_error', 'interrupted', 'running'):
            continue
        if record['status'] != 'prepared' and not retry:
            raise ValueError(f"{record['id']} has an incomplete/error test. Inspect its error, reset Besiege, then use --retry. Successful physical failures are already evaluated and will not be rerun.")
        if Path(record['csv_path']).exists():
            raise ValueError(f"{record['id']} already has a CSV. Recover scoring with the capture stage and saved raw file; do not overwrite it with another physics run.")
        records.append(record)
    records.sort(key=lambda r: (r['category'], physics.LEVELS.index(r['level']), r['model'], r['design']))
    if identifier and not records:
        match = next((r for r in evaluation['records'] if r['id'] == identifier), None)
        if not match:
            raise ValueError('Unknown design ID: ' + identifier)
        if match['status'] != 'evaluated':
            raise ValueError('Design is not testable with the selected filters/environment: ' + identifier)
    return records[:limit] if limit else records


def install(run):
    evaluation = physics.prepare(run)
    physics.setup()
    from config import GAME_ROOT
    game_data = Path(GAME_ROOT) / 'Besiege_Data'
    mappings = [('prepared_saved_machines','SavedMachines'), ('prepared_levels','CustomLevels')]
    pairs = []
    for src_name, dst_name in mappings:
        destination = game_data / dst_name
        if not destination.is_dir():
            raise FileNotFoundError(f'Expected standalone game folder: {destination}')
        for source in (run / 'physics_evaluation' / src_name).iterdir():
            if src_name == 'prepared_levels' and source.stem not in scenes.SUPPORT:
                continue
            if not source.is_file():
                continue
            target = destination / source.name
            if target.exists() and physics.sha(source) != physics.sha(target):
                raise ValueError('Existing game file differs; no files overwritten: ' + str(target))
            pairs.append((source, target))
    for source, target in pairs:
        if not target.exists():
            shutil.copyfile(source, target)
    receipt = [dict(source=str(s), destination=str(d), sha256=physics.sha(d)) for s,d in pairs]
    physics.write(run / 'physics_evaluation/install_receipt.json', receipt)
    print(f'Verified/copied {len(pairs)} prepared files. No existing different file was replaced.')
    return evaluation


@contextmanager
def exclusive_runner(run):
    """OS file lock releases automatically after Ctrl+C/process exit."""
    lock_path = run / 'physics_evaluation/runner.lock'
    with lock_path.open('a+b') as stream:
        if lock_path.stat().st_size == 0:
            stream.write(b'1'); stream.flush()
        stream.seek(0)
        if os.name == 'nt':
            import msvcrt
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError('Another physics runner holds this batch. Do not start a second runner.') from exc
            try:
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)


def mark(run, identifier, **updates):
    evaluation = physics.read(evaluation_path(run))
    record = next(r for r in evaluation['records'] if r['id'] == identifier)
    record.update(updates)
    physics.write(evaluation_path(run), evaluation)


def loaded_lua_matches(loaded_path, prepared_bsg, identifier):
    """Mod source confirms machine import writes embedded Lua to LuaRoot/main.lua."""
    if not loaded_path.is_file():
        return False
    expected = ET.parse(prepared_bsg).find("./Data/StringArray[@key='lua_data']")
    if expected is None or not expected.text:
        raise ValueError('Prepared machine is missing embedded Lua.')
    actual = loaded_path.read_text(encoding='utf-8-sig').replace('\r\n','\n').strip()
    wanted = expected.text.replace('\r\n','\n').strip()
    return 'MATRIX_BEGIN '+identifier in actual and actual == wanted


class ForegroundGame:
    """Only instantiated by the user's explicit Run command, not by status/tests."""
    def __init__(self):
        import pyautogui
        import pyperclip
        import win32gui
        from simulation.operations import focus_window, os_click
        import config
        self.gui, self.clipboard, self.windows, self.config = pyautogui, pyperclip, win32gui, config
        self.restore_focus = focus_window
        self.held_click = os_click
        self.gui.FAILSAFE = True
        self.gui.PAUSE = .12
        focus_window('Besiege')
        self.hwnd = win32gui.GetForegroundWindow()
        self.check()
        left, top, right, bottom = win32gui.GetWindowRect(self.hwnd)
        width, height = self.gui.size()
        if abs(left) > 3 or abs(top) > 3 or abs((right-left)-width) > 6 or abs((bottom-top)-height) > 6:
            raise RuntimeError('Use Besiege fullscreen on the primary monitor, with the same layout as calibration. No test clicks were sent.')

    def check(self, *, recover=True):
        # Preserve the explicit mouse-corner stop before any focus recovery.
        self.gui.failSafeCheck()
        if self.windows.GetForegroundWindow() != self.hwnd:
            if not recover:
                raise RuntimeError('Besiege lost foreground focus; no input sent.')
            print('Besiege lost foreground focus; restoring it automatically before input.',flush=True)
            self.restore_focus('Besiege')
            if self.windows.GetForegroundWindow() != self.hwnd:
                raise RuntimeError('Could not restore the original Besiege window; no input sent.')
        if self.windows.GetWindowText(self.hwnd).strip().casefold() != 'besiege':
            raise RuntimeError('Unexpected foreground window.')

    def click(self, name, *, hold=None):
        self.check()
        x, y = LEVEL_POSITIONS[name] if name in LEVEL_POSITIONS else getattr(self.config, name)
        width, height = self.gui.size()
        # Restore the proven upstream click: cursor settle, 50 ms button hold.
        # PyAutoGUI's zero-duration click can be missed by Unity's frame polling.
        if hold is None:
            self.held_click(int(x*width), int(y*height))
        else:
            # Large builds can miss the standard 50 ms press between Unity frames.
            self.gui.moveTo(int(x*width),int(y*height),_pause=False)
            time.sleep(.15)
            self.check(recover=False)
            self.gui.mouseDown(_pause=False)
            try:
                time.sleep(hold)
            finally:
                self.gui.mouseUp(_pause=False)
        time.sleep(.35)

    def keys(self, *keys):
        self.check()
        self.gui.hotkey(*keys)
        time.sleep(.2)

    def text(self, text):
        self.check()
        self.gui.write(text, interval=.035)
        time.sleep(1)

    def editor_panel_open(self):
        """Look for the adjacent white Save and Open glyphs on the dark editor toolbar."""
        self.check()
        image = self.gui.screenshot().convert('RGB')
        width, height = image.size
        x, y = LEVEL_POSITIONS['POS_LEVEL_OPEN']
        first_x = LEVEL_POSITIONS['POS_LEVEL_EDITOR'][0]
        radius = max(5, round(width * .008))
        for center in (first_x, x):
            cx, cy = round(center*width), round(y*height)
            pixels = list(image.crop((cx-radius, cy-radius, cx+radius, cy+radius)).getdata())
            bright = sum(min(p) > 200 for p in pixels) / len(pixels)
            dark = sum(max(p) < 140 for p in pixels) / len(pixels)
            if not (.035 <= bright <= .45 and dark > .45):
                return False
        return True

    def verify_loaded_machine(self, record):
        loaded = Path(self.config.GAME_ROOT) / 'Besiege_Data/Mods/LuaScripting/LuaRoot/main.lua'
        deadline = time.monotonic()+6
        while time.monotonic() < deadline:
            self.check()
            if loaded_lua_matches(loaded,Path(record['prepared_bsg']),record['id']):
                # Authored levels can reset this toggle after either import.
                # Barren Expanse never uses the editor toolbar.
                if record.get('category') == 'support' or (
                        record.get('category') not in ('lift', 'transport')
                        and (getattr(self, 'editor_level', None) or 'guid_order' in record)):
                    import support_bounds
                    was_on = support_bounds.request(self, True)
                    record['editor_free_build'] = dict(enabled_before=was_on,
                                                       enabled_after=True,
                                                       level=getattr(self, 'editor_level', None))
                print('  Verified imported candidate and embedded Lua: '+record['machine_name'],flush=True)
                return
            time.sleep(.2)
        raise RuntimeError('Candidate import was not verified: game LuaRoot does not match '+record['id']+'. Physics was NOT started. Inspect machine_loader/name screenshots; restore UI layout or check the Lua mod.')

    def paste(self):
        for attempt in range(12):
            try:
                return self.clipboard.paste()
            except Exception:
                if attempt == 11:
                    raise
                time.sleep(.1)

    def screenshot(self, path):
        self.check()
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        filename = str(path.resolve())
        if os.name == 'nt' and not filename.startswith('\\\\?\\'):
            # Campaign nesting can exceed MAX_PATH even though the parent
            # directory exists. Keep the long-path namespace local to this
            # file operation; Pillow receives a stream, not the Windows path.
            filename = ('\\\\?\\UNC\\' + filename[2:] if filename.startswith('\\\\')
                        else '\\\\?\\' + filename)
        capture = self.gui.screenshot()
        with open(filename, 'wb') as stream:
            capture.save(stream, format='PNG')


def level_load_logged(log_path, offset, name):
    with log_path.open('rb') as stream:
        stream.seek(offset)
        loads = [line.strip() for line in stream if line.startswith(b'Load level: ')]
    return bool(loads and loads[-1] == f'Load level: {name}.blv'.encode())


def scene_bridge(game):
    from adaptive_game import ObserverBridge
    return ObserverBridge(directory=Path(game.config.GAME_ROOT)/'Besiege_Data/Mods/BuildArenaObserver/bridge')


def load_level(game, environment, run):
    """Start from stopped physics, Lua hidden, Level Editor panel closed.

    Use the observed local-level loader, not the main machine-loader button.
    Enable Free Build on the stopped editor after every level load. No physics starts.
    """
    if environment not in ENVIRONMENTS:
        raise ValueError('Select one concrete environment to load.')
    if environment in (*scenes.SUPPORT, scenes.BARREN):
        scenes.ensure_scene(scene_bridge(game), environment)
        if environment == scenes.BARREN:
            game.editor_level = None
            return
        scenes.asset(environment, game.config.GAME_ROOT, install=True)
    elif os.environ.get('BUILDARENA_AUTO_SCENES')=='1':
        # BesiegeField loads its own authored BLV and validates it in its native monitor.
        scenes.ensure_scene(scene_bridge(game), 'editor')
    name = environment
    directory = run / 'physics_evaluation/level_logs'
    directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    print(f'LOAD LEVEL: {name}; no simulation started.',flush=True)
    log_path = Path(game.config.GAME_ROOT) / 'Besiege_Data/output_log.txt'
    offset = log_path.stat().st_size
    if not game.editor_panel_open():
        game.click('POS_LEVEL_EDITOR')
    game.click('POS_LEVEL_OPEN')
    time.sleep(1)
    game.screenshot(directory/(timestamp+'_'+name+'_loader.png'))
    game.click('POS_ENTER_NAME')
    game.keys('ctrl','a')
    game.text(name)
    game.click('POS_OPEN_MACHINE')  # Same measured name/load position in this dialog.
    time.sleep(4)
    deadline = time.monotonic() + 6
    while not level_load_logged(log_path, offset, name):
        if time.monotonic() >= deadline:
            failure = directory/(timestamp+'_'+name+'_unverified.png')
            game.screenshot(failure)
            raise RuntimeError(f'Besiege did not confirm loading {name}.blv; inspect {failure}.')
        time.sleep(.2)
    if game.editor_panel_open():
        game.click('POS_LEVEL_CLOSE')
    game.click('POS_EMPTY_SPACE')
    import support_bounds
    previous = support_bounds.request(game, True)
    game.editor_level = name
    print('Verified Level Editor Free Build, previously enabled:',previous,flush=True)
    game.screenshot(directory/(timestamp+'_'+name+'_loaded.png'))
    print(f'LEVEL LOADED: {name}; screenshots saved in {directory}',flush=True)


def load_level_only(run,args):
    if not args.game_ready or args.environment not in ENVIRONMENTS:
        raise ValueError('Load-level needs one concrete environment and --game-ready (stopped physics, Lua hidden, editor panel closed).')
    install(run)
    physics.setup()
    with exclusive_runner(run):
        print('Level setup only; no physics or API calls. Bringing Besiege forward automatically in 3 seconds.',flush=True)
        time.sleep(3)
        load_level(ForegroundGame(),args.environment,run)


def play_one(game, record, run):
    target = run / 'physics_evaluation/game_logs' / record['id'] / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    target.mkdir(parents=True, exist_ok=True)
    game.click('POS_OPEN_FOLDER')
    time.sleep(1)
    game.screenshot(target / 'machine_loader.png')
    game.click('POS_ENTER_NAME')
    time.sleep(.65)
    game.keys('ctrl', 'a')
    game.keys('backspace')
    game.text(record['machine_name'])
    game.screenshot(target / 'machine_name.png')
    game.click('POS_OPEN_MACHINE')
    time.sleep(3)
    game.verify_loaded_machine(record)
    if record['category'] != 'support':
        game.click('POS_SET_GROUND')
    game.screenshot(target / 'before.png')
    game.click('POS_EMPTY_SPACE')
    scenes.verify(scene_bridge(game).command('ping'), record, game.config.GAME_ROOT, run)
    game.keys('ctrl', 'l')
    game.click('POS_START_SIMU')
    sim_started = time.monotonic()
    started = True
    complete = False
    # Stop after the configured *simulation* horizon is present, allowing slower
    # wall time on large structures. Buffer keeps the full original 25 Hz trace.
    timeout = record['duration_seconds']*4 + 30
    try:
        next_poll = record['duration_seconds'] + 1
        while time.monotonic() - sim_started < timeout:
            game.check()
            elapsed = time.monotonic() - sim_started
            if elapsed < next_poll:
                time.sleep(.1)
                continue
            game.click('POS_LOG_WINDOW')
            game.keys('ctrl', 'a')
            game.keys('ctrl', 'c')
            text = game.paste()
            complete = ('MATRIX_BEGIN ' + record['id'] in text and 'MATRIX_END ' + record['id'] in text)
            if not complete:
                game.screenshot(target / 'telemetry_waiting.png')
                if 'MATRIX_BEGIN '+record['id'] in text:
                    (target/'partial_clipboard.txt').write_text(text,encoding='utf-8')
            print(f"  {record['id']}: {elapsed:.0f}s wall time; telemetry {'complete' if complete else 'waiting'}", flush=True)
            if complete:
                game.screenshot(target / 'after.png')
                # Stop while data is still in the clipboard, then release focus
                # from the text area before toggling the Lua window closed.
                game.click('POS_START_SIMU')
                started = False
                game.click('POS_EMPTY_SPACE')
                game.keys('ctrl', 'l')
                raw = target / 'complete_clipboard.txt'
                raw.write_text(text, encoding='utf-8')
                return raw, time.monotonic() - sim_started
            next_poll = elapsed + 3
        game.screenshot(target / 'timeout.png')
        raise TimeoutError(f'No complete Lua telemetry after {timeout}s. Inspect game_logs/{record["id"]}/timeout.png and the Lua Log. This is unscored infrastructure failure, not a failed design.')
    finally:
        if started:
            # Best effort only if game is already foreground. Never regain focus
            # during cancellation/failsafe cleanup.
            try:
                game.check(recover=False)
                game.click('POS_START_SIMU')
                game.click('POS_EMPTY_SPACE')
                game.keys('ctrl', 'l')
            except Exception:
                pass


def run_tests(run, args):
    if not args.game_ready:
        raise ValueError('Save your work, stop physics, hide Lua, set speed 100%, enable Free Build, then supply --game-ready.')
    if not args.environment:
        raise ValueError('Run requires --environment. Use all for automatic scene and level changes.')
    evaluation = physics.read(evaluation_path(run))
    records = selected_records(evaluation, args.environment, task=args.task, model=args.model,
                               identifier=args.id, limit=args.limit, retry=args.retry)
    print('Evaluation API estimate: USD 0. Saved designs and original scorers only.', flush=True)
    print(f'PID {os.getpid()}; foreground terminal run; {len(records)} tests selected.', flush=True)
    for r in records:
        print(f"  {r['id']}: {r['machine_name']}, {r['duration_seconds']}s simulated, {r['parts']} parts", flush=True)
    if not records:
        print('Nothing pending for these filters. Completed valid tests are skipped.'); return
    for record in records:
        scenes.check_job(record)
    stop_path = run / 'physics_evaluation' / STOP_NAME
    if stop_path.exists():
        raise RuntimeError('STOP_PHYSICS exists. Use clear-stop after resetting the game to resume.')
    install(run)
    physics.setup()
    with exclusive_runner(run):
        active = run / 'physics_evaluation/active_runner.json'
        physics.write(active, dict(pid=os.getpid(), status='running', environment=args.environment,
                                   started=datetime.now().astimezone().isoformat(), command=sys.argv,
                                   selected=[r['id'] for r in records]))
        try:
            print('Starting in 3 seconds. Besiege will be brought forward automatically; leave mouse/keyboard alone.', flush=True)
            for seconds in range(3,0,-1):
                print(f'  {seconds}...', flush=True); time.sleep(1)
            game = ForegroundGame()
            for number, record in enumerate(records,1):
                if stop_path.exists():
                    print('Stop requested: no more designs will be started.', flush=True); break
                environment = scenes.check_job(record)
                load_level(game,environment,run)
                print(f"TEST {number}/{len(records)}: {record['id']} BEGIN", flush=True)
                mark(run, record['id'], status='running', live_started=datetime.now().astimezone().isoformat())
                try:
                    raw, seconds = play_one(game, record, run)
                    result = physics.capture(run, record['id'], record['environment'], raw, wall_seconds=seconds)
                    if result['status'] != 'evaluated':
                        raise RuntimeError('Telemetry/scoring error saved; batch stopped. See evaluation.json.')
                    key = 'ballast_max_weight_at_threshold' if record['category']=='support' else 'max_transport_distance' if record['category']=='transport' else 'effective_propulsion_force' if record['level']=='soft' else 'max_height'
                    print(f"TEST {number}/{len(records)}: {record['id']} DONE pass={result['analysis']['pass']} {key}={result['analysis'][key]}", flush=True)
                except BaseException:
                    current = next(r for r in physics.read(evaluation_path(run))['records'] if r['id']==record['id'])
                    if current['status'] == 'running':
                        mark(run, record['id'], status='interrupted', error=traceback.format_exc())
                    raise
            print('Finished selected group. You can now use Besiege and the terminal.', flush=True)
        finally:
            physics.write(active, dict(pid=os.getpid(), status='stopped', ended=datetime.now().astimezone().isoformat()))
            physics.report(run)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=['prepare','run','load-level','status','report','stop','clear-stop'])
    p.add_argument('--run-dir', type=Path, default=physics.DEFAULT)
    p.add_argument('--environment', choices=ENVIRONMENTS+('all',))
    p.add_argument('--task', choices=['all','support','transport','lift'], default='all')
    p.add_argument('--model', choices=['all','g5','sol'], default='all')
    p.add_argument('--id')
    p.add_argument('--limit', type=int, default=0)
    p.add_argument('--retry', action='store_true')
    p.add_argument('--game-ready', action='store_true')
    p.add_argument('--auto-scenes', action='store_true', help='Route from the local menu or a stopped scene. Implied by --environment all.')
    p.add_argument('--load-level', action='store_true', help='Load the selected local level before testing; implied by environment=all.')
    a = p.parse_args()
    if a.limit < 0: p.error('--limit must be nonnegative')
    run = a.run_dir.resolve()
    if a.stage in ('prepare','run','load-level'):
        import buildarena_game_profile as profile
        with profile.use(profile.LOCAL_CONFIG), scenes.automatic(a.auto_scenes or a.environment == 'all'):
            if a.stage == 'prepare': install(run)
            elif a.stage == 'run': run_tests(run, a)
            else: load_level_only(run,a)
    elif a.stage == 'report': physics.report(run)
    elif a.stage == 'status':
        e = physics.read(evaluation_path(run))
        counts = {}
        for r in e['records']:
            counts[r['status']] = counts.get(r['status'],0)+1
        print('Live record states:', json.dumps(counts, indent=2))
        for env in (*ENVIRONMENTS, 'matrix_flat'):
            rs = [r for r in e['records'] if r.get('environment') == env]
            print(env, dict(evaluated=sum(r['status']=='evaluated' for r in rs), total=len(rs),
                            errors=[r['id'] for r in rs if r['status'] not in ('prepared','evaluated')]))
        active = run / 'physics_evaluation/active_runner.json'
        if active.exists(): print('Runner:', json.dumps(physics.read(active), indent=2))
    elif a.stage == 'stop':
        (run / 'physics_evaluation' / STOP_NAME).write_text(datetime.now().astimezone().isoformat(), encoding='utf-8')
        print('Stop requested: the current design may finish; no subsequent test will start.')
    elif a.stage == 'clear-stop':
        (run / 'physics_evaluation' / STOP_NAME).unlink(missing_ok=True)
        print('Stop marker cleared. No test was started.')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nInterrupted. Reset Besiege to stopped, Lua hidden before resuming with --retry.', flush=True)
        sys.exit(130)
