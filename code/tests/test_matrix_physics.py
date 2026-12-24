import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
spec = importlib.util.spec_from_file_location('matrix_physics', Path(__file__).parents[1] / 'scripts/evaluate_one_shot_matrix.py')
physics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(physics)
import matrix_physics_console as console
TEST_TMP = Path(__file__).parents[2] / 'outputs'


class TelemetryTests(unittest.TestCase):
    def setUp(self):
        self.record = dict(id='case', duration_seconds=1, tracked_ids=['Ballast'], mass_ids=['Ballast'], boolean_ids=[])
        self.text = 'MATRIX_BEGIN case\n' + '\n'.join(
            line for i in range(1,26) for line in (f'{i*.04:.2f}, ID_Ballast, 10', f'{i*.04:.2f}, ID_Ballast, 0, 5, 0')
        ) + '\nMATRIX_END case'

    def test_accepts_complete_position_and_mass_streams(self):
        rows, info = physics.validate_and_extract(self.text, self.record)
        self.assertEqual(len(rows), 50)
        self.assertEqual(info['streams'], 2)

    def test_wrong_machine_is_not_a_physics_failure(self):
        with self.assertRaises(ValueError):
            physics.validate_and_extract(self.text.replace('case','other'), self.record)

    def test_missing_mass_or_time_gap_is_rejected(self):
        for text in (self.text.replace('0.40, ID_Ballast, 10\n','').replace('0.44, ID_Ballast, 10\n','').replace('0.48, ID_Ballast, 10\n',''), self.text.replace('MATRIX_END case','')):
            with self.assertRaises(ValueError):
                physics.validate_and_extract(text, self.record)

    def test_buffer_preserves_control_and_mass_updates(self):
        source = ('local frame_count = 0\nlocal function fixed_update()\n  current_time = frame_count / 100\n'
                  '  ballast_control.set_slider("mass", mass_value)\n  if current_time >= 2 then up.start() end\n'
                  '  print(string.format("%.1f, %s, %.1f", current_time, "ID_Ballast", mass_value))\n'
                  '  end\nlocal function on_gui()\n  end')
        actual = physics.buffered_lua(source, 'case', 17)
        self.assertIn('ballast_control.set_slider("mass", mass_value)', actual)
        self.assertIn('if current_time >= 2 then up.start() end', actual)
        self.assertIn('frame_count >= 1700', actual)
        self.assertIn('matrix_emit(string.format("%.2f, %s,', actual)
        self.assertEqual(actual.count('MATRIX_BEGIN case'), 1)


class StateSaveTests(unittest.TestCase):
    @unittest.skipUnless(os.name == 'nt', 'Windows MAX_PATH')
    def test_atomic_save_when_temporary_filename_exceeds_max_path(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            name = 'change_record.json'
            parent = Path(root) / ('x' * (249 - len(root) - len(name) - 2))
            path = parent / name
            self.assertEqual(len(str(path)), 249)
            physics.write(path, {'previous': 0})
            physics.write(path, {'base_revision': 0})
            self.assertEqual(physics.read(path), {'base_revision': 0})
            self.assertEqual(list(parent.iterdir()), [path])

    def test_transient_denial_retries_save_without_touching_old_state(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            path=Path(root)/'evaluation.json'; path.write_text('{"old": true}')
            actual_replace=os.replace
            calls=[]
            def busy_then_available(source,target):
                calls.append(Path(source))
                if len(calls)<=2:
                    self.assertEqual(json.loads(path.read_text()),{'old':True})
                    raise PermissionError('simulated Windows destination lock')
                return actual_replace(source,target)
            with patch.object(physics.os,'replace',side_effect=busy_then_available),patch.object(physics.time,'sleep') as sleep:
                physics.write(path,{'evaluated':3})
            self.assertEqual(len(calls),3)
            self.assertEqual(sleep.call_count,2)
            self.assertEqual(json.loads(path.read_text()),{'evaluated':3})
            self.assertEqual(list(Path(root).glob('*.tmp')),[])

    def test_permanent_denial_keeps_old_and_complete_pending_state(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            path=Path(root)/'evaluation.json'; path.write_text('{"old": true}')
            with patch.object(physics.os,'replace',side_effect=PermissionError('denied')) as replace,patch.object(physics.time,'sleep'):
                with self.assertRaisesRegex(PermissionError,'Existing file preserved'):
                    physics.write(path,{'evaluated':3})
            self.assertEqual(replace.call_count,12)
            self.assertEqual(json.loads(path.read_text()),{'old':True})
            pending=list(Path(root).glob('evaluation.json.*.tmp'))
            self.assertEqual(len(pending),1)
            self.assertEqual(json.loads(pending[0].read_text()),{'evaluated':3})

    @unittest.skipUnless(os.name=='nt','Windows sharing semantics')
    def test_real_windows_reader_lock_is_recovered(self):
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
        kernel.CreateFileW.restype=wintypes.HANDLE
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            path=Path(root)/'evaluation.json';path.write_text('{"old": true}')
            # A real reader that permits reading but not replacing/deleting the
            # destination reproduces Windows' sharing denial without any UI.
            handle=kernel.CreateFileW(str(path),0x80000000,1,None,3,0x80,None)
            self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
            locked=[True]
            def unlock(_):
                self.assertEqual(json.loads(path.read_text()),{'old':True})
                kernel.CloseHandle(handle);locked[0]=False
            try:
                with patch.object(physics.time,'sleep',side_effect=unlock) as sleep:
                    physics.write(path,{'evaluated':3})
                self.assertEqual(sleep.call_count,1)
                self.assertEqual(json.loads(path.read_text()),{'evaluated':3})
            finally:
                if locked[0]: kernel.CloseHandle(handle)


class ConsoleTests(unittest.TestCase):
    def record(self, root, identifier='case', status='prepared', environment='support_hard'):
        return dict(id=identifier, category='support', level='hard', model='openai/gpt-5', design=1,
                    environment=environment, status=status, csv_path=str(Path(root)/(identifier+'.csv')))

    def test_only_pending_correct_environment_selected(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            e = dict(records=[self.record(root), self.record(root,'done','evaluated'), self.record(root,'flat',environment='matrix_flat')])
            self.assertEqual([r['id'] for r in console.selected_records(e,'support_hard')], ['case'])

    def test_error_requires_explicit_retry_and_existing_csv_is_preserved(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            e = dict(records=[self.record(root,status='interrupted')])
            with self.assertRaises(ValueError): console.selected_records(e,'support_hard')
            self.assertEqual(len(console.selected_records(e,'support_hard',retry=True)),1)
            Path(e['records'][0]['csv_path']).write_text('preserved')
            with self.assertRaises(ValueError): console.selected_records(e,'support_hard',retry=True)

    def test_limit_never_selects_completed_physics_failures(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            done = self.record(root,'done','evaluated'); done['analysis']={'pass':False}
            e = dict(records=[done,self.record(root,'one'),self.record(root,'two')])
            self.assertEqual([r['id'] for r in console.selected_records(e,'support_hard',limit=1,retry=True)],['one'])

    def test_runner_lock_released_and_excludes_concurrent_runner(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            (Path(root)/'physics_evaluation').mkdir()
            with console.exclusive_runner(Path(root)):
                with self.assertRaises((RuntimeError,OSError)):
                    with console.exclusive_runner(Path(root)): pass
            with console.exclusive_runner(Path(root)): pass

    def test_capture_uses_original_scorer_and_recovers_same_saved_trace(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            run = Path(root); target=run/'physics_evaluation';target.mkdir()
            bsg=target/'test.bsg';bsg.write_text('frozen')
            record=dict(id='case', environment='support_hard', status='prepared', attempts=[], duration_seconds=1,
                        tracked_ids=['Ballast'], mass_ids=['Ballast'], boolean_ids=[], category='support',
                        prepared_bsg=str(bsg), prepared_sha256=physics.sha(bsg), csv_path=str(target/'trace.csv'), simulation_dir=str(target))
            physics.write(target/'evaluation.json', dict(records=[record]))
            test=TelemetryTests();test.setUp();raw=target/'raw_input.txt';raw.write_text(test.text)
            calls=[]
            class Scorer:
                def analyze_simulation_support(self, **kwargs):
                    calls.append(kwargs)
                    if len(calls)==1: raise ValueError('scorer failure after valid capture')
                    return {'pass':False, 'ballast_max_weight_at_threshold':0}
            def save(run,e): physics.write(target/'evaluation.json',e)
            with patch.object(physics,'setup'),patch.object(physics,'report',side_effect=save),patch.object(physics.importlib,'import_module',return_value=Scorer()):
                self.assertEqual(physics.capture(run,'case','support_hard',raw)['status'],'telemetry_error')
                result=physics.capture(run,'case','support_hard',raw,wall_seconds=2.5)
                self.assertEqual(result['status'],'evaluated')
                self.assertEqual(result['last_wall_seconds'],2.5)
            self.assertEqual(len(calls),2)
            self.assertTrue((target/'analysis.json').is_file())
            self.assertEqual(physics.read(target/'evaluation.json')['records'][0]['last_wall_seconds'],2.5)

    def test_foreground_loop_buffers_then_stops_without_delete(self):
        class Clock:
            now=0
            def sleep(self,s): self.now+=s
            def monotonic(self): return self.now
        class Game:
            actions=[]
            def click(self,name): self.actions.append(name)
            def keys(self,*keys): self.actions.append(keys)
            def text(self,value): self.actions.append(value)
            def check(self): pass
            def verify_loaded_machine(self,record): self.actions.append('VERIFY_CANDIDATE')
            def screenshot(self,path): path.write_text('mock screenshot')
            def paste(self): return 'MATRIX_BEGIN case\n0.04, ID_1, 0, 0, 0\nMATRIX_END case'
        clock=Clock(); game=Game()
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root,patch.object(console.time,'sleep',clock.sleep),patch.object(console.time,'monotonic',clock.monotonic):
            (Path(root)/'physics_evaluation').mkdir()
            from types import SimpleNamespace
            game.config = SimpleNamespace(GAME_ROOT=root)
            with patch.object(console,'scene_bridge'), patch.object(console.scenes,'verify') as proof:
                raw,elapsed=console.play_one(game,dict(id='case',category='support',machine_name='test_sim',duration_seconds=1),Path(root))
                proof.assert_called_once()
            self.assertIn('MATRIX_END case',raw.read_text())
            self.assertEqual(game.actions.count('POS_START_SIMU'),2)
            self.assertEqual(game.actions.count(('ctrl','l')),2)
            self.assertNotIn('POS_DELETE',game.actions)
            self.assertNotIn('POS_SET_GROUND',game.actions)
            self.assertLess(game.actions.index('VERIFY_CANDIDATE'),game.actions.index('POS_START_SIMU'))

    def test_focus_loss_stops_before_any_input(self):
        game=console.ForegroundGame.__new__(console.ForegroundGame)
        game.hwnd=123
        game.gui=types.SimpleNamespace(failSafeCheck=lambda:None)
        game.windows=types.SimpleNamespace(GetForegroundWindow=lambda:456)
        with self.assertRaisesRegex(RuntimeError,'lost foreground'):
            game.check(recover=False)

    def test_focus_is_restored_automatically_before_input(self):
        game=console.ForegroundGame.__new__(console.ForegroundGame)
        game.hwnd=123
        game.gui=Mock()
        game.windows=Mock()
        game.windows.GetForegroundWindow.side_effect=[456,123]
        game.windows.GetWindowText.return_value='Besiege'
        game.restore_focus=Mock()
        game.check()
        game.restore_focus.assert_called_once_with('Besiege')

    def test_unverified_focus_still_blocks_input(self):
        game=console.ForegroundGame.__new__(console.ForegroundGame)
        game.hwnd=123;game.gui=Mock();game.windows=Mock();game.restore_focus=Mock()
        game.windows.GetForegroundWindow.return_value=456
        with self.assertRaisesRegex(RuntimeError,'no input sent'):
            game.check()

    def test_click_uses_proven_held_click_implementation(self):
        game=console.ForegroundGame.__new__(console.ForegroundGame)
        game.check=Mock();game.config=types.SimpleNamespace(POS_OPEN_FOLDER=(.25,.1))
        game.gui=Mock();game.gui.size.return_value=(2560,1600);game.held_click=Mock()
        with patch.object(console.time,'sleep'):
            game.click('POS_OPEN_FOLDER')
        game.held_click.assert_called_once_with(640,160)
        game.gui.click.assert_not_called()

    def test_loaded_lua_requires_exact_candidate_not_just_marker(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            loaded=Path(root)/'main.lua';bsg=Path(root)/'test.bsg'
            expected='-- MATRIX_BEGIN case\nlocal control = 1'
            bsg.write_text('<Machine><Data><StringArray key="lua_data">'+expected+'</StringArray></Data></Machine>')
            loaded.write_text('-- default empty-machine Lua')
            self.assertFalse(console.loaded_lua_matches(loaded,bsg,'case'))
            loaded.write_text(expected)
            self.assertTrue(console.loaded_lua_matches(loaded,bsg,'case'))
            loaded.write_text(expected.replace('control = 1','control = 2'))
            self.assertFalse(console.loaded_lua_matches(loaded,bsg,'case'))

    def test_all_environments_grouped_and_limited_without_duplicates(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            hard=self.record(root,'hard')
            soft=self.record(root,'soft',environment='support_soft');soft['level']='soft'
            flat=self.record(root,'flat',environment='barren_expanse');flat['category']='lift'
            e=dict(records=[soft,flat,hard])
            self.assertEqual([r['id'] for r in console.selected_records(e,'all')],['hard','soft','flat'])
            self.assertEqual([r['id'] for r in console.selected_records(e,'all',limit=2)],['hard','soft'])
            self.assertEqual([r['id'] for r in console.selected_records(e,'all',identifier='flat')],['flat'])

    def test_level_loader_uses_separate_level_panel_and_never_starts_physics(self):
        class Game:
            def __init__(self,root,opened):
                self.actions=[]
                self.config=types.SimpleNamespace(GAME_ROOT=Path(root))
                self.log=Path(root)/'Besiege_Data/output_log.txt'
                self.log.parent.mkdir()
                self.log.write_bytes(b'')
                self.opened=opened
            def editor_panel_open(self):
                return self.opened or 'POS_LEVEL_EDITOR' in self.actions
            def click(self,name): self.actions.append(name)
            def keys(self,*keys): self.actions.append(keys)
            def text(self,value):
                self.actions.append(value)
                self.log.write_text(f'Load level: {value}.blv\n')
            def screenshot(self,path): path.write_text('mock level screenshot')
        for env,name in [('support_medium','support_medium'),('support_soft','support_soft')]:
            with tempfile.TemporaryDirectory(dir=TEST_TMP) as root,patch.object(console.time,'sleep'):
                opened=env=='support_soft'
                game=Game(root,opened)
                with patch.object(console,'scene_bridge'), patch.object(console.scenes,'ensure_scene'), \
                        patch('support_bounds.request',return_value=False) as request:
                    console.load_level(game,env,Path(root))
                request.assert_called_once_with(game,True)
                self.assertEqual(game.editor_level,name)
                self.assertEqual(game.actions[0],'POS_LEVEL_OPEN' if opened else 'POS_LEVEL_EDITOR')
                self.assertIn(name,game.actions)
                self.assertIn('POS_LEVEL_CLOSE',game.actions)
                self.assertNotIn('POS_START_SIMU',game.actions)
                self.assertNotIn('POS_DELETE',game.actions)

    def test_confirmation_requires_a_fresh_matching_level_load(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as root:
            path=Path(root)/'output_log.txt'
            path.write_bytes(b'Load level: matrix_flat.blv\r\n')
            offset=path.stat().st_size
            self.assertFalse(console.level_load_logged(path,offset,'matrix_flat'))
            with path.open('ab') as stream:
                stream.write(b'Load level: other.blv\r\n')
            self.assertFalse(console.level_load_logged(path,offset,'matrix_flat'))


if __name__ == '__main__':
    unittest.main()
