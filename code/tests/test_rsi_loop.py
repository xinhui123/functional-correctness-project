from contextlib import nullcontext
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_rsi_learning import FAILURE, frame

import run_rsi_loop as loop


class AutonomousLoopTests(unittest.TestCase):
    def test_one_run_discovers_qualifies_reuses_and_resumes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run, store = root/'loop', root/'library'
            batch_dir = run/'batch'
            jobs = [dict(design=i, run=str(batch_dir/f'design_{i:02}'), status='pending')
                    for i in range(1, 5)]
            loop.a.write(batch_dir/'batch.json', {'jobs': jobs})
            loop.a.write(run/'loop.json', dict(library=str(store), batches=['batch'], episodes=4,
                                              status='planned', max_model_calls=16, planning_usd='0'))

            def save(path, manifest):
                loop.a.write(path/'manifest.json', manifest)

            def compile_design(child, manifest, index, design):
                revision = child/'revisions'/f'r{index:02}'
                path = revision/'design.json'
                loop.a.write(path, design)
                export = revision/'machine.bsg'
                export.write_text('Fixture export', encoding='utf-8')
                result = dict(index=index, directory=str(revision), design_path=str(path),
                              status='prepared', machine_bsg=str(export))
                manifest['revisions'].append(result)
                save(child, manifest)
                return result

            def generate(_, manifest, job, key):
                job['initial_request'] = {'status': 'answered'}
                sides = ('south', 'north', 'east', 'west', 'down')[:job['design']+1]
                design = frame(sides)
                design.pop('construction_tree')
                return design

            def initialize(_, batch_manifest, job, design):
                child = Path(job['run'])
                child.mkdir()
                prompt = child/'combined_prompt.txt'
                prompt.write_text('Fixture Lift L2', encoding='utf-8')
                manifest = dict(category='lift', level='medium', model=loop.a.MODEL, status='planned',
                                decision_policy='gpt_only', max_rounds=3, reviews_used=0, requests=[],
                                reviews=[], revisions=[], prompt_sha256=loop.a.digest(prompt), source_hashes={})
                compile_design(child, manifest, 0, design)

            def evaluate(child, *, game_ready, physics_only):
                self.assertTrue(game_ready and physics_only)
                manifest = loop.a.read(child/'manifest.json')
                entry = manifest['revisions'][-1]
                revision = Path(entry['directory'])
                passed = entry['index'] > 0
                analysis = dict(FAILURE, **{'pass': passed})
                loop.a.write(revision/'analysis.json', analysis)
                csv, raw = revision/'capture.csv', revision/'raw_telemetry.txt'
                for path in (csv, raw):
                    path.write_text('Fixture telemetry', encoding='utf-8')
                entry.update(status='evaluated', analysis=analysis, capture_dir=str(revision),
                             csv_path=str(csv), csv_sha256=loop.a.digest(csv), raw_sha256=loop.a.digest(raw))
                save(child, manifest)

            def paid_repair(child, manifest, name, endpoint, payload, key):
                manifest['requests'].append({'name': name})
                design = loop.a.read(manifest['revisions'][-1]['design_path'])
                design['operations'].insert(-1, dict(op='connect_blocks', params=dict(
                    block_a=3, face_a='south', block_b=4, face_b='north', connector='Brace')))
                design['expected_parts'] += 1
                return design

            export_proof = {'added_braces': 1, 'retained_poses': 5}
            with (patch.object(loop.a, 'STORE', root),
                  patch.object(loop.a, 'verify'), patch.object(loop.a, 'save', side_effect=save),
                  patch.object(loop.a, 'build_revision', side_effect=compile_design),
                  patch.object(loop.a, 'request', side_effect=paid_repair) as repairs,
                  patch.object(loop.a, 'parse_repair', side_effect=lambda body, *args: body),
                  patch.object(loop.a.console, 'exclusive_runner', side_effect=lambda _: nullcontext()),
                  patch.object(loop.batch, 'verify'), patch.object(loop.batch, 'check_observer'),
                  patch.object(loop.batch, 'save', side_effect=lambda p, m: loop.a.write(p/'batch.json', m)),
                  patch.object(loop.batch, 'request_initial', side_effect=generate) as starts,
                  patch.object(loop.batch, 'initialize_child', side_effect=initialize),
                  patch.object(loop.experiment_api, 'api_key', return_value='fixture-key'),
                  patch.object(loop.construction, 'DEFAULT_SOURCE', root/'absent.json'),
                  patch.object(loop.rsi_skills, 'verify_export', return_value=export_proof),
                  patch.object(loop.strategy, 'run_strategy', side_effect=evaluate),
                  patch.object(loop.strategy, 'repair_payload', return_value=({}, [])),
                  patch.object(loop.strategy, 'validate_contract', side_effect=lambda program: program),
                  patch.object(loop.evidence, 'make_review_evidence', return_value=({}, {}, []))):
                results = loop.run_loop(run)
                self.assertEqual(loop.run_loop(run), results)

            self.assertEqual((starts.call_count, repairs.call_count), (4, 1), results['episodes'])
            self.assertEqual((results['completed'], results['passed'], results['current_release']), (4, 4, 1))
            episodes = results['episodes']
            self.assertEqual([e['release_at_start'] for e in episodes], [0, 0, 0, 1])
            self.assertEqual([e['sol_calls'] for e in episodes], [2, 1, 1, 1])
            self.assertTrue(all(e['repairs'] == 1 for e in episodes))
            key = episodes[0]['discovered']['candidate']
            self.assertEqual(results['active'], [key])
            self.assertEqual([e['skill_trials'][0]['mode'] for e in episodes[1:]], ['qualify', 'qualify', 'reuse'])
            self.assertEqual([e['skill_trials'][0]['outcome']['active'] for e in episodes[1:]], [False, True, True])
            record = loop.library_io.read_library(store)['candidates'][key]
            self.assertEqual((len(record['sources']), len(record['tests'])), (1, 3))


if __name__ == '__main__':
    unittest.main()
