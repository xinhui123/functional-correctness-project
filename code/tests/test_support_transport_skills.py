from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import run_support_transport_skills as suite


class SequenceTests(unittest.TestCase):
    def test_finished_task_specific_handoff_and_resume(self):
        a, runner = suite.a, suite.runner
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            stages = []
            for task in suite.TASKS:
                for model in suite.MODELS:
                    run = root/(task+model.split('/')[-1])
                    run.mkdir()
                    m = dict(category=task, level='hard', samples=10, max_rounds=3,
                             model=model, decision_policy='gpt_only', representation='operations',
                             cross_design_memory=True, max_sol_images=16, max_jev_requests=0,
                             status='planned', implementation_hashes={})
                    if model == a.MODEL:
                        parent = run
                    else:
                        m['inherit_after'] = str(parent)
                    a.write(run/'batch.json', m)
                    stages.append(dict(category=task, model=model, directory=run.name))
            a.write(root/'sequence.json', dict(stages=stages))
            order = []

            def simulate(run):
                m = a.read(run/'batch.json')
                if m['status'] == 'finished':
                    return
                task = m['category']
                order.append((task, m['model']))
                if m['model'] == a.MODEL:
                    lib = dict(skills={'S001': task}, pairs={'historical': task, 'sol_design_10': task})
                else:
                    runner.inherit_library(Path(m['inherit_after']), run, m)
                    lib = a.read(run/'library.json')
                    self.assertEqual(lib['pairs']['sol_design_10'], task)
                    lib['pairs']['gpt5_design_1'] = task
                a.write(run/'library.json', lib)
                a.write(run/'skill_results.json', dict(skill_count=len(lib['skills']), learned_pairs=len(lib['pairs'])))
                m['status'] = 'finished'
                a.write(run/'batch.json', m)

            with (patch.object(runner.batch, 'verify'), patch.object(runner.batch, 'save'),
                  patch.object(runner, 'experiment', side_effect=simulate)):
                suite.execute(root)
                suite.execute(root)
                self.assertEqual(order, [(t, m) for t in suite.TASKS for m in suite.MODELS])
                for i in (0, 2):
                    self.assertEqual(len(a.read(root/stages[i]['directory']/'library.json')['pairs']), 2)
                    self.assertEqual(len(a.read(root/stages[i+1]['directory']/'library.json')['pairs']), 3)
                target = root/stages[-1]['directory']
                with self.assertRaisesRegex(ValueError, 'same task'):
                    runner.inherit_library(root/stages[0]['directory'], target, a.read(target/'batch.json'))
