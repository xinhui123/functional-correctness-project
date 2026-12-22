"""Real long-path PNG IO and narrowly scoped recovery, without game/API work."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_gpt_matrix as campaign
import matrix_physics_console as console
import recover_gpt_matrix_screenshot as recovery
from test_one_shot_matrix import tiny


class ScreenshotTests(unittest.TestCase):
    def test_real_png_save_beyond_260_characters_without_gui(self):
        from PIL import Image
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
            root=Path(folder)
            directory=root/('d'*max(1,218-len(str(root))-1))
            target=directory/'20261116_120320_191987_matrix_flat_loader.png'
            self.assertGreater(len(str(target)),260)
            fake=Mock();fake.gui.screenshot.return_value=Image.new('RGB',(2,2),'red')
            console.ForegroundGame.screenshot(fake,target)
            filename='\\\\?\\'+str(target) if os.name=='nt' else str(target)
            try:
                with open(filename,'rb') as stream,Image.open(stream) as image:
                    self.assertEqual((image.format,image.size),('PNG',(2,2)))
                fake.check.assert_called_once();fake.gui.screenshot.assert_called_once()
            finally:os.unlink(filename)

    def test_focus_failure_still_prevents_capture_or_file_write(self):
        fake=Mock();fake.check.side_effect=RuntimeError('foreground lost')
        with patch('builtins.open') as opened:
            with self.assertRaisesRegex(RuntimeError,'foreground'):console.ForegroundGame.screenshot(fake,Path('unused.png'))
        fake.gui.screenshot.assert_not_called();opened.assert_not_called()


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        # This fixture simulates the historical, screenshot-only update. The production
        # migration must still reject a host that has also changed scene selection.
        self.enterContext(patch.object(recovery,'NEW_SHA',a.digest(recovery.CONSOLE)))

    def test_refuses_capture_started_or_changed_prepared_machine(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
            root=Path(folder);bsg=root/'saved.bsg';bsg.write_text('candidate')
            rev=dict(status='infrastructure_error',id='test',prepared_bsg=str(bsg),prepared_sha256=a.digest(bsg),
                     error='matrix_physics_console.py in load_level\n in screenshot\n FileNotFoundError: ..._loader.png')
            recovery.assert_unstarted(root,rev,root/'observer')
            for extra in ({'capture_dir':'captured'},{'physics_wall_seconds':0},{'during_capture':{'x':1}},
                          {'prepared_sha256':'wrong'},{'error':'FileNotFoundError elsewhere'}):
                with self.assertRaises(ValueError):recovery.assert_unstarted(root,dict(rev,**extra),root/'observer')
            d=root/'observer/captures/test';d.mkdir(parents=True);(d/'before.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'capture evidence'):recovery.assert_unstarted(root,rev,root/'observer')

    def test_only_known_console_hash_migration_is_accepted(self):
        m={'implementation_hashes':{str(recovery.CONSOLE):recovery.OLD_SHA}}
        migrated=recovery.migrated(m)
        self.assertEqual(m['implementation_hashes'][str(recovery.CONSOLE)],recovery.OLD_SHA)
        self.assertEqual(migrated['implementation_hashes'][str(recovery.CONSOLE)],recovery.NEW_SHA)
        m['implementation_hashes'][str(recovery.CONSOLE)]='unrecognized'
        with self.assertRaisesRegex(ValueError,'Unrecognized'):recovery.migrated(m)

    def test_different_host_cannot_resume_old_screen_capture(self):
        m={'implementation_hashes':{str(recovery.CONSOLE):recovery.OLD_SHA}}
        with patch.object(recovery,'NEW_SHA','different'), self.assertRaisesRegex(ValueError,'Unrecognized'):
            recovery.migrated(m)

    def test_offline_recovery_retains_paid_responses_round_count_and_program(self):
        with (tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder,
              patch.object(a,'STORE',Path(folder)/'observer'),
              patch.object(campaign,'STORE',Path(folder)/'campaigns'),
              patch.object(batch,'print_estimate'),patch.object(campaign,'print_estimate'),
              patch('httpx.Client') as http,patch.object(batch,'check_observer') as observer,
              redirect_stdout(io.StringIO())):
            run,parent=campaign.plan()
            first=Path(parent['groups'][0]['run']);m=a.read(first/'batch.json');job=m['jobs'][0];child=Path(job['run'])
            initial=child/'initial_generation';initial.mkdir()
            body={'choices':[{'finish_reason':'stop','message':{'content':json.dumps(tiny())}}]}
            a.write(initial/'response.json',body)
            job['initial_request']={'status':'returned','model':a.MODEL,'usage':{'cost':.1}}
            def build(c,cm,index,design):
                cm['revisions'].append(dict(index=0,id='fixture',status='construction_failed',design_path=str(c/'seed_design.json')))
                a.save(c,cm)
            with patch.object(a,'build_revision',side_effect=build):batch.initialize_child(first,m,job,body)
            cm=a.read(child/'manifest.json');bsg=child/'candidate.bsg';bsg.write_text('saved repaired structure')
            cm['revisions'].append(dict(index=1,id='screenshot_fixture',status='infrastructure_error',category='lift',level='soft',
                design_path=str(child/'seed_design.json'),prepared_bsg=str(bsg),prepared_sha256=a.digest(bsg),
                error='matrix_physics_console.py in load_level\n in screenshot\n FileNotFoundError: ..._loader.png'))
            cm.update(status='infrastructure_error',reviews_used=1,requests=[dict(name='review_01_sol',model=a.MODEL,status='returned',usage={'cost':.2})])
            cm['reviews']=[dict(round=1,completed='fixture')]
            a.write(child/'requests/review_01_sol/response.json',{'saved_repair':True})
            a.save(child,cm)
            for g in parent['groups']:
                p=Path(g['run']);bm=a.read(p/'batch.json');bm['implementation_hashes'][str(recovery.CONSOLE)]=recovery.OLD_SHA
                if p==first:bm['status']='stopped_or_error'
                batch.save(p,bm)
            cm['implementation_hashes'][str(recovery.CONSOLE)]=recovery.OLD_SHA;a.save(child,cm)
            parent['status']='stopped_or_error';campaign.save(run,parent)
            sealed={p:a.digest(p) for p in (initial/'response.json',child/'requests/review_01_sol/response.json',bsg,child/'seed_design.json')}
            before=a.digest(child/'manifest.json')
            recovery.recover(run,False)
            self.assertEqual(a.digest(child/'manifest.json'),before)
            recovery.recover(run,True)
            after=a.read(child/'manifest.json')
            self.assertEqual((after['status'],after['revisions'][-1]['status'],after['reviews_used']),('planned','prepared',1))
            self.assertEqual(after['requests'],cm['requests']);self.assertEqual(after['reviews'],cm['reviews'])
            self.assertEqual(sealed,{p:a.digest(p) for p in sealed})
            campaign.verify(run,a.read(run/'campaign.json'))
            self.assertTrue(list((run/'recovery').glob('*/receipt.json')))
            http.assert_not_called();observer.assert_not_called()


if __name__=='__main__':unittest.main()
