import asyncio
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import bounded_openrouter as http
import run_transport_agent as t
from test_bounded_http import OfflineLoop


class TimeoutTests(unittest.TestCase):
    def wire(self, outcomes):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        payload = {'model': 'gpt-5', 'stream': False}
        send = self.enterContext(patch.object(http, 'send', new=AsyncMock(side_effect=outcomes)))
        def run(coro):
            with asyncio.Runner(loop_factory=OfflineLoop) as loop:
                return loop.run(coro)
        self.enterContext(patch.object(http.asyncio, 'run', side_effect=run))
        sleep = self.enterContext(patch.object(http.time, 'sleep'))
        self.enterContext(http.retry_api_timeouts(lambda: None))
        return lambda: http.post_json('offline',payload,'unused',directory), send, sleep, directory

    def test_gateway_then_client_timeout_repeat_identical_payload(self):
        call, send, sleep, directory = self.wire([(504,'timeout'),http.httpx.ReadTimeout('late'),(200,'success')])
        self.assertEqual(call(),(200,'success'))
        self.assertEqual(send.await_args_list,[send.await_args]*3)
        self.assertEqual([args.args[0] for args in sleep.call_args_list],[5,15])
        self.assertEqual(len(list(directory.glob('timeout_attempts/*/retry.json'))),2)

    def test_deadline_has_finite_number_of_submissions(self):
        call, send, _, _ = self.wire([http.OverallRequestTimeout('late')]*3)
        with self.assertRaises(http.OverallRequestTimeout):
            call()
        self.assertEqual(send.await_count,3)

    def test_completed_output_and_other_errors_are_returned_once(self):
        for outcome in [(200,'invalid JSON or overlapping blocks'), (400,'bad request'), (503,'service error')]:
            with self.subTest(outcome=outcome):
                call, send, sleep, _ = self.wire([outcome])
                self.assertEqual(call(),outcome)
                self.assertEqual(send.await_count,1)
                sleep.assert_not_called()


class HandoffTests(unittest.TestCase):
    def test_ten_live_entry_cycles_keep_versions_library_and_validation_scopes(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        m=t.prepare(root,10)
        m.update(tasks=t.TASK_SEQUENCE,timeout_backoff_seconds=[5,15])
        (root/'host_transport_lift').mkdir()
        m=t.prepare_task_libraries(root,m)
        t.a.write(root/'campaign.json',m)
        categories=[]
        def plan(**kw):
            categories.append(kw['category'])
            self.assertEqual((kw['model'],kw['max_rounds'],kw['level']),('openai/gpt-5',3,'hard'))
            run=root/f'stage{len(categories)}'
            run.mkdir()
            return run,dict(status='planned',model=kw['model'],category=kw['category'],level='hard',
                            jobs=[{} for _ in range(kw['samples'])],implementation_hashes={})
        def save(run,b):
            t.a.write(run/'batch.json',b)
        def simulate(run,policy):
            b=t.a.read(run/'batch.json')
            lib=t.a.read(run/'library.json')
            calls=len(b['jobs'])
            # A distinguishable learned pair for each main or validation arm.
            lib['pairs'][run.name]={'skill':'S001'}
            t.a.write(run/'library.json',lib)
            msg,_=policy('initial','initial',{},[])
            passed=int('tested edit' in msg)
            t.a.write(run/'summary.json',dict(designs=[{} for _ in range(calls)],initial_passes=0,final_passes=passed))
            t.a.write(run/'skill_results.json',dict(skill_count=len(lib['skills']),learned_pairs=len(lib['pairs']),
                      builder_calls=calls,skill_model_calls=0,estimated_token_cost_usd='0'))
            save(run,dict(b,status='finished'))
        def review(work,run,parent,context,key):
            child=copy.deepcopy(parent)
            n=context['design_number']
            if n in (5,6):
                child['prompts']['initial']+=' tested edit'
            if n==6:
                self.assertIn('tested edit',parent['prompts']['initial'])
                self.assertEqual(context['latest']['category'],'lift')
                self.assertEqual(len(context['history']),5)
            return dict(candidate=child,submitted=child!=parent,reason='fixture')
        self.enterContext(patch.object(t.batch,'plan',side_effect=plan))
        self.enterContext(patch.object(t.batch,'save',side_effect=save))
        self.enterContext(patch.object(t.runner,'set_budget'))
        self.enterContext(patch.object(t.runner,'experiment',side_effect=simulate))
        t.run_campaign(root,m,review_fn=review,key='fixture')
        self.assertEqual(categories,['transport']*7+['lift']*7)
        self.assertTrue(m['history'][4]['promoted'])
        self.assertEqual(m['history'][4]['active'],m['history'][5]['main_version'])
        before=Path(m['history'][4]['main_run'])
        after=Path(m['history'][5]['main_run'])
        lift_seed=root/m['library_seeds']['lift']['directory']
        self.assertEqual(t.a.read(after/'batch.json')['library_seed']['sha256'],t.a.digest(lift_seed/'library.json'))
        self.assertEqual(set(t.a.read(after/'library.json')['pairs'])-{after.name},set(t.a.read(lift_seed/'library.json')['pairs']))
        self.assertNotIn(before.name,t.a.read(after/'library.json')['pairs'])
        following=Path(m['history'][6]['main_run'])
        self.assertEqual(t.a.read(following/'batch.json')['library_seed']['sha256'],t.a.digest(after/'library.json'))
        # A different Lift level may import this entire library. Transport may not.
        target=root/'cross_level'
        target.mkdir()
        dest=dict(category='lift', level='soft', implementation_hashes={})
        t.runner.inherit_library(after,target,dest)
        self.assertEqual(t.a.digest(target/'library.json'),t.a.digest(after/'library.json'))
        with self.assertRaisesRegex(ValueError,'same task'):
            t.runner.inherit_library(before,target,dest)
        self.assertEqual(m['status'],'finished')
        t.run_campaign(root,m,stage_fn=None,review_fn=None,key='fixture')
