"""Audit saved Support generation traces offline; no network or game controls."""
import argparse
from collections import Counter
from contextlib import closing
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path, PureWindowsPath
import sqlite3

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = ROOT / 'outputs/buildarena/original_support_hard_sol_20261103_163702_b92bd0'
ONE_SHOT = ROOT / 'outputs/buildarena/oneshot_support_hard_20261104_1737004eea'
GPT5_ONE_SHOT = ROOT / 'outputs/buildarena/oneshot_support_hard_20261104_19565387a9'
PAPER_SOURCE = 'https://arxiv.org/html/2510.16559v7#A4'
# Appendix D, Table 5, Support: input k (1/2/3), output k (1/2/3), requests (1/2/3).
PAPER = {
    'GPT-5': [1063.6,4040.2,7348.7,99.8,164.5,209.9,89.9,179.7,242.0],
    'GPT-4o': [1008.6,748.7,1671.8,19.5,19.0,22.5,102.5,135.7,192.5],
    'Claude-4': [116.3,548.5,1134.4,8.6,30.9,40.3,26.7,94.4,135.1],
    'Grok-4': [301.8,545.1,1152.0,7.6,11.9,14.7,45.5,69.4,91.1],
    'Gemini-2.0': [425.3,1413.9,2308.0,10.4,20.1,22.2,62.7,142.2,186.5],
    'DeepSeek-3.1': [484.4,299.0,424.8,22.1,19.3,18.4,70.5,57.0,64.8],
    'Qwen-3': [880.1,817.5,1263.5,17.7,23.9,23.3,63.8,89.4,104.0],
    'Kimi-K2': [508.8,1750.3,861.1,8.6,22.6,7.3,60.9,160.0,64.2],
    'Seed-1.6': [880.3,2043.2,5423.0,51.5,112.2,165.4,78.3,165.5,293.2],
}
# Support Lv.3, paper v7 Table 2: mean parts, success %, mean official load.
PAPER_RESULTS = {
    'GPT-5':[115.6,10.9,24.9], 'GPT-4o':[29.9,0.0,0.0],
    'Claude-4':[31.5,0.0,0.0], 'Grok-4':[33.3,0.0,0.0],
    'Gemini-2.0':[41.0,0.0,0.0], 'DeepSeek-3.1':[17.8,0.0,0.0],
    'Qwen-3':[22.2,0.0,0.0], 'Kimi-K2':[16.5,0.0,0.0],
    'Seed-1.6':[68.8,3.1,7.1],
}
COMBINED_COLUMNS=['Model / workflow','n','Mean parts','Success (%)','Mean max load',
                  'Input (k)','Output (k)','LLM requests','Team reply turns',
                  'Batch time / n (min)','Cost / design (USD)']
USAGE_KEYS = ('input_tokens', 'output_tokens', 'reasoning_tokens', 'cached_input_tokens',
              'visible_output_tokens', 'reported_cost_usd')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def model_label(run):
    model=run['model']
    return {'openai/gpt-5':'GPT-5','openai/gpt-6.1-sol':'GPT-6.1 Sol'}.get(model,model)


def run_label(run):
    return model_label(run)+' ('+run['workflow']+')'


def usage_values(usage):
    output = usage['completion_tokens']
    reasoning = usage.get('completion_tokens_details', {}).get('reasoning_tokens', 0)
    if not 0 <= reasoning <= output:
        raise ValueError('Reasoning tokens must be a subset of output tokens.')
    return dict(input_tokens=usage['prompt_tokens'], output_tokens=output,
                reasoning_tokens=reasoning, visible_output_tokens=output-reasoning,
                cached_input_tokens=usage.get('prompt_tokens_details', {}).get('cached_tokens', 0),
                reported_cost_usd=usage['cost'])


def aggregate(designs):
    keys = (*USAGE_KEYS, 'api_requests', 'team_reply_turns')
    totals = {key: sum(d[key] for d in designs) for key in keys}
    return dict(n=len(designs), totals=totals,
                mean_per_design={key: value/len(designs) for key, value in totals.items()})


def physics_summary(path,n):
    evaluation=load(path)
    records=evaluation['records']
    if evaluation['n']!=n or len(records)!=n:
        raise ValueError('Physics and generation denominators must match.')
    complete=all(r['status'] in ('evaluated','construction_failed') for r in records)
    measured=[r for r in records if r['status']=='evaluated']
    result=dict(mean_parts=sum(r['parts'] for r in records)/n,
                success_rate_percent=sum(bool(r['analysis']['pass']) for r in measured)*100/n if complete else None,
                mean_max_load=sum(float(r['analysis']['ballast_max_weight_at_threshold']) for r in measured)/n if complete else None)
    for key,value in result.items():
        recorded=evaluation.get('summary',{}).get(key)
        if complete and (recorded is None or not math.isclose(recorded,value,rel_tol=1e-9,abs_tol=1e-9)):
            raise ValueError('Recorded physics summary disagrees with per-design results: '+key)
    return result


def combined_rows(audit):
    rows=[[model+' (paper)',64,*PAPER_RESULTS[model],v[2],v[5],v[8],None,None,None]
          for model,v in PAPER.items()]
    for run in audit['runs']:
        m=run['mean_per_design']; p=run['performance']
        time=next(t for t in audit['timing'] if t['run']==run['run'])
        rows.append([run_label(run),run['n'],p['mean_parts'],p['success_rate_percent'],p['mean_max_load'],
                     m['input_tokens']/1000,m['output_tokens']/1000,m['api_requests'],m['team_reply_turns'],
                     time['batch_seconds']/60/run['n'],m['reported_cost_usd']])
    return rows


def original_metrics(run):
    manifest = load(run/'manifest.json')
    databases = manifest['construction_databases']
    if len(databases) != 1:
        raise ValueError('Audit expects one construction database.')
    database = Path(databases[0])
    if not database.is_file():
        # A moved workspace may retain the absolute path from the recording host.
        archived = PureWindowsPath(databases[0])
        if archived.name == 'task_database.db' and archived.parent.parent.name == 'datacache':
            database = ROOT/'baseline/BuildArena/datacache'/archived.parent.name/archived.name
    with closing(sqlite3.connect(database.resolve().as_uri()+'?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        tasks = [dict(t) for t in db.execute('SELECT * FROM task')]
    roots = sorted((t for t in tasks if t['stage']=='plan'), key=lambda t: int(t['name'].split('_')[-1]))
    owner = {t['stage']+'_'+t['id']: t.get('bind_plan') or t['id'] for t in tasks}
    with closing(sqlite3.connect(f'file:{(run/"requests.db").as_posix()}?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        requests = [dict(row) for row in db.execute('SELECT * FROM requests')]
    if any(r['status']!='returned' or r['http_status']!=200 or not r['usage'] for r in requests):
        raise ValueError('Unaccounted/non-returned requests need separate handling before reporting.')
    if any(r['task'] not in owner for r in requests):
        raise ValueError('Unattributed request: refusing to omit its usage.')
    designs = []
    for index, root in enumerate(roots, 1):
        rows = [r for r in requests if owner[r['task']]==root['id']]
        stage_calls = Counter(r['task'].split('_',1)[0] for r in rows)
        stages = [t for t in tasks if (t.get('bind_plan') or t['id'])==root['id']]
        if stage_calls['plan']!=1 or sum(t['stage']=='draft' for t in stages)!=1:
            raise ValueError('Turn classification requires one planner reply and one final draft summary.')
        # For this pinned implementation each HTTP request yields one model reply.
        # Planner and the drafter's post-team summary are direct on_messages calls.
        team_turns = len(rows)-stage_calls['plan']-1
        values = [usage_values(json.loads(row['usage'])) for row in rows]
        designs.append(dict(design=index, plan_id=root['id'], api_requests=len(rows),
                            team_reply_turns=team_turns, direct_model_replies=stage_calls['plan']+1,
                            stage_requests=dict(stage_calls),
                            final_task_api_replies=sum(t['turn']-1 for t in stages),
                            **{key: sum(v[key] for v in values) for key in USAGE_KEYS}))
    if sum(d['api_requests'] for d in designs)!=len(requests):
        raise ValueError('Every request must be attributed exactly once.')
    result = dict(model=manifest['model'], workflow='original workflow', run=str(run), designs=designs, **aggregate(designs))
    result['requests_missing_from_final_task_counters'] = (
        len(requests)-sum(d['final_task_api_replies'] for d in designs))
    return result


def one_shot_metrics(run):
    manifest = load(run/'manifest.json')
    designs = []
    for item in manifest['designs']:
        if item['attempted_requests']!=1 or item['http_status']!=200:
            raise ValueError('One-shot audit expects exactly one returned request per design.')
        designs.append(dict(design=item['design'], api_requests=1, team_reply_turns=0,
                            direct_model_replies=1, api_seconds=item['api_seconds'],
                            **usage_values(item['usage'])))
    if len(designs)!=manifest['n_sample']:
        raise ValueError('Missing one-shot design.')
    return dict(model=manifest['model'], workflow='one shot', run=str(run), designs=designs, **aggregate(designs))


def timing_snapshot(original, one_shot):
    """Freeze file-metadata timing evidence before subsequent report writes."""
    def iso(timestamp):
        return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()
    om = original/'manifest.json'
    sm = one_shot/'manifest.json'
    start = (one_shot/'combined_prompt.txt').stat().st_mtime
    return [dict(workflow='original workflow', start_utc=iso(om.stat().st_birthtime),
                 finish_utc=iso(om.stat().st_mtime),
                 batch_seconds=om.stat().st_mtime-om.stat().st_birthtime,
                 basis='Original manifest NTFS creation to final generation manifest write; timestamp-derived estimate.'),
            dict(workflow='one shot', start_utc=iso(start), finish_utc=iso(sm.stat().st_mtime),
                 batch_seconds=sm.stat().st_mtime-start,
                 basis='Combined prompt file write to final generation manifest write; timestamp-derived estimate.')]


def markdown_table(headers, rows):
    def fmt(value):
        return 'NR' if value is None else f'{value:,.2f}' if isinstance(value,float) else str(value)
    return ('| '+' | '.join(headers)+' |\n|'+ '|'.join(['---']*len(headers))+'|\n'+
            '\n'.join('| '+' | '.join(map(fmt,row))+' |' for row in rows)+'\n')


def render(audit):
    runs = audit['runs']
    text = '## Performance and generation resources: Support Lv.3\n\n'
    text += ('All values below are per-design means unless labeled batch totals. Local n=5 per condition; '
             'published n=64. Input/output are cumulative across requests, matching Table 5\'s definition.\n\n')
    text += markdown_table(COMBINED_COLUMNS,combined_rows(audit))
    text += ('\nPerformance source: [BuildArena v7, Table 2](https://arxiv.org/html/2510.16559v7); '
             'resource source: [Appendix D Table 5]('+PAPER_SOURCE+'). '
             'NR = not reported in that table; it contains no elapsed-time '
             'column, conversation-turn column or dollar-cost column. This revision includes GPT-5; '
             'the older bundled v3 PDF has only eight resource rows in its Table 3. Full Lv.1/2/3 resource '
             'figures are in generation_comparison.csv; untested local levels remain blank.\n\n')
    text += ('Local physics columns are recomputed from saved evaluation records, retaining all five '
             'attempts in the denominator. Valid failures contribute zero official load. Incomplete '
             'telemetry leaves success/load blank. These are the original benchmark criteria; a pass '
             'does not certify an intact bridge or sustained support for the full simulation.\n\n')
    text += ('A **team reply turn** means one agent reply inside drafter/reviewer, builder/guidance '
             'or refinement round-robin conversation, not a pair of replies and not a tool execution. '
             'Original counts exclude one direct planner reply and one direct final-draft-summary reply '
             'per design. All API/model reply counts include both. One shot has zero multi-agent '
             'conversation turns and one model reply per design. Paper LLM requests are not assumed '
             'to equal conversation turns.\n\n')
    text += ('Output counts include provider-reported reasoning tokens as a subset, not an additional '
             'sum. Visible output below is completion minus reasoning; input includes repeated history '
             'and cache hits. Cache hits affect cost, not the cumulative token count. Paper/provider '
             'token accounting may differ. Reported cost uses historical response usage, not a current '
             'price estimate.\n\n')
    detail=[]
    for run in runs:
        for d in run['designs']:
            detail.append([run_label(run),d['design'],d['input_tokens'],d['output_tokens'],
                           d['reasoning_tokens'],d['visible_output_tokens'],d['api_requests'],
                           d['team_reply_turns'],round(d['reported_cost_usd'],6)])
    text += markdown_table(['Workflow','Design','Input tokens','Output tokens','Reasoning subset',
                            'Visible output','API calls','Team turns','USD'],detail)
    text += '\n### Generation elapsed time\n\n'
    text += markdown_table(['Workflow','Batch generation (min)','Batch time / 5 (min)','Start UTC','Finish UTC'],
                           [[t['label'],t['batch_seconds']/60,t['batch_seconds']/60/t['n'],
                             t['start_utc'],t['finish_utc']] for t in audit['timing']])
    text += ('\nElapsed times are **timestamp-derived estimates**, not originally recorded stopwatch '
             'measurements. Batch time / n is amortized elapsed time, not a mean of individual '
             'design lifetimes (the scheduler interleaves stages). Original: initial manifest creation '
             'to its final generation write. One shot: combined prompt write to final manifest write. '
             'Timing evidence is frozen in generation_timing.json. These figures include scheduling, '
             'local export and retries, exclude physics, and cannot be interpreted as pure inference '
             'speed. The original spatial/agent.py also sleeps five seconds per streamed event.\n\n')
    for one in runs:
        if one['workflow']!='one shot':
            continue
        api=sum(d['api_seconds'] for d in one['designs'])
        text += f'{run_label(one)} explicitly measured HTTP time: {api/60:.2f} minutes total; {api/one["n"]:.2f} seconds per design.\n\n'
    text += 'No equivalent HTTP stopwatch field was recorded for the original batch.\n\n'
    text += ('**Retry accounting:** original HTTP traces contain 1,470 returned HTTP-200 requests. '
             'The final task counters account for 1,170; an earlier 300-call build attempt for Design 5 '
             'failed and was retried. All 1,470 are included here. The final task.turn counters also '
             'include stage-start messages, so summing them is not a reliable resource total. '
             'The earlier interrupted custom-wrapper batch is a different run and is excluded.\n\n')
    text += ('These are descriptive pilot comparisons. Different models, game versions, representation '
             'and execution adapters, caching and workflow limits prevent attributing the result '
             'solely to agent collaboration. No RSI or further generation was run to produce this audit.\n')
    return text


def build(original=ORIGINAL, one_shot=ONE_SHOT, additional_one_shots=(GPT5_ONE_SHOT,)):
    paths=[original,one_shot,*additional_one_shots]
    if len({str(p.resolve()) for p in paths})!=len(paths):
        raise ValueError('Duplicate run paths would double count designs.')
    runs=[original_metrics(original),one_shot_metrics(one_shot),
          *[one_shot_metrics(p) for p in additional_one_shots]]
    for run,path in zip(runs,paths):
        run['performance']=physics_summary(path/'support_evaluation/evaluation.json',run['n'])
    timing_file=original/'support_evaluation/generation_timing.json'
    timing=load(timing_file) if timing_file.exists() else timing_snapshot(original,one_shot)
    # Upgrade the initial two-run snapshot without recomputing its frozen times.
    for i,t in enumerate(timing):
        if 'run' not in t:
            t['run']=str(paths[i])
    indexed={t['run']:t for t in timing}
    timing=[]
    for run,path in zip(runs,paths):
        t=indexed.get(run['run'])
        if t is None:
            t=timing_snapshot(original,path)[1]
        if t['workflow']!=run['workflow']:
            raise ValueError('Timing snapshot does not match workflow.')
        t.update(run=run['run'],label=run_label(run),n=run['n'])
        timing.append(t)
    audit=dict(paper_source=PAPER_SOURCE, runs=runs, timing=timing,
               sources=[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                        for p in (original/'requests.db',*[path/'manifest.json' for path in paths],
                                  *[path/'support_evaluation/evaluation.json' for path in paths])])
    text=render(audit)
    columns=['Task','Model','n']+[f'{metric} Lv.{level}' for metric in
              ('Input tokens (k)','Output tokens (k)','LLM requests') for level in (1,2,3)]
    rows=[['Support',model,64]+values for model,values in PAPER.items()]
    for run in runs:
        m=run['mean_per_design']
        rows.append(['Support',run_label(run),run['n'],
                     None,None,m['input_tokens']/1000,None,None,m['output_tokens']/1000,
                     None,None,m['api_requests']])
    for run in paths:
        target=run/'support_evaluation'; target.mkdir(exist_ok=True)
        (target/'generation_timing.json').write_text(json.dumps(timing,indent=2)+'\n',encoding='utf-8')
        (target/'generation_metrics.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
        (target/'generation_comparison.md').write_text(text,encoding='utf-8')
        (target/'combined_comparison.md').write_text(
            '# Support Lv.3: performance and generation resources\n\n'+
            markdown_table(COMBINED_COLUMNS,combined_rows(audit))+
            '\nPer-design means. Local n=5; paper n=64. NR = not reported. '
            'Time is timestamp-derived batch generation time divided by n; physics excluded. '
            'Output includes reasoning; failures remain in the denominator. See generation_comparison.md for sources and accounting notes.\n',encoding='utf-8')
        with (target/'combined_comparison.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(COMBINED_COLUMNS);writer.writerows(combined_rows(audit))
        with (target/'generation_comparison.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(columns);writer.writerows(rows)
        fields=['model','workflow','design',*USAGE_KEYS,'api_requests','team_reply_turns']
        with (target/'per_design_generation.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore');writer.writeheader()
            for item in runs:
                writer.writerows(dict(model=model_label(item),workflow=item['workflow'],**d) for d in item['designs'])
    return audit,text


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original-run',type=Path,default=ORIGINAL)
    parser.add_argument('--one-shot-run',type=Path,default=ONE_SHOT)
    parser.add_argument('--additional-one-shot-run',type=Path,action='append',
                        help='Additional model run; defaults to the completed GPT-5 pilot.')
    args=parser.parse_args()
    audit,_=build(args.original_run,args.one_shot_run,args.additional_one_shot_run or (GPT5_ONE_SHOT,))
    print(json.dumps([dict(model=model_label(r),workflow=r['workflow'],**r['mean_per_design'],
                          generation_minutes_per_design=t['batch_seconds']/60/r['n'])
                     for r,t in zip(audit['runs'],audit['timing'])],indent=2))
