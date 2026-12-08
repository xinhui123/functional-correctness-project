"""Paired replay integrity: only initial evidence, never previous solutions."""
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import buildarena_adaptive as a
import buildarena_strategy_rerun as replay


class ReplayTests(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.source=self.root/'comparison';self.source.mkdir()
        self.addCleanup(patch.stopall)
        patch.object(replay,'STORE',self.root/'reruns').start()
        patch.object(replay,'print_estimate').start()
        (self.source/'combined_prompt.txt').write_text('ORIGINAL task only')
        a.write(self.source/'source_roles.json',{})
        prices=a.planning_prices(a.read(a.DEFAULT_SOURCE/'manifest.json'))
        jobs=[]
        for n in range(1,6):
            child=self.source/f'design_{n:02}';d=child/'revisions/r00';d.mkdir(parents=True)
            program=dict(name='initial',summary='original only',expected_parts=1,operations=[dict(op='start',params={}),dict(op='get_machine_summary',params={})])
            a.write(d/'design.json',program);a.write(child/'seed_design.json',program)
            (child/'combined_prompt.txt').write_text('ORIGINAL task only');a.write(child/'source_roles.json',{})
            first=dict(index=0,id=f'case{n}',status='construction_failed',parts=1,directory=str(d),design_path=str(d/'design.json'))
            if n<=2:
                capture=child/'captures'/first['id'];capture.mkdir(parents=True)
                for phase in ('before','after'):
                    images=[]
                    for view in a.VIEWS:
                        path=capture/(phase+'_'+view+'.png');Image.new('RGB',(32,32),'gray').save(path)
                        images.append(dict(path=str(path),view=view))
                    a.write(capture/(phase+'.json'),dict(phase=phase,images=images))
                csv=d/'score.csv';csv.write_text('\n'.join(f'{i*.04:.2f},ID_1,0,0,1' for i in range(1,26))+'\n')
                raw=capture/'raw_telemetry.txt';raw.write_text(f"MATRIX_BEGIN case{n}\n"+csv.read_text()+f'MATRIX_END case{n}')
                first.update(status='evaluated',capture_dir=str(capture),csv_path=str(csv),duration_seconds=1,tracked_ids=['1'],boolean_ids=[],mass_ids=[],
                    analysis={'pass':False,'max_height':1},raw_sha256=a.digest(raw),csv_sha256=a.digest(csv))
                _,coverage=a.original_physics.validate_and_extract(raw.read_text(),first);first['telemetry']=coverage
            later=dict(index=1,status='evaluated',analysis={'pass':True},design_path=str(child/'previous_solution.json'))
            a.write(child/'previous_solution.json',{'secret':'DO_NOT_LEAK_PREVIOUS_REPAIR'})
            a.write(child/'manifest.json',dict(revisions=[first,later],seed_design_sha256=a.digest(child/'seed_design.json')))
            jobs.append(dict(design=n,run=str(child),tracking_seed=n))
        a.write(self.source/'batch.json',dict(category='lift',level='hard',task='ORIGINAL task only',max_tokens=1024,prompt_bytes=18,
            jobs=jobs,prices=prices,source_hashes=a.sources(),prompt_sha256=a.digest(self.source/'combined_prompt.txt')))

    def test_plan_preserves_source_and_imports_only_revision_zero(self):
        before={str(p):a.digest(p) for p in self.source.rglob('*') if p.is_file()}
        run,m=replay.plan(self.source)
        self.assertEqual(before,{str(p):a.digest(p) for p in self.source.rglob('*') if p.is_file()})
        self.assertEqual(len(m['jobs']),5)
        self.assertEqual(m['prompt_version'],a.generation.prompts.VERSION)
        self.assertEqual((run/'source_generation_prompt.txt').read_text(),'ORIGINAL task only')
        self.assertNotEqual(m['prompt_sha256'],m['source_generation_prompt_sha256'])
        replay.verify(run,m)
        for job in m['jobs']:
            child=Path(job['run']);cm=a.read(child/'manifest.json')
            self.assertEqual(len(cm['revisions']),1)
            self.assertEqual(cm['requests'],[])
            self.assertEqual(cm['reviews_used'],0)
            self.assertEqual(cm['retrieved_cases'],[])
            self.assertFalse(cm['allow_abandon'])
            self.assertEqual(cm['max_sol_images'],16)
            self.assertNotIn('DO_NOT_LEAK_PREVIOUS_REPAIR',(child/'reviews/review_01/preview_request.json').read_text())
        summary=replay.report(run,m)
        self.assertEqual((summary['api_attempts'],summary['initial_generation_calls']),(0,0))

    def test_imported_capture_paths_are_local_and_source_bytes_match(self):
        run,m=replay.plan(self.source);job=m['jobs'][0]
        child=Path(job['run']);revision=a.read(child/'manifest.json')['revisions'][0]
        for item in a.image_inventory(revision):self.assertTrue(Path(item['path']).is_relative_to(child))
        source_capture=self.source/'design_01/captures/case1'
        self.assertEqual(a.digest(source_capture/'before_front.png'),a.digest(Path(revision['capture_dir'])/'before_front.png'))
        self.assertTrue(Path(revision['csv_path']).is_relative_to(child))

    def test_modified_imported_evidence_blocks_rerun(self):
        run,m=replay.plan(self.source)
        target=Path(m['jobs'][0]['run'])/'revisions/r00/score.csv'
        target.write_text('modified')
        with self.assertRaisesRegex(ValueError,'Pinned source/evidence'):replay.verify(run,m)

    def test_comparison_batch_cannot_be_used_as_memory(self):
        bank=self.root/'memory.json'
        a.write(bank,[dict(run=str(self.source/'design_01'),category='lift',analysis={'pass':True})])
        with self.assertRaisesRegex(ValueError,'cannot be used as memory'):replay.external_cases(bank,self.source,'lift','hard')


if __name__=='__main__':unittest.main()
