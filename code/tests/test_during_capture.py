"""During-capture timing/collection tests; no game, UI or API requests."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import adaptive_game as game
import buildarena_adaptive as adaptive
from buildarena_game_profile import CaptureObserver
import strategy_evidence as evidence


class DuringCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.bridge=game.ObserverBridge(self.root/'observer/bridge')
        self.token='fixture'
        self.source=self.bridge.directory.parent/'captures'/self.token
        self.source.mkdir(parents=True)
        self.destination=self.root/'copied'

    def fixture(self,duration=30,*,complete=True,statuses=None):
        records=[]
        for n,tick in enumerate(game.during_checkpoints(duration)):
            stem=f'during_{tick:06}'
            status=(statuses or {}).get(n,'captured')
            records.append(dict(requested_tick=tick,observer_tick=tick+2,metadata=stem+'.json' if status=='captured' else '',
                                status=status,error='' if status=='captured' else 'Recorded observation failure'))
            if status!='captured':continue
            images=[]
            for view in game.VIEWS:
                name=stem+'_'+view+'.png'
                (self.source/name).write_bytes(b'\x89PNG\r\n\x1a\nfixture-'+name.encode())
                images.append(dict(view=view,path=f'captures/{self.token}/{name}'))
            metadata=dict(phase='during',version=game.OBSERVER_VERSION,machine='fixture_sim',simulating='True',
                          requested_tick=tick,observer_tick=tick+2,images=images)
            (self.source/(stem+'.json')).write_text(json.dumps(metadata))
        index=dict(version=game.OBSERVER_VERSION,ticks_per_second=100,duration_ticks=duration*100,
                   interval_ticks=500,complete=complete,observation_clock='fixture clock',captures=records)
        self.write_index(index)
        return index

    def write_index(self,index):
        (self.source/'during.json').write_text(json.dumps(index))

    def collect(self,duration=30,**kwargs):
        return self.bridge.collect_during(self.token,self.destination,duration,'fixture_sim',**kwargs)

    def test_task_horizons_exclude_before_and_after_endpoints(self):
        self.assertEqual(game.during_checkpoints(30),[500,1000,1500,2000,2500])
        self.assertEqual(game.during_checkpoints(17),[500,1000,1500])
        self.assertEqual(game.during_checkpoints(10),[500])
        self.assertEqual(game.during_checkpoints(5),[])
        for bad in (0,121,30.0,True):
            with self.assertRaises(ValueError):game.during_checkpoints(bad)

    def test_complete_series_preserves_six_views_per_time_and_timestamps(self):
        self.fixture()
        result=self.collect()
        self.assertEqual((result['expected_checkpoints'],result['captured_checkpoints'],result['image_count']),(5,5,30))
        self.assertEqual(result['warnings'],[])
        first=result['images'][0]
        self.assertEqual((first['requested_seconds'],first['observed_seconds']),(5,5.02))
        self.assertEqual(first['sha256'],adaptive.digest(first['path']))
        self.assertEqual(len(list(self.destination.glob('during_*.png'))),30)
        copied=json.loads((self.destination/'during_000500.json').read_text())
        self.assertEqual(Path(copied['images'][0]['path']).parent,self.destination)

    @unittest.skipUnless(os.name == 'nt', 'Windows MAX_PATH')
    def test_long_capture_paths_work_through_repair_payload(self):
        self.bridge = CaptureObserver(self.bridge.directory)
        self.fixture()
        for phase in ('before', 'after'):
            images = []
            for view in game.VIEWS:
                name = f'{phase}_{view}.png'
                (self.source / name).write_bytes(b'\x89PNG\r\n\x1a\nfixture')
                images.append(dict(view=view, path=f'captures/{self.token}/{name}'))
            (self.source / f'{phase}.json').write_text(json.dumps(dict(images=images)))
        (self.source / 'raw_telemetry.txt').write_text('fixture')
        with tempfile.TemporaryDirectory(dir=game.physics.file_path(self.root)) as cleanup_root:
            root = self.root / Path(cleanup_root).name
            self.destination = root / ('p' * (248 - len(str(root)))) / 'capture'
            for phase in ('before', 'after'):
                self.bridge.collect(self.token, self.destination, phase)
            result = self.collect()
            self.assertEqual(self.collect(), result)  # Interrupted copies can be replayed without overwrite.
            revision = dict(index=1, capture_dir=str(self.destination), during_capture=result, duration_seconds=30)
            images = evidence.inventory(revision)
            self.assertEqual(len(images), 42)
            self.assertGreater(len(images[-1]['path']), 260)
            self.assertTrue(evidence.image_part(images[-1])['image_url']['url'].startswith('data:image/png;base64,'))

    def test_missing_observations_are_explicit_and_not_fabricated_images(self):
        self.fixture(statuses={0:'error',1:'missed'})
        result=self.collect()
        self.assertEqual(result['image_count'],18)
        self.assertEqual([w['status'] for w in result['warnings']],['error','missed'])
        self.assertFalse((self.destination/'during_000500_front.png').exists())

    def test_partial_series_is_only_accepted_for_interrupted_capture_recovery(self):
        index=self.fixture(complete=False)
        index['captures']=index['captures'][:2];self.write_index(index)
        with self.assertRaisesRegex(ValueError,'incomplete'):self.collect()
        result=self.collect(require_complete=False)
        self.assertFalse(result['complete'])
        self.assertEqual(result['image_count'],12)

    def test_missing_duplicate_or_reordered_times_are_rejected(self):
        for mutate in (lambda rs:rs.pop(0),lambda rs:rs.append(rs[0]),lambda rs:rs.reverse()):
            index=self.fixture();mutate(index['captures']);self.write_index(index)
            with self.assertRaisesRegex(ValueError,'checkpoints'):self.collect()

    def test_index_cannot_escape_capture_folder_via_metadata(self):
        index=self.fixture();index['captures'][0]['metadata']='../elsewhere.json';self.write_index(index)
        with self.assertRaisesRegex(ValueError,'escapes'):self.collect()
        for phase in ('../before','during_000500/../../file'):
            with self.assertRaisesRegex(ValueError,'Invalid capture phase'):self.bridge.collect(self.token,self.destination,phase)

    def test_image_path_cannot_escape_current_capture(self):
        self.fixture()
        path=self.source/'during_000500.json';data=json.loads(path.read_text())
        data['images'][0]['path']='captures/other/during_000500_front.png';path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'escapes'):self.collect()

    def test_candidate_time_and_live_status_must_match(self):
        for field,value in [('machine','wrong'),('observer_tick',999),('phase','after'),('simulating','False')]:
            self.fixture()
            path=self.source/'during_000500.json';data=json.loads(path.read_text());data[field]=value;path.write_text(json.dumps(data))
            # New destination preserves the existing immutable copy contract.
            self.destination=self.root/field
            with self.assertRaisesRegex(ValueError,'does not match'):self.collect()

    def test_horizon_or_interval_mismatch_is_rejected(self):
        for field,value in [('duration_ticks',1700),('interval_ticks',100),('ticks_per_second',50)]:
            index=self.fixture();index[field]=value;self.write_index(index)
            with self.assertRaises(ValueError):self.collect()

    def test_capture_requires_six_valid_png_views(self):
        self.fixture()
        path=self.source/'during_000500.json';data=json.loads(path.read_text());data['images'].pop();path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'six distinct'):self.collect()
        self.fixture();(self.source/'during_000500_front.png').write_text('not png')
        self.destination=self.root/'invalid_png'
        with self.assertRaisesRegex(ValueError,'not a PNG'):self.collect()

    def test_old_observer_fails_before_arming_simulation(self):
        self.bridge.response=Mock(return_value=dict(id='fixture',status='ready',version='buildarena-observer-v1'))
        with self.assertRaisesRegex(ValueError,'Observer v2'):self.bridge.command('ping')

    def test_during_photos_do_not_change_visual_api_image_selection(self):
        # Existing before/after selection stays at twelve. The new saved-only
        # inventory is deliberately separate, so API cost does not grow silently.
        path=self.root/'capture';path.mkdir()
        for phase in ('before','after'):
            images=[]
            for view in game.VIEWS:
                image=path/f'{phase}_{view}.png';image.write_bytes(b'\x89PNG\r\n\x1a\nfixture')
                images.append(dict(path=str(image),view=view))
            (path/(phase+'.json')).write_text(json.dumps(dict(images=images)))
        (path/'during_000500_front.png').write_bytes(b'\x89PNG\r\n\x1a\nextra')
        inventory=adaptive.image_inventory(dict(capture_dir=str(path),index=0))
        self.assertEqual(len(inventory),12)
        self.assertEqual({i['phase'] for i in inventory},{'before','after'})

    def adapter(self,*,reply_status='complete'):
        run=self.root/'run';run.mkdir()
        adapter=game.AdaptiveGame(run)
        adapter.game=Mock()
        adapter.bridge=Mock()
        adapter.load=Mock()
        adapter.verify_scene=Mock()  # Isolate capture sequencing. Scene validation has its own suite.
        adapter.bridge.command.side_effect=lambda action,**kw:dict(
            status='armed' if action=='arm' else 'released',
            simulating='True' if action=='release' else 'False')
        adapter.bridge.collect.return_value=dict(machine='fixture_sim')
        adapter.bridge.response.return_value=dict(status=reply_status,message='observation error')
        adapter.bridge.collect_during.return_value=dict(image_count=30,warnings=[],complete=reply_status=='complete')
        revision=dict(id='fixture',index=0,duration_seconds=30,machine_name='fixture_sim')
        return adapter,revision

    def test_adapter_collects_during_before_reset_and_arms_exact_horizon(self):
        adapter,revision=self.adapter()
        def collected(*args,**kwargs):
            self.assertEqual(adapter.game.click.call_count,1)
            self.assertTrue(adapter.started)
            return dict(image_count=30,warnings=[],complete=True)
        adapter.bridge.collect_during.side_effect=collected
        adapter.evaluate(revision)
        adapter.verify_scene.assert_called_once()
        adapter.bridge.command.assert_any_call('arm',output='fixture',test_id='fixture',duration_ticks=3000,during_interval_ticks=500)
        self.assertEqual(adapter.game.click.call_count,2)
        self.assertFalse(adapter.started)
        self.assertEqual(revision['during_capture']['image_count'],30)
        adapter.bridge.collect_during.assert_called_once()

    def test_completed_reset_releases_before_stop_and_waits_for_build_mode(self):
        adapter, _ = self.adapter()
        timeline = []
        states = iter(('True', 'True', 'False'))
        def command(action):
            timeline.append(action)
            return {'simulating': next(states)}
        adapter.bridge.command.side_effect = command
        adapter.game.click.side_effect = timeline.append
        with patch.object(game.time, 'sleep'):
            adapter.stop_completed_simulation()
        self.assertEqual(timeline, ['release', 'POS_START_SIMU', 'ping', 'ping'])

    def test_completed_reset_does_not_toggle_an_already_stopped_game(self):
        adapter, _ = self.adapter()
        adapter.bridge.command.side_effect = None
        adapter.bridge.command.return_value = {'simulating': 'False'}
        adapter.stop_completed_simulation()
        adapter.game.click.assert_not_called()
        adapter.bridge.command.assert_called_once_with('release')

    def test_adapter_keeps_partial_during_series_on_error_without_hiding_it(self):
        adapter,revision=self.adapter(reply_status='error')
        with self.assertRaisesRegex(RuntimeError,'observation error'):adapter.evaluate(revision)
        self.assertFalse(adapter.started)
        self.assertEqual(adapter.game.click.call_count,2)
        self.assertFalse(revision['during_capture']['complete'])
        self.assertFalse(adapter.bridge.collect_during.call_args.kwargs['require_complete'])


if __name__=='__main__':unittest.main()
