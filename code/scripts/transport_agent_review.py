"""Draft, replay and retain a child agent using Sol and the measured design record."""
import copy
from pathlib import Path

import buildarena_adaptive as a
import sol_lift_skills as skills
import strategy_evidence
import transport_agent_policy as p

LIMIT = 7
SCHEMA = dict(type='object',additionalProperties=False,
              properties=dict(action=dict(type='string',enum=['read','edit','test','finish']),
                              target=dict(type='string'), offset=dict(type='integer'), value=dict(type='string')),
              required=['action','target','offset','value'])
PROTOCOL = """Use one action per response. read(target=file ID, offset=character position);
edit(target=one editable field, value=complete replacement); test; finish(value=evidence,
hypothesis, predicted effect and test interpretation). Empty strings and zero for unused fields.
A changed draft must pass test after its last edit. You have seven calls total."""
IMPLEMENTATION = """BuildArena L3. The latest design record identifies the current task. GPT-5 produces complete operation-list machines and controls.
Official construction and physics decide success. Stop on first pass or after three repairs.
Each repair can see up to 16 captioned screenshots and previous program and observations.
GPT-5 retrieves skills before construction and each repair and reports which skills it used.
A failed-to-passing repair yields a candidate; GPT-5 creates an entry, links equivalent
evidence or versions an existing skill. Later main designs inherit that library.
After every terminal main design Sol can inspect artifacts, edit any of the five prompt
hooks or their shared Python logic, replay the draft, and submit it to matched fresh tests.
A promoted agent supplies the next design and the next Sol improvement instructions."""

def version_id(v):
    return skills.signature(v)


def hook(version, root, fallbacks=()):
    chain=[version,*fallbacks]
    rollback=root/'policy_rollback.json'
    def apply(stage,text,facts,frames):
        args = dict(stage=stage,text=text,facts=facts,frames=frames)
        a.write(root/'hook_inputs'/stage/(skills.signature(args)+'.json'), args)
        start=a.read(rollback)['index'] if fallbacks and rollback.exists() else 0
        for index in range(start,len(chain)):
            try:
                return p.apply(chain[index], **args)
            except p.PolicyError as exc:
                if index+1==len(chain):
                    raise
                a.write(rollback,dict(index=index+1,stage=stage,error=str(exc),
                                      failed=version_id(chain[index]),active=version_id(chain[index+1])))
    return apply


def replay(old,new,run,context,review_inputs=()):
    cases = [a.read(path) for path in sorted((run/'hook_inputs').glob('*/*.json'))]
    cases.extend(dict(stage='review',text=PROTOCOL,facts=facts,frames=[]) for facts in (review_inputs or [context]))
    observed = len(cases)
    # Validate conditional branches even after an invalid initial design with no repair.
    for stage in p.STAGES:
        if not any(c['stage']==stage for c in cases):
            cases.append(dict(stage=stage,text='Fixture prompt',facts={},frames=[
                dict(view='front',phase='before'),dict(view='side',phase='during')] if stage=='repair' else []))
    results=[]
    for i, args in enumerate(cases):
        before = p.apply(old,**args)
        after = p.apply(new,**args)
        results.append(dict(stage=args['stage'], observed=i<observed,
                            changed=before!=after, before=skills.signature(before),after=skills.signature(after)))
    return results


def evidence(run):
    files = {}
    for path in sorted(run.rglob('*')):
        if not path.is_file():
            continue
        if (path.suffix.lower()=='.png' or path.name in (
            'error.txt','design_response.txt','selection.json','manifest.json','skill_results.json',
            'summary.json','operations.jsonl','library.json','combined_prompt.txt','design.json','response.json')
            or 'hook_inputs' in path.parts):
            files[path.relative_to(run).as_posix()] = path
    for module in (skills, strategy_evidence):
        path=Path(module.__file__)
        files['implementation/'+path.name]=path
    for name in ('strategy_workflow.py','buildarena_adaptive_batch.py','run_sol_lift_skills.py',
                 'transport_agent_policy.py','transport_agent_review.py','run_transport_agent.py'):
        files['implementation/'+name]=Path(__file__).with_name(name)
    return files


def review(root,run,parent,context,key,ask=skills.ask):
    saved=root/'decision.json'
    if saved.is_file():
        return a.read(saved)
    files=evidence(run)
    # Stable, hierarchical listing. Sol may request a directory prefix to enumerate all IDs.
    listing=sorted(files)
    context=dict(context,implementation=IMPLEMENTATION, current_version=parent,
                 editing_contract=p.CONTRACT, files=[k for k in listing if not k.endswith('.png')][:100],
                 screenshot_examples=[k for k in listing if k.endswith('.png')][:12],
                 directory_lookup='read a directory prefix (empty for root) to list IDs; offset pages the listing')
    draft=copy.deepcopy(parent)
    transcript=[]
    review_inputs=[]
    tested=None
    image=None
    a.write(root/'brief.json',context)
    for step in range(1,LIMIT+1):
        directory=root/f's{step}'
        turn=dict(brief=context,transcript=list(transcript),step=step,remaining_including_this=LIMIT-step+1)
        review_inputs.append(turn)
        instruction,_=p.apply(parent,'review',PROTOCOL,turn,[])
        try:
            action=ask(directory,instruction,turn,SCHEMA,key,model=a.MODEL,image=image)
        except ValueError as exc:
            if not (directory/'response.json').is_file():
                raise
            image=None
            reply='Incomplete tool response: '+str(exc)
            transcript.append(dict(result=reply))
            a.write(directory/'tool.json',transcript[-1])
            continue
        image=None
        kind,target,value=action['action'],action['target'],action['value']
        reply=''
        try:
            if kind=='read':
                offset=max(0,action['offset'])
                if target in files and files[target].suffix.lower()=='.png':
                    image=strategy_evidence.image_part(dict(path=str(files[target]),sha256=a.digest(files[target])))
                    reply='Image attached to next call: '+target
                elif target in files:
                    with files[target].open(encoding='utf-8-sig',errors='replace') as f:
                        f.read(min(offset,4000000))
                        reply=f.read(8500)
                else:
                    reply='\n'.join(k for k in listing if k.startswith(target))[offset:offset+8500]
            elif kind=='edit':
                if len(value)>18000 or target not in ('code',*p.STAGES):
                    raise ValueError('Unknown target or edit too long')
                if target=='code':
                    draft['code']=value
                else:
                    draft['prompts'][target]=value
                tested=None
                reply='Saved child draft '+version_id(draft)
            elif kind=='test':
                tests=replay(parent,draft,run,context,review_inputs)
                a.write(directory/'replay.json',tests)
                tested=version_id(draft) if any(row['changed'] for row in tests) else None
                reply=dict(verified=tested, changed=[r['stage'] for r in tests if r['changed']])
            elif kind=='finish':
                if draft!=parent and tested!=version_id(draft):
                    raise ValueError('Draft needs a passing replay with an observable change')
                if not value.strip():
                    raise ValueError('Supply an evidence-based rationale')
                reply='submitted'
            else:
                raise ValueError('Unknown action')
        except (ValueError,TypeError,KeyError) as exc:
            reply='Tool error: '+str(exc)
        transcript.append(dict(action=action, result=reply))
        a.write(directory/'tool.json',transcript[-1])
        a.write(directory/'draft.json',draft)
        if reply=='submitted':
            break
    accepted=reply=='submitted' and draft!=parent
    result=dict(candidate=draft if accepted else parent, proposed=draft, submitted=accepted,
                reason=value if reply=='submitted' else 'Tool budget exhausted without a tested submission',
                steps=len(transcript), parent=version_id(parent))
    a.write(saved,result)
    return result

