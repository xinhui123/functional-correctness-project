"""GPT-only paired control: no decision-model calls or previous-solution leakage."""
import io
import json
from pathlib import Path
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import buildarena_adaptive as a
import buildarena_strategy_rerun as replay
import strategy_evidence as e
import strategy_workflow as w


class DirectWorkflowTests(unittest.TestCase):
    def harness(self):
        import test_strategy_workflow as fixtures
        harness=fixtures.StrategyTests();harness.setUp();self.addCleanup(harness.doCleanups)
        harness.manifest.update(w.gpt_only_settings(3),decision_policy='gpt_only',jev_model=None)
        harness.manifest['prices'].pop(a.DECIDER,None)
        a.save(harness.run,harness.manifest)
        return harness

    def test_three_direct_repairs_and_tests_without_any_jev_dispatch(self):
        harness=self.harness()
        with patch.object(w,'payload',side_effect=AssertionError('Jev payload must not be created')),redirect_stdout(io.StringIO()):
            m,calls,physics=harness.execute()
        self.assertEqual((m['status'],m['reviews_used'],physics),('round_limit',3,3))
        self.assertEqual(calls,['review_01_sol','review_02_sol','review_03_sol'])
        self.assertTrue(all(r['strategy']=='GPT_DIRECT_REPAIR' for r in m['reviews']))
        self.assertTrue(all(not r.get('inspection') for r in m['reviews']))

    def test_pass_on_first_or_third_repair_stops_at_that_round(self):
        for round_number in (1,3):
            harness=self.harness()
            with redirect_stdout(io.StringIO()):m,calls,physics=harness.execute(pass_at=round_number)
            self.assertEqual((m['status'],m['reviews_used'],len(calls),physics),('passed',round_number,round_number,round_number))

    def test_initial_success_needs_no_repair_request_or_physics(self):
        harness=self.harness();harness.manifest['revisions'][0]['analysis']['pass']=True
        a.save(harness.run,harness.manifest)
        with redirect_stdout(io.StringIO()):m,calls,physics=harness.execute()
        self.assertEqual((m['status'],calls,physics),('passed',[],0))

    def test_request_guard_prohibits_jev_before_any_http_or_request_artifact(self):
        harness=self.harness()
        with patch('httpx.Client') as client:
            with self.assertRaisesRegex(ValueError,'Jev is disabled'):
                a.request(harness.run,harness.manifest,'jev_forbidden','https://openrouter.ai/api/alpha/decisions',{'model':a.DECIDER},'fixture-key')
        client.assert_not_called()
        self.assertFalse((harness.run/'requests/jev_forbidden').exists())
        self.assertEqual(a.estimate(harness.manifest)['max_jev_calls'],0)

    def test_direct_payload_has_all_selected_photos_and_no_jev_selected_strategy(self):
        harness=self.harness()
        images=[harness.image('frame_'+str(i)) for i in range(16)]
        sent,chosen=w.repair_payload(harness.run,harness.manifest,
            {'strategy':'GPT_DIRECT_REPAIR','evidence_bundle':'FULL_CONTEXT'},
            {'previous_failure':'fixture physical failure'}, {'FULL_CONTEXT':images},harness.initial)
        text=sent['messages'][0]['content'][0]['text']
        self.assertIn('choose what and how much to repair yourself',text)
        self.assertIn('previous_failure',text)
        self.assertNotIn('SELECTED DECISION',text)
        self.assertNotIn('CHANGE_EDIT_METHOD requires',text)
        self.assertIn('repair_notes',text);self.assertIn('repair_contract',text)
        self.assertEqual(chosen,images)
        self.assertEqual(sum(x['type']=='image_url' for x in sent['messages'][0]['content']),16)


class DirectReplayTests(unittest.TestCase):
    def test_only_original_seeds_evidence_copied_and_no_jev_or_generation_costs(self):
        import test_strategy_rerun as fixtures
        fixture=fixtures.ReplayTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        before={str(p):a.digest(p) for p in fixture.source.rglob('*') if p.is_file()}
        with patch.object(e,'sheet',side_effect=AssertionError('No Jev sheet needed')),redirect_stdout(io.StringIO()):
            run,m=replay.plan(fixture.source,decision_policy='gpt_only')
        self.assertEqual(before,{str(p):a.digest(p) for p in fixture.source.rglob('*') if p.is_file()})
        replay.verify(run,m)
        self.assertEqual(a.read(replay.STORE/'latest_gpt_only.json')['run'],str(run))
        self.assertEqual((m['decision_policy'],m['max_jev_requests'],m['jev_model']),('gpt_only',0,None))
        self.assertNotIn(a.DECIDER,m['prices'])
        for job in m['jobs']:
            child=Path(job['run']);cm=a.read(child/'manifest.json')
            self.assertEqual((len(cm['revisions']),len(cm['requests']),cm['reviews_used']),(1,0,0))
            self.assertEqual((cm['decision_policy'],cm['max_jev_requests'],cm['max_sol_images']),('gpt_only',0,16))
            preview=a.read(child/'reviews/review_01/preview_request.json')
            self.assertEqual(preview['model'],a.MODEL.removeprefix('openai/'))
            self.assertNotIn('DO_NOT_LEAK_PREVIOUS_REPAIR',json.dumps(preview))
            count=sum(x['type']=='image_url' for x in preview['messages'][0]['content'])
            self.assertEqual(count,12 if job['design']<=2 else 0)
        result=replay.report(run,m)
        self.assertEqual((result['initial_generation_calls'],result['api_attempts'],result['mode']),(0,0,'paired_gpt_only'))
        report=(run/'report.md').read_text()
        self.assertIn('Jev calls per design: at most 0',report)


if __name__=='__main__':unittest.main()
