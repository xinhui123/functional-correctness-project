"""Foreground game adapter plus a local, explicitly armed observer bridge.

UI is instantiated only by the user-launched Run. Observer renders do not move
the user's main camera or change construction/controls; live capture adds wall
time and records its actual observer tick alongside the requested checkpoint.
"""
from contextlib import ExitStack
import os
import json
import re
from pathlib import Path
import shutil
import time
import uuid
import benchmark_scenes as scenes

import evaluate_one_shot_matrix as physics
import matrix_physics_console as original_console

ROOT, BASE = physics.ROOT, physics.BASE
STORE = ROOT / 'outputs/buildarena_observer'
_LOCAL = ROOT / 'buildarena.local.json'
GAME_ROOT = (Path(json.loads(_LOCAL.read_text(encoding='utf-8-sig'))['game_root'])
             if _LOCAL.is_file() else Path(os.environ.get('BESIEGE_GAME_ROOT', ROOT/'Besiege')))
OBSERVER_ROOT = GAME_ROOT / 'Besiege_Data/Mods/BuildArenaObserver'
BRIDGE = OBSERVER_ROOT / 'bridge'
OBSERVER_VERSION = 'buildarena-observer-v2'
DURING_INTERVAL_SECONDS = 5
TICKS_PER_SECOND = 100
BRIDGE_PUBLISH_ATTEMPTS = 20
VIEWS = ('front','right','back','left','top','isometric')


def during_checkpoints(duration):
    """Requested observer ticks, excluding stopped start and scored endpoint."""
    if type(duration) is not int or not 1 <= duration <= 120:
        raise ValueError('Expected an integer scoring duration from 1 to 120 seconds.')
    return list(range(DURING_INTERVAL_SECONDS*TICKS_PER_SECOND, duration*TICKS_PER_SECOND,
                      DURING_INTERVAL_SECONDS*TICKS_PER_SECOND))


class ObserverBridge:
    def __init__(self, directory=BRIDGE, timeout=15):
        self.directory, self.timeout = Path(directory), timeout
        self.directory.mkdir(parents=True, exist_ok=True)

    def response(self, identifier):
        path = self.directory / 'response.json'
        try:
            root = json.loads(path.read_text(encoding='utf-8-sig'))
        except (OSError, ValueError):
            return None
        return root if root.get('id') == identifier else None

    def command(self, action, **attributes):
        identifier = uuid.uuid4().hex
        root = dict(id=identifier, action=action, **{k:str(v) for k,v in attributes.items()})
        temporary = self.directory / (identifier + '.pending')
        temporary.write_text(json.dumps(root), encoding='utf-8')
        # The Unity ModIO reader polls request.json every frame. On Windows its
        # open handle can briefly deny atomic replacement. Retry publication of
        # the SAME complete command/id, not the action or any model request.
        for attempt in range(BRIDGE_PUBLISH_ATTEMPTS):
            try:
                os.replace(temporary, self.directory / 'request.json')
                break
            except PermissionError:
                if attempt == BRIDGE_PUBLISH_ATTEMPTS - 1:
                    raise
                if attempt == 0:
                    print('Observer command file temporarily locked; retrying local publication only.', flush=True)
                time.sleep(min(.025 * (attempt + 1), .15))
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            reply = self.response(identifier)
            if reply is not None:
                if reply.get('status') == 'error':
                    raise RuntimeError('Observer: ' + reply.get('message', 'Unknown error'))
                if reply.get('version') != OBSERVER_VERSION:
                    raise ValueError('Observer v2 is required for during captures. Close Besiege, run install_buildarena_observer.ps1, then restart it.')
                return reply
            time.sleep(.1)
        raise TimeoutError('Observer did not acknowledge. Enable BuildArena Observer and restart Besiege if needed. No model request sent.')

    def collect(self, token, destination, phase):
        """Copy only this capture's approved ModIO outputs into its run folder."""
        if not re.fullmatch(r'[A-Za-z0-9_]+', token):
            raise ValueError('Invalid capture token.')
        if phase not in ('before','after') and not re.fullmatch(r'during_[0-9]{6}', phase):
            raise ValueError('Invalid capture phase.')
        source = self.directory.parent / 'captures' / token
        destination = Path(destination); destination.mkdir(parents=True, exist_ok=True)
        metadata = json.loads((source / (phase + '.json')).read_text(encoding='utf-8-sig'))
        for item in metadata['images']:
            original = Path(item['path'])
            if original.is_absolute() or original.parts[:2] != ('captures', token):
                raise ValueError('Observer image escapes its capture token.')
            path = self.directory.parent / original
            if path.resolve().parent != source.resolve() or path.name not in {
                phase + '_' + view + '.png' for view in VIEWS
            }:
                raise ValueError('Observer image escapes the expected phase/view set.')
            target = destination / path.name
            copy_new(path, target)
            item['observer_source'] = str(path)
            item['path'] = str(target)
        physics.write(destination / (phase + '.json'), metadata)
        if phase == 'after': copy_new(source / 'raw_telemetry.txt', destination / 'raw_telemetry.txt')
        return metadata

    def collect_during(self, token, destination, duration, machine_name, *, require_complete=True):
        """Collect a bounded, timestamped series without adding model uploads."""
        if not re.fullmatch(r'[A-Za-z0-9_]+', token): raise ValueError('Invalid capture token.')
        source = self.directory.parent / 'captures' / token
        index = json.loads((source/'during.json').read_text(encoding='utf-8-sig'))
        if index.get('version') != OBSERVER_VERSION or index.get('ticks_per_second') != TICKS_PER_SECOND:
            raise ValueError('Unexpected during-capture protocol.')
        if index.get('duration_ticks') != duration*TICKS_PER_SECOND or index.get('interval_ticks') != DURING_INTERVAL_SECONDS*TICKS_PER_SECOND:
            raise ValueError('During-capture timing differs from the scoring plan.')
        if require_complete and index.get('complete') is not True:
            raise ValueError('During-capture index is incomplete.')
        expected = during_checkpoints(duration)
        records = index.get('captures')
        if not isinstance(records, list): raise ValueError('Missing during-capture records.')
        targets = [r.get('requested_tick') for r in records]
        if targets != expected[:len(records)] or len(records) > len(expected) or (require_complete and targets != expected):
            raise ValueError('During-capture checkpoints are missing, duplicated or out of order.')
        destination = Path(destination); destination.mkdir(parents=True, exist_ok=True)
        images, warnings = [], []
        for record in records:
            tick, actual = record['requested_tick'], record.get('observer_tick')
            if type(actual) is not int or actual < tick:
                raise ValueError('Invalid actual during-capture tick.')
            if record.get('status') in ('missed','error'):
                if not record.get('error'): raise ValueError('Missing during-capture diagnostic.')
                warnings.append(dict(requested_tick=tick,status=record['status'],error=record['error']))
                continue
            if record.get('status') != 'captured' or actual >= duration*TICKS_PER_SECOND:
                raise ValueError('Invalid live during-capture status/time.')
            stem = f'during_{tick:06}'
            if record.get('metadata') != stem+'.json':
                raise ValueError('During metadata escapes its planned checkpoint.')
            metadata = self.collect(token,destination,stem)
            if (metadata.get('phase') != 'during' or metadata.get('machine') != machine_name or
                    metadata.get('version') != OBSERVER_VERSION or str(metadata.get('simulating')).lower() != 'true' or
                    metadata.get('requested_tick') != tick or metadata.get('observer_tick') != actual):
                raise ValueError('During metadata does not match this simulated candidate/time.')
            if len(metadata['images']) != len(VIEWS) or {i['view'] for i in metadata['images']} != set(VIEWS):
                raise ValueError('Expected six distinct views at every during checkpoint.')
            for item in metadata['images']:
                path = Path(item['path'])
                if path.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n': raise ValueError('During capture is not a PNG.')
                images.append(dict(phase='during',view=item['view'],path=str(path),sha256=physics.sha(path),
                                   requested_tick=tick,observer_tick=actual,
                                   requested_seconds=tick/TICKS_PER_SECOND,observed_seconds=actual/TICKS_PER_SECOND))
        physics.write(destination/'during.json',index)
        return dict(index_path=str(destination/'during.json'),interval_seconds=DURING_INTERVAL_SECONDS,
                    clock=index.get('observation_clock'),complete=index['complete'],
                    expected_checkpoints=len(expected),captured_checkpoints=len(images)//len(VIEWS),
                    image_count=len(images),warnings=warnings,images=images)


def copy_new(source, target):
    source, target = Path(source), Path(target)
    if target.exists():
        if physics.sha(source) != physics.sha(target):
            raise ValueError('Existing different game artifact preserved: ' + str(target))
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


class AdaptiveGame:
    def __init__(self, run):
        self.run, self.stack, self.game, self.started = Path(run), ExitStack(), None, False

    def __enter__(self):
        # One OS lock across ALL adaptive runs that share a game/observer.
        (STORE / 'physics_evaluation').mkdir(parents=True, exist_ok=True)
        self.stack.enter_context(original_console.exclusive_runner(STORE))
        try:
            # A saved campaign profile takes precedence over the local default.
            if _LOCAL.is_file() and 'POS_SET_GROUND' not in original_console.LEVEL_POSITIONS and type(self).level is AdaptiveGame.level:
                import buildarena_game_profile as profile
                self.stack.enter_context(profile.use(_LOCAL))
            self.bridge = ObserverBridge()
            reply = self.bridge.command('ping')
            if reply.get('simulating', '').lower() != 'false':
                raise ValueError('Besiege must be stopped before this run.')
            import sys
            if str(BASE) not in sys.path: sys.path.insert(0, str(BASE))
            self.game = original_console.ForegroundGame()
            (self.run / 'physics_evaluation').mkdir(exist_ok=True)
            self.loaded_environment = None
            return self
        except BaseException:
            self.stack.close()
            raise

    def check_stop(self):
        if (self.run / 'STOP').exists():
            raise InterruptedError('STOP requested; no further physics or model call.')

    def level(self, environment):
        if environment == scenes.BARREN:
            scenes.ensure_scene(self.bridge, environment)
        elif environment in scenes.SUPPORT:
            original_console.load_level(self.game, environment, self.run)
        else:
            raise ValueError('Unsupported BuildArena environment '+str(environment))
        self.check_stop()
        self.loaded_environment = environment

    def verify_scene(self, revision, reply):
        return scenes.verify(reply, revision, self.game.config.GAME_ROOT, self.run)

    def load(self, revision):
        self.check_stop()
        self.bridge.command('release')
        if physics.sha(revision['prepared_bsg']) != revision['prepared_sha256']:
            raise ValueError('Prepared machine changed.')
        destination = Path(self.game.config.GAME_ROOT) / 'Besiege_Data/SavedMachines' / Path(revision['prepared_bsg']).name
        copy_new(revision['prepared_bsg'], destination)
        self.level(scenes.check_job(revision))
        self.game.click('POS_OPEN_FOLDER')
        time.sleep(1)
        self.game.click('POS_ENTER_NAME')
        self.game.keys('ctrl','a')
        self.game.keys('backspace')
        self.game.text(revision['machine_name'])
        self.game.click('POS_OPEN_MACHINE')
        time.sleep(3)
        self.game.verify_loaded_machine(revision)
        if revision['category'] != 'support': self.game.click('POS_SET_GROUND')
        self.game.click('POS_EMPTY_SPACE')

    def stop_completed_simulation(self):
        """Release the observer freeze before stopping the already-captured run."""
        state = self.bridge.command('release').get('simulating', '').lower()
        if state == 'false':
            return
        if state != 'true':
            raise RuntimeError('Observer did not report the simulation state after release.')
        self.game.click('POS_START_SIMU')
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            state = self.bridge.command('ping').get('simulating', '').lower()
            if state == 'false':
                return
            if state != 'true':
                break
            time.sleep(.2)
        raise RuntimeError('Game did not return to stopped build mode. Reset before continuing.')

    def evaluate(self, revision):
        self.load(revision)
        target = self.run / 'captures' / revision['id']
        target.mkdir(parents=True, exist_ok=True)
        revision['capture_dir'] = str(target)
        self.check_stop()
        targets = during_checkpoints(revision['duration_seconds'])
        revision['during_capture_policy'] = dict(observer_version=OBSERVER_VERSION,
                    interval_seconds=DURING_INTERVAL_SECONDS,requested_ticks=targets,
                    api_uploads='Before/after only; during views are saved locally.')
        reply = self.bridge.command('arm', output=revision['id'], test_id=revision['id'],
                    duration_ticks=revision['duration_seconds']*TICKS_PER_SECOND,
                    during_interval_ticks=DURING_INTERVAL_SECONDS*TICKS_PER_SECOND)
        if reply['status'] != 'armed': raise ValueError('Observer did not arm.')
        try:
            self.verify_scene(revision, reply)
        except Exception:
            self.bridge.command('release')
            raise
        before = self.bridge.collect(revision['id'], target, 'before')
        if before.get('machine') != revision['machine_name']:
            self.bridge.command('release')
            raise ValueError('Camera capture machine name does not match imported candidate.')
        self.game.screenshot(target / 'before_screen.png')
        self.check_stop()
        print(f"PHYSICS revision {revision['index']}: {revision['duration_seconds']} simulated seconds; six before/after views plus {len(targets)} six-view during checkpoints every {DURING_INTERVAL_SECONDS}s.", flush=True)
        self.game.click('POS_START_SIMU')
        self.started = True
        started = time.monotonic()
        timeout = revision['duration_seconds'] * 4 + 60
        next_message = 10
        during_collected = False
        try:
            while time.monotonic() - started < timeout:
                self.check_stop()
                self.game.check()
                reply = self.bridge.response(revision['id'])
                if reply is not None:
                    if reply['status'] == 'error': raise RuntimeError(reply.get('message'))
                    if reply['status'] == 'complete':
                        self.bridge.collect(revision['id'], target, 'after')
                        revision['during_capture'] = self.bridge.collect_during(revision['id'],target,
                                                    revision['duration_seconds'],revision['machine_name'])
                        during_collected = True
                        print(f"  Saved {revision['during_capture']['image_count']} during images; {len(revision['during_capture']['warnings'])} checkpoint warnings.",flush=True)
                        self.game.screenshot(target / 'after_screen.png')
                        revision['physics_wall_seconds'] = time.monotonic() - started
                        # Original data is persisted and the scene is frozen. Reset
                        # only after all engine-rendered post-test views are saved.
                        # Transfer the reset to a single confirmed Stop attempt.
                        self.started = False
                        self.stop_completed_simulation()
                        return
                if time.monotonic() - started >= next_message:
                    print(f"  Waiting for complete telemetry/captures: {time.monotonic()-started:.0f}s wall time", flush=True)
                    next_message += 10
                time.sleep(.2)
            raise TimeoutError('Incomplete telemetry/captures; infrastructure error, not a physics failure.')
        finally:
            if self.started:
                # Respect mouse-corner cancellation: never regain focus here.
                try:
                    self.game.check(recover=False)
                    self.game.click('POS_START_SIMU')
                    self.started = False
                finally:
                    self.bridge.command('release')
            if not during_collected:
                # Preserve completed live snapshots even when another stage
                # failed. Optional recovery must not mask the original error.
                try:
                    revision['during_capture'] = self.bridge.collect_during(revision['id'],target,
                                          revision['duration_seconds'],revision['machine_name'],require_complete=False)
                except Exception as error:
                    revision['during_collection_error'] = str(error)

    def __exit__(self, *args):
        try:
            self.bridge.command('release')
        finally:
            self.stack.close()
