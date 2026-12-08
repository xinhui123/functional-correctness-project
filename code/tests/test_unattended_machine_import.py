import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import besiege_machine_import as machine


class UnattendedImportTest(unittest.TestCase):
    def setUp(self):
        self.game = machine.ObserverVerifiedGame(Path(self.enterContext(tempfile.TemporaryDirectory())))
        self.game.game = self.window = Mock()
        self.game.bridge = Mock()
        self.game.bridge.command.return_value = {'simulating': 'False'}
        self.window.clipboard.PyperclipException = OSError
        self.enterContext(patch.object(machine.time, 'sleep'))

    def test_empty_paste_refocuses_and_types_exact_name(self):
        self.game.dialog_open = Mock(return_value=True)
        self.window.paste.side_effect = ['previous', '', 'ad37db7er1_sim\u200b']
        self.game.enter_name('ad37db7er1_sim')
        self.assertEqual(self.window.click.call_count, 2)
        self.assertEqual([call.args[0] for call in self.window.gui.write.call_args_list], ['ad37db7er1', 'sim'])
        self.window.keys.assert_any_call('shift', '-')
        self.window.clipboard.copy.assert_called_with('previous')

    def test_wrong_typed_name_is_rejected(self):
        self.game.dialog_open = Mock(return_value=True)
        self.window.paste.side_effect = ['previous', 'wrong', 'wrong']
        with self.assertRaises(machine.LoaderError):
            self.game.enter_name('saved')

    def exercise_load(self, outcomes):
        self.window.config.GAME_ROOT = self.game.run
        saved = self.game.run / 'saved.bsg'
        saved.write_bytes(b'saved')
        rev = dict(prepared_bsg=saved, prepared_sha256=machine.game.physics.sha(saved),
                   id='saved', machine_name='saved', category='lift')
        self.game.import_stopped = Mock(side_effect=outcomes)
        self.game.load(rev)

    def test_loader_recovers_before_arm(self):
        self.exercise_load([machine.LoaderError('dialog stayed open'), None])
        self.assertEqual(self.game.import_stopped.call_count, 2)
        self.assertEqual([c.args for c in self.game.bridge.command.call_args_list], [('release',)] * 2)

    def test_exhaustion_is_bounded_and_other_errors_propagate(self):
        with self.assertRaises(machine.LoaderError):
            self.exercise_load([machine.LoaderError('field empty')] * 3)
        self.assertEqual(self.game.import_stopped.call_count, 3)
        with self.assertRaises(ValueError):
            self.exercise_load([ValueError('damaged metadata')])
        self.assertEqual(self.game.import_stopped.call_count, 1)
