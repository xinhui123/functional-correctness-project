from contextlib import chdir,redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
spec=importlib.util.spec_from_file_location('one_shot',ROOT/'code/scripts/buildarena_one_shot.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def tiny_design(bad=False):
    ops=[{'op':'start','params':{'init_shift':[0,0,0],'init_rotation':[0,0,0]}},
         {'op':'attach_block_to','params':{'base_block':999 if bad else 1,'face':'north','new_block':'Small Wooden Block'}},
         {'op':'attach_block_to','params':{'base_block':2,'face':'north','new_block':'Small Wooden Block'}},
         {'op':'get_machine_summary','params':{}}]
    return {'name':'synthetic three-block chain','summary':'Offline fixture, not a bridge candidate.','expected_parts':3,'checks':{},'operations':ops}


class OneShotTests(unittest.TestCase):
    def test_adapted_prompt_preserves_exact_task_and_original_provenance(self):
        with chdir(module.BASE):
            prompt,roles,task=module.make_prompt()
        self.assertEqual(set(roles),set(module.ROLES))
        self.assertIn(task,prompt)
        self.assertIn('20-unit-wide gap',task)
        self.assertNotIn('{available_blks}',prompt)
        self.assertIn(module.prompts.VERSION,prompt)
        self.assertIn("TERMINATE",roles["draft_reviewer"])
        self.assertNotIn("TERMINATE",prompt)
        self.assertIn('get_machine_summary',prompt)

    def test_no_arbitrary_python_and_only_complete_explicit_operations(self):
        module.parse_design(json.dumps(tiny_design()))
        bad=tiny_design();bad['operations'][1]['op']='__getattribute__'
        with self.assertRaises(ValueError):module.parse_design(json.dumps(bad))
        with self.assertRaises(ValueError):module.parse_design('import os\nos.system("bad")')

    def test_original_geometry_executes_aliases_and_reloads_export(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()):
            root=Path(folder);design_dir=root/'design_01';design_dir.mkdir()
            result=module.execute_program(tiny_design(),root/'project','fixture',design_dir)
            self.assertEqual(result['status'],'ready_for_simulation')
            self.assertEqual(result['parts'],3)
            self.assertAlmostEqual(result['center_spans_xyz'][1],2)
            Machine,_,_,_=module.upstream()
            replay=Machine(name='reload',save_dir=str(root),db_path=str(root/'reload/task_database.db'))
            replay.from_file(result['machine_json'])
            self.assertEqual(replay.num_blocks,3)
            self.assertTrue(Path(result['machine_bsg']).exists())

    def test_bad_operation_stops_without_exporting_a_completed_candidate(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()):
            root=Path(folder);d=root/'design_01';d.mkdir()
            result=module.execute_program(tiny_design(bad=True),root/'project','bad',d)
            self.assertEqual(result['status'],'construction_failed')
            self.assertEqual(result['operations_completed'],1)
            self.assertNotIn('machine_bsg',result)

    def test_original_geometry_rejects_reusing_occupied_attachment_face(self):
        design=tiny_design()
        design['operations'][2]['params']['base_block']=1
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()):
            root=Path(folder);d=root/'design_01';d.mkdir()
            result=module.execute_program(design,root/'project','occupied',d)
            self.assertEqual(result['status'],'construction_failed')
            self.assertEqual(result['operations_completed'],2)
            self.assertEqual(result['parts'],2)

    def test_estimate_only_has_no_key_load_or_inference(self):
        import httpx
        sys.path.insert(0,str(ROOT))
        calls=[]
        def handler(request):
            calls.append(request.method)
            return httpx.Response(200,json={'data':[{'id':module.MODEL,'pricing':{'prompt':'0.000002','completion':'0.00001'}}]})
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()):
            real_client=httpx.Client
            def client_factory(**kwargs):return real_client(transport=httpx.MockTransport(handler),**kwargs)
            with patch.object(module,'ROOT',Path(folder)),patch('httpx.Client',side_effect=client_factory), \
                    patch('local_config.get_openai_api_key',side_effect=AssertionError('Key must not be loaded')):
                self.assertEqual(module.main(['--samples','5','--estimate-only']),0)
            self.assertEqual(calls,[])

    def test_mocked_generation_exactly_one_post_per_design_and_saves_payloads(self):
        import httpx
        sys.path.insert(0,str(ROOT))
        calls=[]
        def handler(request):
            if request.method=='GET':
                return httpx.Response(200,json={'data':[{'id':'openai/gpt-5','pricing':{'prompt':'0.00000125','completion':'0.00001'},'context_length':400000}]})
            body=json.loads(request.content);calls.append(body)
            self.assertEqual(body['model'],'gpt-5')
            self.assertEqual(request.url.host,'api.openai.com')
            self.assertEqual(len(body['messages']),1)
            self.assertNotIn('tools',body)
            return httpx.Response(200,json={'id':'offline','model':'openai/gpt-5','choices':[{'finish_reason':'stop','message':{'content':json.dumps(tiny_design())}}], 'usage':{'cost':0.001}})
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,chdir(module.BASE),redirect_stdout(io.StringIO()):
            root=Path(folder);real_client=httpx.Client
            def client_factory(**kwargs): return real_client(transport=httpx.MockTransport(handler),**kwargs)
            real_execute=module.execute_program
            def fixture_execute(design,project,machine_id,directory):
                return real_execute(design,root/'fixture_project',machine_id,directory)
            with patch.object(module,'ROOT',root),patch('httpx.Client',side_effect=client_factory), \
                    patch('local_config.get_openai_api_key',return_value='offline-not-a-real-key'), \
                    patch.object(module,'execute_program',side_effect=fixture_execute):
                self.assertEqual(module.main(['--samples','2','--model','openai/gpt-5']),0)
            runs=list((root/'outputs/buildarena').glob('*'));self.assertEqual(len(runs),1)
            manifest=json.loads((runs[0]/'manifest.json').read_text())
            self.assertEqual(manifest['requests_attempted'],2)
            self.assertEqual(manifest['ready_for_simulation'],2)
            self.assertIn('support_hard_gpt-5-oneshot_',manifest['machine_project'])
            self.assertEqual(len(calls),2)
            saved=''.join(p.read_text() for p in runs[0].rglob('*.json'))
            self.assertNotIn('offline-not-a-real-key',saved)


if __name__=='__main__':unittest.main()
