from collections import Counter
from copy import deepcopy
from io import StringIO
from pathlib import Path
import socket
import ssl
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import besiegefield_rsi as rsi


class RsiModelLookupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run = Path(tmp.name)
        self.manifest = dict(api_provider='openai', model='gpt-6.1-sol')
        self.url = 'https://api.openai.com/v1/models/gpt-6.1-sol'
        self.enterContext(patch.object(rsi.field, 'configured_openai_key', return_value='private-fixture'))
        self.get = self.enterContext(patch.object(rsi.httpx, 'get'))
        self.sleep = self.enterContext(patch.object(rsi.time, 'sleep'))
        self.output = self.enterContext(patch('sys.stdout', new_callable=StringIO))

    def response(self, status=200):
        return rsi.httpx.Response(status, request=rsi.httpx.Request('GET', self.url),
                                  json={'id': self.manifest['model']})

    def test_lookup_recovers_before_any_paid_request(self):
        self.get.side_effect = [rsi.httpx.ReadTimeout('private-fixture'), self.response(503), self.response()]
        with patch.object(rsi.field, 'request_model') as generate:
            self.assertEqual(rsi.check_api_access(self.run, self.manifest), 'private-fixture')
            generate.assert_not_called()
        self.assertEqual([c.args for c in self.get.call_args_list], [(self.url,)] * 3)
        self.assertEqual([c.args for c in self.sleep.call_args_list], [(2,), (5,)])
        self.assertIn('ReadTimeout', self.output.getvalue())
        self.assertIn('HTTP 503', self.output.getvalue())
        self.assertNotIn('private-fixture', self.output.getvalue())

    def test_persistent_dns_failure_stops_before_game_and_keeps_key_private(self):
        problem = rsi.httpx.ConnectError('private-fixture')
        problem.__cause__ = socket.gaierror('private-fixture')
        self.get.side_effect = problem
        with patch.object(rsi, 'Game') as game, self.assertRaisesRegex(RuntimeError, 'DNS.*3/3') as caught:
            rsi.run_campaign(self.run, dict(self.manifest, requests=[], status='planned'))
        game.assert_not_called()
        self.assertEqual(self.get.call_count, 3)
        self.assertNotIn('private-fixture', str(caught.exception) + self.output.getvalue())

    def test_auth_certificate_and_config_errors_are_not_retried(self):
        self.get.return_value = self.response(401)
        with self.assertRaisesRegex(RuntimeError, 'HTTP 401'):
            rsi.check_api_access(self.run, self.manifest)
        error = rsi.httpx.ConnectError('private-fixture')
        error.__cause__ = ssl.SSLCertVerificationError('private-fixture')
        self.get.side_effect = error
        with self.assertRaisesRegex(RuntimeError, 'TLS certificate'):
            rsi.check_api_access(self.run, self.manifest)
        with self.assertRaisesRegex(RuntimeError, 'official OpenAI plan'):
            rsi.check_api_access(self.run, dict(self.manifest, api_provider='openrouter'))
        self.assertEqual(self.get.call_count, 2)
        self.sleep.assert_not_called()

    def test_api_check_requires_checkpoint_and_leaves_it_unchanged(self):
        args = ['apicheck', '--run-dir', str(self.run)]
        path = self.run / 'manifest.json'
        with self.assertRaises(FileNotFoundError):
            rsi.main(args)
        rsi.write(path, self.manifest)
        original = path.read_bytes()
        self.get.return_value = self.response()
        with patch.object(rsi, 'verify') as verify, patch.object(rsi, 'run_campaign') as run:
            rsi.main(args)
        verify.assert_called_once()
        run.assert_not_called()
        self.get.assert_called_once()
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse((self.run / 'summary.json').exists())


class BesiegeFieldRsiTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='bf_rsi_test_')
        self.addCleanup(temporary.cleanup)
        self.run = Path(temporary.name)
        self.task = rsi.LEVELS[1]
        self.base = rsi.version_id(rsi.BASE)
        self.child = deepcopy(rsi.BASE)
        self.child['prompts']['initial'] = 'Check the usable space against the attachment tree.'
        self.cycle = dict(number=1, task=self.task, status='pending', trials={})
        self.state = dict(cycles=[self.cycle], settings={self.task: {}}, active=self.base,
                          versions={self.base: rsi.BASE})
        self.empty = dict(skills={}, pairs={})

    def test_resume_after_compiled_candidate_keeps_main_and_matching_seeds(self):
        built = Counter()
        seed_by_arm = {}

        def draft(run, manifest, job, version, reference, snapshot, key):
            self.assertEqual(snapshot, self.empty)
            seed_by_arm[job['id']] = job['seed']
            index = len(job['revisions'])
            built[job['id'], index] += 1
            return dict(index=index, status='ready', changed_hooks=['initial'] if version != reference else [])

        interrupted = False

        def evaluate(run, manifest, game, job, setting, revision):
            nonlocal interrupted
            if revision['status'] == 'evaluated':
                return
            if job['id'] == '01_c1' and not interrupted:
                interrupted = True
                revision['status'] = 'infrastructure_error'
                rsi.save(run, manifest)
                raise RuntimeError('lost foreground')
            revision.update(status='evaluated', analysis=dict(native_scene_win=job['arm'] != 'p'))

        decision = dict(candidate=self.child, edit=dict(field='initial', rationale='Reduce invalid builds'), replay=[])
        with (patch.object(rsi, 'draft', side_effect=draft),
              patch.object(rsi.field, 'evaluate_revision', side_effect=evaluate),
              patch.object(rsi, 'review', return_value=decision) as review):
            with self.assertRaisesRegex(RuntimeError, 'lost foreground'):
                rsi.run_cycle(self.run, self.state, self.cycle, None, 'offline')
            saved = rsi.read(self.run / 'manifest.json')
            cycle = saved['cycles'][0]
            self.assertEqual(cycle['trials']['c1']['revisions'][0]['status'], 'infrastructure_error')
            rsi.run_cycle(self.run, saved, cycle, None, 'offline')
            self.assertEqual(review.call_count, 1)
        self.assertEqual(cycle['status'], 'complete')
        self.assertEqual(saved['active'], rsi.version_id(self.child))
        self.assertTrue(cycle['decision']['promoted'])
        self.assertEqual(built['01_m', 0], 1)
        self.assertEqual(built['01_c1', 0], 1)
        self.assertEqual(seed_by_arm['01_c1'], seed_by_arm['01_p1'])
        self.assertEqual(seed_by_arm['01_c2'], seed_by_arm['01_p2'])
        self.assertEqual(len(cycle['trials']['p1']['revisions']), 4)
        self.assertEqual(cycle['trials']['p1']['skill_snapshot'], cycle['trials']['c2']['skill_snapshot'])

    def test_win_without_exposure_cannot_promote(self):
        self.cycle['review'] = dict(edit=dict(field='initial'), replay=[])

        def trial(run, m, game, job, version, reference, snapshot, key):
            job['status'] = 'passed' if job['arm'] == 'c' else 'round_limit'
            job['revisions'] = [dict(status='evaluated', changed_hooks=[],
                                     analysis=dict(native_scene_win=job['arm'] == 'c'))]

        with patch.object(rsi, 'run_trial', side_effect=trial):
            result = rsi.compare(self.run, self.state, self.cycle, None, rsi.BASE, self.child, self.empty, 'offline')
        self.assertFalse(result['promoted'])
        self.assertIn('no changed', result['reason'])

    def test_review_only_change_is_tested_through_both_reviewers(self):
        review_child = deepcopy(rsi.BASE)
        review_child['prompts']['review'] = 'Identify a construction correction.'
        self.cycle['review'] = dict(edit=dict(field='review'), replay=[dict(stage='review', changed=True)])
        self.cycle['trials']['m'] = dict(id='01_m')

        def trial(run, m, game, job, version, reference, snapshot, key):
            won = version == self.child
            job['status'] = 'passed' if won else 'round_limit'
            job['revisions'] = [dict(status='evaluated', changed_hooks=['initial'] if won else [],
                                     analysis=dict(native_scene_win=won))]

        with (patch.object(rsi, 'review', side_effect=[dict(candidate=rsi.BASE), dict(candidate=self.child)]) as review,
              patch.object(rsi, 'run_trial', side_effect=trial)):
            result = rsi.compare(self.run, self.state, self.cycle, None, rsi.BASE, review_child, self.empty, 'offline')
        self.assertEqual([c.args[5] for c in review.call_args_list], ['probe_p', 'probe_c'])
        self.assertEqual(result['tested_versions'], [self.base, rsi.version_id(self.child)])
        self.assertTrue(result['promoted'])

    def test_policy_cannot_remove_required_images(self):
        version = deepcopy(rsi.BASE)
        version['code'] = 'return {"text": text, "indices": indices[:1]}'
        frames = [dict(tick=i) for i in range(rsi.field.REPAIR_IMAGES)]
        with self.assertRaisesRegex(rsi.policy.PolicyError, 'Keep every frame'):
            rsi.render(version, 'repair', {}, frames)

    def test_shared_library_is_frozen_across_resume(self):
        directory = rsi.library_dir(self.run, 'catapult')
        snapshot = rsi.frozen_library(self.run, self.state, self.cycle, 'validation', directory)
        rsi.write(directory / 'library.json', dict(skills={'added': {}}, pairs={}))
        self.assertEqual(rsi.frozen_library(self.run, self.state, self.cycle, 'validation', directory), snapshot)
        rsi.write(self.run / 'cycles/01/validation_library.json', dict(skills={'replaced': {}}, pairs={}))
        with self.assertRaisesRegex(ValueError, 'Frozen skill library changed'):
            rsi.frozen_library(self.run, self.state, self.cycle, 'validation', directory)

    def test_restart_recovers_only_complete_successful_http_bodies(self):
        requests = []
        for name in ('complete', 'partial', 'rejected'):
            directory = self.run / name
            requests.append(dict(status='started', label=name, directory=str(directory)))
            rsi.write(directory / 'response_http.json', dict(status=401 if name == 'rejected' else 200))
            body = '{"id":"saved","choices":[{"finish_reason":"stop"}]}'
            (directory / 'response.partial').write_text(
                body[:-8] if name == 'partial' else body, encoding='utf-8')
        rsi.recover_responses(self.run, dict(requests=requests))
        self.assertEqual(rsi.read(self.run / 'complete/response.json')['id'], 'saved')
        self.assertFalse((self.run / 'partial/response.json').exists())
        self.assertFalse((self.run / 'rejected/response.json').exists())

    def loader_fixture(self):
        game = rsi.Game(self.run, dict(game_root=str(self.run)))
        game.ui = Mock()
        game.bridge = Mock()
        game.bridge.command.return_value = dict(simulating=False, machine='bfr_test')
        game.level = Mock()
        (self.run / 'Besiege_Data' / 'SavedMachines').mkdir(parents=True)
        saved = self.run / 'bfr_test.bsg'
        saved.write_bytes(b'machine')
        revision = dict(id='bfr_test', machine_name='bfr_test', prepared_bsg=str(saved),
                        prepared_sha256=rsi.core.sha(saved), guid_order='first,second')
        return game, revision

    def test_machine_import_closes_the_modal_before_each_level_load(self):
        game, revision = self.loader_fixture()
        flow = []
        dialog = Mock()
        dialog.close_loader.side_effect = lambda: flow.append('close')

        def level(_):
            self.assertIs(game.ui.text, dialog.enter_name)
            flow.append('level')

        game.level.side_effect = level
        dialog.submit_machine.side_effect = [
            rsi.machine_import.LoaderError('Machine loader stayed open.'), None
        ]
        with patch.object(rsi, 'LoadDialog', return_value=dialog):
            game.load_candidate(revision, {})
        self.assertEqual((self.run / 'Besiege_Data/SavedMachines/bfr_test.bsg').read_bytes(), b'machine')
        self.assertEqual(flow, ['close', 'level', 'close', 'level'])
        self.assertEqual(dialog.submit_machine.call_count, 2)
        self.assertEqual([c.args for c in game.bridge.command.call_args_list], [('ping',)])
        shot = self.run / 'physics_evaluation/machine_import/bfr_test_attempt1.png'
        game.ui.screenshot.assert_called_once_with(shot)
        self.assertEqual(revision['import_failures'][0]['screenshot'], str(shot))

    def test_wrong_live_machine_never_arms_and_foreground_failure_is_not_retried(self):
        game, revision = self.loader_fixture()
        dialog = Mock()
        game.bridge.command.return_value = dict(simulating=False, machine='previous')
        with patch.object(rsi, 'LoadDialog', return_value=dialog):
            with self.assertRaisesRegex(rsi.machine_import.LoaderError, 'previous'):
                game.prepare_candidate(revision, {})
            self.assertEqual([c.args for c in game.bridge.command.call_args_list], [('ping',)] * 2)
            self.assertEqual(len(revision['import_failures']), 2)
            game.level.reset_mock()
            game.level.side_effect = RuntimeError('Lost foreground')
            with self.assertRaisesRegex(RuntimeError, 'Lost foreground'):
                game.prepare_candidate(revision, {})
        self.assertEqual(game.level.call_count, 1)

    def test_machine_filename_is_verified_then_committed_before_clicking_load(self):
        window = Mock()
        dialog = rsi.LoadDialog(window, Mock())
        dialog.wait_until = Mock()
        dialog.enter_name = Mock()
        dialog.dialog_open = Mock(return_value=True)
        with patch.object(rsi.time, 'sleep'):
            dialog.submit_machine('bfr_test')
        dialog.enter_name.assert_called_once_with('bfr_test')
        self.assertEqual([c.args for c in window.keys.call_args_list], [('end',), ('enter',)])
        self.assertEqual([c.args for c in window.click.call_args_list],
                         [('POS_OPEN_FOLDER',), ('POS_OPEN_MACHINE',)])


if __name__ == '__main__':
    unittest.main()
