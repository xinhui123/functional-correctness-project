"""Audit one timed-out GPT-5 repair and retain its consumed attempt slot.

Offline only. Never replay that request, erase its possible charge or regenerate
the returned initial design. The user's next Run advances to review two.
"""
import argparse
import copy
from contextlib import ExitStack
from datetime import datetime
import json
from pathlib import Path
import shutil

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import buildarena_gpt_matrix as campaign
import bounded_openrouter as http
import experiment_api

PATCHES={
 'buildarena_adaptive.py':('b7bdf0d2e8154a6e88d9dc12f5c6cc40fffc3f8acde696e690101b4562c20168','c278e89040b2b70b9cb758aa40bdf41e1b68539399209d369be6ffa118e577aa'),
 'buildarena_adaptive_batch.py':('d3532d38a64b9f525c8740f29d35d08ba10685d398527c28d2e7a6b8b983ff9b','32eea9526ebee00031727767453806b977e18c1a543ec5f6d891af2ff49325e9'),
 'buildarena_gpt_matrix.py':('2db846364527b7da654473cdd1265e3bd52fef6ff146efd6e6925f88cbc6d4a0','81bda11c6c83d8e4c014fd72c23900402b8df2121fc8637f60fbe3c51915ddb3')}
HTTP_SHA='0b177fc7eda05098e261854c4e03ee676d8da746411b8659ad7356e592c69077'
# The newer transport retains single-attempt behavior outside the opt-in agent campaign.
HTTP_VERSIONS=(HTTP_SHA,'3cb5251b80b2cf4e72a7920bc8f0334469edb3e312ddb4990ad09b91d2a870d5')
PATCHES['bounded_openrouter.py']=HTTP_VERSIONS


def migrate(manifest):
 m=copy.deepcopy(manifest)
 for field in ('source_hashes','implementation_hashes'):
  for path,expected in m.get(field,{}).items():
   file=Path(path).resolve();patch=PATCHES.get(file.name)
   actual=a.digest(file)
   if actual==expected:continue
   if file.parent==Path(__file__).resolve().parent and patch:
    old,new=patch
    if expected not in (old,new) or actual!=new:raise ValueError('Unknown transport patch: '+path)
    m[field][path]=new
   else:raise ValueError('Unrelated pinned source changed: '+path)
 if a.digest(http.__file__) not in HTTP_VERSIONS:raise ValueError('Bounded transport changed.')
 return m


def enable(m):
 m.update(http_transport=http.PROFILE,http_total_timeout=900)
 m['implementation_hashes'][str(Path(http.__file__).resolve())]=a.digest(http.__file__)


def assert_timeout(child,m,batch_manifest):
 if m['model']!='openai/gpt-5' or m['decision_policy']!='gpt_only' or m['reviews_used']!=1 or m['max_rounds']!=3:
  raise ValueError('Expected first GPT-only repair with the original three-attempt limit.')
 if len(m['revisions'])!=1 or m['revisions'][0]['status']!='construction_failed':
  raise ValueError('This recovery cannot reset physical/construction state.')
 if len(m['requests'])!=1 or len(m['reviews'])!=1:raise ValueError('Unexpected review history.')
 q=m['requests'][0];review=m['reviews'][0]
 if (q['name']!='review_01_sol' or q['status']!='unresolved_or_invalid' or q['model']!='openai/gpt-5'
     or review.get('completed') or review['round']!=1 or q.get('usage') is not None):
  raise ValueError('Not the recognized unresolved repair.')
 if 'httpx.ReadTimeout' not in batch_manifest.get('error',''):raise ValueError('No saved ReadTimeout traceback.')
 folder=Path(child)/'requests'/q['name']
 if any((folder/n).exists() for n in ('response.json','response.txt')):
  raise ValueError('Saved response exists; recover it instead of consuming a missing-response slot.')
 if a.digest(folder/'request.json')!=q['request_sha256']:raise ValueError('Timed-out request changed.')
 payload=a.read(folder/'request.json')
 model='gpt-5' if experiment_api.provider_for(m)=='openai' else 'openai/gpt-5'
 if payload['model']!=model or payload.get('stream') is not False or 'reasoning' in payload or 'reasoning_effort' in payload:
  raise ValueError('Unexpected original inference condition.')
 if a.digest(Path(child)/'seed_design.json')!=m['seed_design_sha256']:raise ValueError('Initial program changed.')
 return q,review


def recover(run,apply=False):
 run=Path(run).resolve()
 with ExitStack() as stack:
  for lock in (a.STORE/'gpt_matrix_runner',a.STORE/'batch_runner',a.STORE):
   (lock/'physics_evaluation').mkdir(parents=True,exist_ok=True)
   stack.enter_context(a.console.exclusive_runner(lock))
  parent=migrate(a.read(run/'campaign.json'))
  if parent['model']!='openai/gpt-5' or [(g['category'],g['level']) for g in parent['groups']]!=list(campaign.SETTINGS):
   raise ValueError('Unexpected campaign.')
  batches=[];children=[];candidate=[];sealed={}
  for number,g in enumerate(parent['groups'],1):
   directory=Path(g['run']).resolve()
   if g['mode']!='fresh' or not directory.is_relative_to(run/'settings'):raise ValueError('Unexpected setting path.')
   bm=migrate(a.read(directory/'batch.json'));batch.verify(directory,bm);batches.append((number,directory,bm))
   for j in bm['jobs']:
    child=Path(j['run']);manifest_path=child/'manifest.json'
    if not manifest_path.exists():
     if j.get('initial_request'):raise ValueError('Unresolved initial attempt in another design.')
     continue
    cm=migrate(a.read(manifest_path));a.verify(child,cm)
    if cm['status']!='running':raise ValueError('Expected the known stopped-in-request trajectory.')
    q,review=assert_timeout(child,cm,bm);candidate.append((j,child,cm,q,review))
    for root in child.iterdir():
     if root.is_dir() and (root.name.startswith('initial_generation') or root.name in ('requests','revisions')):
      for p in root.rglob('*'):
       if p.is_file():sealed[str(p)]=a.digest(p)
    children.append((number,j['design'],child,cm))
  if len(candidate)!=1:raise ValueError('Expected exactly one known timed-out repair.')
  job,child,cm,q,review=candidate[0]
  if (cm['category'],cm['level'],job['design'])!=('lift','soft',1):raise ValueError('Unexpected interrupted design.')
  proof=dict(campaign=str(run),child=str(child),request=q['name'],reasoning='UNCHANGED: no reasoning override',
             action='Mark timed-out review complete as an infrastructure failure, retaining its used request slot. Next user Run starts review two.',
             billing='Initial returned usage preserved. Timed-out repair and earlier interrupted initial remain unknown.',
             api_calls=0,physics_tests=0,remaining_repair_attempts=2)
  if not apply:print(json.dumps(dict(validated=True,**proof),indent=2));return
  backup=run/'recovery'/('timeout_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'));backup.mkdir(parents=True)
  shutil.copyfile(run/'campaign.json',backup/'campaign.json')
  for n,d,_ in batches:shutil.copyfile(d/'batch.json',backup/f'batch_{n:02}.json')
  for n,i,c,_ in children:shutil.copyfile(c/'manifest.json',backup/f'batch_{n:02}_design_{i:02}.json')
  a.write(backup/'receipt.json',dict(at=a.now(),sealed_artifacts=sealed,patches=PATCHES,http_sha256=a.digest(http.__file__),**proof))
  q.update(status='unresolved_timeout',error_type='ReadTimeout',billing_status='unknown')
  for line in (child/'events.jsonl').read_text(encoding='utf-8').splitlines():
   event=json.loads(line)
   if event.get('event')=='request_ended' and event.get('name')==q['name']:
    q['seconds']=(datetime.fromisoformat(event['at'])-datetime.fromisoformat(q['started'])).total_seconds()
    q['timing_source']='saved_request_ended_event'
  review.update(completed=a.now(),recovered='ReadTimeout consumed this bounded attempt; no duplicate repair submitted.',
                repair_error='Network ReadTimeout returned no usable repair. This is not a measured physical failure; its request slot and unknown billing are retained.')
  cm.setdefault('infrastructure_consumed_attempts',[]).append(dict(round=1,request=q['name'],error_type='ReadTimeout',
       output_received=False,note='Only two of the original three repair request slots remain; distinguish this from completed model reviews.'))
  cm['status']='planned';job['status']='adaptive_ready'
  migration=dict(at=a.now(),backup=str(backup),transport=http.PROFILE,total_seconds=900,reasoning_unchanged=True)
  for _,_,c,saved in children:
   enable(saved);saved.setdefault('implementation_migrations',[]).append(migration);a.save(c,saved);a.verify(c,saved)
  for _,d,bm in batches:
   enable(bm);bm.setdefault('implementation_migrations',[]).append(migration)
   if bm['status']=='stopped_or_error':bm['status']='planned'
   batch.save(d,bm)
  parent['status']='planned';parent.setdefault('implementation_migrations',[]).append(migration)
  campaign.save(run,parent);campaign.verify(run,parent)
  if any(a.digest(p)!=sha for p,sha in sealed.items()):raise RuntimeError('Saved API/program artifacts changed.')
  print(json.dumps(dict(prepared=True,backup=str(backup),sealed_files=len(sealed),**proof),indent=2))


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-dir',required=True);p.add_argument('--apply',action='store_true')
 args=p.parse_args();recover(args.run_dir,args.apply)
