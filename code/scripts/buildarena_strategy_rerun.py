"""Paired strategy-v2 replay from original seeds and their original evidence.

Plan copies only revision zero. No prior repairs, final outcomes or memories
from the comparison batch enter the new decision context. Run is user-launched.
"""
import argparse
import copy
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import shutil
import traceback
import uuid

import buildarena_adaptive as a
import experiment_api
import jev_frame_selection as frames
import phase_evidence as phase
import phase_router
import buildarena_adaptive_batch as batch
import strategy_evidence as evidence
import strategy_workflow

STORE=a.STORE/'strategy_reruns'
DEFAULT=a.STORE/'batches/lift_hard_20261113_120045_061f'


def resolve(value=None):return Path(value).resolve() if value else Path(a.read(STORE/'latest.json')['run'])


def report(run,manifest=None):
    manifest=manifest or a.read(run/'batch.json')
    result=batch.report(run,manifest)
    rich = manifest.get('decision_policy') == frames.RICH_POLICY
    mode = 'paired_jev_frame_rerun' if rich else 'paired_gpt_only' if manifest.get('decision_policy') == 'gpt_only' else 'paired_strategy_rerun'
    result.update(mode=mode,initial_generation_calls=0,source_batch=manifest['source_batch'])
    a.write(run/'summary.json',result)
    path=run/'report.md';text=path.read_text(encoding='utf-8')
    title = '# Paired BuildArena frame-selection replay' if rich else '# Paired GPT-only BuildArena rerun' if manifest.get('decision_policy')=='gpt_only' else '# Paired strategy-v2 BuildArena rerun'
    text=text.replace('# Fresh adaptive BuildArena batch',title)
    text=text.replace('One fresh response per starting design, followed by at most three Jev/repair reviews. Initial generation costs are included.',
        'Original starting designs/evidence reused. No generation calls; costs below are NEW rerun calls only. At most three repairs per design. Controller: '+manifest.get('decision_policy','strategy_v2')+'.')
    if rich:
        text += '\nInitial passes are carried forward. Failed revision-zero designs restart at repair 1. GPT receives every frame Jev includes. Confidence is logged per frame.\n'
    else:
        text+=f"\nJev calls per design: at most {manifest.get('max_jev_requests',6)}. GPT image cap: {manifest.get('max_sol_images',4)}; actual saved photos only, all captures retained locally.\n"
    text+='\nHistorical revision-zero evidence may have no during frames; unavailable time points are never fabricated. New physics uses observer-v2 during capture.\n'
    path.write_text(text,encoding='utf-8')
    return result


def save(run,manifest):
    manifest['updated']=a.now();a.write(run/'batch.json',manifest);report(run,manifest)


def external_cases(path,source_batch,category,level):
    if path is None:return []
    records=a.read(Path(path));cases=[]
    if not isinstance(records,list):raise ValueError('Memory bank must be an observed-case list.')
    for case in records:
        origin=Path(case.get('run','')).resolve()
        if origin.is_relative_to(source_batch.resolve()):raise ValueError('Comparison-batch repairs cannot be used as memory in this paired rerun.')
        if case.get('category')!=category or case.get('analysis',{}).get('pass') is not True:continue
        original=a.read(origin/'manifest.json')
        rev=next((r for r in original['revisions'] if r['index']==case['revision'] and r['status']=='evaluated'),None)
        if rev is None or a.digest(rev['design_path'])!=case.get('program_sha256'):raise ValueError('Memory case provenance mismatch.')
        if rev['analysis']!=case['analysis']:raise ValueError('Memory score mismatch.')
        raw=Path(rev['capture_dir'])/'raw_telemetry.txt'
        if a.digest(raw)!=rev['raw_sha256'] or a.digest(rev['csv_path'])!=rev['csv_sha256']:raise ValueError('Memory physical-evidence hash mismatch.')
        cases.append(dict(id='CASE_'+str(len(cases)+1),source_run=str(origin),source_revision=case['revision'],
            source_manifest_sha256=a.digest(origin/'manifest.json'),summary=json.dumps(case.get('program_summary',{}),ensure_ascii=False)[:2500],
            conditions=dict(category=case['category'],level=case.get('level')),analysis={k:v for k,v in case['analysis'].items() if k in evidence.METRICS},
            limitations=['Observed multi-edit case, not a proved causal rule.','Same-task analogy is not held-out transfer.']))
        if len(cases)==3:break
    return sorted(cases,key=lambda c:c['conditions']['level']!=level)


def plan(source=DEFAULT,memory_bank=None,allow_abandon=False,repair_images='expanded',decision_policy='strategy_v2',
         *, run_dir=None, update_latest=True):
    rich = decision_policy == frames.RICH_POLICY
    if decision_policy not in ('strategy_v2','gpt_only',frames.RICH_POLICY):raise ValueError('Unknown paired controller.')
    if rich and (allow_abandon or memory_bank):raise ValueError('Frame-selection replay preserves its repair budget and initial evidence.')
    if decision_policy=='gpt_only' and (allow_abandon or memory_bank):raise ValueError('GPT-only control does not allow abandonment or external memory.')
    settings=(strategy_workflow.gpt_only_settings(3,repair_images) if decision_policy=='gpt_only' else strategy_workflow.plan_settings(3,allow_abandon,repair_images))
    if rich:
        settings = strategy_workflow.frame_selection_settings(3, decision_policy)
    source=Path(source).resolve();old=a.read(source/'batch.json')
    model=a.model_for(old)
    prices={k:v for k,v in old['prices'].items() if decision_policy!='gpt_only' or k!=a.DECIDER}
    prices[model]=experiment_api.openai_prices(model)
    if len(old['jobs'])!=5:raise ValueError('This paired rerun expects the completed five-design batch.')
    for path,expected in old['source_hashes'].items():
        if a.digest(path)!=expected:raise ValueError('Original task/compiler/scorer changed: '+path)
    if a.digest(source/'combined_prompt.txt')!=old['prompt_sha256']:raise ValueError('Original prompt changed.')
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:4]
    run=Path(run_dir) if run_dir is not None else STORE/(old['category']+'_'+old['level']+'_'+('gpt_only_' if decision_policy=='gpt_only' else '')+stamp)
    run.mkdir(parents=True)
    # Preserve initial generation provenance, but future repair requests use current engineering instructions.
    shutil.copyfile(source/'combined_prompt.txt',run/'source_generation_prompt.txt')
    if rich:
        for name in ('combined_prompt.txt', 'source_roles.json', 'prompt_audit.json'):
            shutil.copyfile(source/name, run/name)
        task = old['task']
        prompt = (run/'combined_prompt.txt').read_text(encoding='utf-8')
    else:
        with a.chdir(a.BASE):prompt,roles,task=a.generation.task_prompt(old['category'],old['level'])
        (run/'combined_prompt.txt').write_text(prompt,encoding='utf-8')
        a.write(run/'source_roles.json',roles)
        a.generation.prompts.snapshot(run,old['category'],old['level'])
    prompt_hash=a.digest(run/'combined_prompt.txt')
    implementations=[Path(__file__),Path(a.__file__),Path(batch.__file__),Path(evidence.__file__),Path(strategy_workflow.__file__),
                     Path(experiment_api.__file__),Path(__file__).with_name('bounded_openrouter.py'),
                     Path(a.__file__).with_name('adaptive_game.py'),a.ROOT/'code/observer/BuildArenaObserver.cs',a.ROOT/'code/observer/Mod.xml',
                     Path(a.generation.__file__),Path(a.generation.single.__file__),Path(a.original_physics.__file__),Path(a.console.__file__),*a.generation.prompts.dependencies()]
    if rich:
        implementations.extend(Path(module.__file__) for module in (frames,phase,phase_router))
    hashes={str(p.resolve()):a.digest(p) for p in implementations}
    cases=external_cases(memory_bank,source,old['category'],old['level'])
    jobs=[];sealed={}
    for original_job in old['jobs']:
        n=original_job['design'];origin=Path(original_job['run']);cm=a.read(origin/'manifest.json');first=copy.deepcopy(cm['revisions'][0])
        if a.digest(origin/'seed_design.json')!=cm['seed_design_sha256']:raise ValueError('Original seed changed.')
        if a.digest(first['design_path'])!=cm['seed_design_sha256']:raise ValueError('Original revision zero differs from seed.')
        if first['status'] not in ('evaluated','construction_failed'):raise ValueError('Initial stage has no reusable completed evidence.')
        child=run/f'design_{n:02}';child.mkdir();directory=child/'revisions/r00';directory.parent.mkdir()
        shutil.copytree(first['directory'],directory)
        shutil.copyfile(origin/'seed_design.json',child/'seed_design.json')
        for name in ('combined_prompt.txt','source_roles.json','prompt_audit.json','source_generation_prompt.txt'):shutil.copyfile(run/name,child/name)
        first.update(directory=str(directory),design_path=str(directory/'design.json'),source_revision_directory=cm['revisions'][0]['directory'])
        already_passed = first.get('analysis',{}).get('pass') is True
        if already_passed and not rich:
            raise ValueError('Expected initially failed designs for this comparison.')
        if first['status']=='evaluated' and not already_passed:
            original_capture=Path(first['capture_dir']);target=child/'captures'/first['id'];target.parent.mkdir()
            shutil.copytree(original_capture,target);first['capture_dir']=str(target)
            for metadata in target.glob('*.json'):
                data=a.read(metadata)
                if isinstance(data,dict) and 'images' in data:
                    for item in data['images']:item['path']=str(target/Path(item['path']).name)
                    a.write(metadata,data)
            if first.get('during_capture'):
                first['during_capture']['index_path']=str(target/'during.json')
                for item in first['during_capture']['images']:item['path']=str(target/Path(item['path']).name)
            csv_target=directory/'saved_initial.csv';shutil.copyfile(first['csv_path'],csv_target);first['csv_path']=str(csv_target)
            if a.digest(target/'raw_telemetry.txt')!=first['raw_sha256'] or a.digest(csv_target)!=first['csv_sha256']:raise ValueError('Initial raw evidence changed.')
            _,coverage=a.original_physics.validate_and_extract((target/'raw_telemetry.txt').read_text(encoding='utf-8'),first)
            if coverage!=first['telemetry']:raise ValueError('Initial coverage changed.')
            first['images']=a.image_inventory(first)
        # Seal imported initial evidence only. New review/repair files are separate.
        for p in directory.rglob('*'):
            if p.is_file() and not (rich and p.name == 'phase_diagnostics.json'):
                sealed[str(p.resolve())]=a.digest(p)
        for p in (child/'captures').rglob('*') if (child/'captures').exists() else []:
            if p.is_file():sealed[str(p.resolve())]=a.digest(p)
        status = 'passed' if already_passed else 'physics_ready_for_review' if first['status']=='evaluated' else 'planned'
        manifest=dict(schema='buildarena-adaptive-v1',status=status,
            created=a.now(),run=str(child),task=task,category=old['category'],level=old['level'],model=model,
            api_provider='openai',jev_model=None if decision_policy=='gpt_only' else a.DECIDER,
            seed_id=f'paired_original_{n:02}',source_run=str(source),source_seed_sha256=cm['seed_design_sha256'],
            max_rounds=3,max_tokens=old['max_tokens'],tracking_seed=original_job['tracking_seed'],reviews_used=0,
            revisions=[first],reviews=[],requests=[],source_hashes=a.sources(),implementation_hashes=hashes,
            prompt_version=a.generation.prompts.VERSION,prompt_sha256=prompt_hash,
            source_generation_prompt_sha256=old['prompt_sha256'],seed_design_sha256=cm['seed_design_sha256'],prices=prices,
            planned_text_bytes=len(prompt.encode())+(child/'seed_design.json').stat().st_size+30000,
            machine_project=str(a.BASE/'datacache'/f"{old['category']}_{old['level']}_sol-strategy_{stamp}_{n:02}"),
            initial_generation_reused=True,http_retries=0,decision_policy=decision_policy,max_jev_requests=6,max_sol_images=4,max_jev_preview_images=2,
            cross_design_memory=False,retrieved_cases=cases,rsi_claim=False)
        manifest.update(settings)
        if rich:
            manifest.update(representation=old.get('representation','operations'), initial_pass_carried_forward=already_passed)
        a.save(child,manifest)
        jobs.append(dict(design=n,run=str(child),status=manifest['status'],source_run=str(origin),tracking_seed=original_job['tracking_seed']))
        if rich:
            if first['status'] == 'evaluated' and not already_passed:
                program = a.read(first['design_path'])
                series, controls = phase.buildarena_trace(first, program, include_positions=True)
                diagnostics = phase.describe(first, task, series, controls)
                available = evidence.inventory(first)
                schedule = a.read(first['control_path']) if first.get('control_path') else program
                context = frames.run_context(first, diagnostics, series, schedule, available)
                candidates = frames.candidate_frames(next(iter(diagnostics['events']), None), available)
                sent = frames.request_payload(diagnostics, candidates, a.DECIDER, context)
                a.write(child/'reviews/review_01/preview_request.json',sent)
            continue
        # Reviewable offline request; no inference or physics starts in Plan.
        direct=decision_policy=='gpt_only'
        state,groups,previews=evidence.make_review_evidence(child,manifest,1,include_previews=not direct)
        if direct:
            bundle='FULL_CONTEXT' if groups.get('FULL_CONTEXT') else 'MOTION' if groups.get('MOTION') else 'TEXT_ONLY'
            decision=dict(strategy='GPT_DIRECT_REPAIR',evidence_bundle=bundle)
            sent,selected=strategy_workflow.repair_payload(child,manifest,decision,state,groups,first)
            _, sent = experiment_api.chat_request('openai', sent)
        else:
            sent=strategy_workflow.payload(state,groups,previews,manifest,cases=cases)
        a.write(child/'reviews/review_01/preview_request.json',sent)
    manifest=dict(schema='buildarena-strategy-rerun-v2',model=model,api_provider='openai',jev_model=None if decision_policy=='gpt_only' else a.DECIDER,decision_policy=decision_policy,status='planned',run=str(run),created=a.now(),samples=5,
        source_batch=str(source),source_batch_sha256=a.digest(source/'batch.json'),
        category=old['category'],level=old['level'],task=task,jobs=jobs,max_rounds=3,
        implementation_hashes=hashes,source_hashes=a.sources(),prompt_version=a.generation.prompts.VERSION,prompt_sha256=prompt_hash,
        source_generation_prompt_sha256=old['prompt_sha256'],initial_evidence_hashes=sealed,
        prices=prices,cross_design_memory=False,memory_bank=str(memory_bank) if memory_bank else None,
        **settings)
    save(run,manifest)
    if update_latest:
        a.write(STORE/'latest.json',dict(run=str(run)))
        if decision_policy=='gpt_only':a.write(STORE/'latest_gpt_only.json',dict(run=str(run),source_batch=str(source)))
        print_estimate(run,manifest);print('PLANNED STRATEGY RERUN:',run,flush=True)
    return run,manifest


def verify(run,manifest):
    if manifest['samples']!=5 or len(manifest['jobs'])!=5 or manifest['max_rounds']!=3:raise ValueError('Invalid paired rerun bounds.')
    for group in ('source_hashes','implementation_hashes','initial_evidence_hashes'):
        for path,digest in manifest[group].items():
            if a.digest(path)!=digest:raise ValueError('Pinned source/evidence changed: '+path)
    if a.digest(Path(manifest['source_batch'])/'batch.json')!=manifest['source_batch_sha256']:raise ValueError('Comparison source changed.')
    if a.digest(run/'combined_prompt.txt')!=manifest['prompt_sha256']:raise ValueError('Planned repair prompt changed.')
    if manifest.get('source_generation_prompt_sha256') and a.digest(run/'source_generation_prompt.txt')!=manifest['source_generation_prompt_sha256']:
        raise ValueError('Archived generation prompt changed.')
    for job in manifest['jobs']:
        if Path(job['run']).resolve()!=run.resolve()/f"design_{job['design']:02}":raise ValueError('Unexpected child path.')
        a.verify(Path(job['run']),a.read(Path(job['run'])/'manifest.json'))


def estimate(manifest):
    children=[a.read(Path(j['run'])/'manifest.json') for j in manifest['jobs']]
    children=[c for c in children if c['status'] not in batch.TERMINAL]
    total=sum(Decimal(a.estimate(m)['estimated_full_remaining_batch_usd']) for m in children)
    jev_calls = sum(c.get('max_jev_requests',6) for c in children)
    if manifest.get('decision_policy') == frames.RICH_POLICY:
        jev_calls -= sum(not c['reviews'] and c['revisions'][0]['status'] == 'construction_failed'
                         for c in children)
    return dict(designs=5,active_designs=len(children),decision_policy=manifest.get('decision_policy','strategy_v2'),initial_generation_calls=0,
        max_jev_calls=jev_calls,max_gpt_repair_calls=sum(c['max_rounds'] for c in children),max_new_physics_tests=sum(c['max_rounds'] for c in children),
        max_jev_preview_sheets_per_call=max((c.get('max_jev_preview_images',2) for c in children),default=0),max_gpt_original_images_per_repair=max((c.get('max_sol_images',4) for c in children),default=0),
        estimated_full_rerun_usd=str(total),note='Planning allowance, not a guaranteed cost or dollar cap. No generation, duplicate paid requests or automatic HTTP retries.')


def print_estimate(run,manifest):
    print('RERUN ESTIMATE BEFORE INFERENCE',flush=True)
    print(json.dumps(estimate(manifest),indent=2),flush=True)



def run_batch(run):
    manifest=a.read(run/'batch.json');verify(run,manifest)
    if report(run,manifest)['completed']==5:print('Already terminal.');return
    a.ensure_not_stopped(run)
    lock=a.STORE/'batch_runner';(lock/'physics_evaluation').mkdir(parents=True,exist_ok=True)
    with a.console.exclusive_runner(lock):
        batch.check_observer()  # Includes observer-v2 compatibility before paid decisions.
        if manifest.get('decision_policy') != frames.RICH_POLICY:
            try:
                catalog=a.generation.api_catalog()
                for model in manifest['prices']:
                    if any(x['id']==model for x in catalog):manifest['prices'][model]=a.generation.prices_for(catalog,model)
            except Exception:
                print('Public price refresh unavailable; using visible dated rates.',flush=True)
        for job in manifest['jobs']:
            child=Path(job['run']);cm=a.read(child/'manifest.json');cm['prices']=manifest['prices'];a.save(child,cm)
        print_estimate(run,manifest)
        manifest['status']='running';save(run,manifest)
        try:
            for job in manifest['jobs']:
                a.ensure_not_stopped(run)
                child=Path(job['run']);cm=a.read(child/'manifest.json')
                if cm['status'] in batch.TERMINAL:continue
                print(f"{manifest.get('decision_policy','strategy_v2')} DESIGN {job['design']}/5: same original seed; no generation charge.",flush=True)
                a.run_workflow(child,game_ready=True,refresh_prices=False)
                job['status']=a.read(child/'manifest.json')['status'];save(run,manifest)
            manifest.update(status='finished',finished=a.now());save(run,manifest)
        except BaseException:
            manifest.update(status='stopped_or_error',error=traceback.format_exc());save(run,manifest);raise


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['plan','check','run','status','stop'])
    p.add_argument('--run-dir');p.add_argument('--source-batch',default=str(DEFAULT));p.add_argument('--memory-bank')
    p.add_argument('--allow-abandon',action='store_true');p.add_argument('--repair-images',choices=('expanded','selective'),default='expanded')
    p.add_argument('--decision-policy',choices=('strategy_v2','gpt_only',frames.RICH_POLICY),default='strategy_v2')
    args=p.parse_args()
    if args.stage=='plan':plan(args.source_batch,args.memory_bank,args.allow_abandon,args.repair_images,args.decision_policy);return
    run=resolve(args.run_dir);manifest=a.read(run/'batch.json')
    if args.stage=='status':print(json.dumps(report(run,manifest),indent=2))
    elif args.stage=='stop':batch.stop(run)
    elif args.stage=='check':verify(run,manifest);print('Observer:',batch.check_observer());print_estimate(run,manifest)
    else:run_batch(run)


if __name__=='__main__':main()
