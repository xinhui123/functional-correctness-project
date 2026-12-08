import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import resume_transport_agent as resume


class GatewayResumeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.run = self.root / 'parent'
        self.child = self.run / 'design_02'
        self.current = self.child / 'initial_generation'
        self.archive = self.child / 'initial_generation_504_01'
        self.ledger = {'history': []}
        a = resume.a
        a.write(self.root / 'main01.json', {'run': str(self.root / 'main')})
        a.write(self.root / 'main/batch.json', {'status': 'finished'})
        a.write(self.root / 'parent01.json', {'run': str(self.run)})
        a.write(self.current / 'request.json', {'model': 'gpt-5'})
        a.write(self.current / 'response_http.json', {'status': 504})
        a.write(self.current / 'started.json', {'model': 'gpt-5'})
        first = dict(design=1, status='generation_failed', initial_request={'http_status': 200})
        second = dict(run=str(self.child), design=2, status='generating', tracking_seed=123,
                      initial_request=dict(status='http_error', http_status=504,
                                           request_sha256=a.digest(self.current / 'request.json')))
        self.manifest = dict(status='stopped_or_error', jobs=[first, second])
        a.write(self.run / 'batch.json', self.manifest)
        self.enterContext(patch.object(a, 'STORE', self.root))
        self.enterContext(patch.object(resume.batch, 'verify'))
        self.enterContext(patch.object(resume.batch, 'report'))

    def test_restart_and_repeat_preserve_completed_job_and_failed_attempt(self):
        self.current.rename(self.archive)  # interrupted between rename and ledger save
        resume.recover(self.root, self.ledger)
        resume.recover(self.root, self.ledger)
        jobs = resume.a.read(self.run / 'batch.json')['jobs']
        self.assertEqual(jobs[0], self.manifest['jobs'][0])
        self.assertEqual((jobs[1]['status'], jobs[1]['tracking_seed']), ('pending', 123))
        self.assertNotIn('initial_request', jobs[1])
        self.assertEqual(len(jobs[1]['initial_request_history']), 1)
        self.assertEqual(resume.a.digest(self.archive / 'request.json'),
                         jobs[1]['initial_request_history'][0]['request_sha256'])

    def test_response_or_uncertain_status_cannot_be_reset(self):
        resume.a.write(self.current / 'response_http.json', {'status': 200})
        with self.assertRaises(ValueError):
            resume.recover(self.root, self.ledger)
        resume.a.write(self.current / 'response_http.json', {'status': 504})
        resume.a.write(self.current / 'response.json', {'choices': []})
        with self.assertRaises(ValueError):
            resume.recover(self.root, self.ledger)
        self.assertFalse(self.archive.exists())
        self.assertEqual(resume.a.read(self.run / 'batch.json'), self.manifest)
