"""Generate the 2-model x 9-task one-shot matrix with inspectable saved jobs.

plan prints prices without inference; run sends one request per pending design.
No repair calls, HTTP retries, detached process, or Besiege input is performed.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import chdir, redirect_stdout
from datetime import datetime, timezone
from decimal import Decimal
import csv
import inspect
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import traceback
import uuid
import xml.etree.ElementTree as ET

import buildarena_one_shot as single
import experiment_api

# Shared single-response adaptation; original roles remain provenance.
prompts=single.prompts

ROOT=single.ROOT
BASE=single.BASE
MODELS=('openai/gpt-5','openai/gpt-6.1-sol')
CATEGORIES=('transport','support','lift')
LEVELS=('soft','medium','hard')
ASSEMBLY_OPS=('add_machine','connect_blocks','shift_machine','rotate_machine',
              'get_block_details','get_machine_summary')
TERMINAL={'ready_for_simulation','construction_failed','generation_error','api_error','network_error'}


def now():
    return datetime.now(timezone.utc).isoformat()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path,data):
    # Windows indexers/readers can briefly hold a file during atomic replacement.
    # These retries only save local artifacts; HTTP requests are never retried.
    for attempt in range(8):
        try:
            single.write(path,data)
            return
        except PermissionError:
            if attempt==7:
                raise
            time.sleep(0.05*(attempt+1))


def api_catalog():
    import httpx
    with httpx.Client(timeout=30,follow_redirects=False) as client:
        response=client.get('https://openrouter.ai/api/v1/models')
        response.raise_for_status()
        return response.json()['data']


def prices_for(catalog,model):
    entry=next((e for e in catalog if e['id']==model),None)
    if entry is None:
        raise ValueError('Requested exact model not present in catalog: '+model)
    p=entry['pricing']
    return dict(input=str(Decimal(p['prompt'])),output=str(Decimal(p['completion'])),
                cache_write=str(Decimal(p.get('input_cache_write') or p['prompt'])),
                context_length=entry.get('context_length'),
                max_completion_tokens=entry.get('top_provider',{}).get('max_completion_tokens'),
                supported_parameters=entry.get('supported_parameters',[]),
                source='https://openrouter.ai/api/v1/models',checked=now())


def task_prompt(category,level):
    """Preserve task/detail while adapting source dialogue to one response."""
    import yaml
    Machine,Blocks,available,_=single.upstream()
    from spatial.build import Assembly
    config=yaml.safe_load((BASE/'prompt.yaml').read_text(encoding='utf-8'))
    settings=list(yaml.safe_load_all((BASE/'levels.yaml').read_text(encoding='utf-8')))
    task=next(s['task'] for s in settings if s and s.get('category')==category and s.get('level')==level)
    inventory=Blocks()()
    raw_roles=prompts.source_roles(config,category=='transport')
    roles={name:text.replace('{available_blks}',inventory) for name,text in raw_roles.items()}
    engineering,_=prompts.engineering_sections(raw_roles,inventory)
    sections=[prompts.introduction(category,level)+task,*engineering]
    sections.append('ORIGINAL MACHINE API\n'+'\n\n'.join(
        name+str(inspect.signature(getattr(Machine,name)))+'\n'+prompts.api_doc(inspect.getdoc(getattr(Machine,name)))
        for name in single.ALLOWED))
    if category=='transport':
        sections.append('ORIGINAL CONTROL API\n'+'\n\n'.join(
            name+str(inspect.signature(getattr(Machine,name)))+'\n'+prompts.api_doc(inspect.getdoc(getattr(Machine,name)))
            for name in ('change_control_key','add_control_sequence','review_control_config')))
        storage=Blocks()
        powered={name:storage.get(name,'1').locomotion for name in available
                 if storage.get(name,'1').locomotion}
        sections.append('AVAILABLE POWERED BLOCK ACTIONS AND DEFAULT KEYS\n'+json.dumps(powered))
    modular=category=='lift' and level=='hard'
    if modular:
        sections.append('ORIGINAL ASSEMBLY API\n'+'\n\n'.join(
            name+str(inspect.signature(getattr(Assembly,name)))+'\n'+prompts.api_doc(inspect.getdoc(getattr(Assembly,name)))
            for name in ASSEMBLY_OPS))
    contract=(
        'FINAL ONE-SHOT OUTPUT CONTRACT\nReturn exactly one JSON object; no Markdown fences or other text. '
        'Include name, summary, expected_parts (positive integer), checks (short engineering statements), '
        'and the complete ordered construction operation arrays. '
        'Every operation is {"op":"allowed_method","params":{exact keyword arguments}}. '
        'Expand every block and connector explicitly. No Python, loops, omitted repetitions, placeholders '
        'or new tools. At most 2000 operations across the complete response. '
        'Use only the original available materials; do not construct evaluation ballast. '
        'Directions are x east, y north, z up. Face arguments accept original A-F letters or compass '
        'aliases east, west, north, south, up, down. Compass aliases are resolved from actual face normals '
        'by a deterministic adapter; it does not redesign placements. A-F can rotate with a block. '
        'shift_block.shift_real must contain three finite offsets each within [-0.5,0.5]. '
        'Geometry/collision checks stay enabled. A rejected action ends that construction attempt; no feedback is '
        'returned within this response. expected_parts includes all starting blocks and connectors, excludes '
        'evaluation ballast. Export is not a physics pass. '
        'Each independent component starts empty: its first operation is start exactly once (creates ID 1); '
        'successful attach_block_to/connect_blocks then consume IDs 2,3,... . '
        'Every single-machine operation list ends with get_machine_summary. '
    )
    if modular:
        contract+=(
            'For this Lift/hard task return components as exactly two objects in this order: '
            '{"name":"engine","summary":"...","expected_parts":N,"operations":[...]}, '
            '{"name":"chassis","summary":"...","expected_parts":N,"operations":[...]}. '
            'Build them independently using the MACHINE API above. '
            'Also return assembly_operations, a complete list using only the ASSEMBLY API. '
            'Start this list with two add_machine operations: use machine_id "engine" and then '
            '"chassis" as symbolic references to the just-built components. The adapter substitutes '
            'their file IDs only. Specify init_shift and init_rotation to position them; initial '
            'component blocks otherwise overlap. The engine blocks become A_1,A_2,... and chassis '
            'blocks B_1,B_2,... in assembly. Assembly connect_blocks consumes fresh connector IDs '
            '1,2,..., distinct from compound A_/B_ IDs. Include at least one actual Brace connecting '
            'engine to chassis; design all additional braces yourself. Do not call start on assembly '
            'or flatten both substructures into one machine. End assembly_operations with '
            'get_machine_summary. Top-level expected_parts counts the complete assembled structure. '
        )
    else:
        contract+=(
            'Return operations as the single complete MACHINE API list. Use one connected structure. '
            'For Support Lv.2/3 this selects one of the permitted up-to-three substructures. '
        )
    if category=='transport':
        contract+=(
            'In the same response return control_config and control_sequence, following the original '
            'CONTROLLER schema, using your generated block IDs. control_config is a nonempty list '
            'of {"block_id":ID,"action":"original_action_name","key":"Alpha1"}. '
            'control_sequence is a nonempty, time-sorted list of '
            '{"motion_action":"purpose","time":T,"key":"Alpha1","hold_for":D}. '
            'Use only keys bound by control_config and original actions on the identified powered '
            'blocks. Times must be finite, T>=0, D>0, T+D<=30. Repeated intervals for the same key '
            'must not overlap. No separate controller inference or feedback trials will be made. '
            'Do not place controls in the construction operation list. Cargo is supplied by the simulator. '
        )
    elif category=='lift':
        contract+='The original Lift simulator supplies its prescribed firing protocol; do not invent a different evaluation protocol. '
    else:
        contract+='The original Support simulator supplies placement, increasing ballast and test protocol. '
    contract+='Your complete output must fulfill the ORIGINAL TASK, not the syntax examples in the engineering requirements.'
    sections.append(contract)
    return '\n\n'.join(sections),roles,task


def parse_response(text,category,level):
    if text.strip().startswith('```'):
        text=text.strip().split('\n',1)[1].rsplit('```',1)[0]
    def reject(value):
        raise ValueError('Nonfinite JSON constant: '+value)
    design=json.loads(text,parse_constant=reject)
    if not isinstance(design,dict) or not isinstance(design.get('name'),str):
        raise ValueError('A JSON design object with a name is required.')
    if not isinstance(design.get('summary'),str) or type(design.get('expected_parts')) is not int or design['expected_parts']<1:
        raise ValueError('Design summary and positive expected_parts are required.')
    if category=='lift' and level=='hard':
        components=design.get('components')
        if not isinstance(components,list) or [c.get('name') for c in components]!=['engine','chassis']:
            raise ValueError('Lift/hard requires independent engine and chassis components, in that order.')
        for component in components:
            single.parse_design(json.dumps(component))
        ops=design.get('assembly_operations')
        if not isinstance(ops,list) or len(ops)<4:
            raise ValueError('Missing complete assembly_operations.')
        for item in ops:
            if not isinstance(item,dict) or set(item)!={'op','params'} or item['op'] not in ASSEMBLY_OPS or not isinstance(item['params'],dict):
                raise ValueError('Unsupported assembly operation.')
        if [o['op'] for o in ops[:2]]!=['add_machine','add_machine'] or [o['params'].get('machine_id') for o in ops[:2]]!=['engine','chassis']:
            raise ValueError('Assembly must first add engine, then chassis.')
        if sum(o['op']=='add_machine' for o in ops)!=2 or ops[-1]['op']!='get_machine_summary':
            raise ValueError('Exactly two components and a final assembly summary are required.')
        if len(ops)+sum(len(c['operations']) for c in components)>2000:
            raise ValueError('Complete response exceeds 2000 operations.')
        cross=[o for o in ops if o['op']=='connect_blocks' and o['params'].get('connector')=='Brace'
               and {str(o['params'].get(k,'')).split('_')[0] for k in ('block_a','block_b')}=={'A','B'}]
        if not cross:
            raise ValueError('Assembly needs an actual cross-component Brace operation.')
    else:
        single.parse_design(json.dumps(design))
    if category=='transport':
        validate_controls(design)
    return design


def validate_controls(design):
    config=design.get('control_config');sequence=design.get('control_sequence')
    if not isinstance(config,list) or not config or not isinstance(sequence,list) or not sequence:
        raise ValueError('Transport needs control_config and control_sequence in the same response.')
    keys=set()
    for entry in config:
        if not isinstance(entry,dict) or not {'block_id','action','key'}<=set(entry):
            raise ValueError('Malformed control binding.')
        key=entry['key']
        if not isinstance(key,str) or not (key in ('UpArrow','DownArrow','LeftArrow','RightArrow') or re.fullmatch(r'(Alpha|Keypad)[0-9]',key)):
            raise ValueError('Unsupported control key.')
        keys.add(key)
    previous=-1;intervals={}
    for entry in sequence:
        if not isinstance(entry,dict) or not {'time','key','hold_for'}<=set(entry):
            raise ValueError('Malformed control sequence.')
        t=entry['time'];duration=entry['hold_for'];key=entry['key']
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in (t,duration)):
            raise ValueError('Control times must be finite numbers.')
        if t<previous or t<0 or duration<=0 or t+duration>30 or key not in keys:
            raise ValueError('Control sequence violates timing or key constraints.')
        if key in intervals and t<intervals[key]:
            raise ValueError('Overlapping intervals for the same control key.')
        previous=t;intervals[key]=t+duration


def execute_assembly(design,project,mid,directory):
    from spatial.build import Assembly
    references={};component_results=[]
    for component in design['components']:
        target=directory/component['name'];target.mkdir()
        child_id=mid+('_e' if component['name']=='engine' else '_c')
        result=single.execute_program(component,project,child_id,target)
        component_results.append(dict(name=component['name'],**result))
        if result['status']!='ready_for_simulation':
            return dict(status='construction_failed',parts=sum(r.get('parts',0) for r in component_results),
                        components=component_results,error='An independent component could not be built.')
        references[component['name']]=child_id
    output=project/'machine'/mid;output.mkdir(parents=True,exist_ok=False)
    assembly=Assembly(name=mid,save_dir=str(output),db_path=str(project/'task_database.db'),do_collision=True)
    record=dict(status='construction_failed',parts=0,components=component_results,substructure_count=2)
    try:
        with (directory/'assembly_operations.jsonl').open('w',encoding='utf-8') as stream:
            for i,item in enumerate(design['assembly_operations'],1):
                op=item['op'];params=dict(item['params'])
                if op=='add_machine':
                    params['machine_id']=references[params['machine_id']]
                if op=='connect_blocks':
                    if params.get('connector') not in single.upstream()[3]:
                        raise ValueError('Unavailable connector material.')
                    for face,block in [('face_a','block_a'),('face_b','block_b')]:
                        params[face]=single.resolve_face(assembly,params[block],params[face])
                before=len(assembly.operation_history)
                function=getattr(assembly,op);inspect.signature(function).bind(**params)
                message=function(**params)
                ok=op in single.READ_ONLY or len(assembly.operation_history)==before+1
                stream.write(json.dumps(dict(index=i,op=op,requested_params=item['params'],executed_params=params,
                                             success=ok,output=message),default=str)+'\n');stream.flush()
                if not ok:
                    raise ValueError('Original assembly tool rejected operation '+str(i))
                record['operations_completed']=i
        assembly.to_file(str(output));ET.parse(output/f'{mid}.bsg')
        record.update(status='ready_for_simulation',parts=assembly.num_blocks,
                      declared_part_count_matches=assembly.num_blocks==design['expected_parts'],
                      machine_json=str(output/f'{mid}.json'),machine_bsg=str(output/f'{mid}.bsg'),
                      geometry_collision_checks=True,physics_pass=None)
    except Exception:
        record.update(parts=assembly.num_blocks,error=traceback.format_exc())
        assembly.save_operation_history(output/f'{mid}_partial.json')
    write_json(directory/'execution.json',record)
    return record


def execute_design(design,job,directory):
    project=Path(job['machine_project']);mid=job['machine_id']
    if job['category']=='lift' and job['level']=='hard':
        return execute_assembly(design,project,mid,directory)
    result=single.execute_program(design,project,mid,directory)
    if result['status']=='ready_for_simulation' and job['category']=='transport':
        Machine,_,_,_=single.upstream()
        machine=Machine(name=mid,save_dir=str(project/'machine'/mid),db_path=str(project/'task_database.db'))
        try:
            machine.from_file(result['machine_json'])
            with (directory/'control_operations.jsonl').open('w',encoding='utf-8') as stream:
                for binding in design['control_config']:
                    block=machine.blocks[str(binding['block_id'])]
                    if binding['action'] not in block.locomotion:
                        raise ValueError('Control action is not available on the selected block.')
                    message=machine.change_control_key(block_id=binding['block_id'],action=binding['action'],new_key=binding['key'])
                    if binding['key'] not in block.locomotion[binding['action']]:
                        raise ValueError('Original control tool rejected binding.')
                    stream.write(json.dumps(dict(binding=binding,result=message))+'\n')
                for command in design['control_sequence']:
                    before=len(machine.control_sequence)
                    message=machine.add_control_sequence(time=command['time'],key=command['key'],hold_for=command['hold_for'])
                    if len(machine.control_sequence)!=before+1:
                        raise ValueError('Original control tool rejected schedule.')
                    stream.write(json.dumps(dict(command=command,result=message))+'\n')
            control_path=directory/'control_1.json'
            write_json(control_path,{k:design[k] for k in ('control_config','control_sequence')})
            machine.to_file(str(project/'machine'/mid));ET.parse(result['machine_bsg'])
            result.update(control_path=str(control_path),control_validated=True)
        except Exception:
            result.update(status='construction_failed',error=traceback.format_exc(),control_validated=False)
        write_json(directory/'execution.json',result)
    return result


def plan(samples=5,max_tokens=32768,workers=4,catalog=None):
    stamp=datetime.now().strftime('%Y%m%d_%H%M')+uuid.uuid4().hex[:6]
    run=ROOT/'outputs/buildarena'/('oneshot_matrix_'+stamp);run.mkdir(parents=True)
    prices={model:experiment_api.openai_prices(model) if catalog is None else prices_for(catalog,model) for model in MODELS}
    if catalog is not None:
        for model in MODELS:
            prices[model]['cached_input']=experiment_api.openai_prices(model)['cached_input']
    tasks={};estimates=[];jobs=[]
    for category in CATEGORIES:
        for level in LEVELS:
            label=category+'_'+level
            directory=run/'prompts'/label;directory.mkdir(parents=True)
            prompt,roles,task=task_prompt(category,level)
            (directory/'combined_prompt.txt').write_text(prompt,encoding='utf-8')
            (directory/'task.txt').write_text(task,encoding='utf-8')
            write_json(directory/'source_role_prompts.json',roles)
            prompts.snapshot(directory,category,level)
            tasks[label]=dict(category=category,level=level,prompt=str(directory/'combined_prompt.txt'),
                              prompt_sha256=single.sha(directory/'combined_prompt.txt'),prompt_version=prompts.VERSION,roles=list(roles))
            for model in MODELS:
                p=prices[model]
                estimate=single.estimate_cost(prompt,p,samples,max_tokens)
                if p['context_length'] and estimate['conservative_input_token_allowance']+max_tokens>p['context_length']:
                    raise ValueError('Prompt/output allowance exceeds model context.')
                if p['max_completion_tokens'] and max_tokens>p['max_completion_tokens']:
                    raise ValueError('Completion cap exceeds catalog limit.')
                estimates.append(dict(model=model,task=label,**estimate))
                slug=re.sub(r'[^a-z0-9]+','-',model.rsplit('/',1)[-1].lower())
                project=ROOT/'baseline/BuildArena/datacache'/f'{category}_{level}_{slug}-oneshot_{stamp}'
                for sample in range(1,samples+1):
                    job_id=f'{"g5" if model==MODELS[0] else "sol"}_{label}_{sample:02}'
                    jobs.append(dict(id=job_id,model=model,category=category,level=level,design=sample,
                                     status='pending',machine_project=str(project),machine_id='mx'+uuid.uuid4().hex[:8],
                                     directory=str(run/'designs'/job_id),prompt=tasks[label]['prompt'],
                                     prompt_sha256=tasks[label]['prompt_sha256']))
    # Interleave models/tasks so monitoring reflects progress across the full matrix.
    jobs.sort(key=lambda j:(j['design'],CATEGORIES.index(j['category']),LEVELS.index(j['level']),MODELS.index(j['model'])))
    manifest=dict(prompt_version=prompts.VERSION,prompt_dependencies=prompts.metadata()['dependency_hashes'],schema='buildarena-one-shot-matrix-v1',status='planned',created=now(),run=str(run),
                  models=list(MODELS),categories=list(CATEGORIES),levels=list(LEVELS),samples_per_setting=samples,api_provider='openai',
                  requested_designs=len(jobs),max_tokens=max_tokens,workers=workers,prices=prices,estimates=estimates,
                  estimated_total_usd=str(sum(Decimal(e['planning_upper_estimate_usd']) for e in estimates)),
                  tasks=tasks,jobs=jobs,runner_sha256=single.sha(Path(__file__)),
                  dependency_runner_sha256=single.sha(Path(single.__file__)),
                  source_commit='c3005b90686ea6dae9a69a293e7f6395eae77c9c',
                  source_sha256={name:single.sha(BASE/name) for name in ('prompt.yaml','levels.yaml','spatial/build.py','spatial/utils.py')},
                  one_shot=True,rsi=False,http_retries=0,model_repairs=0,physics_tests=0,
                  deviations=['One combined prompt and one request per design; no intermediate agent turns or feedback.',
                    'Explicit complete JSON operation list; 2000-operation limit, 32768-token default output cap.',
                    'Original geometry methods; deterministic compass-face aliases; collision checks enabled.',
                    'Single structure except Lift/hard, which builds engine and chassis separately and uses original Assembly.',
                    'Transport controller included in the same prompt; exactly one control schedule, no three-trial optimization.',
                    'Provider default reasoning/sampling; no model-specific prompt tuning; construction completion is not physical success.'])
    save_manifest(run,manifest)
    print_estimate(manifest)
    print('Planned directory:',run,flush=True)
    return run,manifest


def print_estimate(manifest):
    print('COST ESTIMATE BEFORE INFERENCE',flush=True)
    for model in manifest['models']:
        amount=sum(Decimal(e['planning_upper_estimate_usd']) for e in manifest['estimates'] if e['model']==model)
        print(f'{model}: {manifest["samples_per_setting"]*9} designs; conservative planning estimate USD {amount}',flush=True)
    print('TOTAL: '+str(manifest['requested_designs'])+' one-shot requests; planning estimate USD '+manifest['estimated_total_usd'],flush=True)
    print('Estimate uses full output caps including reasoning and conservative input allowances. It is not an enforced dollar cap.',flush=True)


def save_manifest(run,manifest):
    manifest['updated']=now()
    manifest['counts']=dict(Counter(j['status'] for j in manifest['jobs']))
    manifest['attempted_requests']=sum(j.get('attempted_requests',0) for j in manifest['jobs'])
    manifest['reported_cost_usd']=str(sum(Decimal(str(j['reported_cost_usd'])) for j in manifest['jobs'] if j.get('reported_cost_usd') is not None))
    manifest['estimated_openai_cost_usd']=str(sum(Decimal(j['estimated_cost_usd']) for j in manifest['jobs'] if j.get('estimated_cost_usd') is not None))
    manifest['cost_missing_for_returned_requests']=sum(j.get('http_status')==200 and j.get('reported_cost_usd') is None and j.get('estimated_cost_usd') is None for j in manifest['jobs'])
    write_json(run/'manifest.json',manifest)
    rows=[]
    for model in manifest['models']:
        for category in CATEGORIES:
            for level in LEVELS:
                group=[j for j in manifest['jobs'] if j['model']==model and j['category']==category and j['level']==level]
                counts=Counter(j['status'] for j in group)
                rows.append(dict(model=model,task=category,level=level,n=len(group),
                                 resolved=sum(j['status'] in TERMINAL for j in group),
                                 exported=counts['ready_for_simulation'],failed=sum(counts[s] for s in TERMINAL-{'ready_for_simulation'}),
                                 pending=counts['pending'],in_flight=counts['requesting'],
                                 reported_cost_usd=str(sum(Decimal(str(j['reported_cost_usd'])) for j in group if j.get('reported_cost_usd') is not None))))
    with (run/'progress.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    text='# One-shot matrix generation\n\n'
    text+=f'Status: {manifest["status"]}; PID: {manifest.get("pid","not running")}; requests attempted: {manifest["attempted_requests"]}/{manifest["requested_designs"]}; reported cost USD {manifest["reported_cost_usd"]}.\n\n'
    text+='| Model | Task | Level | Requested | Resolved | Exported | Failed | Pending | In flight | USD |\n|---|---|---|---|---|---|---|---|---|---|\n'
    for row in rows:
        text+='| '+' | '.join(str(v) for v in row.values())+' |\n'
    text+='\nExports are construction results, not physics passes. Raw responses, programs and logs remain in designs/.\n'
    (run/'progress.md').write_text(text,encoding='utf-8')


def request_job(job,payload,key,endpoint=experiment_api.OPENROUTER+'/chat/completions'):
    """Network-only worker. Local geometry execution stays in the main thread."""
    import httpx
    directory=Path(job['directory'])
    started=time.monotonic()
    try:
        with httpx.Client(timeout=httpx.Timeout(900,connect=30),follow_redirects=False) as client:
            response=client.post(endpoint,json=payload,
                                 headers={'Authorization':'Bearer '+key})
        elapsed=time.monotonic()-started
        if response.status_code!=200:
            write_json(directory/'api_error.json',dict(http_status=response.status_code))
            return dict(status='api_error',http_status=response.status_code,api_seconds=elapsed,
                        error='HTTP '+str(response.status_code)+'; no retry sent. Remaining new requests halted.')
        body=response.text.replace(key,'[REDACTED]')
        (directory/'api_response.json').write_text(body,encoding='utf-8')
        return dict(status='api_returned',http_status=200,api_seconds=elapsed)
    except httpx.HTTPError:
        return dict(status='network_error',api_seconds=time.monotonic()-started,
                    error='Request failed; billing may be unresolved. No retry sent. Remaining new requests halted.')


def process_response(job):
    directory=Path(job['directory'])
    started=time.monotonic()
    try:
        data=load(directory/'api_response.json');usage=data.get('usage') or {}
        job.update(usage=usage,reported_cost_usd=usage.get('cost'),returned_model=data.get('model'),response_id=data.get('id'))
        if job.get('api_provider') == 'openai':
            job['estimated_cost_usd']=experiment_api.estimated_cost(usage,experiment_api.openai_prices(job['model']))
        choice=data['choices'][0];job['finish_reason']=choice.get('finish_reason')
        content=choice['message'].get('content') or ''
        (directory/'response.txt').write_text(content,encoding='utf-8')
        job['response_sha256']=single.sha(directory/'response.txt')
        if choice.get('finish_reason')=='length':
            raise ValueError('Response hit completion cap; retained without a retry.')
        design=parse_response(content,job['category'],job['level'])
        write_json(directory/'design.json',design)
        with (directory/'construction.log').open('w',encoding='utf-8') as stream,redirect_stdout(stream):
            job.update(execute_design(design,job,directory))
    except Exception:
        error=traceback.format_exc();(directory/'error.txt').write_text(error,encoding='utf-8')
        job.update(status='generation_error',error=error)
    job.update(processing_seconds=time.monotonic()-started,finished=now())
    write_json(directory/'job.json',job)


def verify_sources(manifest):
    for name,expected in manifest.get('prompt_dependencies',{}).items():
        if single.sha(Path(name))!=expected:raise ValueError('Prompt implementation changed after planning: '+name)
    if single.sha(Path(__file__))!=manifest['runner_sha256'] or single.sha(Path(single.__file__))!=manifest['dependency_runner_sha256']:
        raise ValueError('Runner changed after planning; make a new plan before sending requests.')
    for name,digest in manifest['source_sha256'].items():
        if single.sha(BASE/name)!=digest:
            raise ValueError('Pinned input source changed after planning: '+name)
    for task in manifest['tasks'].values():
        if single.sha(Path(task['prompt']))!=task['prompt_sha256']:
            raise ValueError('Planned prompt changed.')


def run_batch(run):
    manifest=load(run/'manifest.json');verify_sources(manifest)
    if (run/'STOP').exists():
        raise ValueError('STOP marker present; no requests sent.')
    if any(j['status']=='requesting' for j in manifest['jobs']):
        raise ValueError('Unresolved previous requests: inspect saved responses; refusing automatic paid retries.')
    pending=[j for j in manifest['jobs'] if j['status']=='pending']
    if not pending:
        print('No pending designs. No requests sent.');return
    print_estimate(manifest)
    provider=experiment_api.provider_for(manifest)
    key=experiment_api.api_key(provider)
    manifest.update(status='running',pid=os.getpid(),started=manifest.get('started',now()))
    save_manifest(run,manifest)
    print('RUNNING PID:',os.getpid(),'; directory:',run,flush=True)
    print('Monitor progress.md or use status --run-dir. Create STOP to stop new requests; active requests drain.',flush=True)
    iterator=iter(pending);active={};halt=False
    with ThreadPoolExecutor(max_workers=manifest['workers']) as pool:
        while True:
            while not halt and not (run/'STOP').exists() and len(active)<manifest['workers']:
                job=next(iterator,None)
                if job is None:break
                directory=Path(job['directory']);directory.mkdir(parents=True,exist_ok=False)
                payload=dict(model=job['model'],messages=[dict(role='user',content=Path(job['prompt']).read_text(encoding='utf-8'))],
                             max_tokens=manifest['max_tokens'],response_format=dict(type='json_object'),
                             provider=dict(allow_fallbacks=False,require_parameters=True))
                endpoint,payload=experiment_api.chat_request(provider,payload)
                write_json(directory/'request.json',payload)
                job.update(status='requesting',started=now(),attempted_requests=1,api_provider=provider)
                save_manifest(run,manifest)
                print('SEND',job['id'],flush=True)
                future=pool.submit(request_job,dict(job),payload,key,endpoint);active[future]=job
            if not active:break
            completed,_=wait(active,timeout=15,return_when=FIRST_COMPLETED)
            if not completed:
                save_manifest(run,manifest)
                continue
            for future in completed:
                job=active.pop(future)
                try:job.update(future.result())
                except Exception:
                    job.update(status='network_error',error='Unexpected request worker failure; do not retry automatically.')
                if job['status']=='api_returned':
                    process_response(job)
                else:
                    halt=True;job['finished']=now();write_json(Path(job['directory'])/'job.json',job)
                save_manifest(run,manifest)
                resolved=sum(j['status'] in TERMINAL for j in manifest['jobs'])
                print(f'RESULT {resolved}/{manifest["requested_designs"]} {job["id"]}: {job["status"]}; parts={job.get("parts","NA")}; cost={job.get("reported_cost_usd","unknown")}; total={manifest["reported_cost_usd"]}',flush=True)
    manifest.update(status='generation_finished' if all(j['status'] in TERMINAL for j in manifest['jobs']) else 'stopped',finished=now())
    save_manifest(run,manifest)
    print('BATCH',manifest['status'],json.dumps(manifest['counts']),'; USD',manifest['reported_cost_usd'],flush=True)


class Tee:
    def __init__(self,*streams):self.streams=streams
    def write(self,text):
        for stream in self.streams:stream.write(text);stream.flush()
        return len(text)
    def flush(self):
        for stream in self.streams:stream.flush()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['plan','run','status','stop'])
    parser.add_argument('--run-dir',type=Path)
    parser.add_argument('--samples',type=int,choices=range(1,6),default=5)
    parser.add_argument('--max-tokens',type=int,default=32768)
    parser.add_argument('--workers',type=int,choices=range(1,5),default=4)
    args=parser.parse_args()
    if not 1024<=args.max_tokens<=65536:parser.error('max-tokens must be 1024..65536.')
    if args.run_dir is not None:args.run_dir=args.run_dir.resolve()
    with chdir(BASE):
        if args.stage=='plan':
            plan(args.samples,args.max_tokens,args.workers);return
        if args.run_dir is None:parser.error('--run-dir is required.')
        run=args.run_dir.resolve()
        if args.stage=='status':
            print((run/'progress.md').read_text(encoding='utf-8'));return
        if args.stage=='stop':
            (run/'STOP').write_text(now()+'\n',encoding='utf-8')
            print('Stop requested. No further new requests; active requests will finish.');return
        with (run/'console.log').open('a',encoding='utf-8') as log,redirect_stdout(Tee(sys.stdout,log)):
            run_batch(run)


if __name__=='__main__':
    try:main()
    except Exception as error:
        print(type(error).__name__+': '+str(error),flush=True)
        raise SystemExit(1)
