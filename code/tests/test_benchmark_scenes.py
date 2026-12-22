"""Offline tests for the launch gate. No UI, networking or simulator calls."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import benchmark_scenes as policy


def response(editor=False, **overrides):
    scene = dict(name='MasterSceneMultiplayer' if editor else 'BARREN EXPANSE', editor=editor,
                 ready=True, dirty=False, fixed_delta=.01, time_scale=1, slider=1, machine='example_sim',
                 **dict.fromkeys(policy.FLAGS,False))
    scene.update(overrides)
    return dict(scene=scene, id='nonce', simulating='False')


class SceneTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.job = dict(id='example', machine_name='example_sim', category='lift',
                        level='hard', environment=policy.BARREN)

    def test_published_routes(self):
        for level in ('soft','medium','hard'):
            for category in ('lift','transport'):
                self.assertEqual(policy.required_environment(category,level),policy.BARREN)
            self.assertEqual(policy.required_environment('support',level),'support_'+level)
        for unknown in ('bf30_car_car_level1','matrix_flat','flat'):
            with self.assertRaises(ValueError):
                policy.target(unknown)
        with self.assertRaises(ValueError):
            policy.check_job(dict(self.job,environment='matrix_flat'))

    def test_bad_scene_or_physics_never_yields_a_proof(self):
        for reply in [dict(simulating='False'), response(True),response(machine='old_sim'),
                      response(slider=.5), response(time_scale=0),response(fixed_delta=.02),
                      dict(response(),simulating='True'),response(name='SANDBOX'),
                      *[response(**{flag:True}) for flag in policy.FLAGS]]:
            with self.subTest(reply=reply), self.assertRaises(RuntimeError):
                policy.verify(reply,self.job,self.root,self.root)
        self.assertNotIn('scene_proof', self.job)
        self.assertFalse((self.root/'physics_evaluation').exists())

    @patch('benchmark_scenes.time.sleep')
    def test_both_switch_directions_poll_again(self, sleep):
        for dest, source, target in [('support_soft',False,True),(policy.BARREN,True,False)]:
            bridge = Mock()
            bridge.command.side_effect = [response(source),dict(status='switching'),response(source),
                                          response(target),response(target),response(target)]
            proof = policy.ensure_scene(bridge,dest,allow_switch=True)
            self.assertEqual(proof['editor'],target)
            self.assertEqual(bridge.command.call_count,6)
            self.assertEqual(bridge.command.call_args_list[1].kwargs,
                             dict(destination=policy.target(dest),ticket='nonce'))

    def test_manual_mode_dirty_editor_wrong_game_and_timeouts(self):
        for initial, enabled in [(response(True),False),(response(True,dirty=True),True),
                                 (response(name='SANDBOX'),True),(response(True),True)]:
            bridge=Mock()
            bridge.command.side_effect=[initial,dict(status='switching')]
            with self.assertRaises((RuntimeError,TimeoutError)):
                policy.ensure_scene(bridge,policy.BARREN,allow_switch=enabled,timeout=0)
            if not enabled or initial['scene']['dirty'] or initial['scene']['name']=='SANDBOX':
                self.assertEqual(bridge.command.call_count,1)

    def test_check_after_transition_or_cache_hit(self):
        bridge=Mock()
        bridge.command.side_effect=[response(),response(True)]
        policy.ensure_scene(bridge,policy.BARREN)
        with self.assertRaises(RuntimeError):
            policy.verify(bridge.command('arm'),self.job,self.root,self.root)
        proof=policy.verify(response(),self.job,self.root,self.root)
        self.assertEqual(proof['environment'],policy.BARREN)
        self.assertFalse(proof['historical_build_verified'])
        self.assertEqual(len(list(self.root.glob('physics_evaluation/scenes/*.json'))),1)

    def test_support_checks_installed_level_and_live_piers(self):
        for env in policy.SUPPORT:
            src = policy.asset(env,self.root,install=True)
            rows = []
            for o in ET.parse(src).findall('./Objects/Object'):
                rows.append('|'.join([o.get('ID'),o.get('Prefab'),*[o.find('Position').get(k) for k in 'xyz']]))
            job = dict(self.job,category='support',level=env.split('_')[1],environment=env)
            reply = response(True,entities=';'.join(rows))
            policy.verify(reply,job,self.root,self.root)
            with self.assertRaises(ValueError):
                policy.verify(response(True,entities=rows[0]),job,self.root,self.root)
            dest=self.root/'Besiege_Data/CustomLevels'/src.name
            dest.write_text('unrelated')
            with self.assertRaises(ValueError):
                policy.asset(env,self.root,install=True)
            self.assertEqual(dest.read_text(),'unrelated')

    def test_support_allows_only_the_single_default_editor_build_zone(self):
        zone = '-7306288188249640779|9001|0|5.072|0'
        for env, z in zip(policy.SUPPORT, ('12.5','15','20')):
            src = policy.asset(env,self.root,install=True)
            piers = f'-2480732405738718655|7000|0|0|-{z};-9158472725504859692|7000|0|0|{z}'
            job = dict(self.job,category='support',level=env.split('_')[1],environment=env)
            proof = policy.verify(response(True,entities=zone+';'+piers),job,self.root,self.root)
            inventory = proof['editor_inventory']
            self.assertEqual(inventory['authored_count'],2)
            self.assertEqual(inventory['added_build_zone']['position'],[0,5.072,0])
            self.assertIsNone(policy.check_entities(dict(entities=piers),src)['added_build_zone'])
            for extra in [zone+';9|9001|0|5.072|0',zone+';9|7000|0|0|0',
                          '9|7000|0|5.072|0','9|9001|0|5.072|3','9|9001|0|nan|0',
                          zone+';'+zone]:
                with self.subTest(env=env,extra=extra), self.assertRaises(ValueError):
                    policy.check_entities(dict(entities=piers+';'+extra),src)
            for wrong in [piers.split(';')[0],piers.replace('|7000|','|9001|'),
                          piers.replace('|0|0|','|1|0|')]:
                with self.subTest(env=env,wrong=wrong), self.assertRaises(ValueError):
                    policy.check_entities(dict(entities=zone+';'+wrong),src)

    def test_build_zone_exception_never_masks_an_authored_zone(self):
        src = self.root/'support_soft.blv'
        src.write_text('<Level><Objects><Object ID="1" Prefab="9001">'
                       '<Position x="0" y="5.072" z="0"/></Object></Objects></Level>')
        for entities in ['2|9001|0|5.072|0','1|9001|0|5.072|0;2|9001|0|5.072|0']:
            with self.assertRaises(ValueError):
                policy.check_entities(dict(entities=entities),src)

    def test_cannon_clamped_at_runtime_stops_launch(self):
        path = self.root/'export.bsg'
        path.write_text('<Machine><Blocks><Block id="56"><Data><Single key="bmt-strength">4</Single>'
                        '</Data></Block></Blocks></Machine>')
        job = dict(self.job,prepared_bsg=str(path))
        for value in ('3','','1','4,4'):
            with self.assertRaises(ValueError):
                policy.verify(response(water_strengths=value),job,self.root,self.root)
        policy.verify(response(water_strengths='4'),job,self.root,self.root)

    def test_require_paper_version(self):
        with patch.dict(policy.os.environ,BUILDARENA_REQUIRE_PAPER_BUILD='1'):
            with self.assertRaises(RuntimeError):
                policy.check_physics(response(game_version='1.90-25333')['scene'])
            policy.check_physics(response(game_version='1.75-23370')['scene'])

    def test_prepared_stockfish_exports_only_change_id(self):
        import hashlib
        import json
        from machine_campaign import verified, ROOT
        folder = ROOT/'outputs/fast/sky1'
        if not (folder/'plan.json').is_file():
            self.skipTest('Paired exports are not available')
        data = verified(folder)
        self.assertEqual(len(data['entries']),8)
        for row in data['entries']:
            receipt = json.loads((folder/row['slot']/'receipt.json').read_text(encoding='utf-8-sig'))
            job, ref = receipt['job'],receipt['reference']
            payload = Path(job['prepared_bsg']).read_bytes().replace(job['id'].encode(),ref['id'].encode())
            self.assertEqual(hashlib.sha256(payload).hexdigest(),ref['sha256'])
            self.assertEqual(job['environment'], policy.BARREN)
            self.assertEqual(receipt['tracking_seed'],63)
