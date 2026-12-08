"""Task constraints, exact control horizons and unambiguous native-success evidence."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import besiegefield_tasks as t
import besiegefield_suite as suite

class TaskTests(unittest.TestCase):
    def test_task_count_horizons_and_keys(self):
        expected=[(850,[600,650]),(800,[100,500]),(850,[100,350,450,550]),(400,[]),(400,[])]
        self.assertEqual(len(t.TASKS)*5,25)
        for key,(horizon,ticks) in zip(t.TASKS,expected):
            s=t.spec(key);self.assertEqual(s['duration_ticks'],horizon);self.assertEqual([v['tick'] for v in s['controls']],ticks)

    def test_immutable_board_and_exactly_two_gears(self):
        s=t.spec('cogplate/cogplate_level0');program=copy.deepcopy(s['base_program'])
        with self.assertRaisesRegex(ValueError,'exactly TWO'):t.validate(program,s)
        program[1]['bp_id']=1
        with self.assertRaisesRegex(ValueError,'prefix'):t.validate(program,s,fixture=True)

    def test_forbidden_type_and_extra_transform(self):
        s=t.spec('lift/lift_level1');program=[dict(id='0',order_id=0,parent=-1,bp_id=-1),dict(id='2',order_id=1,parent=0,bp_id=0)]
        with self.assertRaisesRegex(ValueError,'Forbidden'):t.validate(program,s)
        program[1].update(id='1',GlobalPosition=[0,0,0])
        with self.assertRaisesRegex(ValueError,'keys'):t.validate(program,s)

    def test_fixtures_compile_without_silent_drop_and_ground_offset(self):
        with tempfile.TemporaryDirectory() as temporary:
            for i,key in enumerate(t.TASKS):
                s=t.spec(key);program=s['base_program'] or [dict(id='0',order_id=0,parent=-1,bp_id=-1),dict(id='1',order_id=1,parent=0,bp_id=0)]
                rev=t.compile_candidate(program,s,Path(temporary)/str(i),'test_'+str(i),ground=10 if i==0 else 0,fixture=True)
                root=ET.parse(rev['prepared_bsg']).getroot()
                self.assertEqual(rev['parts'],len(program));self.assertEqual(len(rev['guid_order'].split(',')),len(program))
                lua=root.find("./Data/StringArray[@key='lua_data']").text
                self.assertIn(f'if tick == 1 then print("BF_CONTROL test_{i} PLAY") end',lua)
                if i==0:self.assertGreater(float(root.find('./Global/Position').get('y')),10)
                if s['base_program']:
                    fixed=ET.parse(Path(temporary)/str(i)/'fixed_board.bsg').getroot()
                    self.assertEqual(root.find('./Global/Position').attrib,fixed.find('./Global/Position').attrib)

    def evidence(self,directory,won=False,tick=400):
        s=t.spec('cogplate/cogplate_level1');rev=dict(id='x',machine_name='x',parts=2)
        outcome=dict(version=t.MONITOR_VERSION,token='x',machine='x',scene_signature=s['scene_signature'],complete=True,duration_ticks=400,expected_parts=2,fixed_delta=.01,won=won,ticks=tick,control_log='BF_CONTROL x PLAY',reason='native_scene_win' if won else 'horizon')
        samples=[dict(kind='part',phase=phase,index=i,alive=True,tick=0 if phase=='initial' else tick,x=0,y=1,z=0,qx=0,qy=0,qz=0,qw=1,angular_speed=0) for phase in ('initial','terminal') for i in range(2)]
        samples += [dict(kind='part',phase='fixed',index=i,alive=True,tick=k,x=0,y=1,z=0,qx=0,qy=0,qz=0,qw=1,angular_speed=0) for k in range(4,tick+1,4) for i in range(2)]
        # Use a non-gearing identity for generic evidence checks; avoid asking
        # the intentionally small synthetic fixture for board-cog telemetry.
        s['base_program']=[]
        s['target_ids']=[]
        (directory/'outcome.json').write_text(json.dumps(outcome))
        (directory/'events.jsonl').write_text(json.dumps(dict(event='native_level_won',tick=tick)) if won else '')
        (directory/'samples.jsonl').write_text('\n'.join(json.dumps(v) for v in samples))
        return s,rev,outcome

    def test_native_early_win_and_complete_horizon_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);s,r,o=self.evidence(d,True,120);self.assertTrue(t.analyze(d,r,s)['success'])
            s,r,o=self.evidence(d,False,400);self.assertFalse(t.analyze(d,r,s)['success'])

    def test_missing_event_and_short_failure_are_infrastructure_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);s,r,o=self.evidence(d,True,120);(d/'events.jsonl').write_text('')
            with self.assertRaisesRegex(ValueError,'Win/event'):t.analyze(d,r,s)
            s,r,o=self.evidence(d,False,399)
            with self.assertRaisesRegex(ValueError,'horizon'):t.analyze(d,r,s)

    def test_missing_fixed_sample_is_not_a_task_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);s,r,o=self.evidence(d,False,400)
            samples=t.jsonl(d/'samples.jsonl');samples=[v for v in samples if not(v['phase']=='fixed' and v['tick']==40 and v['index']==1)]
            (d/'samples.jsonl').write_text('\n'.join(json.dumps(v) for v in samples))
            with self.assertRaisesRegex(ValueError,'fixed-step'):t.analyze(d,r,s)

    def test_duplicate_paid_submission_guard_and_response_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp);system=run/'system.txt';system.write_text('test system')
            job=dict(id='design',task='test');m=dict(api_provider='openai',settings={'test':{'system_prompt':str(system)}},max_tokens=100,requests=[])
            folder=run/'designs/design/requests/0';folder.mkdir(parents=True)
            suite.write(folder/'started.json',dict(design='design',revision=0,status='started'))
            with self.assertRaisesRegex(RuntimeError,'Unresolved paid request'):suite.inference(run,m,job,0,'prompt',[])
            response=dict(id='saved',choices=[dict(message=dict(content='response'))],usage=dict(cost=.01))
            suite.write(folder/'request.json',suite.openai_payload('test system','prompt',[],100));suite.write(folder/'response.json',response)
            self.assertEqual(suite.inference(run,m,job,0,'prompt',[]),response)
            self.assertEqual(len(m['requests']),1);self.assertEqual(m['requests'][0]['usage']['cost'],.01)

    def test_direct_openai_inference_keeps_image_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            system = run/'system.txt'
            system.write_text('test system')
            picture = run/'scene.png'
            picture.write_bytes(b'fixture image')
            images = [dict(phase='after', view='scene', path=str(picture), sha256=suite.c.sha(picture))]
            job = dict(id='design', task='test')
            manifest = dict(api_provider='openai', settings={'test': {'system_prompt': str(system)}}, max_tokens=100,
                            prices=suite.OPENAI_PRICES, requests=[])
            usage = dict(prompt_tokens=300, completion_tokens=10, prompt_tokens_details={'cached_tokens': 100})
            response = dict(id='saved', choices=[{'finish_reason': 'stop'}], usage=usage)
            with patch.object(suite, 'post_json', return_value=(200, json.dumps(response))) as post:
                self.assertEqual(suite.inference(run, manifest, job, 0, 'repair', images, key='offline'), response)
            endpoint, request, _key, _path = post.call_args.args
            self.assertEqual(endpoint, 'https://api.openai.com/v1/chat/completions')
            self.assertEqual(request['model'], 'gpt-6.1-sol')
            self.assertEqual(request['max_completion_tokens'], 100)
            self.assertNotIn('provider', request)
            self.assertNotIn('max_tokens', request)
            self.assertEqual(request['messages'][1]['content'][-1]['type'], 'image_url')
            self.assertEqual(str(suite.openai_usage_estimate(usage, suite.OPENAI_PRICES)), '0.0005100')

    def test_confirmed_quota_rejection_resumes_as_a_separate_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            prompt = run/'system.txt'
            prompt.write_text('test system')
            job = dict(id='design', task='test')
            manifest = dict(api_provider='openai', settings={'test': {'system_prompt': str(prompt)}}, max_tokens=100,
                            prices=suite.OPENAI_PRICES, requests=[])
            rejection = dict(error=dict(type='insufficient_quota', code='credit_balance_exhausted'))

            def reject(_endpoint, _payload, _key, directory, **_options):
                suite.write(directory/'response_http.json', dict(status=429, headers={'x-request-id': 'req_test'}))
                return 429, json.dumps(rejection)

            with patch.object(suite, 'post_json', side_effect=reject) as post:
                with self.assertRaisesRegex(RuntimeError, 'credit_balance_exhausted'):
                    suite.inference(run, manifest, job, 0, 'prompt', [], key='offline')
                post.assert_called_once()
            first = Path(manifest['requests'][0]['directory'])
            self.assertEqual(manifest['requests'][0]['status'], 'rejected')
            self.assertEqual(suite.read(first/'response.txt'), rejection)

            completion = dict(id='saved', choices=[{'finish_reason': 'stop'}])
            with patch.object(suite, 'post_json', return_value=(200, json.dumps(completion))) as post:
                self.assertEqual(suite.inference(run, manifest, job, 0, 'prompt', [], key='offline'), completion)
                self.assertEqual(suite.inference(run, manifest, job, 0, 'prompt', [], key='offline'), completion)
                post.assert_called_once()
            self.assertEqual([record['status'] for record in manifest['requests']], ['rejected', 'returned'])
            self.assertEqual(Path(manifest['requests'][1]['directory']).name, '0-attempt-2')
            self.assertEqual(suite.read(first/'response.txt'), rejection)

    def test_openai_check_is_a_model_lookup(self):
        response = Mock()
        response.json.return_value = {'id': 'gpt-6.1-sol'}
        with patch.object(suite.httpx, 'get', return_value=response) as get:
            suite.check_openai_access('offline-key')
        get.assert_called_once_with('https://api.openai.com/v1/models/gpt-6.1-sol',
                                    headers={'Authorization': 'Bearer offline-key'}, timeout=20,
                                    follow_redirects=False)

    def test_openrouter_resumes_after_a_confirmed_openai_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            system = run/'system.txt'
            system.write_text('test system')
            job = dict(id='design', task='test')
            directory = run/'designs'/'design'/'requests'/'0'
            directory.mkdir(parents=True)
            started = dict(design='design', revision=0, directory=str(directory), api_provider='openai')
            suite.write(directory/'started.json', started)
            suite.write(directory/'request.json', suite.openai_payload('test system', 'prompt', [], 100))
            suite.write(directory/'response_http.json', dict(status=429, headers={'x-request-id': 'req_test'}))
            suite.write(directory/'response.txt', dict(error=dict(type='insufficient_quota', code='credit_balance_exhausted')))
            manifest = dict(api_provider='openrouter', settings={'test': {'system_prompt': str(system)}},
                            max_tokens=100, prices=suite.OPENAI_PRICES, requests=[started.copy()])
            completion = dict(id='saved', choices=[{'finish_reason': 'stop'}])
            with patch.object(suite, 'openrouter_key_credit', return_value={'remaining_usd': 1}), \
                 patch.object(suite, 'post_json', return_value=(200, json.dumps(completion))) as post:
                self.assertEqual(suite.inference(run, manifest, job, 0, 'prompt', [], key='offline'), completion)
            endpoint, body, _key, path = post.call_args.args
            self.assertEqual(endpoint, 'https://openrouter.ai/api/v1/chat/completions')
            self.assertEqual(body, suite.c.payload('test system', 'prompt', [], 100))
            self.assertEqual(path.name, '0-attempt-2')
            self.assertEqual([r['status'] for r in manifest['requests']], ['rejected', 'returned'])
            self.assertEqual(suite.read(directory/'started.json'), started)

    def test_openrouter_preflight_uses_the_router_key_and_model_catalogue(self):
        with patch.object(suite, 'get_openrouter_api_key', return_value='sk-or-offline'), \
             patch.object(suite, 'openrouter_key_credit', return_value={'remaining_usd': 1}) as credit, \
             patch.object(suite.pilot, 'load_prices', return_value={'input': '0.000002'}) as prices:
            self.assertEqual(suite.check_api_access('openrouter'), ('sk-or-offline', {'input': '0.000002'}))
        credit.assert_called_once_with('sk-or-offline')
        prices.assert_called_once_with()

    def test_suite_early_stop_and_three_repair_cap(self):
        class FakeGame:
            def __init__(self,*args):pass
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def stop_check(self):pass
            def evaluate(self,revision,s):
                revision.update(status='evaluated',analysis=dict(success=revision['index']>=success_round))
        with tempfile.TemporaryDirectory() as tmp:
            for success_round,expected_calls in ((0,1),(1,2),(99,4)):
                run=Path(tmp)/str(success_round);run.mkdir()
                s=t.spec('lift/lift_level1');s['ground_offset']=0
                job=dict(id='test',task=s['id'],status='pending',revisions=[])
                m=dict(api_provider='openai',smokes=[dict(passed=True)]*5,positive_probe=True,settings={s['id']:s},jobs=[job],requests=[])
                response=dict(choices=[dict(finish_reason='stop',message=dict(content='[{"id":"0","order_id":0,"parent":-1,"bp_id":-1},{"id":"1","order_id":1,"parent":0,"bp_id":0}]'))])
                with patch.object(suite,'Game',FakeGame),patch.object(suite,'get_openai_api_key',return_value='offline-key'),patch.object(suite,'check_openai_access'),patch.object(suite,'inference',return_value=response) as api,patch.object(suite,'report'):
                    suite.run_campaign(run,m)
                self.assertEqual(api.call_count,expected_calls)
                self.assertEqual(job['repairs_used'],expected_calls-1)
                self.assertEqual(job['status'],'passed' if success_round<4 else 'round_limit')

    def test_pending_not_counted_as_completed_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs=[dict(id=k+str(i),task=k,status='pending',revisions=[]) for k in t.TASKS for i in range(5)]
            m=dict(status='planned',jobs=jobs,requests=[])
            summary=suite.report(Path(tmp),m)
            self.assertEqual(summary['finished'],0)
            self.assertTrue(all(v['success_percent'] is None for v in summary['settings']))

    def test_stop_physics_releases_freeze_and_checks_build_mode(self):
        game = suite.Game('.', {'game_root': '.'})
        game.ui = Mock()
        game.bridge = Mock()
        game.bridge.command.side_effect = [{'simulating': True}, {'simulating': False}]
        game.stop_physics()
        self.assertEqual(game.bridge.command.call_args_list, [call('release'), call('ping')])
        game.ui.click.assert_called_once_with('POS_START_SIMU')

    def test_smoke_resumes_with_a_serialized_positive_probe(self):
        settings = {key: t.spec(key) for key in t.TASKS}
        manifest = {'settings': settings, 'smokes': [{'task': key, 'passed': True} for key in t.TASKS]}

        def record_win(revision, _spec, *, already_loaded):
            self.assertTrue(already_loaded)
            revision['analysis'] = {'success': True}

        with tempfile.TemporaryDirectory() as temporary:
            run = Path(temporary)
            (run/'smoke').mkdir()
            with patch.object(suite, 'Game') as game_type:
                game = game_type.return_value.__enter__.return_value
                game.evaluate.side_effect = record_win
                suite.smoke(run, manifest)

            self.assertEqual(game.level.call_count, 1)
            self.assertEqual(game.evaluate.call_count, 1)
            spec = game.level.call_args.args[0]
            self.assertEqual(spec['id'], 'probe/native_win')
            probe = ET.parse(spec['source_level'])
            goal = probe.find("./Objects/Object[@Prefab='9003']")
            self.assertEqual(goal.find('Position').attrib, {'x': '0', 'y': '0', 'z': '-1'})
            self.assertEqual(goal.find('Scale').attrib, {'x': '0.5', 'y': '0.2', 'z': '0.5'})
            self.assertEqual(goal.find("./Data/StringArray[@key='lel-logic0-targets']/String").text,
                             '2942|AnyBlock|0')
            fixture = ET.parse(manifest['positive_probe']['prepared_bsg'])
            self.assertEqual(float(fixture.find('./Global/Position').get('y')), 3.)
            self.assertEqual(manifest['status'], 'smoke_passed')
            self.assertTrue(manifest['positive_probe']['analysis']['success'])

    def test_stop_physics_leaves_stopped_game_in_build_mode(self):
        game = suite.Game('.', {'game_root': '.'})
        game.ui = Mock()
        game.bridge = Mock()
        game.bridge.command.return_value = {'simulating': False}
        game.stop_physics()
        game.bridge.command.assert_called_once_with('release')
        game.ui.click.assert_not_called()

    def test_cleanup_preserves_original_error(self):
        game = suite.Game('.', {'game_root': '.'})
        failure = ValueError('missing Lua marker')
        with patch.object(game, 'stop_physics', side_effect=RuntimeError('Stop failed')):
            game.__exit__(ValueError, failure, None)
        self.assertEqual(failure.__notes__, ['Besiege cleanup also failed: Stop failed'])

if __name__=='__main__':unittest.main()
