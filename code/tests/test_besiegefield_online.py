from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'code/scripts'))

import besiegefield_online as online
import besiegefield_tasks as native
import besiegefield_windows_tasks as tasks
import sol_lift_skills as skills


class OnlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = tasks.catalog()

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='bf30_test_')
        self.run = Path(directory.name).resolve()
        self.assertEqual(self.run.parent, Path(tempfile.gettempdir()).resolve())
        self.addCleanup(directory.cleanup)

    def test_tasks_load_and_every_fixture_compiles(self):
        self.assertEqual(len(self.catalogue), 30)
        self.assertNotIn('delivery/delivery_level5', self.catalogue)
        self.assertNotIn('jump/jump_level2', self.catalogue)
        self.assertNotIn('lift/lift_level3', self.catalogue)
        for n, setting in enumerate(self.catalogue.values()):
            with self.subTest(task=setting['id']):
                program = tasks.fixture(setting)
                token = f'fixture{n}'
                revision = native.compile_candidate(program, setting, self.run / token, token, fixture=True)
                self.assertEqual(revision['parts'], len(program))
                self.assertIsNotNone(revision['prepared_sha256'])

    def test_immediate_inputs_and_pickup_pulses_hit_real_ticks(self):
        catapult = self.catalogue['catapult/catapult_level1']
        self.assertEqual(catapult['controls'], [dict(tick=1, key='L', down=True)])
        picking = self.catalogue['fetch/fetch_level1']
        pulse = [c for c in picking['controls'] if c['key'] == 'V']
        self.assertEqual([c['tick'] for c in pulse], [101, 102])
        self.assertEqual([c['down'] for c in pulse], [True, False])
        self.assertEqual(picking['duration_ticks'], 2200)

    def test_camera_selection_for_short_and_long_runs(self):
        for ticks in ([200], [200, 400]):
            with self.subTest(ticks=ticks):
                capture = self.run / str(len(ticks))
                capture.mkdir()
                frames = [('before', 0, (*tasks.VIEWS, 'scene')),
                          *((f'during_{tick:06}', tick, ('isometric', 'scene')) for tick in ticks),
                          ('after', 500, (*tasks.VIEWS, 'scene'))]
                records = []
                for phase, tick, views in frames:
                    for view in views:
                        Image.new('RGB', (1, 1)).save(capture / f'{phase}_{view}.png')
                        records.append(dict(phase=phase, view=view, tick=tick, t=tick / 100))
                (capture / 'images.jsonl').write_text('\n'.join(map(json.dumps, records)), encoding='utf-8')
                selected = tasks.repair_images(capture)
                self.assertEqual(len({frame['path'] for frame in selected}), 16)
                self.assertEqual(sum(frame['phase'].startswith('during_') for frame in selected), 2 * len(ticks))

    def test_verified_cameras_keep_context_and_detail_in_sixteen_frames(self):
        profile = tasks.CAPTURE_PROFILE
        for ticks in ((200,), (200, 400, 600)):
            with self.subTest(ticks=ticks):
                capture = self.run / str(len(ticks))
                capture.mkdir()
                frames = [('before', 0, (*tasks.VIEWS, 'scene')),
                          *((f'during_{tick:06}', tick, ('isometric', 'scene')) for tick in ticks),
                          ('after', 800, (*tasks.VIEWS, 'scene'))]
                records = []
                for phase, tick, views in frames:
                    for view in views:
                        Image.new('RGB', (1, 1)).save(capture / f'{phase}_{view}.png')
                        context = view == 'scene' and phase != 'after'
                        records.append(dict(
                            phase=phase, view=view, tick=tick, t=tick / 100, capture_profile=profile,
                            frame='machine_and_task_targets' if context else 'machine',
                            direction='top' if context else 'rear_oblique' if view == 'scene' else view,
                            camera_mode='world_context' if context else 'isolated_machine',
                            projected_machine_pixels=1000, visible_machine_pixels=900 if context else 1000,
                        ))
                (capture / 'images.jsonl').write_text('\n'.join(map(json.dumps, records)), encoding='utf-8')
                selected = tasks.repair_images(capture, capture_profile=profile)
                self.assertEqual(len({frame['path'] for frame in selected}), 16)
                self.assertTrue(all(frame['visible_machine_pixels'] >= 900 for frame in selected))
                self.assertEqual([frame['tick'] for frame in selected
                                  if frame['view'] == 'scene' and frame['phase'].startswith('during_')],
                                 [ticks[0], ticks[-1]] if len(ticks) > 1 else list(ticks))
                self.assertEqual(next(frame['camera_mode'] for frame in selected
                                      if frame['view'] == 'scene' and frame['phase'] == 'after'),
                                 'isolated_machine')
                context = next(frame for frame in records if frame['camera_mode'] == 'world_context')
                with self.assertRaisesRegex(ValueError, 'Unverified machine visibility'):
                    tasks.frame_receipt(capture, dict(context, visible_machine_pixels=799), capture_profile=profile)
                with self.assertRaisesRegex(ValueError, 'Missing visibility evidence'):
                    tasks.frame_receipt(capture, dict(context, capture_profile=''), capture_profile=profile)

    def test_running_monitor_must_advertise_the_requested_camera_profile(self):
        bridge = online.suite.Bridge(self.run)
        with patch.object(bridge, 'command', return_value=dict(simulating=False)):
            with self.assertRaisesRegex(RuntimeError, 'Restart Besiege'):
                bridge.check_idle(tasks.CAPTURE_PROFILE)
            self.assertFalse(bridge.check_idle()['simulating'])

    def test_native_trajectory_adapts_to_released_score(self):
        original = self.catalogue['car/car_level1']
        rows = [dict(kind='part', block_type=0, index=0, alive=True, tick=i * 4,
                     x=3 * i / 30, y=0, z=4 * i / 30)
                for i in range(31)]
        (self.run / 'samples.jsonl').write_text('\n'.join(map(json.dumps, rows)), encoding='utf-8')
        result = tasks.score(self.run, original, dict(native_scene_win=False))
        self.assertEqual(result['score'], 5)
        self.assertEqual(result['score_name'], 'root_endpoint_displacement')
        target = self.catalogue['catapult/catapult_level8']
        missing_boulder = tasks.score(self.run, target, dict(native_scene_win=False))
        self.assertIsNone(missing_boulder['score'])
        gear = self.catalogue['cogplate/cogplate_level0']
        self.assertEqual(tasks.score(self.run, gear, dict(native_scene_win=True))['score'], 1)

    def test_later_level_retrieves_a_skill_from_the_same_family(self):
        levels = ['lift/lift_level1', 'lift/lift_level5']
        jobs = [dict(id=str(n), task=task, revisions=[], status='pending') for n, task in enumerate(levels)]
        manifest = dict(settings={key: self.catalogue[key] for key in levels}, requests=[], jobs=jobs)
        library_dir = self.run / 'skills/lift'
        online.write(library_dir / 'library.json', dict(skills={}, pairs={}))
        retrieved = []
        learned = dict(title='Support the payload', applies_when='Payload lacks support',
                       correction='Place a support below it', expected_effect='Cargo remains above the base',
                       limits='Check the available space')

        def ask(folder, prompt, data, schema, key):
            if schema == skills.LEARNING:
                return dict(candidate=learned, decision='new', reason='A measured pass followed the change',
                            existing_id='', revision=None)
            return dict(selected=[dict(id='S001', reason='The scene contains a raised payload')])

        def proposal(run, manifest, job, index, setting, guidance, key):
            retrieved.append((job['task'], index, [skill['id'] for skill in guidance]))
            win = job['task'] == levels[1] or index == 1
            return dict(index=index, status='evaluated', program=[dict(instance=index)],
                        analysis=dict(native_scene_win=win, score=float(win)), retrieved_skills=guidance)

        with patch.object(online, 'proposed_revision', side_effect=proposal):
            for job in jobs:
                online.run_design(self.run, manifest, None, job, library_dir, 'unused', ask)
        self.assertEqual(retrieved, [(levels[0], 0, []), (levels[0], 1, []), (levels[1], 0, ['S001'])])
        saved = online.read(library_dir / 'library.json')
        self.assertEqual(len(saved['pairs']), 1)
        self.assertEqual([job['best_revision'] for job in jobs], [1, 0])


    def test_jump_fixture_uses_level_origin_without_a_second_platform_lift(self):
        setting = self.catalogue['jump/jump_level1']
        manifest = dict(settings={setting['id']: setting}, smokes={})

        def evaluate(revision, _setting, *, already_loaded):
            self.assertTrue(already_loaded)
            from xml.etree import ElementTree as ET
            local_y = float(ET.parse(revision['prepared_bsg']).find('./Global/Position').get('y'))
            self.assertAlmostEqual(local_y, 1.0)
            capture = self.run / 'jump_capture'
            capture.mkdir()
            row = dict(kind='part', phase='initial', index=0, y=local_y + 19.95)
            (capture / 'samples.jsonl').write_text(json.dumps(row), encoding='utf-8')
            revision.update(capture_dir=str(capture), selected_images=list(range(16)),
                            analysis=dict(native_scene_win=False, score=row['y']))

        with patch.object(online, 'Game') as factory:
            game = factory.return_value.__enter__.return_value
            game.level.return_value = 20.0
            game.evaluate.side_effect = evaluate
            online.smoke(self.run, manifest, [setting['id']])
        result = manifest['smokes'][setting['id']]
        self.assertEqual(result['ground_offset'], 0.0)
        self.assertAlmostEqual(result['initial_root_y'], 20.95)

    def test_request_receipt_reuses_response_and_detects_changed_inputs(self):
        manifest = dict(api_provider='openai', model='gpt-6.1-sol', requests=[],
                        prices=online.experiment_api.openai_prices(online.core.MODEL))
        response = dict(id='test', choices=[dict(finish_reason='stop', message=dict(content='ok'))])
        folder = self.run / 'call'
        with patch.object(online, 'post_json', return_value=(200, json.dumps(response))) as post:
            for _ in range(2):
                result = online.request_model(self.run, manifest, folder, 'unused', 'system', 'input',
                                              label='test', output_tokens=100)
                self.assertEqual(result['id'], 'test')
            self.assertEqual(post.call_count, 1)
            with self.assertRaisesRegex(RuntimeError, 'inputs changed'):
                online.request_model(self.run, manifest, folder, 'unused', 'system', 'changed',
                                     label='test', output_tokens=100)
        self.assertEqual(len(manifest['requests']), 1)

    def test_o3_builder_and_skill_payloads_use_the_pinned_snapshot(self):
        image = self.run / 'frame.png'
        Image.new('RGB', (1, 1)).save(image)
        images = [dict(path=str(image), sha256=online.core.sha(image), phase='before', view='top')] * 16
        schema = dict(type='object', properties={'result': {'type': 'string'}},
                      required=['result'], additionalProperties=False)
        model = online.O3_SNAPSHOT
        manifest = dict(api_provider='openai', model=model, requests=[], prices=online.O3_PRICES)
        result = dict(id='o3-response', model=model,
                      choices=[dict(finish_reason='stop', message=dict(content='ok'))])
        with patch.object(online, 'post_json', return_value=(200, json.dumps(result))) as post:
            online.request_model(self.run, manifest, self.run / 'builder', 'unused', 'system',
                                 'repair', images=images, label='builder', output_tokens=online.BUILDER_TOKENS)
            online.request_model(self.run, manifest, self.run / 'skill', 'unused', 'system',
                                 'learn', schema=schema, label='skill', output_tokens=online.SKILL_TOKENS)
        (builder_url, builder, *_), (skill_url, skill, *_) = [call.args for call in post.call_args_list]
        self.assertEqual(builder_url, online.experiment_api.OPENAI + '/chat/completions')
        self.assertEqual(builder_url, skill_url)
        self.assertEqual(builder['model'], model)
        self.assertEqual(skill['model'], model)
        self.assertNotIn('provider', builder)
        self.assertEqual(builder['messages'][0], dict(role='developer', content='system'))
        self.assertEqual(skill['messages'][0], dict(role='developer', content='system'))
        self.assertEqual(skill['max_completion_tokens'], online.SKILL_TOKENS)
        self.assertEqual(skill['response_format']['json_schema']['schema'], schema)
        self.assertEqual(sum(part['type'] == 'image_url' for part in builder['messages'][-1]['content']), 16)
        self.assertEqual([receipt['returned_model'] for receipt in manifest['requests']], [model, model])

    def test_o3_rejects_a_completion_from_another_model(self):
        record = dict(api_provider='openai', model=online.O3_SNAPSHOT, directory=str(self.run))
        good = dict(model=online.O3_SNAPSHOT)
        self.assertEqual(online.verified_response(record, good), good)
        with self.assertRaisesRegex(RuntimeError, online.O3_SNAPSHOT):
            online.verified_response(record, dict(model='o3-pro'))

    def test_official_api_key_comes_from_the_saved_openai_section(self):
        path = self.run / 'test.config'
        path.write_text('[openai]\napi_key=configured-key\n[openrouter]\napi_key=router-key\n',
                        encoding='utf-8')
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'environment-key'}):
            self.assertEqual(online.configured_openai_key(path), 'configured-key')

    def test_o3_waits_for_sol_before_any_api_call(self):
        source = self.run / 'sol'
        source.mkdir()
        manifest = dict(status='planned', skills_from=str(source), requests=[], jobs=[])
        prior = dict(status='running', jobs=[dict(status='round_limit')])
        with (patch.object(online, 'skill_source_manifest', return_value=prior),
              patch.object(online, 'check_api_access') as access):
            with self.assertRaisesRegex(RuntimeError, 'Complete GPT-6.1 Sol'):
                online.run_campaign(self.run, manifest)
        access.assert_not_called()
        self.assertFalse((self.run / 'skill_handoff.json').exists())

    def test_o3_continues_the_copied_skill_library_on_resume(self):
        source = self.run / 'sol'
        source.mkdir()
        target = self.run / 'o3'
        prior = dict(status='completed', jobs=[dict(status='round_limit')], model='gpt-6.1-sol')
        online.write(source / 'manifest.json', prior)
        manifest = dict(skills_from=str(source), requests=[], jobs=[])
        empty = dict(skills={}, pairs={})
        definition = dict(title='Support the payload', applies_when='Payload lacks support',
                          correction='Add a support', expected_effect='Keep the payload above the base',
                          limits='Check clearance')
        inherited = dict(skills={'S001': dict(versions=[dict(definition=definition, source_pair='pair1')],
                                               pairs=['pair1'])},
                         pairs={'pair1': dict(skill='S001', version=1, source='old-design')})
        for family in tasks.FAMILIES:
            online.write(source / 'skills' / family / 'library.json', inherited if family == 'lift' else empty)
            online.write(target / 'skills' / family / 'library.json', empty)
        online.write(source / 'skills' / 'lift' / 'skill_calls' / 'old.json', dict(old=True))
        library_dir = target / 'skills' / 'lift'
        with patch.object(online, 'skill_source_manifest', return_value=prior) as lookup:
            online.inherit_skills(target, manifest)
            # Replay a partially committed snapshot, then continue with new evidence.
            manifest.pop('skill_import')
            online.inherit_skills(target, manifest)
            self.assertEqual(lookup.call_count, 1)
            library = online.read(library_dir / 'library.json')
            self.assertEqual(library, inherited)
            self.assertFalse((library_dir / 'skill_calls' / 'old.json').exists())
            pair = dict(id='pair2', sha256='new-evidence', level=2,
                        evidence=dict(source='o3-design', parent=dict(index=0), passing=dict(index=1)))
            decision = dict(candidate=definition, decision='equivalent', existing_id='S001',
                            reason='New result confirms the inherited correction', revision=None)
            skills.learn(library_dir, library, pair, 'unused', lambda *_: decision)
            online.inherit_skills(target, manifest)
        self.assertEqual(online.read(library_dir / 'library.json')['skills']['S001']['pairs'], ['pair1', 'pair2'])
        self.assertEqual(online.read(source / 'skills' / 'lift' / 'library.json'), inherited)
        self.assertEqual(manifest['skill_import']['counts']['lift'], dict(skills=1, pairs=1))
