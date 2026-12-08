"""Real compiler roundtrip plus mocked API/game safety checks; no live requests."""
import copy
import csv
import importlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'code/scripts'))
sys.path.insert(0, str(ROOT))
import besiegefield_core as c
import besiegefield_pilot as p


def telemetry(identifier='fixture', duration=1, parts=2, disappear=False):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(['time', 'block', 'alive', 'x', 'y', 'z'])
    for tick in range(0, duration * 100 + 1, 4):
        for block in range(parts):
            alive = not (disappear and tick == duration * 100 and block == 0)
            writer.writerow([f'{tick/100:.2f}', block, int(alive), 0 if alive else '', 1 if alive else '', tick / 10 if alive else ''])
    return 'MATRIX_BEGIN ' + identifier + '\n' + stream.getvalue() + 'MATRIX_END ' + identifier


class PilotTests(unittest.TestCase):
    def setUp(self):
        parent = ROOT / 'outputs/besiegefield_setup/test_tmp'
        parent.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=parent)
        self.directory = Path(self.tmp.name)
        self.spec = c.task_spec('car/car_level1')

    def tearDown(self):
        self.tmp.cleanup()

    def test_original_compiler_exports_all_fixture_parts_and_embeds_lua(self):
        rev = c.compile_candidate(c.fixture(), self.spec, self.directory, 'fixture', 0)
        tree = ET.parse(rev['prepared_bsg'])
        self.assertEqual(len(tree.findall('./Blocks/Block')), 7)
        self.assertEqual(tree.getroot().get('name'), 'fixture')
        self.assertEqual(tree.find('./Data/Boolean[@key="lua"]').text, 'True')
        lua = tree.find('./Data/StringArray[@key="lua_data"]').text
        self.assertIn('tick >= 500', lua)
        self.assertIn('MATRIX_BEGIN fixture', lua)
        self.assertIn('sample(0, 0)', lua)
        self.assertNotIn('DURATION_TICKS', lua)
        self.assertNotIn('TEST_ID', lua)
        self.assertEqual(len(tree.findall('./Blocks/Block/Data/String[@key="bmt-lua_ref_key"]')), 7)
        wheels = [b for b in tree.findall('./Blocks/Block') if b.get('id') == '2']
        self.assertEqual(len(wheels), 4)
        self.assertTrue(all(b.find('./Data/Boolean[@key="bmt-automatic"]').text == 'True' for b in wheels))

    def test_truthy_upstream_reject_and_part_constraints_are_not_accepted(self):
        _, compiler, _ = c.upstream()
        with patch.object(compiler, 'valid_check', return_value=('Reject', 'bad')):
            with self.assertRaises(ValueError):
                c.validate_program(c.fixture(), self.spec)
        q = c.fixture(); q[1]['id'] = '999'
        with self.assertRaises(ValueError): c.validate_program(q, self.spec)
        q = c.fixture(); q[1]['parent'] = 2
        with self.assertRaises(ValueError): c.validate_program(q, self.spec)
        q = c.fixture(); q[0]['GlobalPosition'] = [99, 99, 99]
        with self.assertRaises(ValueError): c.validate_program(q, self.spec)

    def test_car_metric_uses_final_3d_displacement_and_root_survival(self):
        a, csv_text = c.analyze_raw(telemetry(), 'fixture', 1, 2)
        self.assertEqual(a['score'], 10.)
        self.assertEqual(a['signed_forward_distance'], 10.)
        self.assertEqual(a['samples'], 52)
        self.assertTrue(a['starting_block_survived'])
        b, _ = c.analyze_raw(telemetry(disappear=True), 'fixture', 1, 2)
        self.assertFalse(b['starting_block_survived'])
        self.assertEqual(b['score'], 0.)
        self.assertEqual(b['missing_part_samples'], 1)

    def test_corrupt_or_incomplete_telemetry_cannot_be_scored(self):
        good = telemetry()
        bad = [good.replace('MATRIX_END fixture', ''), good.replace('fixture', 'other'),
               good.replace('0.00,0,1,0,1,0.0\n', ''), good.replace('0.04,0,1,0,1,0.4', '0.04,0,1,nan,1,0.4'),
               good.replace('MATRIX_END fixture', '0.00,0,1,0,1,0\nMATRIX_END fixture')]
        for value in bad:
            with self.subTest(value=value[-90:]):
                with self.assertRaises((ValueError, TypeError)): c.analyze_raw(value, 'fixture', 1, 2)

    def test_only_six_complementary_images_are_selected(self):
        png = b'\x89PNG\r\n\x1a\n' + b'fixture'
        for phase in ('before', 'after'):
            for view in ('front','back','left','right','top','isometric'):
                (self.directory / f'{phase}_{view}.png').write_bytes(png)
        images = c.choose_images(dict(capture_dir=str(self.directory)))
        self.assertEqual(len(images), 6)
        self.assertEqual({x['view'] for x in images}, {'isometric','front','top'})
        body = c.payload('system', 'task', images, 32768)
        self.assertEqual(body['model'], 'openai/gpt-6.1-sol')
        self.assertNotIn('reasoning', body)
        self.assertNotIn('temperature', body)
        self.assertEqual(sum(x['type']=='image_url' for x in body['messages'][1]['content']), 6)
        Path(images[0]['path']).write_bytes(png + b'changed')
        with self.assertRaises(ValueError): c.payload('system', 'task', images, 32768)

    def base_manifest(self):
        system = self.directory / 'system.txt'; system.write_text('system', encoding='utf-8')
        return dict(status='planned', model=c.MODEL, max_tokens=32768, max_repairs=3, target_distance=10.,
                    task=self.spec, system_prompt=str(system), requests=[], revisions=[],
                    prices=dict(input='0.000002',output='0.00001',cache_write='0.0000025',source='mock catalogue',checked='offline'),
                    smoke=dict(status='passed',scene_sha256=self.spec['level_sha256']))

    def test_unresolved_request_is_never_retried_and_returned_response_is_reused(self):
        m = self.base_manifest()
        folder = self.directory / 'requests/00'; folder.mkdir(parents=True)
        p.write(folder/'started.json', {'status':'started'})
        with patch.object(p, 'post_json') as transport:
            with self.assertRaises(RuntimeError): p.request_model(self.directory, m, 0, 'prompt', [])
            transport.assert_not_called()
        body = c.payload('system','prompt',[],32768)
        p.write(folder/'request.json',body)
        response = dict(id='saved',usage={'cost':.01},choices=[{'message':{'content':'saved'}}])
        p.write(folder/'response.json',response)
        with patch.object(p, 'post_json') as transport:
            self.assertEqual(p.request_model(self.directory,m,0,'prompt',[]),response)
            transport.assert_not_called()
        self.assertEqual(len(m['requests']),1)
        self.assertEqual(m['requests'][0]['usage']['cost'],.01)

    def test_one_api_submission_is_logged_without_exposing_key(self):
        import local_config
        m = self.base_manifest()
        response = dict(id='fake',usage={'cost':.01},choices=[{'finish_reason':'stop','message':{'content':'[]'}}])
        with patch.object(local_config,'get_openrouter_api_key',return_value='private-key'), \
             patch.object(p,'post_json',return_value=(200,json.dumps(response))) as transport:
            p.request_model(self.directory,m,0,'prompt',[])
            transport.assert_called_once()
        self.assertNotIn('private-key',(self.directory/'requests/00/request.json').read_text())
        self.assertEqual(m['requests'][0]['status'],'returned')

    def test_free_smoke_gate_prevents_any_paid_request(self):
        m = self.base_manifest(); m['smoke']['status']='pending'
        with patch.object(p,'load_prices') as catalog,patch.object(p,'request_model') as request:
            with self.assertRaises(ValueError):p.run_workflow(self.directory,m,True)
            catalog.assert_not_called();request.assert_not_called()

    def test_early_success_and_three_repair_bound_use_original_compiler(self):
        for pass_at, expected_calls in ((0,1),(1,2),(None,4)):
            with self.subTest(pass_at=pass_at):
                folder=self.directory/str(pass_at);folder.mkdir()
                m=self.base_manifest()
                class FakeGame:
                    def __init__(self,*args):pass
                    def __enter__(self):return self
                    def __exit__(self,*args):pass
                response={'choices':[{'finish_reason':'stop','message':{'content':'```json\n'+json.dumps(c.fixture())+'\n```'}}]}
                def fake_request(run,manifest,index,prompt,images):
                    manifest['requests'].append({'index':index})
                    return response
                def fake_evaluate(game,rev):
                    score=12. if pass_at is not None and rev['index']>=pass_at else 2.
                    rev.update(status='evaluated',analysis=dict(score=score,starting_block_survived=True,signed_forward_distance=score),selected_images=[])
                with patch.object(p,'load_prices',return_value=m['prices']),patch.object(p,'CarGame',FakeGame), \
                     patch.object(p,'request_model',side_effect=fake_request) as request,patch.object(p,'evaluate',side_effect=fake_evaluate):
                    p.run_workflow(folder,m,True)
                self.assertEqual(request.call_count,expected_calls)
                self.assertEqual(m['status'],'target_met' if pass_at is not None else 'round_limit')


if __name__ == '__main__':
    unittest.main()
