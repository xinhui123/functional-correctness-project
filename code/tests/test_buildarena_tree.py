"""Check tree campaigns through the original builder without live inference."""
from contextlib import redirect_stdout
from decimal import Decimal
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'code/scripts'))
import buildarena_adaptive as adaptive
import buildarena_adaptive_batch as batch
import buildarena_gpt_matrix as campaign
import buildarena_tree as tree
import experiment_api
import strategy_workflow


def fixture(task, level='hard'):
    beam = [{'id':1}, {'id':2,'block':'Small Wooden Block','parent':1,'face':'north'}]
    design = dict(name='fixture', summary='Offline construction fixture', checks=[])
    if (task, level) == ('lift', 'hard'):
        design.update(components=dict(engine=beam,chassis=beam),
                      placements=dict(engine=dict(position=[0,0,0],rotation=[0,0,0]),
                                      chassis=dict(position=[3,0,0],rotation=[0,0,0])),
                      joins=[dict(engine_block=1,engine_face='east',chassis_block=1,chassis_face='west',connector='Brace')])
    elif task == 'transport':
        design.update(nodes=[{'id':1}] + [dict(id=i,block='Powered Wheel',parent=1,face=face)
                                        for i,face in ((2,'east'),(3,'west'))],
                      control_config=[dict(block_id=2,action='spinning_forward',key='Alpha1'),
                                      dict(block_id=3,action='spinning_backward',key='Alpha1')],
                      control_sequence=[dict(time=2,key='Alpha1',hold_for=20,motion_action='fixture')])
    else:
        design.update(nodes=beam)
    return design


class TreeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=ROOT/'outputs')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_gpt5_tree_campaign_compiles_and_prepares_all_nine_settings(self):
        with patch.object(campaign,'STORE',self.root/'campaigns'), redirect_stdout(io.StringIO()):
            run, manifest = campaign.plan(model='openai/gpt-5', all_levels_tree=True)
            campaign.verify(run, manifest)
        estimate = campaign.estimate(manifest)
        self.assertEqual((estimate['new_designs'],estimate['max_new_model_calls'],estimate['max_jev_calls']),(45,180,0))
        self.assertEqual([(g['category'], g['level']) for g in manifest['groups']], list(campaign.SETTINGS))
        self.assertTrue((run.parent/'latest_gpt5_all_tree.json').is_file())
        for group in manifest['groups']:
            task, level = group['category'], group['level']
            target = Path(group['run'])
            planned = adaptive.read(target/'batch.json')
            prompt = (target/'combined_prompt.txt').read_text(encoding='utf-8')
            self.assertIn(planned['task'], prompt)
            self.assertEqual((planned['model'], planned['representation']), ('openai/gpt-5', tree.VERSION))
            self.assertNotIn('ordered operation arrays', prompt)
            self.assertNotIn('ORIGINAL MACHINE API', prompt)
            self.assertEqual('Return `components`' in prompt, (task, level) == ('lift', 'hard'))
            raw = fixture(task, level)
            compiled = tree.parse_response(json.dumps(raw), task, level)
            self.assertEqual(compiled['construction_tree'], raw)
            case = self.root/f'{task}_{level}'
            case.mkdir()
            protocol = dict(category=task,level=level,model='openai/gpt-5',machine_project=str(case/'project'),
                            tracking_seed=1,revisions=[])
            with patch.object(adaptive,'save'), redirect_stdout(io.StringIO()):
                revision = adaptive.build_revision(case, protocol, 0, compiled)
            self.assertEqual(revision['status'], 'prepared', revision.get('error'))
            self.assertEqual(revision['parts'], compiled['expected_parts'])
            self.assertTrue(Path(revision['prepared_bsg']).is_file())
            self.assertEqual(adaptive.read(Path(revision['directory'])/'construction_tree.json'), raw)
            if task == 'transport':
                self.assertTrue(revision['control_validated'])
                self.assertEqual('Ballast' in revision['tracked_ids'], level != 'soft')

    def test_transport_level2_plan_compiles_and_prepares_medium_cargo(self):
        with patch.object(campaign, 'STORE', self.root/'campaigns'), redirect_stdout(io.StringIO()):
            run, manifest = campaign.plan(transport_level2=True)
            campaign.verify(run, manifest)
        self.assertEqual([(g['category'], g['level']) for g in manifest['groups']], [('transport', 'medium')])
        estimate = campaign.estimate(manifest)
        self.assertEqual((estimate['new_designs'], estimate['max_new_model_calls'], estimate['max_jev_calls']), (5, 20, 0))
        target = Path(manifest['groups'][0]['run'])
        prompt = (target/'combined_prompt.txt').read_text(encoding='utf-8')
        self.assertIn('2.5x2.5x1.5 cargo', prompt)
        self.assertNotIn('4x8x1.5 cargo', prompt)
        self.assertEqual(adaptive.read(target/'batch.json')['representation'], tree.VERSION)
        raw = fixture('transport')
        compiled = tree.parse_response(json.dumps(raw), 'transport', 'medium')
        case = self.root/'fixture'
        protocol = dict(category='transport', level='medium', machine_project=str(case/'project'),
                        tracking_seed=1, revisions=[])
        with patch.object(adaptive, 'save'), redirect_stdout(io.StringIO()):
            revision = adaptive.build_revision(case, protocol, 0, compiled)
        self.assertEqual(revision['status'], 'prepared', revision.get('error'))
        self.assertEqual(revision['environment'], 'barren_expanse')
        self.assertTrue(revision['control_validated'])
        self.assertIn('Ballast', revision['tracked_ids'])
        self.assertTrue(Path(revision['prepared_bsg']).is_file())

    def test_repair_receives_tree_and_keeps_image_attachment(self):
        path = self.root/'combined_prompt.txt'; path.write_text('Fixture tree request')
        raw = fixture('support')
        design_path = self.root/'design.json'
        adaptive.write(design_path, tree.parse_response(json.dumps(raw),'support','hard'))
        image = dict(revision=0,phase='after',view='front',source_time=2)
        manifest = dict(representation=tree.VERSION,decision_policy='gpt_only',max_sol_images=16,max_tokens=32768)
        with patch('strategy_evidence.image_part',return_value={'type':'image_url','image_url':{'url':'fixture'}}) as image_part:
            payload, selected = strategy_workflow.repair_payload(self.root,manifest,{'evidence_bundle':'FULL_CONTEXT'},
                {},{'FULL_CONTEXT':[image]},{'index':0,'design_path':str(design_path)})
        body = payload['messages'][0]['content']
        self.assertIn(json.dumps(raw),body[0]['text'])
        self.assertNotIn('"operations"',body[0]['text'])
        self.assertEqual(selected,[image])
        image_part.assert_called_once_with(image)
        raw.update(repair_notes=dict(diagnosis='fixture',evidence_basis=[],changed_components=[],
                                     expected_observable_effect=[],uncertainties=[]),
                   repair_contract=[dict(scope='machine',block_id=1,kind='position',target=[0,0,0])])
        response = {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(raw)}}]}
        self.assertEqual(adaptive.parse_repair(response,'support','hard',tree.VERSION)['construction_tree'],raw)

    def test_rejects_operation_substitution_and_forward_parent(self):
        raw = fixture('support')
        raw['operations'] = []
        with self.assertRaises(ValueError):
            tree.parse_response(json.dumps(raw),'support','hard')
        del raw['operations']
        raw['nodes'][1]['parent'] = 2
        with self.assertRaisesRegex(ValueError,'earlier'):
            tree.parse_response(json.dumps(raw),'support','hard')

    def test_direct_repair_records_usage_and_blocks_jev(self):
        manifest = dict(api_provider='openai',model=adaptive.MODEL,decision_policy='gpt_only',max_rounds=3,
                        max_tokens=1024,max_jev_requests=0,requests=[],prices={adaptive.MODEL:experiment_api.openai_prices(adaptive.MODEL)})
        payload = dict(model=adaptive.MODEL,messages=[{'role':'user','content':[{'type':'text','text':'fixture'}]}],
                       provider={'require_parameters':True},max_tokens=1024)
        response = dict(id='fixture',model='gpt-6.1-sol',usage=dict(prompt_tokens=1000,completion_tokens=100))
        with patch.object(adaptive,'save'), patch('bounded_openrouter.post_json',return_value=(200,json.dumps(response))) as send:
            adaptive.request(self.root,manifest,'repair','unused',payload,'openai-fixture')
            with self.assertRaisesRegex(ValueError,'Jev is disabled'):
                adaptive.request(self.root,manifest,'decision',experiment_api.DECISIONS,
                                 {'model':adaptive.DECIDER},'router-fixture')
        endpoint, body, key = send.call_args.args[:3]
        self.assertEqual((endpoint,body['model'],key),(experiment_api.OPENAI+'/chat/completions','gpt-6.1-sol','openai-fixture'))
        self.assertNotIn('provider',body)
        self.assertEqual(body['max_completion_tokens'],1024)
        self.assertEqual(Decimal(manifest['requests'][0]['estimated_cost_usd']),Decimal('0.003'))
