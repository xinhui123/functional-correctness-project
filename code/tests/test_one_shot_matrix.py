from contextlib import chdir,redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import buildarena_one_shot_matrix as module


def tiny():
    return dict(name='offline fixture',summary='Synthetic geometry fixture, not a task solution.',expected_parts=3,
                operations=[dict(op='start',params={}),
                 dict(op='attach_block_to',params=dict(base_block=1,face='north',new_block='Small Wooden Block')),
                 dict(op='attach_block_to',params=dict(base_block=2,face='north',new_block='Small Wooden Block')),
                 dict(op='get_machine_summary',params={})])


def modular():
    engine=tiny();engine['name']='engine'
    chassis=tiny();chassis['name']='chassis'
    return dict(name='assembly fixture',summary='Two separated components joined by one brace.',expected_parts=7,
                components=[engine,chassis],assembly_operations=[
                    dict(op='add_machine',params=dict(machine_id='engine',init_shift=[0,0,0],init_rotation=[0,0,0])),
                    dict(op='add_machine',params=dict(machine_id='chassis',init_shift=[3,0,0],init_rotation=[0,0,0])),
                    dict(op='connect_blocks',params=dict(block_a='A_1',face_a='east',block_b='B_1',face_b='west',connector='Brace')),
                    dict(op='get_machine_summary',params={})])


def transport():
    design=tiny()
    design['operations'][1]['params']['new_block']='Powered Wheel'
    design['operations'][1]['params']['face']='east'
    design['operations'][2]['params']['base_block']=1
    design['operations'][2]['params']['face']='west'
    design['operations'][2]['params']['new_block']='Powered Wheel'
    design.update(control_config=[dict(block_id=2,action='spinning_forward',key='Alpha1'),
                                  dict(block_id=3,action='spinning_backward',key='Alpha1')],
                  control_sequence=[dict(time=2,key='Alpha1',hold_for=20,motion_action='fixture')])
    return design


def catalog():
    return [dict(id=model,pricing=dict(prompt='0.000002',completion='0.00001'),context_length=400000,
                 top_provider=dict(max_completion_tokens=128000)) for model in module.MODELS]


class MatrixTests(unittest.TestCase):
    def test_all_nine_prompts_contain_exact_task_adapted_roles_and_special_contracts(self):
        import yaml
        source=yaml.safe_load((module.BASE/'prompt.yaml').read_text(encoding='utf-8'))
        with chdir(module.BASE):
            for category in module.CATEGORIES:
                for level in module.LEVELS:
                    text,roles,task=module.task_prompt(category,level)
                    self.assertIn(task,text)
                    self.assertNotIn('{available_blks}',text)
                    self.assertEqual(set(roles),set(module.single.ROLES)|({'controller'} if category=='transport' else set()))
                    self.assertIn(module.prompts.VERSION,text)
                    self.assertNotIn('TERMINATE',text)
                    if category=='lift' and level=='hard':self.assertIn('Do not call start on assembly',text)
        self.assertIn('system_message',source['controller'])

    def test_modular_lift_rejects_flattening_and_missing_cross_brace(self):
        module.parse_response(json.dumps(modular()),'lift','hard')
        with self.assertRaises(ValueError):module.parse_response(json.dumps(tiny()),'lift','hard')
        bad=modular();bad['assembly_operations'].pop(2)
        with self.assertRaises(ValueError):module.parse_response(json.dumps(bad),'lift','hard')
        bad=transport();bad['control_sequence'][0]['hold_for']=31
        with self.assertRaises(ValueError):module.parse_response(json.dumps(bad),'transport','soft')

    def test_original_assembly_export_and_replay_preserve_both_components(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()):
            root=Path(folder);out=root/'design';out.mkdir()
            result=module.execute_assembly(modular(),root/'project','assembly',out)
            self.assertEqual(result['status'],'ready_for_simulation',result.get('error'))
            self.assertEqual(result['parts'],7)
            from spatial.build import Assembly
            rebuilt=Assembly(name='replay',save_dir=str(root),db_path=str(root/'project/task_database.db'))
            rebuilt.from_file(result['machine_json'])
            self.assertEqual(len(rebuilt.machines),2)
            self.assertEqual(rebuilt.num_blocks,7)

    def test_transport_control_survives_as_separate_simulator_input(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()):
            root=Path(folder);out=root/'design';out.mkdir()
            job=dict(category='transport',level='soft',machine_project=str(root/'project'),machine_id='car')
            result=module.execute_design(transport(),job,out)
            self.assertEqual(result['status'],'ready_for_simulation',result.get('error'))
            self.assertTrue(result['control_validated'])
            controls=module.load(result['control_path'])
            self.assertEqual(controls['control_sequence'][0]['key'],'Alpha1')
            from simulation import simulation_transport
            saved=root/'saved';saved.mkdir()
            with patch.object(simulation_transport,'SavedMachines',str(saved)),patch.object(simulation_transport,'run_simulation_sequence',return_value=None) as simulate:
                simulation_transport.main(result['machine_json'],level='soft',control_path=result['control_path'])
                self.assertEqual(simulate.call_args.kwargs['duration'],30)
                self.assertTrue((saved/'car_sim_1.bsg').is_file())

    def test_unknown_previous_requests_cannot_be_paid_again(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()),patch.object(module,'ROOT',Path(folder)):
            run,manifest=module.plan(samples=1,catalog=catalog())
            manifest['jobs'][0]['status']='requesting'
            module.save_manifest(run,manifest)
            with self.assertRaisesRegex(ValueError,'Unresolved previous requests'):
                module.run_batch(run)

    def test_matrix_plan_has_90_distinct_jobs_and_sends_no_model_requests(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()),patch.object(module,'ROOT',Path(folder)):
            run,manifest=module.plan(catalog=catalog())
            self.assertEqual(len(manifest['jobs']),90)
            self.assertEqual(len({j['id'] for j in manifest['jobs']}),90)
            self.assertEqual(len(manifest['tasks']),9)
            self.assertEqual(manifest['attempted_requests'],0)
            self.assertFalse((run/'console.log').exists())
            self.assertEqual({j['model'] for j in manifest['jobs']},set(module.MODELS))

    def test_mocked_full_matrix_one_post_per_design_resume_and_no_key_saved(self):
        import httpx
        sys.path.insert(0,str(ROOT))
        calls=[]
        def handler(request):
            body=json.loads(request.content);calls.append(body)
            self.assertIn(module.prompts.VERSION,body['messages'][0]['content'])
            task,level=re.search(r'SETTING: (\w+)/(\w+)',body['messages'][0]['content']).groups()
            design=transport() if task=='transport' else modular() if task=='lift' and level=='hard' else tiny()
            return httpx.Response(200,json=dict(id='fixture',model=body['model'],usage=dict(prompt_tokens=10,completion_tokens=20,cost=.001),
              choices=[dict(finish_reason='stop',message=dict(content=json.dumps(design)))]))
        real_client=httpx.Client
        def client_factory(**kwargs):return real_client(transport=httpx.MockTransport(handler),**kwargs)
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()),patch.object(module,'ROOT',Path(folder)):
            run,manifest=module.plan(samples=1,catalog=catalog())
            with patch('httpx.Client',side_effect=client_factory),patch('local_config.get_openai_api_key',return_value='offline-secret-fixture'):
                module.run_batch(run)
                self.assertEqual(len(calls),18)
                import report_one_shot_matrix
                rows=report_one_shot_matrix.report(run)
                self.assertEqual(len(rows),18)
                self.assertTrue(all(row['exported']==1 and row['physical_success_rate'] is None for row in rows))
                conditions=list((run/'conditions').glob('*/manifest.json'))
                self.assertEqual(len(conditions),18)
                self.assertTrue(all(module.load(p)['status']=='generation_finished' for p in conditions))
                self.assertEqual(len(calls),18)
                finished=module.load(run/'manifest.json')
                self.assertEqual(finished['counts'].get('ready_for_simulation'),18,[(j['id'],j.get('error')) for j in finished['jobs'] if j['status']!='ready_for_simulation'])
                module.run_batch(run)
                self.assertEqual(len(calls),18)
            for path in run.rglob('*.json'):
                self.assertNotIn('offline-secret-fixture',path.read_text(encoding='utf-8'))


if __name__=='__main__':unittest.main()
