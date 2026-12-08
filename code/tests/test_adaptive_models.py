"""Exact model choice survives generation, child initialization and repair."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import strategy_workflow as strategy


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup)
        self.addCleanup(patch.stopall)
        patch.object(batch,'STORE',Path(self.temp.name)/'batches').start()
        patch.object(batch,'print_estimate').start()

    def test_separate_five_design_plans_keep_exact_model_prices_and_strategy(self):
        with redirect_stdout(io.StringIO()):
            runs=[batch.plan(model=model) for model in a.SUPPORTED_MODELS]
        self.assertNotEqual(runs[0][0],runs[1][0])
        for run,m in runs:
            batch.verify(run,m)
            pointer=batch.STORE/('latest_sol.json' if m['model']==a.MODEL else 'latest_gpt5.json')
            self.assertEqual(a.read(pointer)['run'],str(run))
            self.assertEqual(len(m['jobs']),5)
            self.assertEqual(set(m['prices']),{m['model'],a.DECIDER})
            self.assertEqual(m['decision_policy'],'strategy_v2')
            self.assertFalse(m['allow_abandon'])
            self.assertEqual(m['repair_image_policy'],'expanded_context_v1')
            self.assertEqual((m['max_sol_images'],m['max_jev_preview_images'],m['max_jev_requests']),(16,2,6))
            estimate=batch.estimate(m)
            self.assertEqual((estimate['max_total_calls'],estimate['max_physics_tests']),(50,20))
            self.assertEqual(batch.report(run)['model'],m['model'])
            self.assertEqual(m['prompt_version'],a.generation.prompts.VERSION)

    def test_gpt5_initial_and_repair_payloads_and_child_remain_gpt5(self):
        from test_one_shot_matrix import tiny
        with redirect_stdout(io.StringIO()):run,m=batch.plan(samples=1,level='soft',model='openai/gpt-5')
        body=dict(model='openai/gpt-5',usage={'cost':.01},choices=[dict(finish_reason='stop',message={'content':json.dumps(tiny())})])
        job=m['jobs'][0]
        with patch('bounded_openrouter.post_json',return_value=(200,json.dumps(body))) as post:
            batch.request_initial(run,m,job,'offline-fixture')
            endpoint,payload=post.call_args.args[:2]
            self.assertEqual((endpoint,payload['model']),('https://api.openai.com/v1/chat/completions','gpt-5'))
        with patch.object(a,'build_revision'):
            batch.initialize_child(run,m,job,body)
        child=Path(job['run']);cm=a.read(child/'manifest.json')
        self.assertEqual((cm['model'],cm['decision_policy']),('openai/gpt-5','strategy_v2'))
        self.assertFalse(cm['allow_abandon'])
        self.assertEqual((cm['max_sol_images'],cm['repair_image_policy']),(16,'expanded_context_v1'))
        base=dict(index=0,design_path=str(child/'seed_design.json'))
        payload,images=strategy.repair_payload(child,cm,{'evidence_bundle':'TEXT_ONLY'},{},{'TEXT_ONLY':[]},base)
        self.assertEqual(payload['model'],'openai/gpt-5')
        self.assertEqual(images,[])
        self.assertEqual(a.estimate(cm)['repair_model'],'openai/gpt-5')
        with patch('httpx.Client') as client:
            with self.assertRaisesRegex(ValueError,'Unplanned model'):
                a.request(child,cm,'wrong_model','https://openrouter.ai/api/v1/chat/completions',dict(payload,model=a.MODEL),'offline-fixture')
        client.assert_not_called()
        with patch('bounded_openrouter.post_json',return_value=(200,json.dumps(body))) as post, redirect_stdout(io.StringIO()):
            a.request(child,cm,'selected_repair','https://openrouter.ai/api/v1/chat/completions',payload,'offline-fixture')
            endpoint,sent=post.call_args.args[:2]
            self.assertEqual((endpoint,sent['model']),('https://api.openai.com/v1/chat/completions','gpt-5'))
        self.assertEqual(cm['requests'][-1]['model'],'openai/gpt-5')

    def test_legacy_model_default_and_invalid_model_fail_before_planning(self):
        self.assertEqual(a.model_for({}),a.MODEL)
        with self.assertRaisesRegex(ValueError,'Unsupported planned'):
            batch.plan(model='openai/another-model')
        self.assertFalse(batch.STORE.exists())


if __name__=='__main__':unittest.main()
