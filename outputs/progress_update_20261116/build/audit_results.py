"""Read-only audit and presentation data. Never runs a model or the game."""
from collections import Counter
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'code/scripts'))
import buildarena_adaptive as a
import buildarena_gpt_matrix as campaign

OUT=Path(__file__).parent
current=a.STORE/'gpt_matrix/sol_20261116_115402_365d'
manifest=a.read(current/'campaign.json')
old=ROOT/'outputs/buildarena/oneshot_matrix_20261105_1453ddf44b'
old_records=a.read(old/'physics_evaluation/evaluation.json')['records']
paired=a.STORE/'strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76'
jev=a.STORE/'batches/lift_hard_sol_20261113_175514_b68b'
groups=[];all_requests=[];raw_pairs=0;states=Counter();details=[]
source_hashes={}

def check(path, expected=None):
    digest=a.digest(path)
    if expected is not None and expected!=digest: raise ValueError('Artifact hash mismatch: '+str(path))
    source_hashes[str(path)]=digest

for group in manifest['groups']:
    run=Path(group['run']);bm=a.read(run/'batch.json');row=campaign.group_summary(run)
    initial=0;notes=[];local_requests=[];first_failed_builds=0
    for job in bm['jobs']:
        child=Path(job['run']);cm=a.read(child/'manifest.json');first,last=cm['revisions'][0],cm['revisions'][-1]
        initial+=first.get('analysis',{}).get('pass') is True
        first_failed_builds+=first['status']=='construction_failed'
        if job.get('initial_request'):local_requests.append(job['initial_request'])
        local_requests.extend(cm['requests'])
        check(child/'seed_design.json',cm['seed_design_sha256'])
        check(child/'manifest.json')
        for rev in cm['revisions']:
            states[rev['status']]+=1
            if rev['status']=='evaluated':
                check(Path(rev['capture_dir'])/'raw_telemetry.txt',rev['raw_sha256'])
                check(rev['csv_path'],rev['csv_sha256']);raw_pairs+=1
        program=a.read(last['design_path'])
        details.append(dict(task=group['category'],level=group['level'],design=job['design'],run=str(child),
            origin=group['mode'],initial_pass=first.get('analysis',{}).get('pass') is True,
            final_pass=last.get('analysis',{}).get('pass') is True,repairs=cm['reviews_used'],
            final_status=last['status'],parts=last.get('parts'),analysis=last.get('analysis',{}),
            diagnosis=program.get('repair_notes',{}).get('diagnosis'),
            changed_components=program.get('repair_notes',{}).get('changed_components',[])))
    if group['mode']=='fresh':all_requests.extend(local_requests)
    historical=[r for r in old_records if r['model']==a.MODEL and r['category']==group['category'] and r['level']==group['level']]
    assert len(historical)==5
    old_pass=sum(r.get('analysis',{}).get('pass') is True for r in historical)
    row.update(origin=group['mode'],initial_passes=initial,final_passes=round(row['success_percent']/20),
               old_oneshot_passes=old_pass,old_oneshot_success=old_pass*20,
               initial_construction_failures=first_failed_builds,
               repair_calls=sum('review_' in q.get('name','') and q.get('model')==a.MODEL for q in local_requests),
               prompt_tokens=sum(q.get('usage',{}).get('prompt_tokens',0) for q in local_requests),
               completion_tokens=sum(q.get('usage',{}).get('completion_tokens',0) for q in local_requests),
               api_seconds=sum(q.get('seconds',0) for q in local_requests))
    groups.append(row)

fresh=[g for g in groups if g['origin']=='fresh']
task_rows=[]
for task in ('lift','support','transport'):
    rows=[g for g in fresh if g['category']==task]
    task_rows.append(dict(task=task,n=sum(r['requested'] for r in rows),
        initial_passes=sum(r['initial_passes'] for r in rows),final_passes=sum(r['final_passes'] for r in rows),
        repairs=sum(r['repair_calls'] for r in rows),cost=str(sum((Decimal(r['reported_cost_usd']) for r in rows),Decimal(0)))))

def paired_row(run):
    m=a.read(run/'batch.json');s=campaign.group_summary(run);req=[];rounds=[]
    for j in m['jobs']:
        cm=a.read(Path(j['run'])/'manifest.json');req.extend(cm['requests']);rounds.append(cm['reviews_used'])
    costs=[Decimal(str(q['usage']['cost'])) for q in req]
    return dict(parts=s['mean_final_parts'],success=s['success_percent'],height=s['mean_indicator'],
        repairs=rounds,repair_api_calls=len(req),gpt_calls=sum(q['model']==a.MODEL for q in req),
        jev_calls=sum(q['model']==a.DECIDER for q in req),repair_cost=str(sum(costs,Decimal(0))))

for j in a.read(paired/'batch.json')['jobs']:
    source_job=next(x for x in a.read(jev/'batch.json')['jobs'] if x['design']==j['design'])
    c0=a.read(Path(j['run'])/'manifest.json');c1=a.read(Path(source_job['run'])/'manifest.json')
    assert c0['seed_design_sha256']==c1['seed_design_sha256']
    assert c0['prompt_sha256']==c1['prompt_sha256']

cost=sum((Decimal(q['usage']['cost']) if isinstance(q['usage']['cost'],str) else Decimal(str(q['usage']['cost'])) for q in all_requests),Decimal(0))
pending=a.read(a.STORE/'gpt_matrix/gpt5_20261116_115408_6df5/campaign.json')
data=dict(as_of='16 November 2026',groups=groups,task_rows=task_rows,designs=details,
          fresh=dict(n=40,initial_passes=sum(g['initial_passes'] for g in fresh),final_passes=sum(g['final_passes'] for g in fresh),
              cost=str(cost),api_calls=len(all_requests),repair_calls=sum(g['repair_calls'] for g in fresh),
              prompt_tokens=sum(q['usage'].get('prompt_tokens',0) for q in all_requests),
              completion_tokens=sum(q['usage'].get('completion_tokens',0) for q in all_requests),
              api_seconds=sum(q.get('seconds',0) for q in all_requests),
              elapsed_span_seconds=(datetime.fromisoformat(manifest['finished'])-datetime.fromisoformat(manifest['started'])).total_seconds()),
          full=dict(n=45,final_passes=sum(g['final_passes'] for g in groups),old_oneshot_passes=sum(g['old_oneshot_passes'] for g in groups)),
          paired=dict(gpt_only=paired_row(paired),jev=paired_row(jev)),
          gpt5_status=pending['status'],validated_raw_csv_pairs=raw_pairs,revision_states=dict(states),
          source_paths=dict(current=str(current),old_matrix=str(old),paired=str(paired),jev=str(jev),support=str(ROOT/'SUPPORT_RESULTS.md')),
          source_hashes=source_hashes)
assert data['fresh']['initial_passes']==21 and data['fresh']['final_passes']==32
assert data['fresh']['repair_calls']==40 and data['fresh']['api_calls']==80
assert cost==Decimal('8.1900580')
assert data['full']['final_passes']==36 and data['full']['old_oneshot_passes']==19
data['final_unbuilt']=[dict(task=d['task'],level=d['level'],design=d['design'],status=d['final_status'])
                      for d in details if d['final_status']!='evaluated']
(OUT/'data.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in data.items() if k in ('fresh','full','task_rows','paired','gpt5_status','validated_raw_csv_pairs','revision_states')},indent=2))
