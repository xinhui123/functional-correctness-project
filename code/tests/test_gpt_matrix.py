"""Campaign scheduling/provenance and all-task preparation, with no API/game."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'code/scripts'))
import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_gpt_matrix as campaign
from test_one_shot_matrix import tiny, modular, transport


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT/'outputs')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.addCleanup(patch.stopall)
        patch.object(campaign, 'STORE', self.root/'campaigns').start()
        patch.object(campaign, 'print_estimate').start()
        patch.object(batch, 'print_estimate').start()
        patch.object(a, 'STORE', self.root/'observer').start()

    def historical(self):
        run, m = batch.plan(category='lift', level='hard', decision_policy='gpt_only',
                            output_store=self.root/'historical', update_latest=False)
        for job in m['jobs']:
            child = Path(job['run'])
            a.write(child/'seed_design.json', {'fixture':True})
            a.write(child/'design.json', {'fixture':True})
            (child/'data.csv').write_text('synthetic csv fixture')
            passed = job['design'] < 5
            rev = dict(index=0, status='evaluated', parts=10, design_path=str(child/'design.json'),
                       analysis={'pass':passed, 'max_height':100 if passed else 2},
                       capture_dir=str(child), csv_path=str(child/'data.csv'))
            (child/'raw_telemetry.txt').write_text('synthetic telemetry fixture')
            rev.update(raw_sha256=a.digest(child/'raw_telemetry.txt'), csv_sha256=a.digest(child/'data.csv'))
            cm = dict(status='passed' if passed else 'round_limit', decision_policy='gpt_only', model=a.MODEL,
                      revisions=[rev], reviews_used=1, requests=[], seed_design_sha256=a.digest(child/'seed_design.json'))
            a.write(child/'manifest.json', cm); job['status']=cm['status']
        m['status']='finished'; batch.save(run,m)
        return run

    def plan(self, **kwargs):
        with redirect_stdout(io.StringIO()): return campaign.plan(**kwargs)

    def test_both_campaigns_exact_85_new_designs_zero_jev_and_historical_row(self):
        historical=self.historical()
        sol, sm=self.plan(reuse_completed_lift=True, completed_lift=historical)
        g5, gm=self.plan(model='openai/gpt-5')
        campaign.verify(sol,sm); campaign.verify(g5,gm)
        self.assertEqual((campaign.estimate(sm)['new_designs'],campaign.estimate(gm)['new_designs']),(40,45))
        self.assertEqual((campaign.estimate(sm)['max_new_model_calls'],campaign.estimate(gm)['max_new_model_calls']),(160,180))
        self.assertEqual(len([g for m in (sm,gm) for g in m['groups'] if g['mode']=='fresh']),17)
        for manifest in (sm,gm):
            for group in manifest['groups']:
                if group['mode']!='fresh':continue
                b=a.read(Path(group['run'])/'batch.json')
                self.assertEqual((b['samples'],b['max_rounds'],b['max_jev_requests'],b['max_sol_images']),(5,3,0,16))
                self.assertEqual((b['decision_policy'],b['jev_model'],b['model']),('gpt_only',None,manifest['model']))
                self.assertNotIn(a.DECIDER,b['prices'])
                self.assertFalse(b['allow_abandon']);self.assertFalse(b['cross_design_memory'])
                self.assertFalse(any((Path(j['run'])/'manifest.json').exists() for j in b['jobs']))
        result=campaign.summary(sm)
        self.assertEqual((result['new_completed'],result['historical_completed']),(0,5))
        self.assertEqual(result['settings'][2]['success_percent'],80)
        self.assertTrue(all(r['success_percent'] is None for r in result['settings'] if r['origin']=='fresh'))
        # Only model-specific campaign pointers, never clobber ordinary batch pointers.
        self.assertEqual(a.read(campaign.STORE/'latest_sol.json')['run'],str(sol))
        self.assertEqual(a.read(campaign.STORE/'latest_gpt5.json')['run'],str(g5))

    def test_reuse_is_validated_and_stop_never_touches_historical_source(self):
        source=self.historical()
        with self.assertRaisesRegex(ValueError,'match the Sol'):
            self.plan(model='openai/gpt-5',reuse_completed_lift=True,completed_lift=source)
        run,m=self.plan(reuse_completed_lift=True,completed_lift=source)
        before=a.digest(source/'batch.json')
        with redirect_stdout(io.StringIO()):campaign.stop(run)
        self.assertEqual(a.digest(source/'batch.json'),before)
        self.assertFalse((source/'STOP').exists())
        for g in m['groups']:
            if g['mode']=='fresh':self.assertTrue((Path(g['run'])/'STOP').exists())
        job=a.read(source/'batch.json')['jobs'][0]
        (Path(job['run'])/'data.csv').write_text('changed')
        with self.assertRaisesRegex(ValueError,'Historical evidence changed'):campaign.verify(run,m)

    def test_resume_skips_complete_setting_and_stops_on_error_before_next_setting(self):
        run,m=self.plan(model='openai/gpt-5')
        first=Path(m['groups'][0]['run']); bm=a.read(first/'batch.json')
        for j in bm['jobs']:j['status']='generation_failed'
        batch.save(first,bm)
        with (patch.object(batch,'check_observer') as check,
              patch.object(a.generation,'api_catalog',side_effect=ValueError('offline')),
              patch.object(batch,'run_batch',side_effect=RuntimeError('infra fixture')) as runner,
              redirect_stdout(io.StringIO())):
            with self.assertRaisesRegex(RuntimeError,'infra fixture'):campaign.run_campaign(run,True)
        check.assert_called_once();runner.assert_called_once_with(Path(m['groups'][1]['run']),game_ready=True)
        self.assertEqual(a.read(run/'campaign.json')['status'],'stopped_or_error')
        self.assertEqual(campaign.summary(a.read(run/'campaign.json'))['new_completed'],5)

    def test_complete_campaign_does_not_contact_game_or_api_and_status_is_read_only(self):
        run,m=self.plan()
        for g in m['groups']:
            p=Path(g['run']); bm=a.read(p/'batch.json')
            for j in bm['jobs']:j['status']='generation_failed'
            batch.save(p,bm)
        files={p:a.digest(p) for p in run.rglob('*.json')}
        campaign.summary(m)
        self.assertEqual(files,{p:a.digest(p) for p in run.rglob('*.json')})
        with patch.object(batch,'check_observer') as check,patch.object(batch,'run_batch') as runner,redirect_stdout(io.StringIO()):
            campaign.run_campaign(run,True)
        check.assert_not_called();runner.assert_not_called()

    def test_runs_each_setting_once_sequentially_and_finished_resume_is_idle(self):
        run,m=self.plan()
        order=[]
        def finish(path,game_ready):
            self.assertTrue(game_ready)
            bm=a.read(path/'batch.json');order.append((bm['category'],bm['level']))
            for j in bm['jobs']:j['status']='generation_failed'
            batch.save(path,bm)
        with (patch.object(batch,'check_observer'),
              patch.object(a.generation,'api_catalog',side_effect=ValueError('offline')),
              patch.object(batch,'run_batch',side_effect=finish) as runner,redirect_stdout(io.StringIO())):
            campaign.run_campaign(run,True)
            campaign.run_campaign(run,True)
        self.assertEqual(order,list(campaign.SETTINGS));self.assertEqual(runner.call_count,9)
        self.assertEqual(a.read(run/'campaign.json')['status'],'finished')

    def test_changed_child_model_blocks_before_game_and_metrics_keep_failures_in_denominator(self):
        run,m=self.plan()
        p=Path(m['groups'][0]['run']);bm=a.read(p/'batch.json');bm['model']='openai/gpt-5';a.write(p/'batch.json',bm)
        with patch.object(batch,'check_observer') as check:
            with self.assertRaisesRegex(ValueError,'matches|match'):campaign.run_campaign(run,True)
        check.assert_not_called()
        for job in bm['jobs']:job['status']='generation_failed'
        a.write(p/'batch.json',bm)
        row=campaign.group_summary(p)
        self.assertEqual((row['completed'],row['success_percent'],row['mean_final_parts'],row['mean_indicator'],row['final_physics_scored']),(5,0,0,0,0))


class TaskAdapterTests(unittest.TestCase):
    def test_original_compiler_and_adaptive_preparation_for_all_nine_settings_offline(self):
        # Real original construction, assembly, control and Lua preprocessing;
        # synthetic small fixtures test adapters, not benchmark performance.
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,redirect_stdout(io.StringIO()):
            root=Path(folder)
            with patch.object(batch,'print_estimate'),patch('httpx.Client') as network:
                for task,level in campaign.SETTINGS:
                    with self.subTest(task=task,level=level):
                        run,m=batch.plan(samples=1,category=task,level=level,decision_policy='gpt_only',
                                         output_store=root/'batches',update_latest=False)
                        job=m['jobs'][0];child=Path(job['run']);(child/'initial_generation').mkdir()
                        job['initial_request']=dict(model=a.MODEL,status='returned',usage={'cost':0})
                        design=modular() if (task,level)==('lift','hard') else transport() if task=='transport' else tiny()
                        body=dict(choices=[dict(finish_reason='stop',message={'content':json.dumps(design)})])
                        original=a.build_revision
                        def build(child,manifest,index,design):
                            manifest['machine_project']=str(root/'projects'/f'{task}_{level}')
                            return original(child,manifest,index,design)
                        with patch.object(a,'build_revision',side_effect=build):batch.initialize_child(run,m,job,body)
                        cm=a.read(child/'manifest.json');rev=cm['revisions'][0]
                        self.assertEqual(rev['status'],'prepared',rev.get('error'))
                        self.assertEqual(cm['max_jev_requests'],0);self.assertIsNone(cm['jev_model'])
                        self.assertEqual(rev['environment'],'support_'+level if task=='support' else 'barren_expanse')
                        self.assertTrue(Path(rev['prepared_bsg']).exists())
                        self.assertTrue(rev['tracked_ids'] or rev['mass_ids'])
                        lua=Path(rev['directory'],'instrumented.lua').read_text()
                        self.assertIn('MATRIX_END '+rev['machine_id'],lua)
                        self.assertEqual(rev['duration_seconds'],17 if task=='support' else 10 if task=='lift' and level=='soft' else 30)
                        if task=='support':self.assertIn('Ballast',rev['mass_ids'])
                        if task=='transport':self.assertTrue(Path(rev['control_path']).exists())
                network.assert_not_called()


if __name__=='__main__':unittest.main()
