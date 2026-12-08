"""Offline tests for the standalone bounded GPT-5 hello script."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import test_gpt5_hello as hello


class HelloTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  self.addCleanup(patch.stopall);patch.object(hello,'STORE',self.root).start()
  patch.object(hello.experiment_api,'api_key',return_value='offline-key').start()
 def test_one_gpt5_hello_call_with_normal_reasoning_and_small_cap(self):
  body=json.dumps(dict(model='openai/gpt-5',id='fixture',usage={'cost':.001},choices=[dict(finish_reason='stop',message={'content':'Hello!'})]))
  with patch.object(hello,'post_json',return_value=(200,body)) as send,redirect_stdout(io.StringIO()) as output:
   self.assertEqual(hello.main([]),0)
  send.assert_called_once();payload=send.call_args.args[1]
  self.assertEqual(payload['model'],'gpt-5');self.assertEqual(payload['messages'],[dict(role='user',content='hello')])
  self.assertEqual(payload['max_completion_tokens'],2048);self.assertNotIn('reasoning',payload)
  self.assertEqual(send.call_args.kwargs['total_seconds'],180)
  self.assertIn('Reply: Hello!',output.getvalue());self.assertNotIn('offline-key',output.getvalue())
 def test_http_failure_is_not_retried_and_echoed_key_is_redacted(self):
  with patch.object(hello,'post_json',return_value=(402,'offline-key')) as send,redirect_stdout(io.StringIO()) as output:
   self.assertEqual(hello.main([]),1)
  send.assert_called_once();self.assertNotIn('offline-key',output.getvalue())
  for p in self.root.rglob('*.txt'):self.assertNotIn('offline-key',p.read_text())
 def test_timeout_does_not_retry(self):
  with patch.object(hello,'post_json',side_effect=TimeoutError('offline-key')) as send,redirect_stdout(io.StringIO()) as output:
   self.assertEqual(hello.main(['--timeout','30']),1)
  send.assert_called_once();self.assertNotIn('offline-key',output.getvalue());self.assertIn('Billing may be unknown',output.getvalue())
 def test_empty_length_limited_reply_is_not_reported_as_success(self):
  body=json.dumps({'choices':[{'finish_reason':'length','message':{'content':''}}]})
  with patch.object(hello,'post_json',return_value=(200,body)) as send,redirect_stdout(io.StringIO()) as output:
   self.assertEqual(hello.main([]),2)
  send.assert_called_once();self.assertIn('HTTP succeeded but no visible reply',output.getvalue())


if __name__=='__main__':unittest.main()
