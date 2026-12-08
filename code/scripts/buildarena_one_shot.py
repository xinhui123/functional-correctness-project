"""One API request per Support/hard design; local BuildArena execution.

The response is a declarative JSON construction program, never Python to exec().
No simulation, hidden job, model repair loop or automatic HTTP retry is started.
"""
import argparse
from contextlib import chdir, redirect_stdout
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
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

import one_shot_prompts as prompts

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'baseline/BuildArena'
MODEL='openai/gpt-6.1-sol'
ROLES=('planner','drafter','draft_reviewer','builder','guidance')
ALLOWED=('start','attach_block_to','connect_blocks','shift_block','twist_block','flip_spin',
         'remove_block','get_block_details','get_machine_summary')
READ_ONLY={'get_block_details','get_machine_summary'}
DIRECTIONS={'east':[1,0,0],'west':[-1,0,0],'north':[0,1,0],
            'south':[0,-1,0],'up':[0,0,1],'down':[0,0,-1]}
VERIFIED_DEFAULT_PRICES={'input':'0.000002','output':'0.00001','cache_write':'0.0000025',
    'context_length':1050000,'source':'https://openrouter.ai/openai/gpt-6.1-sol',
    'checked':'2026-11-04','note':'Published input/output USD 2/10 per million; planning input allowance USD 2.50/M includes a 25% margin, not a quoted cache-write price.'}


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False,default=str)+'\n',encoding='utf-8')
    tmp.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def upstream():
    if str(BASE) not in sys.path:
        sys.path.insert(0,str(BASE))
    # spatial.build reads its block YAMLs relative to the working directory.
    from spatial.build import Machine,Blocks,AvailableBlocks,AvailableConnectors
    return Machine,Blocks,AvailableBlocks,AvailableConnectors


def make_prompt():
    import yaml
    Machine,Blocks,_,_=upstream()
    prompt_config=yaml.safe_load((BASE/'prompt.yaml').read_text(encoding='utf-8'))
    levels=list(yaml.safe_load_all((BASE/'levels.yaml').read_text(encoding='utf-8')))
    task=next(v['task'] for v in levels if v and v.get('category')=='support' and v.get('level')=='hard')
    blocks=Blocks()()
    raw_roles=prompts.source_roles(prompt_config)
    roles={name:text.replace('{available_blks}',blocks) for name,text in raw_roles.items()}
    engineering,_=prompts.engineering_sections(raw_roles,blocks)
    sections=[prompts.introduction('support','hard')+task,*engineering]
    docs=[]
    for name in ALLOWED:
        function=getattr(Machine,name)
        docs.append(f'{name}{inspect.signature(function)}\n{prompts.api_doc(inspect.getdoc(function))}')
    sections.append('LOCAL EXECUTION API (self is provided by Python):\n'+'\n\n'.join(docs))
    sections.append('FINAL ONE-SHOT OUTPUT CONTRACT — FOLLOW THIS FORMAT:\n'
        'Return exactly one JSON object, without Markdown fences or text outside it.\n'
        'Keys: name (string), summary (short engineering description), expected_parts (integer), '
        'checks (object with short strings span_and_bearing, cargo_clearance, load_path, '
        'connection_strategy), operations (complete ordered array).\n'
        'Each operations entry is {"op":"API method name","params":{its keyword arguments}}. '
        'Use only the listed API methods and exact argument names. No loops, omitted repeated '
        'blocks, placeholders, ellipses, imports, scripts, or new tools. Expand the entire '
        'construction into explicit operations. A list with hundreds of operations is allowed.\n'
        'The machine is initially empty. First call start exactly once. It creates block ID 1. '
        'Each successful attach_block_to or connect_blocks consumes the next integer ID. '
        'Specify all blocks and every required connector, not just the deck. expected_parts '
        'includes the starting block and connectors, and excludes the later test ballast. '
        'Use a single connected structure, within the task limit of at most three substructures.\n'
        'The only materials are the original available blocks/connectors. Do not add test ballast. '
        'The original Support simulator later handles placement and the test load. '
        'Use x east, y north, z up, as in the engineering requirements.\n'
        'Face arguments may use an original A–F label OR a world-direction alias: east, west, '
        'north, south, up, down. The local compiler deterministically resolves a direction '
        'to an existing face whose actual world normal matches it. It does not redesign '
        'anything. Face letters can rotate with attached blocks; do not assume they always '
        'mean the same world direction. Use labels explicitly when a face is not axis-aligned.\n'
        'shift_block offsets must stay within [-0.5,0.5] on each axis. Keep attachments intact. '
        'The geometry checks remain enabled. If any operation fails, execution stops and '
        'records a construction failure. No tool feedback is returned within this response. '
        'Complete all reviews before returning the final operation list. Do not request '
        'clarification, wait for another agent, or substitute a different task. Do not '
        'claim physical success before Besiege testing. End with get_machine_summary.\n'
        'JSON shape (illustration of syntax, not a proposed solution):\n'
        '{"name":"...","summary":"...","expected_parts":123,'
        '"checks":{"span_and_bearing":"...","cargo_clearance":"...","load_path":"...",'
        '"connection_strategy":"..."},"operations":[{"op":"start","params":'
        '{"init_shift":[0,0,0],"init_rotation":[0,0,0],"note":"..."}},'
        '{"op":"attach_block_to","params":{"base_block":1,"face":"north",'
        '"new_block":"Small Wooden Block","note":"..."}},'
        '{"op":"get_machine_summary","params":{}}]}\n'
        'The illustrative list above is incomplete. Your list must contain the entire '
        'bridge that meets the ORIGINAL TASK, including all structural reinforcement you design.')
    return '\n\n'+'\n\n'.join(sections),roles,task


def get_pricing(client,model):
    import httpx
    try:
        return fetch_catalog_pricing(client,model)
    except (httpx.HTTPError,KeyError,json.JSONDecodeError):
        if model!=MODEL:
            raise
        print('Public pricing catalog unavailable; using the dated verified default-model rates with an input-price margin.',flush=True)
        return dict(VERIFIED_DEFAULT_PRICES,catalog_refresh='unavailable')


def fetch_catalog_pricing(client,model):
    response=client.get('https://openrouter.ai/api/v1/models',timeout=30)
    response.raise_for_status()
    entry=next((m for m in response.json()['data'] if m['id']==model),None)
    if entry is None:
        raise ValueError('Exact model ID is not in the public OpenRouter catalog; no paid request sent.')
    prices=entry['pricing']
    return {'input':str(Decimal(prices['prompt'])), 'output':str(Decimal(prices['completion'])),
            'cache_write':str(Decimal(prices.get('input_cache_write') or prices['prompt'])),
            'context_length':entry.get('context_length'),
            'source':'https://openrouter.ai/api/v1/models', 'checked':datetime.now(timezone.utc).isoformat()}


def estimate_cost(prompt,prices,samples,max_tokens):
    estimated_input=math.ceil(len(prompt)/3.5)
    input_allowance=len(prompt.encode('utf-8'))+2048
    # Sol's published long-context pricing is higher above 272k input tokens.
    long_context=input_allowance>272000
    input_rate=max(Decimal(prices['input']),Decimal(prices['cache_write']))*(2 if long_context else 1)
    output_rate=Decimal(prices['output'])*(Decimal('1.5') if long_context else 1)
    per_call=input_allowance*input_rate+max_tokens*output_rate
    return dict(requested_designs=samples, inference_requests=samples, sdk_retries=0, model_repairs=0,
                estimated_input_tokens_per_call=estimated_input, conservative_input_token_allowance=input_allowance,
                max_completion_tokens_per_call=max_tokens,
                output_tokens_include_reasoning=True,
                planning_upper_estimate_usd=str(per_call*samples),
                note='Planning estimate, not an enforced dollar cap or a quote. Actual cost depends on provider usage. '
                     'Uses full output cap and a conservative input allowance; excludes any account/platform fees.')


def parse_design(content,max_operations=2000):
    text=content.strip()
    if text.startswith('```') and text.endswith('```'):
        text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
    def bad_constant(value):
        raise ValueError(f'Nonfinite JSON constant: {value}')
    design=json.loads(text,parse_constant=bad_constant)
    if not isinstance(design,dict) or not isinstance(design.get('operations'),list):
        raise ValueError('Response must be a JSON object containing operations.')
    if not isinstance(design.get('summary'),str) or type(design.get('expected_parts')) is not int or design['expected_parts']<1:
        raise ValueError('Response needs summary and positive expected_parts.')
    ops=design['operations']
    if not 2<=len(ops)<=max_operations:
        raise ValueError(f'Expected 2..{max_operations} explicit operations.')
    for item in ops:
        if not isinstance(item,dict) or set(item)!={'op','params'} or item['op'] not in ALLOWED or not isinstance(item['params'],dict):
            raise ValueError('Each operation needs an allowed op and params object.')
    if ops[0]['op']!='start' or sum(item['op']=='start' for item in ops)!=1:
        raise ValueError('Start must be the first operation and appear exactly once.')
    if ops[-1]['op']!='get_machine_summary':
        raise ValueError('Final operation must be get_machine_summary.')
    return design


def resolve_face(machine,block_id,selector):
    if selector not in DIRECTIONS:
        return selector
    block=machine.blocks[str(block_id)]
    direction=DIRECTIONS[selector]
    matches=[]
    for name,face in block.faces.items():
        normal=face.normal.vec_abs.real
        if sum(float(normal[i])*direction[i] for i in range(3))>0.999999:
            matches.append(name)
    if len(matches)!=1:
        raise ValueError(f'Block {block_id}: {selector} does not resolve to exactly one face.')
    return matches[0]


def execute_program(design,project,machine_id,design_dir):
    Machine,_,available,connectors=upstream()
    machine_dir=project/'machine'/machine_id
    machine_dir.mkdir(parents=True,exist_ok=False)
    machine=Machine(name=machine_id,save_dir=str(machine_dir),db_path=str(project/'task_database.db'),do_collision=True)
    trace=design_dir/'operations.jsonl'
    result=dict(status='executing',machine_id=machine_id,operations_completed=0,geometry_collision_checks=True)
    try:
        with trace.open('w',encoding='utf-8') as log:
            for index,item in enumerate(design['operations'],1):
                op=item['op']; params=dict(item['params'])
                if op=='attach_block_to' and params.get('new_block') not in available:
                    raise ValueError('Block type is not in the original available construction materials.')
                if op=='connect_blocks' and params.get('connector') not in connectors:
                    raise ValueError('Connector type is not available.')
                if op=='shift_block':
                    v=params.get('shift_real',[])
                    if len(v)!=3 or any(not isinstance(n,(int,float)) or not math.isfinite(n) or abs(n)>0.5 for n in v):
                        raise ValueError('shift_real must contain three finite offsets within [-0.5,0.5].')
                for key,block_key in [('face','base_block'),('face_a','block_a'),('face_b','block_b')]:
                    if key in params:
                        params[key]=resolve_face(machine,params[block_key],params[key])
                function=getattr(machine,op)
                inspect.signature(function).bind(**params)
                before=len(machine.operation_history)
                output=function(**params)
                successful=op in READ_ONLY or len(machine.operation_history)==before+1
                log.write(json.dumps(dict(index=index,op=op,requested_params=item['params'],
                                          executed_params=params,success=successful,output=output),default=str)+'\n')
                log.flush()
                if not successful:
                    raise ValueError(f'Original geometry tool rejected operation {index}: {op}. See operations.jsonl.')
                result['operations_completed']=index
        result.update(status='ready_for_simulation',parts=machine.num_blocks,
                      declared_part_count_matches=machine.num_blocks==design['expected_parts'])
        machine.to_file(str(machine_dir))
        ET.parse(machine_dir/f'{machine_id}.bsg')
        result.update(machine_json=str(machine_dir/f'{machine_id}.json'),machine_bsg=str(machine_dir/f'{machine_id}.bsg'))
        solids=[block.center_pos.real for block in machine.blocks.values() if block.type!='connection']
        result['center_spans_xyz']=[max(float(p[i]) for p in solids)-min(float(p[i]) for p in solids) for i in range(3)]
        result['physics_pass']=None
    except Exception:
        result.update(status='construction_failed',parts=machine.num_blocks,error=traceback.format_exc())
        # Keep partial operations for diagnosis; they are not a completed candidate.
        machine.save_operation_history(str(machine_dir/f'{machine_id}_partial.json'))
    write(design_dir/'execution.json',result)
    return result


def build_saved(response_path):
    design_dir=response_path.parent
    if (design_dir/'execution.json').exists():
        raise ValueError('An execution result already exists. Preserve it; do not silently overwrite a previous attempt.')
    design=parse_design(response_path.read_text(encoding='utf-8'))
    run=design_dir.parent
    manifest=json.loads((run/'manifest.json').read_text(encoding='utf-8'))
    record=next(r for r in manifest['designs'] if r['directory']==str(design_dir))
    if record.get('response_sha256') and sha(response_path)!=record['response_sha256']:
        raise ValueError('Saved response changed; refusing to label an edited program as the original one-shot output.')
    with (design_dir/'construction.log').open('w',encoding='utf-8') as log,redirect_stdout(log):
        result=execute_program(design,Path(manifest['machine_project']),record['machine_id'],design_dir)
    record.update(result)
    write(run/'manifest.json',manifest)
    print(json.dumps(result,indent=2))


def generate(args):
    import httpx
    import experiment_api
    prompt,role_prompts,task=make_prompt()
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+uuid.uuid4().hex[:4]
    run=ROOT/'outputs/buildarena'/('oneshot_support_hard_'+stamp)
    run.mkdir(parents=True)
    model_slug=re.sub(r'[^a-z0-9]+','-',args.model.rsplit('/',1)[-1].lower()).strip('-')
    if not model_slug:
        raise ValueError('Model must contain a name suitable for an artifact directory.')
    project=BASE/'datacache'/('support_hard_'+model_slug+'-oneshot_'+stamp)
    (run/'combined_prompt.txt').write_text(prompt,encoding='utf-8')
    write(run/'source_role_prompts.json',role_prompts)
    prompts.snapshot(run,'support','hard')
    (run/'task.txt').write_text(task,encoding='utf-8')
    payload=dict(model=args.model,messages=[{'role':'user','content':prompt}],max_tokens=args.max_tokens,
                 response_format={'type':'json_object'},provider={'allow_fallbacks':False,'require_parameters':True})
    provider = 'openai' if args.model.startswith('openai/') else 'openrouter'
    endpoint, payload = experiment_api.chat_request(provider,payload)
    write(run/'request.json',payload)
    manifest=dict(prompt_version=prompts.VERSION,prompt_dependencies=prompts.metadata()['dependency_hashes'],status='prepared',run=str(run),model=args.model,task='support/hard',n_sample=args.samples,
                  machine_project=str(project),designs=[],rsi=False,one_shot=True,api_provider=provider,
                  runner_sha256=sha(Path(__file__)),
                  source_sha256={name:sha(BASE/name) for name in ['prompt.yaml','levels.yaml','spatial/build.py','spatial/utils.py']},
                  source_commit='c3005b90686ea6dae9a69a293e7f6395eae77c9c',
                  changes_from_original=['One combined prompt and one inference per design; no role conversation or model repair.',
                      'Complete JSON operation list executed deterministically; up to 2000 operations, no 300-turn team cap.',
                      'Direction aliases resolved deterministically to original face labels.',
                      'Single connected assembly; original task allows up to three and prior five plans used one.',
                      'Completion token cap explicitly set; other model generation/reasoning settings use provider defaults.'])
    write(run/'manifest.json',manifest)
    print('Run directory:',run,flush=True)
    with httpx.Client(timeout=httpx.Timeout(600,connect=30),follow_redirects=False) as client:
        prices=experiment_api.openai_prices(args.model) if provider == 'openai' else get_pricing(client,args.model)
        estimate=estimate_cost(prompt,prices,args.samples,args.max_tokens)
        manifest.update(pricing=prices,cost_estimate=estimate)
        write(run/'manifest.json',manifest)
        print('COST ESTIMATE BEFORE INFERENCE:',json.dumps(estimate,indent=2),flush=True)
        if args.estimate_only:
            print('Estimate only: no credentials loaded and no inference requested. Combined prompt saved.',flush=True)
            return 0
        key=experiment_api.api_key(provider)
        manifest['status']='running'
        total=Decimal(0)
        for sample in range(1,args.samples+1):
            directory=run/f'design_{sample:02}'
            directory.mkdir()
            mid='os'+uuid.uuid4().hex[:8]
            record=dict(design=sample,directory=str(directory),machine_id=mid,status='requesting',attempted_requests=1)
            manifest['designs'].append(record)
            write(run/'manifest.json',manifest)
            print(f'Design {sample}/{args.samples}: sending its ONE model request...',flush=True)
            started=time.monotonic()
            try:
                response=client.post(endpoint,json=payload,
                                     headers={'Authorization':'Bearer '+key})
            except httpx.HTTPError:
                record.update(status='network_error',error='Request failed; provider billing may be unresolved. No retry sent.')
                write(run/'manifest.json',manifest)
                print(record['error'],flush=True)
                break
            record['http_status']=response.status_code
            record['api_seconds']=time.monotonic()-started
            if response.status_code!=200:
                record.update(status='api_error',error=f'HTTP {response.status_code}; no retry sent. Raw provider error omitted to protect credentials.')
                write(directory/'api_error.json',{'http_status':response.status_code})
                write(run/'manifest.json',manifest)
                print(record['error'],flush=True)
                break
            safe_response=response.text.replace(key,'[REDACTED]')
            (directory/'api_response.json').write_text(safe_response,encoding='utf-8')
            try:
                data=json.loads(safe_response)
                usage=data.get('usage') or {}
                record.update(usage=usage,response_id=data.get('id'),returned_model=data.get('model'))
                if usage.get('cost') is not None:
                    total+=Decimal(str(usage['cost']))
                record['reported_cost_usd']=usage.get('cost')
                if provider == 'openai':
                    record['estimated_cost_usd']=experiment_api.estimated_cost(usage,prices)
                    manifest['estimated_openai_cost_usd']=str(sum(Decimal(r['estimated_cost_usd'])
                        for r in manifest['designs'] if r.get('estimated_cost_usd') is not None))
                manifest['total_reported_cost_usd']=str(total)
                choice=data['choices'][0]
                record['finish_reason']=choice.get('finish_reason')
                content=choice['message'].get('content') or ''
                (directory/'response.txt').write_text(content,encoding='utf-8')
                record['response_sha256']=sha(directory/'response.txt')
                if record['finish_reason']=='length':
                    raise ValueError('Response reached token cap; retained as generation failure, no retry.')
                design=parse_design(content)
                write(directory/'design.json',design)
                with (directory/'construction.log').open('w',encoding='utf-8') as log,redirect_stdout(log):
                    built=execute_program(design,project,mid,directory)
                record.update(built)
            except Exception as error:
                record.update(status='generation_or_build_error',error=str(error))
                (directory/'error.txt').write_text(traceback.format_exc(),encoding='utf-8')
            write(run/'manifest.json',manifest)
            print(f"Design {sample}: {record['status']}; parts={record.get('parts','—')}; reported cost={record.get('reported_cost_usd','unavailable')}",flush=True)
            print('Design files:',directory,flush=True)
        manifest['status']='generation_finished'
        manifest['requests_attempted']=len(manifest['designs'])
        manifest['ready_for_simulation']=sum(r['status']=='ready_for_simulation' for r in manifest['designs'])
        write(run/'manifest.json',manifest)
    print('Finished. Manifest:',run/'manifest.json',flush=True)
    print('Construction completion is not a physics pass. Besiege testing is a separate next step.',flush=True)
    return 0 if len(manifest['designs'])==args.samples and all(r['status']=='ready_for_simulation' for r in manifest['designs']) else 1


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples',type=int,choices=range(1,6),default=1)
    parser.add_argument('--model',default=MODEL)
    parser.add_argument('--max-tokens',type=int,default=32768)
    parser.add_argument('--estimate-only',action='store_true')
    parser.add_argument('--build-response',type=Path,help='Execute a saved response.txt offline, without another model request.')
    args=parser.parse_args(argv)
    if args.build_response:
        args.build_response=args.build_response.resolve()
    if not 1024<=args.max_tokens<=65536:
        parser.error('--max-tokens must be 1024..65536 (including reasoning).')
    with chdir(BASE):
        if args.build_response:
            build_saved(args.build_response.resolve())
            return 0
        return generate(args)


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        # Never echo HTTP request headers or unsanitized provider errors.
        print(f'{type(error).__name__}: {error}',flush=True)
        raise SystemExit(1)
