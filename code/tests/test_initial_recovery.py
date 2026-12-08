"""Explicit interrupted-generation recovery, accounting and visible waiting."""
from contextlib import redirect_stdout
import copy
import io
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
import recover_gpt_initial as recovery


class InitialRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.addCleanup(patch.stopall)
        patch.object(a,'STORE',self.root/'observer').start()
        patch.object(campaign,'STORE',self.root/'campaigns').start()
        patch.object(batch,'print_estimate').start();patch.object(campaign,'print_estimate').start()
        with redirect_stdout(io.StringIO()):self.run,self.parent=campaign.plan(model='openai/gpt-5')
        self.directory=Path(self.parent['groups'][0]['run']);self.m=a.read(self.directory/'batch.json');self.job=self.m['jobs'][0]
        self.child=Path(self.job['run']);self.initial=self.child/'initial_generation';self.initial.mkdir()
        request=dict(model='openai/gpt-5',max_tokens=self.m['max_tokens'],messages=[dict(role='user',content=(self.directory/'combined_prompt.txt').read_text())])
        a.write(self.initial/'request.json',request);a.write(self.initial/'started.json',dict(model='openai/gpt-5',at='fixture',retries=0))
        self.job.update(status='generating',initial_request=dict(name='initial_generation',model='openai/gpt-5',status='attempted',started='fixture',request_sha256=a.digest(self.initial/'request.json')))
        self.m['status']='stopped_or_error';batch.save(self.directory,self.m)
        self.parent['status']='stopped_or_error';campaign.save(self.run,self.parent)

    def recover(self,apply=False):
        with redirect_stdout(io.StringIO()):recovery.recover(self.run,apply)

    def test_archive_preserves_unknown_cost_and_next_run_posts_once(self):
        sealed={p.name:a.digest(p) for p in self.initial.iterdir()}
        previous=a.digest(self.directory/'batch.json')
        with patch('httpx.Client') as client:self.recover(False)
        client.assert_not_called();self.assertEqual(a.digest(self.directory/'batch.json'),previous)
        self.recover(True)
        m=a.read(self.directory/'batch.json');job=m['jobs'][0];archive=self.child/'initial_generation_attempt_01'
        self.assertEqual(sealed,{p.name:a.digest(p) for p in archive.iterdir()})
        self.assertFalse(self.initial.exists());self.assertNotIn('initial_request',job)
        self.assertEqual(job['status'],'pending');self.assertEqual(job['initial_request_history'][0]['billing_status'],'unknown')
        self.assertEqual(len(m['jobs']),5)
        current=campaign.summary(a.read(self.run/'campaign.json'))
        self.assertEqual((current['new_completed'],current['new_missing_cost_records']),(0,1))
        self.assertEqual(campaign.estimate(a.read(self.run/'campaign.json'))['max_new_model_calls'],181)
        with patch('bounded_openrouter.post_json',return_value=(200,'{"model":"openai/gpt-5","usage":{"cost":0.12},"choices":[]}')) as client,redirect_stdout(io.StringIO()):
            batch.request_initial(self.directory,m,job,'offline-key')
            batch.request_initial(self.directory,m,job,'offline-key')
            client.assert_called_once()
        result=batch.report(self.directory)
        self.assertEqual((result['api_attempts'],result['missing_usage_or_cost'],result['reported_cost_usd']),(2,1,'0.12'))
        current=campaign.summary(a.read(self.run/'campaign.json'))
        self.assertEqual((current['new_reported_cost_usd'],current['new_missing_cost_records']),('0.12',1))

    def test_response_or_child_prevents_retry_and_files_remain_intact(self):
        for target in (self.initial/'response.txt',self.child/'manifest.json'):
            target.write_text('{}')
            with self.assertRaises(ValueError):self.recover(True)
            self.assertTrue((self.initial/'started.json').exists());target.unlink()
        self.assertFalse((self.child/'initial_generation_attempt_01').exists())

    def test_changed_prompt_or_unknown_source_patch_blocks_migration(self):
        path=self.directory/'combined_prompt.txt';path.write_text('changed')
        with self.assertRaisesRegex(ValueError,'Prompt changed'):self.recover(True)
        self.assertTrue(self.initial.exists())
        fake=copy.deepcopy(self.parent);name=str(Path(campaign.__file__).resolve());fake['implementation_hashes'][name]='unknown'
        with self.assertRaisesRegex(ValueError,'Unrecognized'):recovery.migrated(fake)

    def test_no_second_reset_after_the_explicit_retry(self):
        self.recover(True)
        with self.assertRaisesRegex(ValueError,'exactly one'):self.recover(True)
        m=a.read(self.directory/'batch.json');job=m['jobs'][0]
        job['initial_request']=copy.deepcopy(job['initial_request_history'][0]);job['initial_request']['status']='attempted'
        self.initial.mkdir();a.write(self.initial/'started.json',{'model':'openai/gpt-5'})
        with self.assertRaisesRegex(ValueError,'already prepared'):recovery.validate_attempt(self.run,self.directory,m,job)

    def test_active_runner_lock_prevents_any_recovery(self):
        with patch.object(a.console,'exclusive_runner',side_effect=RuntimeError('runner active')):
            with self.assertRaisesRegex(RuntimeError,'runner active'):self.recover(True)
        self.assertTrue((self.initial/'started.json').exists())


class HeartbeatTests(unittest.TestCase):
    def test_elapsed_progress_has_no_network_or_retry(self):
        stop=Mock();stop.wait.side_effect=[False,False,True]
        with patch.object(batch.time,'monotonic',side_effect=[15,30]),patch('builtins.print') as output,patch('httpx.Client') as http:
            batch.initial_heartbeat(stop,0,'openai/gpt-5',1)
        self.assertEqual(output.call_count,2)
        self.assertIn('15s elapsed',output.call_args_list[0].args[0]);self.assertIn('30s elapsed',output.call_args_list[1].args[0])
        self.assertIn('do not start another runner',output.call_args_list[1].args[0]);http.assert_not_called()


if __name__=='__main__':unittest.main()
