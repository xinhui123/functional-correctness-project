"""Verify a stopped Besiege machine import using the loader and the live observer."""
from pathlib import Path
from contextlib import contextmanager
import ctypes
import time
from unittest.mock import patch
from uuid import uuid4

import adaptive_game as game


class LoaderError(RuntimeError):
    """Transient UI failure before arming the physics observer."""


@contextmanager
def keep_desktop_awake():
    # Thread-scoped Windows power request. Windows releases it on process exit.
    set_state = ctypes.windll.kernel32.SetThreadExecutionState
    set_state.argtypes = [ctypes.c_uint32]
    set_state.restype = ctypes.c_uint32
    previous = set_state(0x80000003)  # CONTINUOUS | SYSTEM_REQUIRED | DISPLAY_REQUIRED
    if not previous:
        raise ctypes.WinError()
    try:
        yield
    finally:
        set_state(previous)


def loader_visible(image):
    # The calibrated local-items dialog has a red LOAD heading and red close X.
    for bounds in ((.102, .145, .175, .197), (.922, .045, .947, .080)):
        box = tuple(round(v * image.size[i % 2]) for i, v in enumerate(bounds))
        patch = image.crop(box).convert('RGB')
        red = sum(r > 100 and r > 1.6 * g and r > 1.3 * b for r, g, b in patch.getdata())
        if red < .025 * patch.width * patch.height:
            return False
    return True


class ObserverVerifiedGame(game.AdaptiveGame):
    def wait_until(self, predicate, message):
        deadline = time.monotonic() + 30
        while True:
            self.check_stop()
            self.game.check()
            if predicate():
                return
            if time.monotonic() >= deadline:
                raise LoaderError(message)
            time.sleep(.2)

    def dialog_open(self):
        return loader_visible(self.game.gui.screenshot())

    def close_loader(self):
        window = self.game
        window.check()
        if not self.dialog_open():
            return
        window.keys('escape')
        if self.dialog_open():
            window.check()
            width, height = window.gui.size()
            window.held_click(round(.932 * width), round(.062 * height))
        self.wait_until(lambda: not self.dialog_open(), 'Previous load dialog stayed open.')

    def enter_name(self, name):
        """Refocus and try both input methods; wait for Unity's actual copy event."""
        window = self.game
        clip = window.clipboard
        previous = None
        try:
            previous = window.paste()
            for paste in (True, False):
                self.check_stop()
                window.check()
                if not self.dialog_open():
                    raise LoaderError('Load dialog disappeared before filename entry.')
                window.click('POS_ENTER_NAME')
                window.keys('ctrl', 'a')
                window.keys('backspace')
                if paste:
                    clip.copy(name)
                    window.keys('ctrl', 'v')
                    time.sleep(.5)  # Do not clear the clipboard while Unity is consuming the paste.
                else:
                    # Send shifted underscores explicitly on the Windows game keyboard.
                    for i, part in enumerate(name.split('_')):
                        if i:
                            window.keys('shift', '-')
                        if part:
                            window.check()
                            window.gui.write(part, interval=.085)
                window.keys('ctrl', 'a')
                sentinel = 'verify_' + uuid4().hex
                clip.copy(sentinel)
                window.keys('ctrl', 'c')
                deadline = time.monotonic() + 2
                while time.monotonic() < deadline:
                    observed = window.paste()
                    if observed.rstrip('\u200b') == name:
                        return
                    if observed != sentinel:
                        break
                    time.sleep(.08)
            raise LoaderError(f'Filename field did not confirm {name!r}.')
        except clip.PyperclipException as error:
            raise LoaderError('Windows clipboard temporarily unavailable.') from error
        finally:
            try:
                if previous is not None:
                    clip.copy(previous)
            except clip.PyperclipException:
                pass

    def load(self, revision):
        self.check_stop()
        window = self.game
        data = Path(window.config.GAME_ROOT) / 'Besiege_Data'
        prepared = Path(revision['prepared_bsg'])
        if game.physics.sha(prepared) != revision['prepared_sha256']:
            raise ValueError('Prepared machine changed.')
        game.copy_new(prepared, data / 'SavedMachines' / prepared.name)
        name = revision['machine_name']
        identifier = revision['id']
        evidence = self.run / 'physics_evaluation' / ('import_' + identifier)
        for attempt in range(1, 4):
            self.check_stop()
            if self.bridge.command('release')['simulating'].lower() != 'false':
                raise RuntimeError('Import requires stopped physics.')
            try:
                self.import_stopped(revision, prepared, data, evidence)
                break
            except LoaderError as exc:
                window.screenshot(evidence / (f'attempt{attempt}_' + uuid4().hex[:8] + '.png'))
                print(f'Pre-physics loader attempt {attempt}/3 for {name}: {exc}', flush=True)
                if attempt == 3:
                    raise
                # Reset the loader on the next pass. The saved design and physics budget stay intact.
                self.loaded_environment = None
        if revision['category'] != 'support':
            window.click('POS_SET_GROUND')
        window.click('POS_EMPTY_SPACE')
        print(f'Confirmed saved machine in stopped Besiege: {name}', flush=True)

    def import_stopped(self, revision, prepared, data, evidence):
        window = self.game
        name, identifier = revision['machine_name'], revision['id']
        window.check()
        if self.loaded_environment != revision['environment']:
            self.close_loader()
            try:
                with patch.object(window, 'text', self.enter_name):
                    self.level(revision['environment'])
            except RuntimeError as exc:
                if str(exc).startswith('Besiege did not confirm loading '):
                    raise LoaderError(str(exc)) from exc
                raise
        if not self.dialog_open():
            window.click('POS_OPEN_FOLDER')
        self.wait_until(self.dialog_open, 'Machine loader did not open.')
        self.enter_name(name)
        window.keys('end')
        window.keys('enter')  # Commit the Unity text field before clicking Load.
        time.sleep(.4)
        if self.dialog_open():
            window.click('POS_OPEN_MACHINE')
        self.wait_until(lambda: not self.dialog_open(), f'Machine loader stayed open after submitting {name}.')
        lua = data / 'Mods/LuaScripting/LuaRoot/main.lua'
        self.wait_until(lambda: game.original_console.loaded_lua_matches(lua, prepared, identifier),
                        f'Active Lua did not match saved machine {name}.')
        # A new stopped-state snapshot reads Machine.Active().Name in Unity. Its
        # unique token cannot consume or overwrite the official physics capture.
        token = 'import_' + uuid4().hex
        reply = self.bridge.command('snapshot', output=token)
        metadata = game.physics.read(self.bridge.directory.parent / 'captures' / token / 'before.json')
        if (reply['status'] != 'complete' or reply['simulating'].lower() != 'false'
                or metadata['machine'] != name or metadata['phase'] != 'before'
                or metadata['simulating'].lower() != 'false'):
            raise LoaderError(f"Expected stopped machine {name}, observer reported {metadata.get('machine')}.")
        game.physics.write(evidence / (token + '.json'), dict(request=reply['id'], snapshot=token,
            machine=name, prepared_sha256=revision['prepared_sha256']))
