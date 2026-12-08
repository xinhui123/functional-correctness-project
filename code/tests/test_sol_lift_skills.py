import json
import sys
import tempfile
import unittest
from contextlib import ExitStack, nullcontext
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import run_sol_lift_skills as runner
import sol_lift_skills as s


def definition(action):
    return dict(title=action, applies_when='the mount points down', correction=action,
                expected_effect='upward lift', limits='one observed context')


def decision(action, sid='', title='rotate the mount'):
    return dict(candidate=definition(title), decision=action, existing_id=sid, reason='matched physical role',
                revision=definition(title) if action == 'refine' else None)


def pair(i):
    return dict(id=str(i), sha256=str(i), level='hard', evidence=dict(
        source='fixture', parent=dict(index=0), passing=dict(index=1)))


class SkillTests(unittest.TestCase):
    def test_versioning_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            lib = dict(skills={}, pairs={})
            for i, answer in enumerate([decision('new'), decision('equivalent', 'S001'),
                                        decision('refine', 'S001', 'rotate relative to this mount'),
                                        decision('new', title='move a separate mount')]):
                s.learn(run, lib, pair(i), None, lambda *_: answer)
            s.learn(run, lib, pair(0), None, lambda *_: self.fail('paid twice for a pair'))
            self.assertEqual([v['version'] for v in s.catalog(lib)], [2, 1])
            self.assertEqual(len(lib['skills']['S001']['pairs']), 3)
            self.assertEqual(lib['skills']['S001']['versions'][0]['definition']['correction'], 'rotate the mount')
            self.assertEqual(s.a.read(run/'library.json'), lib)
            no = s.select(run, 'empty', lib, dict(phase='initial'), None, lambda *_: dict(selected=[]))
            self.assertTrue(no.endswith('[]'))
            with self.assertRaises(ValueError):
                s.select(run, 'unknown', lib, dict(phase='repair'), None,
                         lambda *_: dict(selected=[dict(id='S999', reason='guess')]))

    def test_actual_parent_construction_failure_and_prior_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            revisions = []
            for i, status in enumerate(('construction_failed', 'evaluated', 'evaluated')):
                design = dict(operations=[dict(op='rotate_block', params=dict(angle=i))])
                s.a.write(d/'revisions'/f'r{i:02}'/'design.json', design)
                revisions.append(dict(index=i, status=status, analysis=dict(pass_dummy=False)))
            revisions[-1]['analysis'] = {'pass': True}
            revisions[1]['analysis'] = {'pass': False}
            manifest = dict(category='lift', model=s.a.MODEL, level='hard', task='lift', revisions=revisions,
                            requests=[dict(name='review_02_sol', model=s.a.MODEL)],
                            reviews=[dict(round=2, base_revision=0, input_revision=1)])
            item, = s.pairs(d, manifest)
            e = item['evidence']
            self.assertEqual((e['parent']['index'], e['prior_context'][0]['index']), (0, 1))
            self.assertEqual(e['operation_changes'][0]['inserted'][0]['params']['angle'], 2)

    def test_five_designs_pass_guidance_to_builder_and_learn_before_next(self):
        self.exercise_campaign(s.a.MODEL, 5, inherited=False)

    def test_ten_gpt5_designs_reuse_seed_and_learn_with_gpt5(self):
        self.exercise_campaign('openai/gpt-5', 10, inherited=True)

    def test_support_online_repair_learning(self):
        self.exercise_campaign(s.a.MODEL, 2, inherited=False, category='support')

    def test_transport_online_repair_learning(self):
        self.exercise_campaign('openai/gpt-5', 2, inherited=True, category='transport')

    def exercise_campaign(self, model, count, inherited, category='lift'):
        # Use the normal initial HTTP and repair prompt paths. Substitute only model
        # responses, construction/scoring and machine-specific resources.
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as st:
            run = Path(tmp)
            key = 'fixture-key'
            a, batch, strategy = runner.a, runner.batch, runner.strategy
            (run/'combined_prompt.txt').write_text('Test lift task.', encoding='utf-8')
            jobs = []
            for i in range(1, count+1):
                child = run/f'design_{i:02}'
                child.mkdir()
                jobs.append(dict(design=i, run=str(child), status='pending'))
            m = dict(status='planned', model=model, category=category, level='hard', task=category+' fixture',
                     max_tokens=2048, jobs=jobs, prices={}, api_provider='openai', cross_design_memory=True,
                     skill_budget={}, decision_policy='gpt_only', max_rounds=3, max_sol_images=16)
            lib = dict(skills={}, pairs={})
            if inherited:
                s.learn(run, lib, pair(0), None, lambda *_: decision('new'))
                m['library_seed'] = dict(pairs=1, sha256=a.digest(run/'library.json'))
            a.write(run/'archive.json', dict(pair_ids=[], inherited_pair_ids=list(lib['pairs'])))
            a.write(run/'batch.json', m)
            a.write(run/'library.json', lib)
            def mock(obj, name, **kwargs):
                return st.enter_context(patch.object(obj, name, **kwargs))
            mock(a, 'STORE', new=run)
            mock(runner.game_profile, 'use', return_value=nullcontext())
            mock(batch, 'verify')
            mock(batch, 'check_observer')
            mock(runner.experiment_api, 'api_key', return_value=key)
            mock(a, 'verify')
            mock(a, 'print_estimate')
            def save(child, manifest):
                a.write(child/'manifest.json', manifest)
            mock(a, 'save', side_effect=save)
            def batch_save(root, manifest):
                a.write(root/'batch.json', manifest)
                a.write(root/'summary.json', dict(api_attempts=0, estimated_openai_cost_usd='0'))
            mock(batch, 'save', side_effect=batch_save)
            initial_prompts, repair_prompts = [], []
            def post(endpoint, payload, *args, **kwargs):
                self.assertEqual(payload['model'], model.removeprefix('openai/'))
                initial_prompts.append(payload['messages'][0]['content'])
                return 200, json.dumps(dict(choices=[dict(message=dict(content='{}'), finish_reason='stop')]))
            import bounded_openrouter
            mock(bounded_openrouter, 'post_json', side_effect=post)
            def revision(child, index, passed):
                path = child/'revisions'/f'r{index:02}'/'design.json'
                design = dict(operations=[dict(op='rotate_block', params=dict(angle=index))],
                              expected_parts=2, skill_use=[])
                a.write(path, design)
                return dict(index=index, status='evaluated', analysis={'pass': passed}, parts=2,
                            design_path=str(path), directory=str(path.parent))
            def initialize(root, manifest, job, body):
                child = Path(job['run'])
                (child/'combined_prompt.txt').write_text('Lift.', encoding='utf-8')
                save(child, dict(m, reviews=[], requests=[], reviews_used=0, revisions=[revision(child, 0, False)]))
            mock(batch, 'initialize_child', side_effect=initialize)
            mock(runner.evidence, 'make_review_evidence', return_value=(dict(history=['failure']), {'TEXT_ONLY': []}, []))
            mock(runner.evidence, 'contract_results', return_value=[])
            mock(a.generation.prompts, 'program_text_for_model', return_value='fixture base')
            def request(child, manifest, name, endpoint, payload, token):
                self.assertEqual(payload['model'], model)
                repair_prompts.append(payload['messages'][0]['content'][0]['text'])
                manifest['requests'].append(dict(name=name, model=model))
                return {}
            mock(a, 'request', side_effect=request)
            mock(a, 'parse_repair', return_value=dict(operations=['changed'], repair_contract=[]))
            mock(strategy, 'validate_contract', side_effect=lambda design: design)
            def build(child, manifest, idx, design):
                # One design uses all three slots and remains failed.
                passed = child.name != f'design_{count:02}'
                r = revision(child, idx, passed)
                manifest['revisions'].append(r)
                return r
            mock(a, 'build_revision', side_effect=build)
            def skill_post(endpoint, payload, *args, **kwargs):
                self.assertEqual(payload['model'], model.removeprefix('openai/'))
                data = json.loads(payload['messages'][1]['content'])
                if 'pair' in data:
                    answer = decision('equivalent', 'S001') if data['catalog'] else decision('new')
                else:
                    if data['query']['phase'] == 'initial':
                        self.assertEqual(data['query']['category'], category)
                    answer = dict(selected=[dict(id='S001', reason='orientation')])
                return 200, json.dumps(dict(choices=[dict(message=dict(content=json.dumps(answer)), finish_reason='stop')]))
            mock(s, 'post_json', side_effect=skill_post)
            runner.experiment(run)
            self.assertEqual(len(initial_prompts), count)
            self.assertEqual('S001' in initial_prompts[0], inherited)
            self.assertTrue(all('S001' in p for p in initial_prompts[1:]))
            self.assertEqual(len(repair_prompts), count+2)
            self.assertTrue(all('S001' in p for p in repair_prompts[1:]))
            result = a.read(run/'skill_results.json')
            self.assertEqual(result['learned_pairs'], count-1+int(inherited))
            self.assertEqual([r['status'] for r in result['designs']], ['passed']*(count-1)+['round_limit'])
            self.assertEqual(len(result['designs'][-1]['attempts']), 4)
            runner.experiment(run)
            self.assertEqual(len(initial_prompts), count)

