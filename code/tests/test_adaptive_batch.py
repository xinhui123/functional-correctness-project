"""Fresh-batch boundaries tested without network, Windows input or physics."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import buildarena_adaptive_batch as batch
import buildarena_adaptive as a
import local_config


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs')
        self.addCleanup(self.temp.cleanup)
        self.store=Path(self.temp.name)/'batches'
        self.addCleanup(patch.stopall)
        patch.object(batch,'STORE',self.store).start()
        patch.object(batch,'print_estimate').start()
        patch.object(a.generation,'task_prompt',return_value=('fixture original combined prompt',{},'Fixture task')).start()
        self.run,self.manifest=batch.plan()

    def body(self,content='{}',finish='stop'):
        return dict(model=a.MODEL,usage={'cost':.01},choices=[dict(finish_reason=finish,message={'content':content})])

    def build(self,run,manifest,index,design):
        rev=dict(index=0,status='prepared',parts=1,directory=str(run),design_path=str(run/'seed_design.json'))
        manifest['revisions'].append(rev);a.save(run,manifest);return rev

    def exercise(self, fail_at=None, invalid_at=None):
        order=[]
        def initial(run,m,job,key):
            order.append(('generate',job['design']))
            job['initial_request']=dict(name='initial_generation',model=a.MODEL,usage={'cost':.01},status='returned')
            (Path(job['run'])/'initial_generation').mkdir(exist_ok=True)
            return self.body(finish='length' if job['design']==invalid_at else 'stop')
        def workflow(child,**kwargs):
            i=int(child.name.split('_')[1]);order.append(('adaptive',i))
            if i==fail_at:raise RuntimeError('Infrastructure error')
            m=a.read(child/'manifest.json')
            m['status']='passed'
            m['revisions'][0].update(status='evaluated',analysis={'pass':True,'max_height':100},telemetry={})
            a.save(child,m)
        with (patch.object(batch,'check_observer'),patch.object(a.generation,'api_catalog',side_effect=ValueError('offline')),
             patch.object(local_config,'get_openrouter_api_key',return_value='offline-key'),
             patch.object(local_config,'get_openai_api_key',return_value='offline-key'),
             patch.object(batch,'request_initial',side_effect=initial),
             patch.object(a.generation,'parse_response',return_value={'summary':'fixture','operations':[]}),
             patch.object(a,'build_revision',side_effect=self.build),patch.object(a,'run_workflow',side_effect=workflow)):
            if fail_at:
                with self.assertRaisesRegex(RuntimeError,'Infrastructure'):batch.run_batch(self.run,True)
            else:batch.run_batch(self.run,True)
        return order

    def test_plan_creates_five_independent_pending_designs_and_pins(self):
        self.assertEqual(len(self.manifest['jobs']),5)
        self.assertEqual({j['status'] for j in self.manifest['jobs']},{'pending'})
        self.assertEqual(len({j['run'] for j in self.manifest['jobs']}),5)
        self.assertFalse(self.manifest['cross_design_memory'])
        batch.verify(self.run,self.manifest)
        self.assertFalse(any((Path(j['run'])/'manifest.json').exists() for j in self.manifest['jobs']))

    def test_caps_cover_five_fresh_calls_and_three_reviews_per_design(self):
        e=batch.estimate(self.manifest)
        self.assertEqual((e['max_initial_generation_calls'],e['max_jev_calls'],e['max_repair_calls']),(5,30,15))
        self.assertEqual((e['max_total_calls'],e['max_physics_tests']),(50,20))
        for kwargs in (dict(samples=6),dict(samples=0),dict(max_rounds=4)):
            with self.assertRaises(ValueError):batch.plan(**kwargs)

    def test_finishes_each_design_before_generating_next_and_resume_skips_done(self):
        order=self.exercise()
        self.assertEqual(order,[(s,i) for i in range(1,6) for s in ('generate','adaptive')])
        self.assertEqual(batch.report(self.run)['completed'],5)
        with patch.object(batch,'check_observer') as observer,patch.object(batch,'request_initial') as initial:
            batch.run_batch(self.run,True)
        observer.assert_not_called();initial.assert_not_called()

    def test_infrastructure_failure_stops_before_next_generation(self):
        self.assertEqual(self.exercise(fail_at=1),[('generate',1),('adaptive',1)])
        self.assertEqual(a.read(self.run/'batch.json')['status'],'stopped_or_error')

    def test_resume_reuses_existing_initial_design_before_next_generation(self):
        self.exercise(fail_at=1)
        order=self.exercise()
        self.assertEqual(order[0],('adaptive',1))
        self.assertNotIn(('generate',1),order)
        self.assertEqual(len([x for x in order if x[0]=='generate']),4)

    def test_interrupted_child_initialization_cannot_trigger_new_request(self):
        child=Path(self.manifest['jobs'][0]['run'])
        a.write(child/'manifest.json',dict(status='planned',revisions=[],requests=[],reviews_used=0))
        with (patch.object(batch,'check_observer'),patch.object(a.generation,'api_catalog',side_effect=ValueError('offline')),
              patch.object(local_config,'get_openrouter_api_key',return_value='offline-key'),
              patch.object(local_config,'get_openai_api_key',return_value='offline-key'),
              patch.object(batch,'request_initial') as request):
            with self.assertRaisesRegex(RuntimeError,'initialization was interrupted'):batch.run_batch(self.run,True)
        request.assert_not_called()

    def test_malformed_initial_output_is_retained_and_counts_toward_five(self):
        order=self.exercise(invalid_at=2)
        self.assertNotIn(('adaptive',2),order)
        result=batch.report(self.run)
        self.assertEqual((result['completed'],result['final_passes']),(5,4))
        self.assertEqual(result['designs'][1]['status'],'generation_failed')

    def test_initial_response_is_reused_without_resend_and_redacts_key(self):
        job=self.manifest['jobs'][0]
        with patch('bounded_openrouter.post_json',return_value=(200,json.dumps(dict(self.body(),echo='offline-key')))) as post:
            batch.request_initial(self.run,self.manifest,job,'offline-key')
            batch.request_initial(self.run,self.manifest,job,'offline-key')
            post.assert_called_once()
            endpoint, payload = post.call_args.args[:2]
            self.assertEqual((endpoint,payload['model']),('https://api.openai.com/v1/chat/completions','gpt-6.1-sol'))
            self.assertIn('max_completion_tokens',payload)
            self.assertNotIn('provider',payload)
        for p in (Path(job['run'])/'initial_generation').iterdir():self.assertNotIn('offline-key',p.read_text())
        self.assertEqual(job['initial_request']['usage']['cost'],.01)

    def test_uncertain_initial_attempt_cannot_be_resent(self):
        job=self.manifest['jobs'][0]
        d=Path(job['run'])/'initial_generation';d.mkdir()
        (d/'started.json').write_text('{}')
        with patch('httpx.Client') as client:
            with self.assertRaisesRegex(RuntimeError,'Unresolved'):batch.request_initial(self.run,self.manifest,job,'offline-key')
        client.assert_not_called()

    def test_http_error_stops_and_preserves_attempt_without_retry(self):
        job=self.manifest['jobs'][0]
        with patch('bounded_openrouter.post_json',return_value=(429,'offline-key error')) as post:
            with self.assertRaisesRegex(RuntimeError,'429'):batch.request_initial(self.run,self.manifest,job,'offline-key')
            with self.assertRaisesRegex(RuntimeError,'Unresolved'):batch.request_initial(self.run,self.manifest,job,'offline-key')
            post.assert_called_once()
        self.assertEqual(job['initial_request']['status'],'http_error')

    def test_stop_reaches_batch_and_all_child_workflows(self):
        batch.stop(self.run)
        self.assertTrue((self.run/'STOP').exists())
        for job in self.manifest['jobs']:self.assertTrue((Path(job['run'])/'STOP').exists())
        with patch('httpx.Client') as client:
            with self.assertRaises(InterruptedError):batch.request_initial(self.run,self.manifest,self.manifest['jobs'][0],'offline-key')
        client.assert_not_called()

    def test_changed_prompt_blocks_run_before_game_or_api(self):
        (self.run/'combined_prompt.txt').write_text('changed')
        with patch.object(batch,'check_observer') as observer,patch.object(batch,'request_initial') as request:
            with self.assertRaisesRegex(ValueError,'Prompt changed'):batch.run_batch(self.run,True)
        observer.assert_not_called();request.assert_not_called()

    def test_report_includes_initial_generation_and_repair_cost_once(self):
        self.exercise()
        m=a.read(self.run/'batch.json');child=Path(m['jobs'][0]['run']);c=a.read(child/'manifest.json')
        c['requests']=[dict(name='review_01_sol',model=a.MODEL,usage={'cost':.02})];a.save(child,c)
        report=batch.report(self.run)
        self.assertEqual((report['api_attempts'],report['reported_cost_usd']),(6,'0.07'))
        text=(child/'report.md').read_text()
        self.assertIn('Fresh one-shot generation',text)
        self.assertIn('API attempts: 2',text)
        self.assertIn('0.03',text)

    def test_no_visual_decision_is_offered_before_any_physics_images(self):
        with patch.object(a,'evidence',return_value={}):payload=a.jev_payload({})
        options=payload['questions']['next_action']['criteria']
        self.assertEqual(set(options),{'REPAIR_TEXT','ABANDON'})
        body={'answers':{'next_action':{'choice':'REPAIR_TEXT','probabilities':{'REPAIR_TEXT':.9,'ABANDON':.1}}}}
        self.assertEqual(a.parse_action(body,tuple(options))['action'],'REPAIR_TEXT')
        body['answers']['next_action']['choice']='REPAIR_VISUAL'
        with self.assertRaises(ValueError):a.parse_action(body,tuple(options))


if __name__=='__main__':unittest.main()
