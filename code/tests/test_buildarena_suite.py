"""No Besiege, API, or GUI use. Test stopped transitions and native receipt recovery."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import benchmark_scenes as scenes
import buildarena_suite as suite


def stopped(dest):
    name, editor = scenes.SCENES[dest] if dest!='menu' else ('TITLE SCREEN',False)
    return dict(id='ticket', simulating='False', scene=dict(
        name=name, editor=editor, dirty=False, ready=dest!='menu', machine=''))


class Navigation(unittest.TestCase):
    def test_click_waits_for_unity_but_never_blindly_reclicks(self):
        from types import SimpleNamespace
        from matrix_physics_console import ForegroundGame
        window = ForegroundGame.__new__(ForegroundGame)
        window.gui, window.check = Mock(), Mock()
        window.gui.size.return_value = (1200,800)
        window.config = SimpleNamespace(POS_START_SIMU=(.05,.1))
        with patch('matrix_physics_console.time.sleep') as delay:
            window.click('POS_START_SIMU',hold=.2)
        window.gui.mouseDown.assert_called_once()
        window.gui.mouseUp.assert_called_once()
        delay.assert_any_call(.2)

    @patch('buildarena_mcts_physics.time.sleep')
    def test_delayed_and_unconfirmed_start_have_distinct_evidence(self,sleep):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            driver = suite.adapter.PhysicsGame(root)
            driver.game = Mock()
            driver.bridge = Mock()
            driver.bridge.response.return_value = None
            job = dict(id='case1',directory=folder)
            driver.bridge.command.side_effect = [stopped('editor'),dict(id='live',simulating='True')]
            driver.confirm_start(job,root)
            self.assertTrue(suite.native.read(root/'simulation_start.json')['confirmed'])
            driver.bridge.command.side_effect = [stopped('editor')]
            with self.assertRaisesRegex(TimeoutError,'did not confirm'):
                driver.confirm_start(job,root,timeout=0)
            self.assertFalse(suite.native.read(root/'simulation_start.json')['confirmed'])
            driver.game.click.assert_not_called()

    def test_start_probe_does_not_overwrite_completed_capture(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            driver = suite.adapter.PhysicsGame(root)
            driver.game = Mock()
            driver.bridge = Mock()
            driver.bridge.response.return_value = None
            (root/'raw_telemetry.txt').touch()
            (root/'after.json').touch()
            driver.confirm_start(dict(id='case1',directory=folder),root)
            driver.bridge.command.assert_not_called()

    @patch('install_buildarena_observer.game_running',return_value=False)
    @patch('buildarena_suite.subprocess.Popen')
    @patch('install_buildarena_observer.install')
    @patch('install_buildarena_observer.build')
    @patch('buildarena_suite.bridge_for')
    @patch('buildarena_suite.time.sleep')
    def test_cold_start_from_launcher_menu(self,sleep,make_bridge,build,install,launch,running):
        bridge = make_bridge.return_value
        bridge.command.side_effect = [TimeoutError(), *[stopped('menu') for _ in range(7)],
                                      dict(status='switching'),*[stopped(scenes.BARREN) for _ in range(3)]]
        root = Path('test-game')
        suite.start_game(root)
        build.assert_called_once_with(root)
        install.assert_called_once_with(root)
        launch.assert_called_once_with([str(root/'Besiege.exe'),'+load_level','BARREN EXPANSE'],cwd=root)
        self.assertEqual([r.kwargs['destination'] for r in bridge.command.call_args_list
                          if r.args == ('switch_scene',)],[scenes.BARREN])

    def test_warm_start_reuses_live_observer_and_never_installs(self):
        with (patch.object(suite.installer,'game_running',return_value=True),
              patch.object(suite,'bridge_for') as bridge,
              patch.object(suite.installer,'build') as build,
              patch.object(suite.installer,'install') as install,
              patch.object(suite.subprocess,'Popen') as launch):
            for dest in ('menu','editor',scenes.BARREN):
                bridge.return_value.command.return_value = stopped(dest)
                suite.start_game(Path('test-game'))
            for reply in (dict(stopped('editor'),simulating='True'),stopped('editor')):
                reply['scene']['dirty'] = True
                bridge.return_value.command.return_value = reply
                with self.assertRaises(RuntimeError):
                    suite.start_game(Path('test-game'))
            build.assert_not_called()
            install.assert_not_called()
            launch.assert_not_called()

    def test_old_observer_waits_for_exit_then_installs_once(self):
        with (patch.object(suite.installer,'game_running',side_effect=[True,True,False]) as running,
              patch.object(suite,'bridge_for') as bridge,
              patch.object(suite.installer,'build') as build,
              patch.object(suite.installer,'install') as install,
              patch.object(suite.subprocess,'Popen') as launch,
              patch.object(suite.time,'sleep')):
            bridge.return_value.command.side_effect = [dict(simulating='False',status='ready'),
                                                       *[stopped(scenes.BARREN) for _ in range(3)]]
            build.side_effect = lambda root: self.assertEqual(running.call_count,3)
            root = Path('test-game')
            suite.start_game(root)
            install.assert_called_once_with(root)
            launch.assert_called_once()

    def test_no_reply_and_still_open_never_installs(self):
        with (patch.object(suite.installer,'game_running',return_value=True),
              patch.object(suite,'bridge_for') as bridge,
              patch.object(suite.installer,'install') as install,
              patch.object(suite.subprocess,'Popen') as launch):
            bridge.return_value.command.side_effect = TimeoutError('No reply')
            with self.assertRaisesRegex(SystemExit,'still open'):
                suite.reuse_or_wait(Path('test-game'),timeout=0)
            install.assert_not_called()
            launch.assert_not_called()

    @patch('benchmark_scenes.time.sleep')
    def test_round_trip_with_menu_entry_and_slow_load(self,sleep):
        bridge = Mock()
        replies = []
        current = 'menu'
        for dest in (scenes.BARREN,'editor',scenes.BARREN):
            replies.extend([stopped(current),dict(status='switching'),TimeoutError(),
                            stopped(dest),stopped(dest),stopped(dest)])
            current = dest
        bridge.command.side_effect = replies
        self.assertEqual([r['editor'] for r in suite.check_scenes(bridge)],[False,True,False])
        self.assertEqual([r.kwargs for r in bridge.command.call_args_list if r.args != ('ping',)],
                         [dict(ticket='ticket',destination=s) for s in (scenes.BARREN,'editor',scenes.BARREN)])

    def test_dirty_level_is_protected_even_in_correct_scene(self):
        reply = stopped('editor')
        reply['scene']['dirty'] = True
        bridge = Mock()
        bridge.command.return_value = reply
        with self.assertRaisesRegex(RuntimeError,'Save'):
            scenes.ensure_scene(bridge,'support_medium',allow_switch=True)
        bridge.command.assert_called_once_with('ping')

    def test_no_fallback_from_old_observer_or_running_game(self):
        for reply in [dict(simulating='False'),dict(stopped('editor'),simulating='True')]:
            bridge = Mock()
            bridge.command.return_value = reply
            with self.assertRaises(RuntimeError):
                suite.check_scenes(bridge)
            bridge.command.assert_called_once_with('ping')

    def test_scope_restored_on_error(self):
        with patch.dict(os.environ,BUILDARENA_AUTO_SCENES='0'):
            with self.assertRaises(ValueError), scenes.automatic():
                self.assertEqual(os.environ['BUILDARENA_AUTO_SCENES'],'1')
                raise ValueError
            self.assertEqual(os.environ['BUILDARENA_AUTO_SCENES'],'0')


class Replay(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.run = self.root/'new'
        patcher = patch.object(suite,'ROOT',self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.paths = [self.source(t,i) for i,t in enumerate(('support','transport','lift','support'))]

    def source(self,task,index):
        directory = self.root/'outputs'/str(index)
        directory.mkdir(parents=True)
        mid = f'mc{index:014}'
        name = mid+('_sim_1' if task=='transport' else '_sim')
        for f in [mid+'.bsg',mid+'.json',name+'.bsg',name+'.json','block_id_'+name+'.json',
                  'instrumented.lua','original.lua','design.json','control_1.json']:
            (directory/f).write_text(mid+' input',encoding='utf-8')
        job = dict(category=task,level='hard',id=mid,machine_name=name,index=index,parts=21,
                   tracked_ids=['1'],boolean_ids=[],mass_ids=[],duration_seconds=17 if task=='support' else 30,
                   directory=str(directory),simulation_dir=str(directory),environment='matrix_flat',
                   control_validated=True,control_path=str(directory/'control_1.json'),
                   prepared_bsg=str(directory/(name+'.bsg')),machine_bsg=str(directory/(mid+'.bsg')),
                   machine_json=str(directory/(mid+'.json')),prepared_sha256=suite.native.digest(directory/(name+'.bsg')))
        path=directory/'receipt.json'
        suite.native.write(path,dict(status='prepared',job=job,tracking_seed=index,design_key=mid))
        return str(path.relative_to(self.root))

    def test_preserve_inputs_controls_and_tracking(self):
        rows = suite.plan(self.run,self.paths)
        self.assertEqual([r['setting'] for r in rows],
                         ['lift_hard','transport_hard','support_hard','support_hard'])
        self.assertEqual([r['signature']['tracking_seed'] for r in rows],[2,1,0,3])
        control = suite.native.read(self.run/'002/receipt.json')['job']['control_path']
        Path(control).write_text('changed')
        with patch.object(suite,'start_game') as start, self.assertRaisesRegex(ValueError,'Changed input'):
            suite.run_suite(self.run,start=True)
        start.assert_not_called()

    def test_one_session_one_change_and_resume(self):
        suite.plan(self.run,self.paths)
        current = scenes.BARREN
        changes = []
        bridge = Mock()

        def command(action,**kwargs):
            nonlocal current
            if action=='ping':
                return stopped(current)
            self.assertEqual(action,'switch_scene')
            current = kwargs['destination']
            changes.append(current)
            return dict(status='switching')

        def measure(job,commit):
            scenes.ensure_scene(bridge,job['environment'])
            raw = Path(job['directory'])/'mock.txt'
            raw.write_text('test')
            commit(str(raw))

        def score(run,job,raw,space):
            job['analysis'] = {'pass':True,'max_height':1,'max_transport_distance':2,
                               'ballast_max_weight_at_threshold':3}
            return {}

        bridge.command.side_effect = command
        from contextlib import nullcontext
        with (patch.object(suite.profile,'read',return_value=(self.root,None,None)),
              patch.object(suite.profile,'use',return_value=nullcontext()),
              patch.object(suite,'keep_desktop_awake',return_value=nullcontext()),
              patch.object(suite,'start_game') as start,
              patch.object(suite.adapter,'PhysicsGame') as session,
              patch.object(suite.adapter,'score',side_effect=score),
              patch('benchmark_scenes.time.sleep')):
            session.return_value.__enter__.return_value.measure.side_effect = measure
            suite.run_suite(self.run,start=True)
            suite.run_suite(self.run,start=True)
            session.assert_called_once_with(self.run)
            start.assert_called_once_with(self.root)
        self.assertEqual(changes,['editor'])

    def test_missing_trace_never_relaunches(self):
        suite.plan(self.run,self.paths)
        path = self.run/'001/receipt.json'
        receipt = suite.native.read(path)
        receipt.update(status='launched',native_raw=str(self.run/'missing'))
        suite.native.write(path,receipt)
        with patch.object(suite,'start_game') as start, self.assertRaisesRegex(RuntimeError,'complete trace'):
            suite.run_suite(self.run,start=True)
        start.assert_not_called()

    def test_explicit_retry_is_offline_preserves_receipt_and_rechecks_old_trace(self):
        suite.plan(self.run,self.paths)
        path = self.run/'001/receipt.json'
        original = suite.native.read(path)
        missing = self.root/'not-written.txt'
        original.update(status='launched',native_raw=str(missing))
        suite.native.write(path,original)
        previous = path.read_bytes()
        with patch.object(suite.adapter,'PhysicsGame') as session:
            rows = suite.prepare_retry(self.run,'001')
            summary = suite.save_status(self.run, rows)
            session.assert_not_called()
        self.assertEqual(path.read_bytes(),previous)
        self.assertEqual(summary[0]['prior_unscored_ids'],[original['job']['id']])
        self.assertEqual(summary[0]['attempt'],2)
        retry=suite.native.read(self.run/rows[0]['folder']/'receipt.json')
        self.assertEqual(retry['status'],'prepared')
        self.assertNotEqual(original['job']['id'],retry['job']['id'])
        for field in ('design_key','tracking_seed','reference'):
            self.assertEqual(original[field],retry[field])
        with self.assertRaisesRegex(ValueError,'Only a recorded launch'):
            suite.prepare_retry(self.run,'001')
        missing.write_text('late telemetry')
        with self.assertRaisesRegex(ValueError,'trace exists'):
            suite.verified(self.run)

    def test_retry_rejects_available_data_and_completed_trials(self):
        suite.plan(self.run,self.paths)
        path = self.run/'001/receipt.json'
        r = suite.native.read(path)
        r.update(status='launched',native_raw=str(path))
        suite.native.write(path,r)
        with self.assertRaisesRegex(ValueError,'trace exists'):
            suite.prepare_retry(self.run,'001')
        r.update(status='scored')
        suite.native.write(path,r)
        with self.assertRaisesRegex(ValueError,'Only a recorded launch'):
            suite.prepare_retry(self.run,'001')
        self.assertFalse((self.run/'retries').exists())

    def test_failed_launch_is_reflected_in_live_summary(self):
        suite.plan(self.run,self.paths)
        def timeout(run,directory,*args):
            path=directory/'receipt.json'
            r=suite.native.read(path)
            r.update(status='launched', native_raw=str(self.root/'not-written.txt'))
            suite.native.write(path,r)
            raise TimeoutError('no telemetry')
        with patch.object(suite.adapter,'evaluate',side_effect=timeout), self.assertRaises(TimeoutError):
            suite.run_suite(self.run)
        self.assertEqual(suite.native.read(self.run/'status.json')[0]['status'],'launched')

    def test_summary_survives_a_later_preflight_failure(self):
        suite.plan(self.run,self.paths)

        def trial(run,directory,*args):
            if directory.name=='002':
                raise ValueError('Wrong scene')
            receipt=suite.native.read(directory/'receipt.json')
            receipt['status']='scored'
            receipt['job']['analysis']={'max_height':50,'pass':True}
            suite.native.write(directory/'receipt.json',receipt)
            return receipt

        with patch.object(suite.adapter,'evaluate',side_effect=trial), self.assertRaisesRegex(ValueError,'Wrong scene'):
            suite.run_suite(self.run)
        rows=suite.native.read(self.run/'status.json')
        self.assertEqual([r['status'] for r in rows],['scored','prepared','prepared','prepared'])
        self.assertEqual(rows[0]['value'],50)


if __name__=='__main__':
    unittest.main()
