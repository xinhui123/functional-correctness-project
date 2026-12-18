import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import besiegefield_jev_text_only as text_arm


class TextOnlyRepairTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='bf_jev_text_test_')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.image_dir = self.root / 'image'
        self.text_dir = self.root / 'text'
        self.archived = [dict(id='0', order_id=0, parent=-1, bp_id=-1)] + [
            dict(id='1', order_id=i, parent=0, bp_id=i - 1) for i in range(1, 5)]
        self.case = dict(id='01', task='jump/jump_level1', program=self.archived, ground_offset=0.)
        self.setting = dict(id=self.case['task'], base_program=[], deafult_prompt='Jump', controls=[],
                            block_limitations=[0, 1], WHEEL_AUTO_ON=True, duration_ticks=850)
        self.image_run = dict(settings={self.case['task']: self.setting}, requests=[])
        self.ranking = dict(selected=[4, 3, 2], ranked=[dict(index=id_, probability=id_ / 5)
                                                       for id_ in (4, 3, 2, 1)])

    def test_cached_and_missing_scores_use_the_same_paired_receipt(self):
        with patch.object(text_arm.images_arm, 'RUN', self.image_dir):
            path = text_arm.ranking_path(self.case)

            def score(run, manifest, case, payloads, key):
                self.assertEqual(run, self.image_dir)
                self.assertIs(manifest, self.image_run)
                text_arm.write(path, self.ranking)
                return self.ranking

            with patch.object(text_arm, 'score_shared_jev', side_effect=score) as jev:
                first = text_arm.shared_ranking(self.text_dir, self.case, self.image_run, (), 'jev-test')
                second = text_arm.shared_ranking(self.text_dir, self.case, self.image_run, (), None)
            self.assertEqual(jev.call_count, 1)
            self.assertEqual(first, second)
            self.assertEqual(text_arm.read(self.text_dir / 'designs/01/jev_ranking.json'), self.ranking)
            provenance = text_arm.read(self.text_dir / 'designs/01/jev_source.json')
            self.assertEqual(provenance['path'], str(path))

    def test_text_only_repair_sends_same_targets_and_no_images(self):
        base = text_arm.images_arm
        manifest = dict(api_provider='openai', model=base.suite.OPENAI_MODEL,
                        prices=base.api.openai_prices(base.core.MODEL), requests=[])
        context = dict(prior_construction_tree=self.archived, prior_analysis=dict(native_scene_win=False))
        blocks = {str(i): {'values': {'x': [i, i + 1]}} for i in range(5)}

        def evidence(_case, _setting):
            return context, blocks, base.tasks.repair_images(Path('unused'))

        def post(endpoint, payload, key, *args, **kwargs):
            self.assertEqual(endpoint, base.api.OPENAI + '/chat/completions')
            self.assertEqual(payload['model'], base.suite.OPENAI_MODEL)
            self.assertEqual(key, 'sol-test')
            user = payload['messages'][1]['content']
            self.assertIsInstance(user, str)
            fields = json.loads(user.rsplit('\n', 1)[-1])
            self.assertEqual(fields['frames'], [])
            self.assertEqual(set(fields['selected_block_traces']), {'4', '3', '2'})
            self.assertEqual(fields['prior_construction_tree'], self.archived)
            content = '```json\n' + json.dumps(self.archived) + '\n```'
            return 200, json.dumps(dict(choices=[dict(finish_reason='stop', message=dict(content=content))]))

        def evaluate(revision, _setting):
            revision.update(status='evaluated', analysis=dict(native_scene_win=True, score=1))

        game = Mock()
        game.evaluate.side_effect = evaluate
        with (patch.object(base, 'RUN', self.image_dir),
              patch.object(text_arm, 'read_source_evidence', side_effect=evidence),
              patch.object(base.tasks, 'system_prompt', return_value='Repair this machine.'),
              patch.object(base.tasks, 'repair_images', side_effect=AssertionError('Camera frames should not be opened.')),
              patch.object(base.online, 'post_json', side_effect=post) as sol,
              patch.object(base.native, 'compile_candidate', return_value={'id': 'mock', 'status': 'ready'}),
              patch.object(text_arm, 'score_shared_jev', side_effect=AssertionError('Should use saved scores.'))):
            text_arm.write(text_arm.ranking_path(self.case), self.ranking)
            text_arm.run_case(self.text_dir, manifest, self.case, self.setting, game, self.image_run, None, 'sol-test')
        self.assertEqual(self.case['status'], 'won')
        self.assertEqual(sol.call_count, 1)
        self.assertEqual(text_arm.read(self.text_dir / 'designs/01/requests/sol/images.json'), [])


if __name__ == '__main__':
    unittest.main()
