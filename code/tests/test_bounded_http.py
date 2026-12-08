"""Offline HTTP deadline, progress, redaction and consumed-review recovery."""
import asyncio
from contextlib import redirect_stdout
import copy
import io
import json
from pathlib import Path
import selectors
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import httpx

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import bounded_openrouter as http
import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_gpt_matrix as campaign
import recover_gpt_repair_timeout as recovery
from test_one_shot_matrix import tiny


class TimerSelector(selectors.BaseSelector):
 """Mock HTTP uses timers only; forbid socket IO in the offline test runner."""
 def register(self,*args,**kwargs):raise AssertionError('Socket IO is forbidden in this offline test.')
 def unregister(self,*args,**kwargs):raise AssertionError('Socket IO is forbidden in this offline test.')
 def select(self,timeout=None):
  if timeout:time.sleep(timeout)
  return []
 def get_map(self):return {}
 def close(self):pass


class OfflineLoop(asyncio.SelectorEventLoop):
 # Windows' normal event loop creates a loopback socket pair during startup.
 # That is blocked in the tool sandbox. These mocked requests need no sockets.
 def __init__(self):super().__init__(selector=TimerSelector())
 def _make_self_pipe(self):pass
 def _close_self_pipe(self):pass
 def _write_to_self(self):pass


class Stream(httpx.AsyncByteStream):
 def __init__(self,chunks=None,keepalive=False):self.chunks=chunks;self.keepalive=keepalive;self.closed=False
 async def __aiter__(self):
  try:
   if self.keepalive:
    while True:
     yield b' ';await asyncio.sleep(.01)
   else:
    for chunk in self.chunks:yield chunk;await asyncio.sleep(0)
  finally:self.closed=True
 async def aclose(self):self.closed=True


class TransportTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup);self.directory=Path(self.temp.name)
  self.payload=dict(model='openai/gpt-5',messages=[dict(role='user',content='fixture')],stream=False,max_tokens=32768)
 def send(self,handler,**kwargs):
  with redirect_stdout(io.StringIO()),asyncio.Runner(loop_factory=OfflineLoop) as runner:
   return runner.run(http.send('https://example.invalid/chat',self.payload,'offline-secret',self.directory,transport=httpx.MockTransport(handler),**kwargs))
 def test_success_one_post_unchanged_inference_and_no_canonical_partial(self):
  calls=[];before=copy.deepcopy(self.payload)
  async def handler(request):
   calls.append(request);return httpx.Response(200,json={'model':'openai/gpt-5','choices':[],'usage':{'cost':.1}})
  status,text=self.send(handler,total_seconds=2)
  self.assertEqual(status,200);self.assertEqual(len(calls),1);self.assertEqual(self.payload,before)
  self.assertNotIn('reasoning',json.loads(calls[0].content));self.assertFalse(json.loads(calls[0].content)['stream'])
  self.assertEqual(json.loads(text)['usage']['cost'],.1)
  self.assertTrue((self.directory/'response.partial').exists());self.assertFalse((self.directory/'response.json').exists())
  self.assertEqual(a.read(self.directory/'http_progress.json')['http_status'],200)
 def test_keepalive_bytes_cannot_extend_overall_deadline(self):
  stream=Stream(keepalive=True);calls=[]
  async def handler(request):calls.append(request);return httpx.Response(200,stream=stream)
  began=time.monotonic()
  with self.assertRaises(http.OverallRequestTimeout):self.send(handler,total_seconds=.08,progress_seconds=.015)
  self.assertLess(time.monotonic()-began,3);self.assertEqual(len(calls),1);self.assertTrue(stream.closed)
  state=a.read(self.directory/'http_progress.json');self.assertGreater(state['received_bytes'],0)
  self.assertEqual(state['error_type'],'OverallRequestTimeout');self.assertFalse((self.directory/'response.json').exists())
 def test_deadline_also_covers_wait_for_headers(self):
  calls=[]
  async def handler(request):calls.append(request);await asyncio.sleep(60)
  with self.assertRaises(http.OverallRequestTimeout):self.send(handler,total_seconds=.05)
  self.assertEqual(len(calls),1);self.assertEqual(a.read(self.directory/'http_progress.json')['received_bytes'],0)
 def test_partial_echoed_secrets_and_headers_are_sanitized(self):
  async def handler(request):
   return httpx.Response(200,headers={'x-request-id':'offline-secret','authorization':'offline-secret'},stream=Stream([b'{"echo":"offline-',b'secret"}']))
  self.send(handler,total_seconds=2)
  for path in self.directory.iterdir():self.assertNotIn('offline-secret',path.read_text())
  self.assertEqual(http.safe_bytes(b'prefix offline-', 'offline-secret'),b'prefix [REDACTED_PARTIAL]')
  self.assertNotIn('authorization',a.read(self.directory/'response_http.json')['headers'])
 def test_http_error_is_returned_once_without_retry(self):
  calls=[]
  async def handler(request):calls.append(request);return httpx.Response(503,json={'error':'fixture'})
  status,_=self.send(handler,total_seconds=2);self.assertEqual((status,len(calls)),(503,1))


class TimeoutRecoveryTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  self.addCleanup(patch.stopall);patch.object(a,'STORE',self.root/'observer').start();patch.object(campaign,'STORE',self.root/'campaigns').start()
  patch.object(batch,'print_estimate').start();patch.object(campaign,'print_estimate').start()
  with redirect_stdout(io.StringIO()):self.run,self.parent=campaign.plan(model='openai/gpt-5')
  self.directory=Path(self.parent['groups'][0]['run']);self.bm=a.read(self.directory/'batch.json');self.job=self.bm['jobs'][0]
  self.child=Path(self.job['run']);initial=self.child/'initial_generation';initial.mkdir()
  body=dict(model='openai/gpt-5',usage={'cost':.1},choices=[dict(finish_reason='stop',message={'content':json.dumps(tiny())})])
  a.write(initial/'response.json',body);self.job['initial_request']=dict(model='openai/gpt-5',name='initial_generation',status='returned',usage={'cost':.1})
  def build(c,m,index,design):
   m['revisions'].append(dict(index=0,id='fixture',status='construction_failed',design_path=str(c/'seed_design.json'),error='fixture geometry failure'));a.save(c,m)
  with patch.object(a,'build_revision',side_effect=build):batch.initialize_child(self.directory,self.bm,self.job,body)
  self.cm=a.read(self.child/'manifest.json');self.cm.update(status='running',reviews_used=1,reviews=[dict(round=1,input_revision=0)])
  self.payload=dict(model='openai/gpt-5',stream=False,max_tokens=32768,messages=[dict(role='user',content=[dict(type='text',text='fixture repair')])])
  _,wire=a.experiment_api.chat_request('openai',self.payload)
  folder=self.child/'requests/review_01_sol';a.write(folder/'request.json',wire);a.write(folder/'started.json',{'fixture':True})
  self.cm['requests']=[dict(name='review_01_sol',model='openai/gpt-5',status='unresolved_or_invalid',started='2026-11-17T03:49:42+00:00',request_sha256=a.digest(folder/'request.json'))]
  (self.child/'events.jsonl').write_text(json.dumps(dict(at='2026-11-17T04:56:54+00:00',event='request_ended',name='review_01_sol'))+'\n')
  a.save(self.child,self.cm);self.bm.update(status='stopped_or_error',error='httpx.ReadTimeout: fixture');batch.save(self.directory,self.bm)
  self.parent['status']='stopped_or_error';campaign.save(self.run,self.parent)
 def test_timeout_slot_retained_initial_reused_and_only_two_further_repairs(self):
  files={p:a.digest(p) for root in ('initial_generation','requests') for p in (self.child/root).rglob('*') if p.is_file()}
  with patch('httpx.AsyncClient') as network,redirect_stdout(io.StringIO()):recovery.recover(self.run,True)
  network.assert_not_called();cm=a.read(self.child/'manifest.json')
  self.assertEqual((cm['reviews_used'],len(cm['requests'])),(1,1));self.assertTrue(cm['reviews'][0]['completed'])
  self.assertEqual(cm['requests'][0]['status'],'unresolved_timeout');self.assertEqual(cm['http_total_timeout'],900)
  self.assertEqual(files,{p:a.digest(p) for p in files});self.assertEqual(len(cm['revisions']),1)
  campaign.verify(self.run,a.read(self.run/'campaign.json'))
  reply=(200,json.dumps(dict(model='openai/gpt-5',usage={'cost':.2},choices=[])))
  with patch.object(http,'post_json',return_value=reply) as send,redirect_stdout(io.StringIO()):
   a.request(self.child,cm,'review_02_sol','https://example.invalid/chat',self.payload,'offline-secret')
   a.request(self.child,cm,'review_03_sol','https://example.invalid/chat',self.payload,'offline-secret')
   with self.assertRaisesRegex(ValueError,'Hard per-model'):a.request(self.child,cm,'review_04_sol','https://example.invalid/chat',self.payload,'offline-secret')
  self.assertEqual(send.call_count,2);self.assertNotIn('reasoning',send.call_args.args[1])
 def test_existing_response_or_non_timeout_cannot_consume_slot(self):
  folder=self.child/'requests/review_01_sol';a.write(folder/'response.json',{'fixture':True})
  with self.assertRaisesRegex(ValueError,'Saved response'):recovery.assert_timeout(self.child,self.cm,self.bm)
  (folder/'response.json').unlink()
  with self.assertRaisesRegex(ValueError,'ReadTimeout'):recovery.assert_timeout(self.child,self.cm,dict(self.bm,error='other error'))
 def test_active_lock_or_unrelated_patch_blocks_recovery(self):
  with patch.object(a.console,'exclusive_runner',side_effect=RuntimeError('active runner')):
   with self.assertRaisesRegex(RuntimeError,'active runner'):recovery.recover(self.run,True)
  cm=copy.deepcopy(self.cm);cm['implementation_hashes'][str(Path(a.__file__).resolve())]='unknown'
  with self.assertRaisesRegex(ValueError,'Unknown transport patch'):recovery.migrate(cm)


if __name__=='__main__':unittest.main()
