from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import besiegefield_jev_repair as experiment


class JevRepairTests(unittest.TestCase):
    def test_trace_columns_round_trip_constant_and_changing_fields(self):
        unity_value = float(experiment.np.float32(.8))
        samples = [['initial', 0, 0., 2, True, 0., 1., 0., 0., 0., 0., 1., 0., 0.],
                   ['fixed', 4, .04, 2, True, 0., unity_value, 1., .1, 0., 0., .99, 14., 2.],
                   ['terminal', 5, .05, 2, False, 0., 0., 0., 0., 0., 0., 0., 0., 0.]]
        trace = experiment.trace_columns(samples)
        columns = trace['values']
        self.assertIn('y', trace['float32_columns'])
        reconstructed = []
        for index, row in enumerate(samples):
            decoded = row[:3]
            for name, column in columns.items():
                value = column[index] if isinstance(column, list) else column
                decoded.append(float(experiment.np.float32(value)) if name in trace['float32_columns'] else value)
            reconstructed.append(decoded)
        self.assertEqual(columns['block_type'], 2)
        self.assertEqual(columns['alive'], [True, True, False])
        self.assertEqual(reconstructed, samples)

    def test_packing_preserves_every_trace_and_uses_fixed_parts_as_context(self):
        traces = {str(index): [[tick, index, .123456789] for tick in range(50)] for index in range(8)}
        setting = dict(base_program=[{}, {}])
        with patch.object(experiment, 'JEV_REQUEST_BYTES', 4200):
            requests = list(experiment.jev_requests(dict(task='Gearing'), traces, setting))
        self.assertGreater(len(requests), 1)
        observed = {}
        for request in requests:
            state = request['state']
            self.assertEqual(state['fixed_block_traces'], {'0': traces['0'], '1': traces['1']})
            self.assertEqual(set(request['questions']), {'block_' + key for key in state['candidate_block_traces']})
            self.assertTrue(observed.keys().isdisjoint(state['candidate_block_traces']))
            observed.update(state['candidate_block_traces'])
            self.assertEqual(json.loads(experiment.canonical(request)), request)
            self.assertLessEqual(experiment.byte_count(request), 4200)
        self.assertEqual(observed, {k: traces[k] for k in '234567'})

    def test_ranking_uses_yes_probabilities_and_rejects_missing_answers(self):
        probabilities = {'block_2': .31, 'block_5': .64, 'block_4': .64, 'block_7': .9}
        request = dict(questions=dict.fromkeys(probabilities))
        response = dict(answers={name: dict(type='noul', noul=p) for name, p in probabilities.items()})
        self.assertEqual(experiment.rank_targets([(request, response)])['selected'], [7, 4, 5])
        del response['answers']['block_5']
        with self.assertRaisesRegex(ValueError, 'missing or unexpected'):
            experiment.rank_targets([(request, response)])

    def test_repair_reuses_the_paid_requests_after_a_game_failure(self):
        blocks = {str(i): [[0, i]] for i in range(5)}
        root = dict(id='0', order_id=0, parent=-1, bp_id=-1)
        repaired = [root, dict(id='1', order_id=1, parent=0, bp_id=0)]
        setting = dict(id='jump/jump_level1', base_program=[], deafult_prompt='Jump', controls=[],
                       block_limitations=[0, 1], WHEEL_AUTO_ON=True, duration_ticks=850)
        case = dict(id='01', task=setting['id'], ground_offset=20.0)
        context = dict(prior_construction_tree=[root], telemetry_columns=['phase', 'block_type'])
        manifest = dict(jobs=[case], requests=[], api_provider='openai', model=experiment.suite.OPENAI_MODEL,
                        prices=experiment.api.openai_prices(experiment.core.MODEL))

        def mock_jev(payload, key):
            self.assertEqual(payload['model'], 'typesafe/jev-1.14')
            self.assertEqual(key, 'test-openrouter-key')
            answers = {name: dict(type='noul', noul=int(name[-1]) / 10) for name in payload['questions']}
            return 200, json.dumps(dict(answers=answers, usage=dict(cost=.01)))

        def mock_sol(endpoint, payload, key, *args, **kwargs):
            self.assertEqual(endpoint, experiment.api.OPENAI + '/chat/completions')
            self.assertEqual(payload['model'], experiment.suite.OPENAI_MODEL)
            self.assertEqual(key, 'test-openai-key')
            prompt = payload['messages'][1]['content']
            self.assertIn('"selected_jev_targets":[{"index":4,"probability":0.4}', prompt)
            self.assertIn('"prior_construction_tree"', prompt)
            content = '```json\n' + json.dumps(repaired) + '\n```'
            return 200, json.dumps(dict(choices=[dict(finish_reason='stop', message=dict(content=content))]))

        def mock_compile(program, task, folder, token, *, ground):
            self.assertEqual(program, repaired)
            self.assertEqual(ground, 20.0)
            return dict(id=token, status='ready')

        def mock_game(revision, _setting):
            if game.evaluate.call_count == 1:
                raise TimeoutError('Simulated interruption')
            revision.update(status='evaluated', analysis=dict(native_scene_win=True, score=1))

        game = Mock()
        game.evaluate.side_effect = mock_game
        with (tempfile.TemporaryDirectory(prefix='bf_jev_test_') as temporary,
              patch.object(experiment, 'evidence', return_value=(context, blocks, [])),
              patch.object(experiment.tasks, 'system_prompt', return_value='Repair one machine.'),
              patch.object(experiment.suite.router, 'decision_http', side_effect=mock_jev) as jev,
              patch.object(experiment.online, 'post_json', side_effect=mock_sol) as sol,
              patch.object(experiment.native, 'compile_candidate', side_effect=mock_compile) as compiler):
            run = Path(temporary).resolve()
            keys = ('test-openrouter-key', 'test-openai-key')
            with self.assertRaisesRegex(TimeoutError, 'interruption'):
                experiment.run_case(run, manifest, case, setting, game, *keys)
            self.assertEqual(case['repair']['status'], 'infrastructure_error')
            experiment.run_case(run, manifest, case, setting, game, *keys)
            self.assertEqual(case['status'], 'won')
            self.assertEqual((jev.call_count, sol.call_count, game.evaluate.call_count, compiler.call_count),
                             (1, 1, 2, 2))
            ranked = experiment.read(run / 'designs/01/jev_ranking.json')
            self.assertEqual(ranked['selected'], [4, 3, 2])


if __name__ == '__main__':
    unittest.main()
