"""Offline regression tests; no Windows input, network or paid inference."""
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'code/scripts'))
sys.path.insert(0, str(ROOT))
import buildarena_adaptive as adaptive
import adaptive_game
import local_config


def design():
    return dict(name='fixture', summary='Offline fixture.', expected_parts=1,
                operations=[dict(op='start', params={}),dict(op='get_machine_summary',params={})])


def decision(action='REPAIR_TEXT'):
    return dict(answers=dict(next_action=dict(choice=action,confidence=.8,
                 probabilities={a: .8 if a==action else .1 for a in adaptive.ACTIONS})))


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT/'outputs')
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name)
        (self.run/'design.json').write_text(json.dumps(design()))
        (self.run/'combined_prompt.txt').write_text('Original fixture task.')
        self.manifest = dict(status='planned',max_rounds=3,max_tokens=1024,reviews_used=0,reviews=[],requests=[],
             category='support',level='soft',task='Fixture task',seed_id='fixture', prices={
                adaptive.MODEL:dict(input='.000002',output='.00001',cache_write='.000002',source='fixture',checked='fixture'),
                adaptive.DECIDER:dict(input='.000000042',output='0',source='fixture',checked='fixture')},
             planned_text_bytes=100,revisions=[self.revision(0)])
        adaptive.write(self.run/'manifest.json',self.manifest)

    def revision(self, index):
        return dict(index=index,status='prepared',parts=1,design_path=str(self.run/'design.json'),directory=str(self.run))

    def exercise(self, action='REPAIR_TEXT', pass_at=None, malformed=False, physics_only=False):
        def scored(run, rev):
            rev.update(status='evaluated',analysis={'pass':rev['index']==pass_at,'ballast_max_weight_at_threshold':0},telemetry={})
        def built(run, manifest, index, program):
            rev=self.revision(index);manifest['revisions'].append(rev)
            return rev
        def requested(run, manifest, name, endpoint, payload, key):
            manifest['requests'].append(dict(name=name,model=payload['model'],status='returned'))
            return decision(action) if name.endswith('jev') else {'fixture':True}
        with patch.object(adaptive,'verify'),patch.object(adaptive,'print_estimate'), \
             patch.object(local_config,'get_openrouter_api_key',return_value='offline-placeholder'), \
             patch.object(adaptive_game,'AdaptiveGame') as game, \
             patch.object(adaptive,'score_revision',side_effect=scored), \
             patch.object(adaptive,'image_inventory',return_value=[]), \
             patch.object(adaptive,'jev_payload',return_value={'model':adaptive.DECIDER}), \
             patch.object(adaptive,'repair_payload',return_value=({'model':adaptive.MODEL},[])), \
             patch.object(adaptive,'request',side_effect=requested) as request, \
             patch.object(adaptive,'parse_repair',side_effect=ValueError('bad output') if malformed else None,return_value=design()), \
             patch.object(adaptive,'build_revision',side_effect=built):
            adaptive.run_workflow(self.run,game_ready=True,refresh_prices=False,physics_only=physics_only)
            if physics_only: local_config.get_openrouter_api_key.assert_not_called()
            return adaptive.read(self.run/'manifest.json'), request.call_count, game.return_value.__enter__.return_value.evaluate.call_count

    def test_three_reviews_hard_cap_and_final_repair_is_tested(self):
        result,calls,physics=self.exercise()
        self.assertEqual(result['status'],'round_limit')
        self.assertEqual(result['reviews_used'],3)
        self.assertEqual(calls,6)
        self.assertEqual(physics,4)
        self.assertEqual([r['index'] for r in result['revisions']],[0,1,2,3])

    def test_pass_stops_before_another_paid_review(self):
        result,calls,physics=self.exercise(pass_at=1)
        self.assertEqual(result['status'],'passed')
        self.assertEqual((calls,physics),(2,2))

    def test_initial_pass_uses_no_decider_or_repair(self):
        result,calls,physics=self.exercise(pass_at=0)
        self.assertEqual((result['status'],calls,physics),('passed',0,1))

    def test_abandon_preserves_failed_outcome(self):
        result,calls,physics=self.exercise(action='ABANDON')
        self.assertEqual((result['status'],calls,physics),('abandoned',1,1))
        self.assertFalse(result['revisions'][0]['analysis']['pass'])

    def test_physics_only_does_not_load_key_or_call_models(self):
        result,calls,physics=self.exercise(physics_only=True)
        self.assertEqual((result['status'],calls,physics),('physics_ready_for_review',0,1))

    def test_resume_durable_revision_closes_its_old_review(self):
        self.manifest.update(reviews_used=1,reviews=[dict(round=1,input_revision=0)])
        self.manifest['revisions'].append(self.revision(1))
        adaptive.write(self.run/'manifest.json',self.manifest)
        result,calls,physics=self.exercise(pass_at=1)
        self.assertEqual(calls,0)
        self.assertEqual(result['status'],'passed')
        self.assertTrue(result['reviews'][0]['completed'])

    def test_malformed_repairs_consume_rounds_without_repeat_physics(self):
        result,calls,physics=self.exercise(malformed=True)
        self.assertEqual((result['status'],calls,physics),('round_limit',6,1))
        self.assertTrue(all(r.get('repair_error') for r in result['reviews']))

    def test_resume_last_review_does_not_skip_its_pending_repair(self):
        self.manifest.update(reviews_used=3,reviews=[dict(round=3,input_revision=0)])
        adaptive.write(self.run/'manifest.json',self.manifest)
        result,calls,physics=self.exercise()
        self.assertEqual(calls,2)
        self.assertEqual(physics,2)
        self.assertEqual(result['revisions'][-1]['index'],3)

    def test_infrastructure_error_never_reaches_decider(self):
        self.manifest['revisions'][0]['status']='infrastructure_error'
        adaptive.write(self.run/'manifest.json',self.manifest)
        with patch.object(adaptive,'verify'),patch.object(adaptive,'request') as request:
            with self.assertRaisesRegex(RuntimeError,'interrupted'):
                adaptive.run_workflow(self.run,game_ready=True,refresh_prices=False)
            request.assert_not_called()

    def test_cold_process_scores_with_real_upstream_import_from_project_root(self):
        # A mocked scorer or a warm spatial.build import hid the cwd regression.
        machine=self.run/'lift_hard_fixture_20261113_0000/simulation/case'
        machine.mkdir(parents=True)
        (machine/'case_sim.bsg').write_text('<Machine/>')
        (machine/'case_sim.json').write_text('{}')
        (machine/'block_id_case_sim.json').write_text('[{"1":"Starting Block"}]')
        raw=self.run/'raw_telemetry.txt'
        raw.write_text('MATRIX_BEGIN case\n'+'\n'.join(
            f'{i*.04:.2f}, ID_1, 0, 1, 0' for i in range(1,76))+'\nMATRIX_END case')
        rev=dict(index=0,id='case',category='lift',directory=str(self.run),capture_dir=str(self.run),
                 duration_seconds=3,tracked_ids=['1'],boolean_ids=[],mass_ids=[],
                 csv_path=str(machine/'simulation_log_case_sim.csv'),simulation_dir=str(machine))
        adaptive.write(self.run/'fixture.json',rev)
        script=('import sys,json; from pathlib import Path; '
                'sys.path.insert(0,str(Path("code/scripts").resolve())); '
                'import buildarena_adaptive as a; '
                'assert "spatial.build" not in sys.modules; '
                'r=Path(sys.argv[1]); v=a.read(r/"fixture.json"); '
                'a.score_revision(r,v); '
                'assert Path.cwd()==a.ROOT; '
                'assert v["status"]=="evaluated" and not v["analysis"]["pass"]; '
                'print("cold-score-ok")')
        result=subprocess.run([sys.executable,'-X','utf8','-c',script,str(self.run)],
                              cwd=ROOT,capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('cold-score-ok',result.stdout)

    def test_offline_recovery_uses_evidence_without_models_or_game(self):
        self.manifest['revisions'][0].update(status='infrastructure_error',error='old scoring error')
        adaptive.write(self.run/'manifest.json',self.manifest)
        def score(run,rev):
            rev.update(status='evaluated',analysis={'pass':False},telemetry={},raw_sha256='raw',csv_sha256='csv')
        with patch.object(adaptive,'verify'),patch.object(adaptive,'score_revision',side_effect=score), \
             patch.object(adaptive,'image_inventory',return_value=[{'fixture':True}]), \
             patch.object(adaptive,'request') as request,patch.object(adaptive_game,'AdaptiveGame') as game:
            adaptive.analyze_saved(self.run)
        request.assert_not_called();game.assert_not_called()
        result=adaptive.read(self.run/'manifest.json')
        self.assertEqual(result['status'],'physics_ready_for_review')
        self.assertEqual(result['reviews_used'],0)
        self.assertEqual(result['revisions'][0]['recovered_errors'][0]['error'],'old scoring error')

    def test_offline_recovery_rejects_missing_views_before_scoring(self):
        self.manifest['revisions'][0]['status']='infrastructure_error'
        adaptive.write(self.run/'manifest.json',self.manifest)
        with patch.object(adaptive,'verify'),patch.object(adaptive,'image_inventory',side_effect=ValueError('Missing views')), \
             patch.object(adaptive,'score_revision') as score:
            with self.assertRaisesRegex(ValueError,'Missing views'):adaptive.analyze_saved(self.run)
        score.assert_not_called()
        self.assertEqual(adaptive.read(self.run/'manifest.json')['status'],'planned')

    def test_offline_recovery_keeps_completed_score_without_repeat(self):
        self.manifest['revisions'][0]['status']='evaluated'
        adaptive.write(self.run/'manifest.json',self.manifest)
        with patch.object(adaptive,'verify'),patch.object(adaptive,'score_revision') as score:
            adaptive.analyze_saved(self.run)
        score.assert_not_called()

    def test_decision_rejects_unknown_or_missing_options(self):
        with self.assertRaises(ValueError): adaptive.parse_action(decision('RUN_PYTHON'))
        bad=decision();bad['answers']['next_action']['probabilities'].pop('ABANDON')
        with self.assertRaises(ValueError): adaptive.parse_action(bad)

    def test_no_network_resend_after_uncertain_attempt(self):
        directory=self.run/'requests/review_01_jev';directory.mkdir(parents=True)
        adaptive.write(directory/'started.json',{'status':'attempted'})
        with patch('httpx.Client') as client:
            with self.assertRaisesRegex(RuntimeError,'Unresolved'):
                adaptive.request(self.run,self.manifest,'review_01_jev','fixture',{'model':adaptive.DECIDER},'offline-key')
            client.assert_not_called()

    def test_request_reuses_saved_response_without_network(self):
        directory=self.run/'requests/review_01_jev';directory.mkdir(parents=True)
        adaptive.write(directory/'response.json',decision())
        with patch('httpx.Client') as client:
            self.assertEqual(adaptive.request(self.run,self.manifest,'review_01_jev','fixture',{'model':adaptive.DECIDER},'offline-key'),decision())
            client.assert_not_called()

    def test_hard_request_cap_enforced_at_network_boundary(self):
        self.manifest['requests']=[dict(model=adaptive.DECIDER)]*3
        with patch('httpx.Client') as client:
            with self.assertRaisesRegex(ValueError,'request limit'):
                adaptive.request(self.run,self.manifest,'review_04_jev','fixture',{'model':adaptive.DECIDER},'offline-key')
            client.assert_not_called()

    def test_api_response_redacts_key_and_logs_reported_usage(self):
        body=decision();body.update(usage={'cost':.001},echo='offline-key')
        response=Mock(status_code=200,text=json.dumps(body))
        with patch('httpx.Client') as client:
            client.return_value.__enter__.return_value.post.return_value=response
            adaptive.request(self.run,self.manifest,'review_01_jev',adaptive.experiment_api.DECISIONS,{'model':adaptive.DECIDER},'offline-key')
            client.return_value.__enter__.return_value.post.assert_called_once()
        for p in (self.run/'requests/review_01_jev').iterdir():
            self.assertNotIn('offline-key',p.read_text())
        self.assertEqual(self.manifest['requests'][0]['usage']['cost'],.001)

    def test_stop_prevents_network(self):
        (self.run/'STOP').touch()
        with patch('httpx.Client') as client:
            with self.assertRaises(InterruptedError):
                adaptive.request(self.run,self.manifest,'review_01_jev','fixture',{'model':adaptive.DECIDER},'offline-key')
            client.assert_not_called()

    def test_visual_images_are_versioned_and_automatically_encoded(self):
        image=self.run/'before.png';image.write_bytes(b'\x89PNG\r\n\x1a\nfixture')
        item=dict(path=str(image),sha256=adaptive.digest(image),phase='before',view='front',revision=0)
        with patch.object(adaptive,'evidence',return_value={'last_valid_physics':{'images':[item]}}):
            payload,images=adaptive.repair_payload(self.run,self.manifest,True)
        parts=payload['messages'][0]['content']
        self.assertTrue(parts[2]['image_url']['url'].startswith('data:image/png;base64,'))
        self.assertIn('revision 0',parts[1]['text'])
        self.assertEqual(len(images),1)
        with patch.object(adaptive,'evidence',return_value={'last_valid_physics':{'images':[item]}}):
            payload,images=adaptive.repair_payload(self.run,self.manifest,False)
        self.assertFalse(any(p['type']=='image_url' for p in payload['messages'][0]['content']))

    def test_visual_request_without_images_stops_before_inference(self):
        with patch.object(adaptive,'evidence',return_value={}):
            with self.assertRaisesRegex(ValueError,'no valid'):
                adaptive.repair_payload(self.run,self.manifest,True)

    def test_image_inventory_rejects_stale_external_capture(self):
        path=self.run/'captures';path.mkdir()
        outside=self.run/'other.png';outside.write_bytes(b'\x89PNG\r\n\x1a\nfixture')
        (path/'before.json').write_text(json.dumps({'images':[dict(path=str(outside),view='front')]}))
        with self.assertRaisesRegex(ValueError,'Invalid image'):
            adaptive.image_inventory(dict(capture_dir=str(path),index=0))

    def test_bridge_rejects_unrelated_response(self):
        (self.run/'response.json').write_text(json.dumps(dict(id='other',status='complete')))
        self.assertIsNone(adaptive_game.ObserverBridge(self.run).response('expected'))

    def test_bridge_collect_copies_and_rewrites_only_current_token(self):
        token='fixture'
        bridge=self.run/'observer/bridge';bridge.mkdir(parents=True)
        source=bridge.parent/'captures'/token;source.mkdir(parents=True)
        image=source/'before_front.png';image.write_bytes(b'\x89PNG\r\n\x1a\nfixture')
        (source/'before.json').write_text(json.dumps({'images':[dict(path='captures/fixture/before_front.png',view='front')]}))
        target=self.run/'copy'
        root=adaptive_game.ObserverBridge(bridge).collect(token,target,'before')
        self.assertEqual(Path(root['images'][0]['path']),target/'before_front.png')
        self.assertEqual((target/'before_front.png').read_bytes(),image.read_bytes())


if __name__=='__main__': unittest.main()
