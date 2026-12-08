"""Summarize saved matrix generation and expose per-condition manifests offline."""
import argparse
import csv
from decimal import Decimal
import json
from pathlib import Path
import shutil

import buildarena_one_shot_matrix as matrix


def mean(values):
    return sum(values)/len(values) if values else None


def report(run):
    manifest=matrix.load(run/'manifest.json')
    rows=[];details=[];structures=[]
    for model in manifest['models']:
        for category in matrix.CATEGORIES:
            for level in matrix.LEVELS:
                jobs=[j for j in manifest['jobs'] if j['model']==model and j['category']==category and j['level']==level]
                returned=[j for j in jobs if j.get('http_status')==200 and j.get('usage')]
                exported=[j for j in jobs if j['status']=='ready_for_simulation']
                resolved=sum(j['status'] in matrix.TERMINAL for j in jobs)
                row=dict(model=model,task=category,level=level,requested=len(jobs),
                         responses=len(returned),exported=len(exported),failed=resolved-len(exported),unresolved=len(jobs)-resolved,
                         mean_parts_exported=mean([j['parts'] for j in exported]),
                         api_calls=sum(j.get('attempted_requests',0) for j in jobs),
                         mean_input_tokens=mean([j['usage']['prompt_tokens'] for j in returned]),
                         mean_output_tokens=mean([j['usage']['completion_tokens'] for j in returned]),
                         mean_reasoning_tokens=mean([j['usage'].get('completion_tokens_details',{}).get('reasoning_tokens',0) for j in returned]),
                         mean_api_seconds=mean([j['api_seconds'] for j in returned]),
                         reported_cost_usd=str(sum(Decimal(str(j['reported_cost_usd'])) for j in jobs if j.get('reported_cost_usd') is not None)),
                         physical_evaluations=0,physical_success_rate=None,mean_physical_indicator=None)
                rows.append(row)
                model_short='g5' if model==matrix.MODELS[0] else 'sol'
                for job in exported:
                    source=Path(job['machine_bsg'])
                    destination=run/'exports'/model_short/category/level/f'design_{job["design"]:02}.bsg'
                    destination.parent.mkdir(parents=True,exist_ok=True)
                    if destination.exists():
                        if matrix.single.sha(destination)!=matrix.single.sha(source):
                            raise ValueError('Existing export differs; refusing overwrite: '+str(destination))
                    else:
                        shutil.copyfile(source,destination)
                    structures.append(dict(model=model,task=category,level=level,design=job['design'],
                                           machine_id=job['machine_id'],parts=job['parts'],
                                           export_bsg=str(destination),source_bsg=str(source),
                                           sha256=matrix.single.sha(destination)))
                target=run/'conditions'/f'{model_short}_{category}_{level}';target.mkdir(parents=True,exist_ok=True)
                condition=dict(status='generation_finished' if resolved==len(jobs) else 'generation_incomplete',
                               run=str(target),parent_batch=str(run),model=model,task=category+'/'+level,
                               n_sample=len(jobs),machine_project=jobs[0]['machine_project'],designs=jobs,
                               one_shot=True,rsi=False,source_commit=manifest['source_commit'],
                               source_sha256=manifest['source_sha256'],runner_sha256=manifest['runner_sha256'],
                               requests_attempted=row['api_calls'],ready_for_simulation=len(exported),
                               total_reported_cost_usd=row['reported_cost_usd'],
                               note='Saved matrix outputs only; physical performance has not been evaluated for this batch.')
                matrix.write_json(target/'manifest.json',condition)
                for job in jobs:
                    usage=job.get('usage') or {}
                    details.append(dict(model=model,task=category,level=level,design=job['design'],id=job['id'],
                                        status=job['status'],parts=job.get('parts'),api_calls=job.get('attempted_requests',0),
                                        input_tokens=usage.get('prompt_tokens'),output_tokens=usage.get('completion_tokens'),
                                        reasoning_tokens=usage.get('completion_tokens_details',{}).get('reasoning_tokens'),
                                        api_seconds=job.get('api_seconds'),processing_seconds=job.get('processing_seconds'),
                                        reported_cost_usd=job.get('reported_cost_usd'),
                                        machine_json=job.get('machine_json'),machine_bsg=job.get('machine_bsg'),
                                        control_path=job.get('control_path'),directory=job['directory'],error=job.get('error')))
    for name,items in [('generation_summary.csv',rows),('per_design_generation.csv',details),('structure_index.csv',structures)]:
        if not items:continue
        with (run/name).open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(items[0]));writer.writeheader();writer.writerows(items)
    matrix.write_json(run/'generation_summary.json',dict(batch=str(run),status=manifest['status'],rows=rows))
    headers=['Model','Task','Level','n','Exported','Failed','Unresolved','Mean exported parts','Mean input','Mean output','Mean API seconds','Reported USD']
    text='# One shot matrix generation results\n\n'
    text+='All requested attempts are retained. Exported means the original geometry executor completed; it does not imply physical success. No Besiege simulations have run for this batch.\n\n'
    text+='| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'
    for row in rows:
        values=[row[k] for k in ('model','task','level','requested','exported','failed','unresolved','mean_parts_exported','mean_input_tokens','mean_output_tokens','mean_api_seconds','reported_cost_usd')]
        text+='| '+' | '.join('N/A' if v is None else f'{v:.2f}' if isinstance(v,float) else str(v) for v in values)+' |\n'
    text+='\nToken and API-time means use returned responses, including parse/construction failures. Mean exported parts is conditional on successful export; it is not the paper\'s physical-evaluation mean-parts metric. Output includes reasoning. Reported costs may be incomplete if a response has no cost field or billing remains unresolved.\n\n'
    text+='Per-condition manifests are in conditions/. Native game files are grouped in exports/<model>/<task>/<level>/; structure_index.csv maps every copy to the original and its checksum. Exact prompts are in prompts/; raw responses, construction histories, controls, component/assembly traces and errors are in designs/. The root manifest remains the authoritative generation state.\n'
    (run/'generation_summary.md').write_text(text,encoding='utf-8')
    print('Summary:',run/'generation_summary.md')
    print('Resolved:',sum(j['status'] in matrix.TERMINAL for j in manifest['jobs']), '/',manifest['requested_designs'])
    print('Exported:',sum(r['exported'] for r in rows),'; recorded USD',manifest['reported_cost_usd'])
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',type=Path,required=True)
    args=parser.parse_args();report(args.run_dir.resolve())
