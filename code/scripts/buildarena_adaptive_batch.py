"""Fresh one-shot -> physics -> bounded Jev/Sol repair, sequential by design.

Plan is offline. Only the user-launched Run sends inference or game input.
No previous design/repair evidence is injected into another starting design.
"""
import argparse
from contextlib import chdir
from datetime import datetime
from decimal import Decimal
import json
import os
import os
from pathlib import Path
import shutil
import sys
import threading
import time
import traceback
import uuid

import buildarena_adaptive as a
import buildarena_tree as tree
import experiment_api
import jev_frame_selection as frames

STORE = a.STORE / 'batches'
TERMINAL = {'passed', 'abandoned', 'round_limit', 'generation_failed'}


def resolve(value=None):
    return Path(value).resolve() if value else Path(a.read(STORE / 'latest.json')['run'])


def report(run, manifest=None):
    manifest = manifest or a.read(run / 'batch.json')
    rows, requests = [], []
    for job in manifest['jobs']:
        child_path = Path(job['run']) / 'manifest.json'
        child = a.read(child_path) if child_path.exists() else None
        initial = job.get('initial_request')
        requests.extend(job.get('initial_request_history', []))
        if initial: requests.append(initial)
        if child: requests.extend(child['requests'])
        revisions = child['revisions'] if child else []
        first = revisions[0] if revisions else {}
        final = revisions[-1] if revisions else {}
        key = ('ballast_max_weight_at_threshold' if manifest['category'] == 'support' else
               'max_transport_distance' if manifest['category'] == 'transport' else
               'effective_propulsion_force' if manifest['level'] == 'soft' else 'max_height')
        rows.append(dict(design=job['design'], status=child['status'] if child else job['status'],
                         initial_pass=first.get('analysis', {}).get('pass'),
                         final_pass=final.get('analysis', {}).get('pass'),
                         initial_parts=first.get('parts'), final_parts=final.get('parts'),
                         initial_indicator=first.get('analysis', {}).get(key),
                         final_indicator=final.get('analysis', {}).get(key),
                         reviews=child['reviews_used'] if child else 0, run=job['run']))
    known = [Decimal(str(q['usage']['cost'])) for q in requests
             if isinstance(q.get('usage'), dict) and q['usage'].get('cost') is not None]
    estimates = [Decimal(q['estimated_cost_usd']) for q in requests if q.get('estimated_cost_usd') is not None]
    summary = dict(model=a.model_for(manifest), jev_model=manifest.get('jev_model',a.DECIDER), decision_policy=manifest.get('decision_policy','legacy'),allow_abandon=manifest.get('allow_abandon',True),repair_image_policy=manifest.get('repair_image_policy','selective_v2'),status=manifest['status'], requested=len(rows),
                   completed=sum(r['status'] in TERMINAL for r in rows),
                   initial_passes=sum(r['initial_pass'] is True for r in rows),
                   final_passes=sum(r['final_pass'] is True for r in rows),
                   api_attempts=len(requests), reported_cost_usd=str(sum(known)),
                   estimated_openai_cost_usd=str(sum(estimates)), api_provider=experiment_api.provider_for(manifest),
                   representation=manifest.get('representation','operations'),
                   missing_usage_or_cost=len(requests)-len(known)-len(estimates),
                   designs=rows)
    a.write(run / 'summary.json', summary)
    lines = ['# Fresh adaptive BuildArena batch', '',
             f"Model: {a.model_for(manifest)}; policy: {manifest.get('decision_policy','legacy')}. Status: {summary['status']}; complete: {summary['completed']}/{len(rows)}; task: {manifest['category']}/{manifest['level']}.",
             f"Initial passes: {summary['initial_passes']}; final passes: {summary['final_passes']}; requested denominator: {len(rows)}.",
             f"API attempts: {len(requests)}; reported cost: USD {sum(known)}; estimated OpenAI token cost: USD {sum(estimates)}; missing usage/cost records: {summary['missing_usage_or_cost']}.", '',
             '| Design | State | Initial pass | Final pass | Initial parts | Final parts | Initial indicator | Final indicator | Reviews |',
             '|---|---|---|---|---|---|---|---|---|']
    for row in rows:
        lines.append('| ' + ' | '.join(str(row[k]) if row[k] is not None else '—' for k in
                     ('design','status','initial_pass','final_pass','initial_parts','final_parts','initial_indicator','final_indicator','reviews')) + ' |')
    lines += ['', 'One fresh response per starting design, followed by at most three repairs. Initial generation costs are included.',
              ('Each design and repair retrieves from the campaign skill library. Skill-model usage is in the campaign ledger.'
               if manifest.get('cross_design_memory') else
               'No cross-design memory or repair sharing. Adaptive revisions within a design are not independent samples.'),
              'Pending/unscored designs are not assumed physical failures; generation failures remain in the requested denominator.',
              'Per-design folders retain requests, revisions, construction traces, physics scores and six before/six after images per physical test.']
    (run / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return summary


def save(run, manifest):
    manifest['updated'] = a.now()
    a.write(run / 'batch.json', manifest)
    report(run, manifest)


def estimate(manifest):
    # Unknown fresh-program length is budgeted at four bytes per completion
    # token. This is an explicitly approximate allowance, never a dollar cap.
    allowance = dict(max_rounds=manifest['max_rounds'], max_tokens=manifest['max_tokens'],
                     planned_text_bytes=manifest['prompt_bytes'] + 4*manifest['max_tokens'] + 16000,
                     prices=manifest['prices'],model=a.model_for(manifest),
                     max_sol_images=manifest.get('max_sol_images',12),
                     max_jev_requests=manifest.get('max_jev_requests',manifest['max_rounds']),
                     max_jev_preview_images=manifest.get('max_jev_preview_images',0))
    repair = Decimal(a.estimate(allowance)['estimated_full_remaining_batch_usd'])
    prices = manifest['prices'][a.model_for(manifest)]
    initial = manifest['prompt_bytes'] * max(Decimal(prices['input']), Decimal(prices['cache_write'])) + manifest['max_tokens'] * Decimal(prices['output'])
    n = manifest['samples']
    extra = sum(len(j.get('initial_request_history', [])) for j in manifest['jobs'])
    return dict(designs=n, archived_initial_attempts=extra, max_initial_generation_calls=n+extra,
                max_jev_calls=n*allowance['max_jev_requests'], max_repair_calls=n*manifest['max_rounds'],
                max_total_calls=n*(1+manifest['max_rounds']+allowance['max_jev_requests'])+extra,
                max_physics_tests=n*(1+manifest['max_rounds']),
                initial_generation_allowance_usd=str(initial*(n+extra)),
                all_generation_and_review_allowance_usd=str((initial+repair)*n+initial*extra),
                note='Planning estimate using full completion caps and generous input allowances. Excludes any timeout retry costs; early completion reduces requests.')


def print_estimate(manifest):
    print('BATCH API ESTIMATE BEFORE INFERENCE', flush=True)
    print(json.dumps(estimate(manifest), indent=2), flush=True)
    for model, prices in manifest['prices'].items():
        print(model, 'pricing:', prices['source'], 'checked:', prices['checked'], flush=True)


def plan(samples=5, category='lift', level='hard', max_rounds=3, max_tokens=32768, model=a.MODEL, decision_policy='strategy_v2', allow_abandon=False, repair_images='expanded', output_store=None, update_latest=True, http_total_timeout=None, representation='operations', compact_directory=False, cross_design_memory=False, http_retries=0):
    import strategy_workflow as policy
    settings=(policy.gpt_only_settings(max_rounds,repair_images) if decision_policy=='gpt_only'
              else policy.plan_settings(max_rounds,allow_abandon,repair_images))
    if decision_policy == policy.phase.POLICY:
        settings = policy.evidence_only_settings(max_rounds)
    elif decision_policy in frames.FRAME_POLICIES:
        settings = policy.frame_selection_settings(max_rounds, decision_policy)
    a.model_for({'model':model})
    if decision_policy not in ('legacy', 'strategy_v2', *policy.DIRECT_POLICIES):raise ValueError('Unknown decision policy.')
    if decision_policy in policy.DIRECT_POLICIES and allow_abandon:raise ValueError('This policy does not abandon before the repair limit.')
    sample_limit = 10 if cross_design_memory else 5
    if type(samples) is not int or not 1 <= samples <= sample_limit:
        raise ValueError(f'Choose 1..{sample_limit} fresh designs.')
    if not 1 <= max_rounds <= 3 or not 1024 <= max_tokens <= 32768: raise ValueError('Invalid round/token cap.')
    if category not in a.generation.CATEGORIES or level not in a.generation.LEVELS: raise ValueError('Unknown task setting.')
    if representation not in ('operations',tree.VERSION) or (representation == tree.VERSION and (
            (category, level) not in tree.SUPPORTED_SETTINGS or decision_policy not in policy.DIRECT_POLICIES)):
        raise ValueError('Construction-tree generation requires a supported task, level, and policy.')
    if http_total_timeout is not None and (type(http_total_timeout) is not int or not 1<=http_total_timeout<=1800):raise ValueError('Invalid overall HTTP deadline.')
    nonce = uuid.uuid4().hex
    if compact_directory:
        name = f'{category[0]}{level[0]}_{nonce[:8]}'
    else:
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + nonce[:4]
        name = category + '_' + level + '_' + ('sol' if model==a.MODEL else 'gpt5') + '_' + stamp
    run = Path(output_store or STORE) / name
    if compact_directory and os.name == 'nt':
        # The upstream construction tools still open ordinary Windows paths.
        longest = run.absolute() / 'design_05/revisions/r03/chassis/operations.jsonl'
        if len(str(longest).encode('utf-16-le')) // 2 >= 260:
            raise ValueError(f'BuildArena output folder is too deep for the upstream constructor: {run.parent}')
    run.mkdir(parents=True)
    with chdir(a.BASE): prompt, roles, task = a.generation.task_prompt(category, level)
    if representation == tree.VERSION:
        prompt = tree.render_prompt(prompt, category, level)
    (run / 'combined_prompt.txt').write_text(prompt, encoding='utf-8')
    a.write(run / 'source_roles.json', roles)
    audit = a.generation.prompts.snapshot(run,category,level)
    if representation == tree.VERSION:
        audit.update(construction_representation=tree.VERSION, effective_prompt_sha256=a.digest(run/'combined_prompt.txt'),
                     tree_contract_sha256=a.digest(tree.PROMPT))
        a.write(run/'prompt_audit.json',audit)
    implementation = [Path(__file__).resolve(), Path(a.__file__), Path(a.__file__).with_name('adaptive_game.py'),
                      a.ROOT/'code/observer/BuildArenaObserver.cs', a.ROOT/'code/observer/Mod.xml',
                      Path(a.generation.__file__), Path(a.generation.single.__file__), Path(a.console.__file__),
                      Path(a.original_physics.__file__), *a.generation.prompts.dependencies(),
                      Path(__file__).with_name('strategy_workflow.py'),Path(__file__).with_name('strategy_evidence.py')]
    implementation.extend((Path(experiment_api.__file__), Path(__file__).with_name('bounded_openrouter.py')))
    if representation == tree.VERSION:
        implementation.extend((Path(tree.__file__), tree.PROMPT))
    if decision_policy in policy.ROUTED_POLICIES:
        implementation.extend(Path(__file__).with_name(name) for name in ('phase_evidence.py', 'phase_router.py'))
    if decision_policy in frames.FRAME_POLICIES:
        implementation.append(Path(frames.__file__))
    jobs = []
    for i in range(1, samples+1):
        child = run / f'design_{i:02}'; child.mkdir()
        jobs.append(dict(design=i, run=str(child), status='pending', tracking_seed=int.from_bytes(uuid.uuid4().bytes[:4], 'big')))
    manifest = dict(prompt_version=a.generation.prompts.VERSION,schema='buildarena-fresh-adaptive-batch-v1', status='planned', run=str(run), created=a.now(),
                    samples=samples, model=model, jev_model=a.DECIDER, decision_policy=decision_policy,
                    api_provider='openai', representation=representation,
                    max_jev_requests=2*max_rounds if decision_policy=='strategy_v2' else max_rounds,
                    max_sol_images=4 if decision_policy=='strategy_v2' else 12,
                    max_jev_preview_images=2 if decision_policy=='strategy_v2' else 0,
                    category=category, level=level, max_rounds=max_rounds, max_tokens=max_tokens,
                    task=task, prompt_bytes=len(prompt.encode()), prompt_sha256=a.digest(run/'combined_prompt.txt'),
                    source_hashes=a.sources(), implementation_hashes={str(p):a.digest(p) for p in implementation},
                    prices=a.planning_prices(a.read(a.DEFAULT_SOURCE/'manifest.json'),model), jobs=jobs,
                    cross_design_memory=cross_design_memory, http_retries=http_retries)
    manifest['prices'][model] = experiment_api.openai_prices(model)
    if decision_policy in ('strategy_v2', *policy.DIRECT_POLICIES):manifest.update(settings)
    if decision_policy=='gpt_only':
        manifest['jev_model']=None
        manifest['prices'].pop(a.DECIDER,None)
    if http_total_timeout is not None:manifest.update(http_transport='bounded_json_http_v1',http_total_timeout=http_total_timeout)
    save(run, manifest)
    if update_latest:
        a.write(STORE/'latest.json', dict(run=str(run)))
        a.write(STORE/('latest_sol.json' if model==a.MODEL else 'latest_gpt5.json'),dict(run=str(run),model=model))
    print_estimate(manifest)
    print('PLANNED BATCH:', run, flush=True)
    return run, manifest


def verify(run, manifest):
    a.model_for(manifest)
    experiment_api.provider_for(manifest)
    representation = manifest.get('representation', 'operations')
    if representation not in ('operations',tree.VERSION) or (representation == tree.VERSION and (
            (manifest['category'], manifest['level']) not in tree.SUPPORTED_SETTINGS
            or manifest.get('decision_policy') not in ('gpt_only', 'jev_evidence_v1', *frames.FRAME_POLICIES))):
        raise ValueError('Invalid construction representation for batch.')
    if manifest.get('decision_policy')=='gpt_only' and (
            manifest.get('max_jev_requests')!=0 or manifest.get('allow_abandon') is not False
            or manifest.get('jev_model') is not None):
        raise ValueError('Invalid GPT-only controller configuration.')
    if manifest.get('decision_policy') == 'jev_evidence_v1' and (
            manifest.get('max_jev_requests') != manifest['max_rounds'] or manifest.get('max_sol_images') != 4
            or manifest.get('max_jev_preview_images') != 2 or manifest.get('allow_abandon') is not False
            or manifest.get('jev_model') != a.DECIDER or manifest.get('repair_image_policy') != 'selective_v2'):
        raise ValueError('Invalid Jev evidence-selector configuration.')
    decision_policy = manifest.get('decision_policy')
    if decision_policy in frames.FRAME_POLICIES:
        from strategy_workflow import frame_selection_settings
        expected = frame_selection_settings(manifest['max_rounds'], decision_policy)
        if manifest.get('jev_model') != a.DECIDER or any(manifest.get(k) != v for k, v in expected.items()):
            raise ValueError('Invalid Jev frame-selector configuration.')
    sample_limit = 10 if manifest.get('cross_design_memory') else 5
    if not 1 <= manifest['samples'] <= sample_limit or len(manifest['jobs']) != manifest['samples']:
        raise ValueError('Invalid batch size.')
    if not 1 <= manifest['max_rounds'] <= 3: raise ValueError('Maximum three review rounds.')
    for field in ('source_hashes','implementation_hashes'):
        for path, expected in manifest[field].items():
            if a.digest(path) != expected: raise ValueError('Pinned source changed; inspect before resuming: '+path)
    if a.digest(run/'combined_prompt.txt') != manifest['prompt_sha256']: raise ValueError('Prompt changed.')
    for job in manifest['jobs']:
        if Path(job['run']).resolve() != run.resolve()/f"design_{job['design']:02}": raise ValueError('Unexpected child directory.')


def stopped(run):
    a.ensure_not_stopped(run)


def initial_heartbeat(stop, began, model, design):
    while not stop.wait(15):
        print(f"  Waiting for {model}, design {design}: {int(time.monotonic()-began)}s elapsed. "
              'This request is still in progress; do not start another runner. HTTP timeout: 900s; no automatic retry.',flush=True)


def request_initial(run, manifest, job, key, *, guidance=None, prompt_transform=None):
    directory = Path(job['run'])/'initial_generation'; directory.mkdir(exist_ok=True)
    response_path = directory/'response.json'
    if response_path.exists():
        body = a.read(response_path)
        if not job.get('initial_request'): raise RuntimeError('Saved response lacks attempt accounting; inspect before recovery.')
        experiment_api.record_usage(job['initial_request'], body, manifest.get('prices', {}).get(a.model_for(manifest)))
        save(run, manifest)
        return body
    if (directory/'started.json').exists() or job.get('initial_request'):
        raise RuntimeError('Unresolved initial generation; refusing a duplicate paid request. '
                           'A previous run may have been interrupted or charged. Inspect '+str(directory))
    stopped(run); a.ensure_not_stopped(Path(job['run']))
    payload = dict(model=a.model_for(manifest), messages=[dict(role='user',content=(run/'combined_prompt.txt').read_text(encoding='utf-8'))],
                   max_tokens=manifest['max_tokens'], provider=dict(require_parameters=True), stream=False)
    if guidance:
        payload['messages'][0]['content'] += '\n' + guidance
    if prompt_transform is not None:
        payload['messages'][0]['content'] = prompt_transform(payload['messages'][0]['content'])
    provider = experiment_api.provider_for(manifest)
    endpoint, payload = experiment_api.chat_request(provider, payload)
    a.write(directory/'request.json', payload)
    # Intent precedes every network submission; interruption cannot silently retry.
    a.write(directory/'started.json',dict(at=a.now(),retries=0,model=a.model_for(manifest),endpoint=endpoint))
    info = dict(name='initial_generation',model=a.model_for(manifest),api_provider=provider,status='attempted',
                started=a.now(),request_sha256=a.digest(directory/'request.json'))
    job.update(initial_request=info,status='generating'); save(run, manifest)
    import httpx
    began = time.monotonic()
    stop = threading.Event()
    heartbeat = threading.Thread(target=initial_heartbeat,args=(stop,began,a.model_for(manifest),job['design']),daemon=True)
    print(f"  Sending initial generation to {a.model_for(manifest)}. It can take several minutes; elapsed updates every 15s.",flush=True)
    bounded=provider=='openai' or manifest.get('http_transport')=='bounded_json_http_v1'
    if not bounded:heartbeat.start()
    try:
        stopped(run); a.ensure_not_stopped(Path(job['run']))
        if bounded:
            from bounded_openrouter import post_json
            status,text=post_json(endpoint,payload,key,directory,
                                  total_seconds=manifest.get('http_total_timeout',900),label=f"{a.model_for(manifest)} initial design {job['design']}")
        else:
            with httpx.Client(timeout=httpx.Timeout(900,connect=30),follow_redirects=False) as client:
                response = client.post(endpoint, json=payload, headers={'Authorization':'Bearer '+key})
            status,text=response.status_code,response.text
        info.update(seconds=time.monotonic()-began,http_status=status)
        text = text.replace(key,'[REDACTED]')
        (directory/'response.txt').write_text(text,encoding='utf-8')
        if status != 200:
            info['status']='http_error'; raise RuntimeError(f"Initial generation HTTP {status}; no retry.")
        body = json.loads(text)
        if body.get('error'): raise ValueError('Provider error object; response retained.')
        a.write(response_path,body)
        experiment_api.record_usage(info, body, manifest.get('prices', {}).get(a.model_for(manifest)))
        return body
    except BaseException as error:
        if info['status']=='attempted':info['status']='unresolved_or_invalid'
        info.update(error_type=type(error).__name__,error=str(error).replace(key,'[REDACTED]')[:2000])
        raise
    finally:
        stop.set()
        if not bounded:heartbeat.join(timeout=1)
        info.setdefault('seconds',time.monotonic()-began)
        save(run,manifest)


def initialize_child(run, manifest, job, body):
    child = Path(job['run'])
    if (child/'manifest.json').exists(): return  # Durable construction intent already exists.
    try:
        choice=body['choices'][0]
        if choice.get('finish_reason')!='stop': raise ValueError('Initial response incomplete; no automatic retry.')
        content=choice['message'].get('content')
        if not isinstance(content,str):raise ValueError('Initial output is not text JSON.')
        (child/'initial_generation/design_response.txt').write_text(content,encoding='utf-8')
        parser = tree.parse_response if manifest.get('representation') == tree.VERSION else a.generation.parse_response
        design=parser(content,manifest['category'],manifest['level'])
    except Exception:
        job.update(status='generation_failed',error=traceback.format_exc())
        (child/'initial_generation/error.txt').write_text(job['error'],encoding='utf-8')
        save(run,manifest);return
    shutil.copyfile(run/'combined_prompt.txt',child/'combined_prompt.txt')
    shutil.copyfile(run/'source_roles.json',child/'source_roles.json')
    if (run/'prompt_audit.json').exists():shutil.copyfile(run/'prompt_audit.json',child/'prompt_audit.json')
    a.write(child/'seed_design.json',design)
    project='adbf_'+a.digest(run/'combined_prompt.txt')[:4]+'_'+run.name.rsplit('_',1)[-1]+f"_{job['design']:02}"
    model_slug='sol' if a.model_for(manifest)==a.MODEL else 'gpt5'
    child_manifest=dict(schema='buildarena-adaptive-v1',status='planned',created=a.now(),run=str(child),
                        task=manifest['task'],category=manifest['category'],level=manifest['level'],
                        model=a.model_for(manifest),jev_model=manifest.get('jev_model',a.DECIDER),seed_id=f"fresh_{job['design']:02}",source_run=str(run),
                        max_rounds=manifest['max_rounds'],max_tokens=manifest['max_tokens'],tracking_seed=job['tracking_seed'],
                        decision_policy=manifest.get('decision_policy','legacy'),
                        max_jev_requests=manifest.get('max_jev_requests',manifest['max_rounds']),
                        max_sol_images=manifest.get('max_sol_images',12),max_jev_preview_images=manifest.get('max_jev_preview_images',0),
                        reviews_used=0,revisions=[],reviews=[],requests=[],initial_request=job['initial_request'],
                        initial_request_history=job.get('initial_request_history',[]),
                        prompt_version=manifest.get('prompt_version','concatenated-v1'),
                        source_hashes=manifest['source_hashes'],implementation_hashes=manifest['implementation_hashes'],
                        prompt_sha256=manifest['prompt_sha256'],seed_design_sha256=a.digest(child/'seed_design.json'),
                        prices=manifest['prices'],planned_text_bytes=manifest['prompt_bytes']+(child/'seed_design.json').stat().st_size+16000,
                        machine_project=str(a.BASE/'datacache'/f"{manifest['category']}_{manifest['level']}_{model_slug}-adapt_{project}"),
                        initial_generation_reused=False,rsi_claim=False,http_retries=0,cross_design_memory=False)
    for field in ('allow_abandon','repair_image_policy','controller_profile','http_transport','http_total_timeout','http_retries','api_provider','representation','cross_design_memory'):
        if field in manifest:child_manifest[field]=manifest[field]
    a.save(child,child_manifest)  # Interrupted construction must never silently rerun.
    a.build_revision(child,child_manifest,0,design)
    a.save(child,child_manifest)
    job['status']='adaptive_ready';save(run,manifest)


def check_observer():
    from adaptive_game import ObserverBridge
    import benchmark_scenes as scenes
    reply=ObserverBridge().command('ping')
    if reply.get('simulating','').lower()!='false':raise ValueError('Stop Besiege physics before Run.')
    scene = scenes.state(reply)
    if scene.get('dirty') is not False:
        raise ValueError('Save any pending level edits before Run.')
    return reply


def run_batch(run, game_ready=False):
    if not game_ready:raise ValueError('Confirm stopped game, Lua hidden, editor closed and speed 100%.')
    manifest=a.read(run/'batch.json');verify(run,manifest)
    if report(run,manifest)['completed']==manifest['samples']:
        print('Already finished; no inference or physics started.');return
    stopped(run)
    # Separate lock across fresh batches; original game lock remains held by
    # each per-design workflow and is never acquired recursively.
    lock=a.STORE/'batch_runner';(lock/'physics_evaluation').mkdir(parents=True,exist_ok=True)
    with a.console.exclusive_runner(lock):
        check_observer()  # Reject unavailable/running game before any paid call.
        try:
            import httpx
            provider = experiment_api.provider_for(manifest)
            try:
                if provider == 'openrouter' or manifest.get('decision_policy') != 'gpt_only':
                    catalog=a.generation.api_catalog()
                else:
                    catalog=[]
                if provider == 'openrouter':
                    manifest['prices'][a.model_for(manifest)]=a.generation.prices_for(catalog,a.model_for(manifest))
                if manifest.get('decision_policy')!='gpt_only' and any(x['id']==a.DECIDER for x in catalog):manifest['prices'][a.DECIDER]=a.generation.prices_for(catalog,a.DECIDER)
            except (httpx.HTTPError,OSError,ValueError,KeyError):
                print('Public price refresh unavailable; visible dated planning rates retained.',flush=True)
            print_estimate(manifest)
            key=experiment_api.api_key(provider)
            if provider == 'openai' and manifest.get('decision_policy') != 'gpt_only':
                experiment_api.api_key('openrouter')
            manifest.update(status='running',started=manifest.get('started',a.now()));save(run,manifest)
            for job in manifest['jobs']:
                stopped(run)
                child=Path(job['run'])
                if (child/'manifest.json').exists():
                    saved=a.read(child/'manifest.json')
                    if not saved['revisions']:
                        raise RuntimeError('Local construction initialization was interrupted; inspect child artifacts before recovery.')
                    state=saved['status']
                    if state in TERMINAL:
                        job['status']=state;save(run,manifest);continue
                elif job['status']=='generation_failed':continue
                print(f"DESIGN {job['design']}/{manifest['samples']}: fresh generation -> checks -> physics -> up to {manifest['max_rounds']} reviews.",flush=True)
                if not (child/'manifest.json').exists():
                    body=request_initial(run,manifest,job,key)
                    stopped(run)
                    initialize_child(run,manifest,job,body)
                    if job['status']=='generation_failed':
                        print('Initial output invalid/incomplete; preserved as failed design, no regeneration.',flush=True);continue
                a.run_workflow(child,game_ready=True,refresh_prices=False)
                job['status']=a.read(child/'manifest.json')['status'];save(run,manifest)
                print(f"DESIGN {job['design']}/{manifest['samples']} DONE: {job['status']}",flush=True)
            manifest.update(status='finished',finished=a.now());save(run,manifest)
            print('FINISHED BATCH:',run/'report.md',flush=True)
        except BaseException:
            manifest.update(status='stopped_or_error',error=traceback.format_exc());save(run,manifest)
            raise


def stop(run):
    manifest=a.read(run/'batch.json')
    (run/'STOP').write_text(a.now(),encoding='utf-8')
    for job in manifest['jobs']:(Path(job['run'])/'STOP').write_text(a.now(),encoding='utf-8')
    print('STOP saved for batch and all designs; an in-flight request may still be billed.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['plan','check','run','status','stop'])
    p.add_argument('--model',choices=a.SUPPORTED_MODELS,default=a.MODEL)
    p.add_argument('--decision-policy',choices=('strategy_v2','legacy','gpt_only','jev_evidence_v1',*frames.FRAME_POLICIES),default='strategy_v2')
    p.add_argument('--allow-abandon',action='store_true')
    p.add_argument('--repair-images',choices=('expanded','selective'),default='expanded')
    p.add_argument('--batch-dir');p.add_argument('--samples',type=int,default=5)
    p.add_argument('--category',choices=a.generation.CATEGORIES,default='lift')
    p.add_argument('--level',choices=a.generation.LEVELS,default='hard')
    p.add_argument('--max-rounds',type=int,default=3);p.add_argument('--game-ready',action='store_true')
    args=p.parse_args()
    if args.stage=='plan':plan(args.samples,args.category,args.level,args.max_rounds,model=args.model,decision_policy=args.decision_policy,allow_abandon=args.allow_abandon,repair_images=args.repair_images);return
    run=resolve(args.batch_dir)
    if args.stage=='stop':stop(run);return
    m=a.read(run/'batch.json')
    if args.stage=='status':print(json.dumps(report(run,m),indent=2))
    elif args.stage=='check':
        verify(run,m);print('Observer:',check_observer());print_estimate(m);print('No inference or physics started.')
    else:run_batch(run,game_ready=args.game_ready)


if __name__=='__main__':main()
