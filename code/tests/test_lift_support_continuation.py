import copy
import shutil
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_lift_support_continuation as continuation


class ContinuationTest(unittest.TestCase):
    def test_resume_at_task_boundary_keeps_promoted_agent_and_separate_skills(self):
        c = continuation.campaign
        a = c.a
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        # Construct a same-host transfer fixture without modifying the historical ledger
        # or relaxing the production rejection of cross-environment continuations.
        prior = continuation.TRANSFER
        fixture = root/'transfer'
        shutil.copytree(prior/'versions',fixture/'versions')
        source = a.read(prior/'campaign.json')
        source['host'] = {file:a.digest(file) for file in source['host']}
        a.write(fixture/'campaign.json',source)
        self.enterContext(patch.object(continuation,'TRANSFER',fixture))
        ledger = continuation.prepare(root)
        self.assertEqual(ledger['active'], a.read(continuation.TRANSFER / 'campaign.json')['active'])
        self.assertEqual([row['design'] for row in ledger['history']], list(range(1, 16)))
        self.assertEqual(ledger, continuation.prepare(root))
        stages = []

        def simulate(run, policy):
            manifest = a.read(run / 'batch.json')
            c.batch.verify(run, manifest)
            category = manifest['category']
            self.assertEqual((manifest['level'], manifest['model'], manifest['max_rounds'],
                              manifest['max_jev_requests'], manifest['http_retries']),
                             ('hard', 'openai/gpt-5', 3, 0, 2))
            library = a.read(run / 'library.json')
            markers = {k for k in library['pairs'] if k.startswith('fixture_')}
            self.assertTrue(all(k.startswith('fixture_' + category) for k in markers))
            count = manifest['samples']
            if count == 1:
                self.assertEqual(len(markers), stages.count(category))
                stages.append(category)
            library['pairs'][f'fixture_{category}_{run.name}'] = {}
            a.write(run / 'library.json', library)
            text, _ = policy('initial', 'Build', {}, [])
            passed = int('boundary test' in text)
            c.batch.save(run, dict(manifest, status='finished'))
            a.write(run / 'summary.json', dict(designs=[{} for _ in range(count)], initial_passes=0, final_passes=passed))
            a.write(run / 'skill_results.json', dict(skill_count=len(library['skills']), learned_pairs=len(library['pairs']),
                      builder_calls=0, skill_model_calls=0, estimated_token_cost_usd='0'))

        def review(folder, run, version, context, key):
            n = context['design_number']
            self.assertEqual(len(context['history']), n - 1)
            self.assertIn('21-30 Support L3', context['current_campaign_schedule'])
            candidate = copy.deepcopy(version)
            if n == 20:
                candidate['prompts']['initial'] += ' boundary test'
            if n == 21:
                self.assertIn('boundary test', version['prompts']['initial'])
            return dict(candidate=candidate, submitted=candidate != version, reason='fixture')

        def stop_before_support(root, name, source, version, seeds):
            if name == 'main21':
                raise InterruptedError('fixture pause')
            return continuation.stage(root, name, source, version, seeds)

        with patch.object(c.runner, 'experiment', side_effect=simulate), patch.object(c.meta, 'review', side_effect=review):
            with self.assertRaises(InterruptedError):
                c.run_campaign(root, ledger, stage_fn=stop_before_support, review_fn=continuation.review, key='offline')
            resumed = continuation.prepare(root)
            self.assertEqual(len(resumed['history']), 20)
            self.assertTrue(resumed['history'][-1]['promoted'])
            c.run_campaign(root, resumed, stage_fn=continuation.stage, review_fn=continuation.review, key='offline')
        self.assertEqual(stages, ['lift'] * 5 + ['support'] * 10)
        for label, category in [('main16', 'lift'), ('main21', 'support')]:
            run = Path(a.read(root / (label + '.json'))['run'])
            seed = a.read(run / 'batch.json')['library_seed']
            self.assertEqual(seed['sha256'], ledger['library_seeds'][category]['sha256'])
        self.assertEqual(resumed['status'], 'finished')
        self.assertEqual(len(resumed['history']), 30)
