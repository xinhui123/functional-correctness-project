"""Apply a campaign's machine-specific Besiege setup to the existing adapters."""
from contextlib import contextmanager
from functools import partial
import json
from pathlib import Path
import sys
from unittest.mock import patch

import adaptive_game as game
import matrix_physics_console as console
from evaluate_one_shot_matrix import file_path

LOCAL_CONFIG = game.ROOT / 'buildarena.local.json'
SAVED_PROFILE = 'game_profile.json'
CONTROLS = {*console.LEVEL_POSITIONS, 'POS_OPEN_FOLDER', 'POS_ENTER_NAME', 'POS_OPEN_MACHINE',
            'POS_SET_GROUND', 'POS_EMPTY_SPACE', 'POS_START_SIMU'}


class CaptureObserver(game.ObserverBridge):
    """Run the existing capture protocol with Windows-safe source and output paths."""

    def __init__(self, directory, timeout=15):
        super().__init__(file_path(directory), timeout)

    def collect(self, token, destination, phase):
        return super().collect(token, file_path(destination), phase)

    def collect_during(self, token, destination, duration, machine_name, *, require_complete=True):
        return super().collect_during(token, file_path(destination), duration, machine_name,
                                      require_complete=require_complete)


def read(path):
    data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    game_root = Path(data['game_root'])
    width, height = data['screen']
    points = data['positions']
    if not game_root.is_absolute() or not (game_root / 'Besiege.exe').is_file():
        raise ValueError(f'Set game_root in {path} to the folder containing Besiege.exe.')
    if type(width) is not int or type(height) is not int or width <= 0 or height <= 0 or points.keys() != CONTROLS:
        raise ValueError(f'Expected the fullscreen size and each BuildArena click position in {path}.')
    positions = {}
    for control, (x, y) in points.items():
        if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 <= y < height):
            raise ValueError(f'Click position {control} is outside the calibrated screen in {path}.')
        positions[control] = (x / width, y / height)
    return game_root, (width, height), positions


@contextmanager
def use(path):
    game_root, screen, positions = read(path)
    import pyautogui
    actual_screen = tuple(pyautogui.size())
    # The reference screenshot can be a uniformly scaled view of the desktop.
    if abs(actual_screen[0] / actual_screen[1] - screen[0] / screen[1]) > .005:
        raise ValueError(f'BuildArena click calibration is for {screen}, but the desktop is {actual_screen}.')

    with patch.object(sys, 'path', [str(game.BASE), *sys.path]):
        import config

    bridge = game_root / 'Besiege_Data/Mods/BuildArenaObserver/bridge'
    observer = partial(CaptureObserver, directory=bridge)
    original_copy = game.copy_new

    def copy_if_needed(source, target):
        source, target = file_path(source), file_path(target)
        # Accept the existing scenario when migration changed only its line endings.
        if target.suffix == '.blv' and target.is_file():
            if source.read_bytes().replace(b'\r\n', b'\n') == target.read_bytes().replace(b'\r\n', b'\n'):
                return
        original_copy(source, target)

    with (patch.object(config, 'GAME_ROOT', game_root), patch.dict(console.LEVEL_POSITIONS, positions),
          patch.object(game, 'ObserverBridge', observer), patch.object(game, 'copy_new', copy_if_needed)):
        yield
