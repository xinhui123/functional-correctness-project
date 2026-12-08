import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('window_focus', ROOT / 'baseline/BuildArena/simulation/window_focus.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FocusTests(unittest.TestCase):
    def gui(self, windows=None):
        gui = Mock()
        windows = windows if windows is not None else {1: ('Besiege', 'UnityWndClass')}
        gui.EnumWindows.side_effect = lambda callback, arg: [callback(h, arg) for h in windows]
        gui.IsWindowVisible.return_value = True
        gui.GetWindowText.side_effect = lambda h: windows[h][0]
        gui.GetClassName.side_effect = lambda h: windows[h][1]
        gui.IsIconic.return_value = False
        gui.GetForegroundWindow.return_value = 99
        return gui

    def run_focus(self, gui, **kwargs):
        return module.focus_windows_game('Besiege', gui=gui, sleep=lambda _: None,
                                         announce=Mock(), **kwargs)

    def test_already_foreground_avoids_activation(self):
        gui = self.gui()
        gui.GetForegroundWindow.return_value = 1
        self.assertTrue(self.run_focus(gui))
        gui.SetForegroundWindow.assert_not_called()

    def test_excludes_explorer_and_substring_titles(self):
        gui = self.gui({2: ('Besiege', 'CabinetWClass'), 3: ('Besiege - Explorer', 'UnityWndClass'), 1: ('Besiege', 'UnityWndClass')})
        gui.GetForegroundWindow.side_effect = [99, 1]
        self.assertTrue(self.run_focus(gui))
        gui.SetForegroundWindow.assert_called_once_with(1)

    def test_windows_error_can_still_have_focused_game(self):
        gui = self.gui()
        gui.SetForegroundWindow.side_effect = OSError('No error message is available')
        gui.GetForegroundWindow.side_effect = [99, 1]
        self.assertTrue(self.run_focus(gui))

    def test_manual_switch_after_denied_activation(self):
        gui = self.gui()
        gui.SetForegroundWindow.side_effect = OSError('blocked')
        gui.GetForegroundWindow.side_effect = [99, 99, 99, 1]
        self.assertTrue(self.run_focus(gui, clock=Mock(side_effect=[0, 1, 2])))

    def test_timeout_does_not_report_success(self):
        gui = self.gui()
        with self.assertRaisesRegex(RuntimeError, 'no simulation clicks were sent'):
            self.run_focus(gui, clock=Mock(side_effect=[0, 21]))

    def test_missing_game_fails(self):
        with self.assertRaisesRegex(RuntimeError, 'No visible game'):
            self.run_focus(self.gui({2: ('Besiege files', 'CabinetWClass')}))

    def test_multiple_games_fail(self):
        with self.assertRaisesRegex(RuntimeError, 'Multiple game windows'):
            self.run_focus(self.gui({1: ('Besiege', 'UnityWndClass'), 2: ('Besiege', 'UnityWndClass')}))

    def test_minimized_game_restored(self):
        gui = self.gui()
        gui.IsIconic.return_value = True
        gui.GetForegroundWindow.side_effect = [99, 1]
        self.assertTrue(self.run_focus(gui))
        gui.ShowWindow.assert_called_once_with(1, 9)


if __name__ == '__main__':
    unittest.main()
