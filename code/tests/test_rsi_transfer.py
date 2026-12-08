from contextlib import chdir, contextmanager, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_rsi_learning import FAILURE, frame
import run_rsi_transfer as transfer


def example():
    chassis = frame(('south', 'north'))
    chassis.pop('construction_tree')
    chassis.update(name='chassis', summary='Fixture frame')
    engine = dict(name='engine', summary='Fixture root', operations=frame(())['operations'], expected_parts=1)
    assembly = [
        dict(op='add_machine', params=dict(machine_id='engine', init_shift=[0, 0, 5], init_rotation=[0, 0, 0])),
        dict(op='add_machine', params=dict(machine_id='chassis', init_shift=[0, 0, 0], init_rotation=[0, 0, 0])),
        dict(op='connect_blocks', params=dict(block_a='A_1', face_a='down', block_b='B_1', face_b='up',
                                             connector='Brace')),
        dict(op='get_machine_summary', params={}),
    ]
    design = dict(name='fixture', summary='Modular frame', components=[engine, chassis],
                  assembly_operations=assembly, expected_parts=7)
    repaired = deepcopy(chassis)
    repaired['operations'].insert(-1, dict(op='connect_blocks', params=dict(
        block_a=3, face_a='south', block_b=4, face_b='north', connector='Brace')))
    repaired['expected_parts'] += 1
    skill = transfer.learning.extract_skill(chassis, repaired)
    key = transfer.rsi_improver.digest(skill)
    library = transfer.learning.new_library()
    library['candidates'][key] = dict(sources={'old': {}}, tests={}, program=skill)
    return design, library, key


class TransferTests(unittest.TestCase):
    def test_native_modular_export_preserves_parent_and_adds_brace(self):
        design, library, key = example()
        before = deepcopy(design)
        (trial, patched), _ = transfer.select_transfer(library, design, FAILURE, 'new')
        self.assertEqual((trial['candidate'], trial['component'], trial['mode']), (key, 'chassis', 'transfer_pending'))
        self.assertEqual(design, before)
        self.assertEqual(patched['assembly_operations'], design['assembly_operations'])
        self.assertEqual(patched['components'][0], design['components'][0])
        a = transfer.a
        a.bootstrap_core()
        with tempfile.TemporaryDirectory() as directory, chdir(a.BASE), redirect_stdout(io.StringIO()):
            project = Path(directory)
            exports = []
            for name, program in [('before', design), ('after', patched)]:
                a.generation.parse_response(json.dumps(program), 'lift', 'hard')
                out = project/name
                out.mkdir()
                built = a.generation.execute_assembly(program, project, name, out)
                self.assertEqual(built['status'], 'ready_for_simulation', built)
                self.assertTrue(built['declared_part_count_matches'])
                exports.append(built['machine_bsg'])
            proof = transfer.rsi_skills.verify_export(*exports, 1, trial['connector_type'])
            self.assertEqual(proof, dict(added_braces=1, retained_poses=7))

    def test_retirement_and_physics_gates_apply_on_l3(self):
        design, library, key = example()
        self.assertIsNone(transfer.select_transfer(library, design, dict(FAILURE, max_height=8), 'new')[0])
        self.assertIsNone(transfer.select_transfer(library, design, FAILURE, 'old')[0])
        library['candidates'][key]['tests']['test'] = {'passed': False}
        self.assertIsNone(transfer.select_transfer(library, design, FAILURE, 'new')[0])

    def test_l3_failed_skill_uses_one_slot_and_sol_finishes(self):
        design, library, key = example()
        original = deepcopy(library)
        a = transfer.a
        with tempfile.TemporaryDirectory() as directory:
            child = Path(directory)
            manifest = dict(category='lift', level='hard', revisions=[], reviews=[], reviews_used=0,
                            max_rounds=3, status='planned')

            def save(path, state):
                a.write(path/'manifest.json', state)

            def build(path, state, index, program):
                folder = path/'revisions'/f'r{index:02}'
                a.write(folder/'design.json', program)
                rev = dict(index=index, directory=str(folder), design_path=str(folder/'design.json'),
                           machine_bsg=str(folder/'machine.bsg'), status='prepared')
                state['revisions'].append(rev)
                save(path, state)
                return rev

            def physics(path, **kwargs):
                state = a.read(path/'manifest.json')
                rev = state['revisions'][-1]
                rev.update(status='evaluated', analysis=dict(FAILURE, **{'pass': rev['index'] == 2}))
                save(path, state)

            def direct(path, state, current, review, api_key):
                build(path, state, review['round'], design)

            build(child, manifest, 0, design)
            with (patch.object(a, 'verify'), patch.object(a, 'save', side_effect=save),
                  patch.object(a, 'build_revision', side_effect=build),
                  patch.object(transfer.rsi_skills, 'verify_export', return_value={'added_braces': 1}),
                  patch.object(transfer.loop.strategy, 'run_strategy', side_effect=physics) as native,
                  patch.object(transfer.loop, 'sol_repair', side_effect=direct) as sol,
                  patch.object(transfer.library_io, 'scored', side_effect=lambda r, d: r['analysis'])):
                final = transfer.transfer_episode(child, library, 'fixture', child)
                self.assertEqual(transfer.transfer_episode(child, library, 'fixture', child), final)
            self.assertEqual((native.call_count, sol.call_count), (3, 1))
            self.assertEqual((final['status'], final['reviews_used'], final['rsi_release_at_start']), ('passed', 2, 0))
            first, second = final['reviews']
            self.assertEqual(first['rsi_trial']['candidate'], key)
            self.assertIs(first['rsi_outcome']['passed'], False)
            self.assertNotIn('rsi_trial', second)
            self.assertEqual(library, original)

    def test_sequential_stages_freeze_final_l2_and_resume(self):
        _, library, key = example()
        a = transfer.a
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            source_store, folder = run/'training', run/'l3'
            reference = run/'reference.json'
            a.write(reference, {})
            a.write(run/'loop.json', dict(status='planned', library=str(source_store), planning_usd='0'))
            a.write(folder/'transfer.json', dict(status='planned', planning_usd='0',
                    baseline=dict(path=str(reference), sha256=a.digest(reference), passed=4, designs=5)))
            stages = []
            using_local_profile = False

            @contextmanager
            def use_profile(profile):
                nonlocal using_local_profile
                self.assertEqual(profile, transfer.game_profile.LOCAL_CONFIG)
                using_local_profile = True
                try:
                    yield
                finally:
                    using_local_profile = False

            jobs = {level: [(run/level, {'jobs': [dict(status='pending') for _ in range(8)]})]
                    for level in ('medium', 'hard')}

            def stage(root, location, config, batches, store, api_key, frozen=None):
                self.assertTrue(using_local_profile)
                stages.append(location)
                if location == run:
                    self.assertIsNone(frozen)
                    library['active'] = [key]
                    library['release'] = 1
                    a.write(source_store/'library.json', library)
                else:
                    self.assertEqual(frozen, library)
                    self.assertEqual(store, folder)
                    a.write(source_store/'library.json', transfer.learning.new_library())
                for job in batches[0][1]['jobs']:
                    job['status'] = 'passed'
                config['status'] = 'finished'
                a.write(location/('loop.json' if location == run else 'transfer.json'), config)

            with (patch.object(a, 'STORE', run), patch.object(transfer.loop.construction, 'DEFAULT_SOURCE', run/'absent'),
                  patch.object(transfer, 'batches_for', side_effect=lambda p, c, level: jobs[level]),
                  patch.object(transfer.game_profile, 'use', side_effect=use_profile),
                  patch.object(transfer.batch, 'check_observer', side_effect=lambda: self.assertTrue(using_local_profile)),
                  patch.object(transfer.loop.experiment_api, 'api_key'),
                  patch.object(transfer, 'run_stage', side_effect=stage), patch.object(transfer, 'write_summary')):
                transfer.campaign(run, True)
                transfer.campaign(run, True)
                self.assertEqual(stages, [run, folder])
                self.assertEqual(a.read(folder/'library.json'), library)
                a.write(folder/'library.json', {})
                with self.assertRaisesRegex(ValueError, 'frozen L2 library changed'):
                    transfer.campaign(run, True)
