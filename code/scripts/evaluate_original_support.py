"""Evaluate five saved Support/hard designs using upstream preprocessing and scoring.

prepare/report are offline. run invokes the original game's UI automation in the
user's foreground terminal. No credentials or model client calls are needed.
"""
import argparse
from contextlib import closing, redirect_stdout
from datetime import datetime
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import traceback
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'baseline/BuildArena'
DEFAULT_RUN = ROOT / 'outputs/buildarena/original_support_hard_sol_20261103_163702_b92bd0'
PAPER = [
    ('GPT-5', [40.1, 80.3, 115.6, 85.9, 59.4, 10.9, 324.9, 178.4, 24.9]),
    ('GPT-4o', [36.8, 16.7, 29.9, 40.6, 0.0, 0.0, 181.2, 0.0, 0.0]),
    ('Claude-4', [8.0, 21.4, 31.5, 7.8, 1.6, 0.0, 36.8, 3.3, 0.0]),
    ('Grok-4', [18.7, 22.3, 33.3, 46.9, 15.6, 0.0, 211.4, 44.5, 0.0]),
    ('Gemini-2.0', [20.5, 23.5, 41.0, 23.4, 0.0, 0.0, 105.5, 0.0, 0.0]),
    ('DeepSeek-3.1', [19.0, 10.5, 17.8, 25.0, 0.0, 0.0, 122.6, 0.0, 0.0]),
    ('Qwen-3', [18.6, 18.0, 22.2, 12.5, 4.7, 0.0, 70.5, 13.9, 0.0]),
    ('Kimi-K2', [23.3, 34.7, 16.5, 29.7, 4.7, 0.0, 122.6, 18.6, 0.0]),
    ('Seed-1.6', [33.4, 36.2, 68.8, 45.3, 9.4, 3.1, 197.4, 25.8, 7.1]),
]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, indent=2, default=str) + '\n', encoding='utf-8')
    temporary.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model_label(evaluation):
    model=evaluation.get('model','GPT-6.1 Sol')
    return {'openai/gpt-5':'GPT-5','openai/gpt-6.1-sol':'GPT-6.1 Sol'}.get(model,model)


def new_attempt_directory(record, attempt):
    # Keep filenames below MAX_PATH without changing registry/system settings.
    project = Path(record['simulation_dir']).parent.parent.name
    if not project.endswith('_sim'):
        raise ValueError('Unexpected simulation project name.')
    return BASE/'datacache'/(project[:-4]+f'a{attempt:02}_sim')/'simulation'/record['machine_id']


def preflight_csv(directory, name):
    path=directory/f'simulation_log_{name}.csv'
    if os.name=='nt' and len(str(path.resolve())) >= 250:
        raise ValueError(f'Test CSV path is too long ({len(str(path.resolve()))} characters).')
    # Check actual write access before giving the game any controls. The upstream
    # routine replaces this empty placeholder at the beginning of the live test.
    with path.open('x',encoding='utf-8'):
        pass
    return path


def select_candidates(database):
    """One terminal candidate per root; prefer the refined successor, never both."""
    with closing(sqlite3.connect(f'file:{database.resolve().as_posix()}?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        tasks = [dict(r) for r in db.execute('SELECT * FROM task')]
        machines = [dict(r) for r in db.execute('SELECT * FROM machine')]
    roots = sorted((t for t in tasks if t['stage'] == 'plan'), key=lambda t: int(t['name'].split('_')[-1]))
    if len(roots) != 5 or any(t['status'] in ('pending', 'processing') for t in tasks):
        raise ValueError('Expected exactly five root plans and no active construction tasks.')
    selected = []
    for index, root in enumerate(roots, 1):
        if root['sub_structure'] != 1:
            raise ValueError('This evaluator requires single-structure plans; do not score components as designs.')
        candidates = [m for m in machines if m['bind_plan'] == root['id'] and m['status'] != 'objected']
        candidates = [m for m in candidates if m['status'] in ('completed', 'unverified')]
        refined = [m for m in candidates if m['id'].endswith('_rfd')]
        candidates = refined or candidates
        if len(candidates) != 1:
            raise ValueError(f'Design {index}: expected one final candidate, found {len(candidates)}.')
        machine = candidates[0]
        # run_refine stores a task-ID path, although exports use the machine ID.
        source = database.parent / 'machine' / machine['id'] / (machine['id'] + '.json')
        if not source.is_file():
            raise FileNotFoundError(source)
        selected.append(dict(design=index, code_index=index-1, plan_id=root['id'],
                             machine_id=machine['id'], source_json=str(source.resolve()),
                             source_sha256=sha(source), construction_parts=machine['num_blocks'],
                             construction_status=machine['status'], status='prepared', attempts=[]))
    return selected


def select_one_shot_candidates(generation):
    n=generation['n_sample']
    attempts=generation['designs']
    if generation.get('status')!='generation_finished' or len(attempts)!=n:
        raise ValueError('One-shot generation has not finished all requested design attempts.')
    if sorted(r['design'] for r in attempts)!=list(range(1,n+1)):
        raise ValueError('Duplicate or missing one-shot design indexes.')
    records=[]
    for r in sorted(attempts,key=lambda row:row['design']):
        base=dict(design=r['design'],code_index=r['design']-1,machine_id=r['machine_id'],
                  construction_parts=r.get('parts',0),parts=r.get('parts',0),attempts=[],
                  generation_status=r['status'])
        if r['status']!='ready_for_simulation':
            base.update(status='construction_failed',error=r.get('error','No completed machine was exported.'))
        else:
            source=Path(r['machine_json'])
            if not source.is_file():
                raise FileNotFoundError(source)
            base.update(status='prepared',source_json=str(source.resolve()),source_sha256=sha(source))
        records.append(base)
    return records


def setup_upstream():
    sys.path.insert(0, str(BASE))
    os.chdir(BASE)
    # Physics has no LLM stage. Do not activate any inference adapter or key.
    for name in list(os.environ):
        if name.endswith('_API_KEY') or name in ('BUILDARENA_RECORD_DIR', 'BUILDARENA_OPENROUTER_SETTINGS', 'BUILDARENA_PILOT_BUDGET_DB'):
            os.environ.pop(name, None)


def prepare(run):
    target = run / 'support_evaluation'
    manifest_path = target / 'evaluation.json'
    if manifest_path.exists():
        print('Existing evaluation preserved:', manifest_path)
        return json.loads(manifest_path.read_text(encoding='utf-8'))
    generation = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
    is_one_shot=generation.get('one_shot') is True and generation.get('task')=='support/hard'
    if not is_one_shot and (generation.get('entrypoint') != 'script.run_construction' or generation.get('task') != 'support/hard'):
        raise ValueError('Expected the original Support/hard construction run.')
    database = Path(generation['machine_project'])/'task_database.db' if is_one_shot else Path(generation['construction_databases'][0])
    records = select_one_shot_candidates(generation) if is_one_shot else select_candidates(database)
    target.mkdir(parents=True, exist_ok=True)
    setup_upstream()
    from simulation import simulation_support
    from analyze.sim_common import load_block_data
    # Short original-style paths also keep one-shot exports below Windows MAX_PATH.
    stage = (BASE/'datacache' if is_one_shot else target) / (database.parent.name + '_sim')
    saved = target / 'prepared_saved_machines'
    saved.mkdir(exist_ok=True)
    for record in records:
        if record['status']=='construction_failed':
            continue
        mid = record['machine_id']
        staged_json = stage / 'machine' / mid / (mid + '.json')
        staged_json.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(record['source_json'], staged_json)
        # Reuse upstream ballast, placement, rotation and embedded Lua verbatim.
        # Intercept only copying to the external game and UI execution in prepare.
        with (target / f'prepare_design_{record["design"]:02}.log').open('w', encoding='utf-8') as log, redirect_stdout(log), \
                patch.object(simulation_support, 'SavedMachines', str(saved)), \
                patch.object(simulation_support, 'run_simulation_sequence', return_value=None):
            simulation_support.main(str(staged_json), level='hard')
        sim_dir = stage / 'simulation' / mid
        record.update(simulation_dir=str(sim_dir),
                      prepared_bsg=str(sim_dir / f'{mid}_sim.bsg'),
                      parts=len(load_block_data(str(sim_dir / f'block_id_{mid}_sim.json'))))
    evaluation = dict(model=model_label(generation), task='Support', level=3, n=len(records), records=records,
                      workflow='one_shot' if is_one_shot else 'original',
                      original_database=str(database), source_run=str(run), api_calls_for_evaluation=0,
                      game_version='standalone Besiege 1.90-25333', paper_game_version='Steam Besiege 1.75 build 23370',
                      simulator='simulation.simulation_support', scorer='analyze.sim_support',
                      duration_seconds=17, aggregation='arithmetic mean over all requested designs; failed valid tests score zero load',
                      paper_source='user-supplied Table 2 screenshot; https://arxiv.org/html/2510.16559v3',
                      parts_exclude_test_ballast=True, status='prepared')
    if is_one_shot:
        evaluation.update(generation_reported_cost_usd=generation.get('total_reported_cost_usd'),
                          baseline_reference=str(DEFAULT_RUN/'support_evaluation/evaluation.json'))
    write(manifest_path, evaluation)
    report(target, evaluation)
    return evaluation


def validate_telemetry(path):
    positions, weights = [], []
    ignored_partial_rows = []
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.reader(stream):
            if len(row) < 2 or row[1].strip() != 'ID_Ballast':
                continue
            if len(row) in (2, 4) or (len(row) in (3, 5) and any(not v.strip() for v in row[2:])):
                # Clipboard snapshots can catch a line while Lua is appending it.
                # Keep the raw CSV; the original scorer also ignores these rows.
                ignored_partial_rows.append(row)
                continue
            if len(row) not in (3, 5):
                raise ValueError('Malformed ballast telemetry.')
            numbers = [float(row[0])] + [float(v) for v in row[2:]]
            if not all(math.isfinite(n) for n in numbers):
                raise ValueError('Nonfinite ballast telemetry.')
            (weights if len(row) == 3 else positions).append(numbers)
    if len(positions) < 2 or len(weights) < 2:
        raise ValueError('Missing ballast position/mass rows: infrastructure error, not a physics failure.')
    times = sorted(set(r[0] for r in positions))
    gaps = [b-a for a,b in zip(times, times[1:])]
    if times[0] > 0.5 or times[-1] < 14.5 or max(gaps, default=99) > 0.5:
        raise ValueError(f'Incomplete telemetry coverage: t={times[0]}..{times[-1]}; max gap={max(gaps, default=99)}.')
    mass_times = sorted(set(r[0] for r in weights))
    if mass_times[0] > 0.5 or mass_times[-1] < 14.5 or max((b-a for a,b in zip(mass_times,mass_times[1:])), default=99) > 0.5:
        raise ValueError('Incomplete ballast mass coverage; no physical score assigned.')
    return dict(position_rows=len(positions), weight_rows=len(weights),
                first_time=times[0], last_time=times[-1], max_gap=max(gaps),
                ignored_partial_rows=len(ignored_partial_rows), partial_row_examples=ignored_partial_rows[:5])


def score_recorded_csv(path):
    """Validate coverage, then feed complete captured rows to the original scorer.

    Clipboard fragments with an empty last field can otherwise make the upstream
    analyzer catch a conversion error and silently return all-zero metrics.
    Keep the original CSV unchanged and record a derived input when needed.
    """
    telemetry=validate_telemetry(path)
    from analyze.sim_support import analyze_simulation_support
    directory=path.parent
    if telemetry['ignored_partial_rows']:
        project=directory.parent.parent.name
        derived=BASE/'datacache'/(project[:-4]+'v'+sha(path)[:8]+'_sim')/'simulation'/directory.name
        derived.mkdir(parents=True,exist_ok=True)
        for name in (f'{directory.name}_sim.bsg',f'{directory.name}_sim.json',f'block_id_{directory.name}_sim.json'):
            shutil.copyfile(directory/name,derived/name)
        with path.open(encoding='utf-8-sig',newline='') as source, \
                (derived/path.name).open('w',encoding='utf-8',newline='') as out:
            writer=csv.writer(out)
            for row in csv.reader(source):
                if len(row) in (3,5) and row[1].strip()=='ID_Ballast' and all(v.strip() for v in row):
                    writer.writerow(row)
        telemetry.update(raw_csv_sha256=sha(path),analysis_csv=str(derived/path.name),
                         preprocessing='Complete numeric ballast rows only; partial clipboard fragments excluded; raw CSV retained.')
        directory=derived
    analysis=analyze_simulation_support(str(directory),verbose=True)
    return telemetry,analysis


def analyze_saved(run, design=None):
    """Recover scoring from recorded trajectories, with no game input or inference."""
    target=run/'support_evaluation'
    evaluation=json.loads((target/'evaluation.json').read_text(encoding='utf-8'))
    setup_upstream()
    for record in evaluation['records']:
        if design and record['design']!=design:
            continue
        if record['status']=='evaluated' or not record.get('csv_path'):
            continue
        path=Path(record['csv_path'])
        telemetry,analysis=score_recorded_csv(path)
        write(path.parent/'analysis.json',analysis)
        record.update(status='evaluated',telemetry=telemetry,analysis=analysis)
        record.pop('error',None)
        record['attempts'][-1]['analysis_recovered_at']=datetime.now().astimezone().isoformat()
        report(target,evaluation)
    report(target,evaluation)


def report(target, evaluation):
    records = evaluation['records']
    done = [r for r in records if r.get('status') == 'evaluated']
    failed=[r for r in records if r.get('status')=='construction_failed']
    n=evaluation.get('n',len(records))
    complete = len(done)+len(failed) == n
    summary = dict(n=n, evaluated=len(done), construction_failures=len(failed),
                   mean_parts=sum(r['parts'] for r in records)/n,
                   success_rate_percent=sum(bool(r['analysis']['pass']) for r in done)*100/n if complete else None,
                   mean_max_load=sum(float(r['analysis']['ballast_max_weight_at_threshold']) for r in done)/n if complete else None)
    evaluation['summary'] = summary
    evaluation['status'] = 'evaluated' if complete else 'incomplete'
    write(target/'evaluation.json', evaluation)
    columns = ['Task', 'Model', 'n'] + [f'{metric} Lv.{level}' for metric in ('Parts', 'Success (%)', 'Max load') for level in (1,2,3)]
    rows = [['Support', model, 64] + values for model, values in PAPER]
    if evaluation.get('workflow')=='one_shot':
        baseline=Path(evaluation['baseline_reference'])
        if baseline.is_file():
            reference_evaluation=json.loads(baseline.read_text(encoding='utf-8'))
            reference=reference_evaluation['summary']
            rows.append(['Support',model_label(reference_evaluation)+' (original workflow)',reference['n'],None,None,reference['mean_parts'],
                         None,None,reference['success_rate_percent'],None,None,reference['mean_max_load']])
    label=model_label(evaluation)+(' (one shot)' if evaluation.get('workflow')=='one_shot' else (
        ' (original workflow)' if evaluation.get('one_shot_reference') else ' (local)'))
    rows.append(['Support', label, n, None, None, summary['mean_parts'], None, None,
                 summary['success_rate_percent'], None, None, summary['mean_max_load']])
    if evaluation.get('workflow')!='one_shot' and evaluation.get('one_shot_reference'):
        reference_path=Path(evaluation['one_shot_reference'])
        if reference_path.is_file():
            reference_evaluation=json.loads(reference_path.read_text(encoding='utf-8'))
            reference=reference_evaluation['summary']
            rows.append(['Support',model_label(reference_evaluation)+' (one shot)',reference['n'],None,None,reference['mean_parts'],
                         None,None,reference['success_rate_percent'],None,None,reference['mean_max_load']])
    with (target/'comparison_table.csv').open('w', newline='', encoding='utf-8-sig') as out:
        writer = csv.writer(out); writer.writerow(columns); writer.writerows(rows)
    def fmt(v):
        return '—' if v is None else f'{v:.1f}' if isinstance(v, float) else str(v)
    text = 'Support comparison with supplied Table 2\n\n'
    text += '| ' + ' | '.join(columns) + ' |\n|' + '|'.join(['---']*len(columns)) + '|\n'
    text += '\n'.join('| ' + ' | '.join(map(fmt,row)) + ' |' for row in rows)
    text += (f'\n\nLocal results: {n} independent designs; only Lv.3 tested. Published rows: n=64. '
             'Local standalone game 1.90 differs from paper Steam game 1.75. No superiority/significance claim. '
             'Parts include original construction components and exclude the added evaluation ballast. '
             'Success and mean maximum load remain blank until every attempt has valid telemetry or a recorded construction failure. '
             'Valid physical failures contribute zero load; telemetry errors remain unscored. '
             f'Load uses upstream ballast_max_weight_at_threshold, averaged over all {n} attempts, not max across designs.\n\n')
    text += f"Evaluation progress: {len(done)}/{n} physically evaluated; {len(failed)} construction failures.\n\n"
    if failed:
        text += 'Construction failures count as unsuccessful attempts without claiming a physical measurement; their partial part counts are retained.\n\n'
    text += '| Design | Machine | Parts | Status | Pass | Maximum load |\n|---|---|---|---|---|---|\n'
    for record in records:
        result=record.get('analysis',{})
        text += f"| {record['design']} | {record['machine_id']} | {record['parts']} | {record['status']} | {result.get('pass','—')} | {fmt(result.get('ballast_max_weight_at_threshold'))} |\n"
    generation_report=target/'generation_comparison.md'
    if generation_report.is_file():
        text += '\n'+generation_report.read_text(encoding='utf-8')
    (target/'comparison_table.md').write_text(text, encoding='utf-8')
    with (target/'per_design_results.csv').open('w', newline='', encoding='utf-8-sig') as out:
        fields=['design','code_index','machine_id','parts','status','pass','max_load','hold_time','min_height','csv_path','error']
        writer=csv.DictWriter(out, fieldnames=fields); writer.writeheader()
        for r in records:
            a=r.get('analysis',{})
            writer.writerow({**{k:r.get(k,'') for k in fields[:5]}, 'pass':a.get('pass',''),
                             'max_load':a.get('ballast_max_weight_at_threshold',''),
                             'hold_time':a.get('hold_time_above_threshold',''), 'min_height':a.get('ballast_min_height',''),
                             'csv_path':r.get('csv_path',''), 'error':r.get('error','')})
    print(json.dumps(summary, indent=2))
    print('Comparison table:', target/'comparison_table.md', flush=True)


def run_tests(run, ready, design=None, retry=False):
    if not ready:
        raise ValueError('Open support_hard.blv; stop simulation; hide Lua; use --game-ready.')
    evaluation = prepare(run)
    setup_upstream()
    from benchmark_scenes import legacy_support_setup
    from simulation.operations import run_simulation_sequence
    target=run/'support_evaluation'
    for record in evaluation['records']:
        if design and record['design'] != design:
            continue
        if record['status'] in ('evaluated','construction_failed'):
            print(f"Skipping resolved design {record['design']}/{evaluation['n']}", flush=True)
            continue
        if record['attempts'] and not retry:
            raise ValueError('Previous unfinished/failed test preserved. Restore stopped game/Lua state and use -Retry -Design N.')
        if sha(Path(record['source_json'])) != record['source_sha256']:
            raise ValueError('Construction artifact changed after evaluation was prepared.')
        mid=record['machine_id']; name=f'{mid}_sim'
        destination=legacy_support_setup(run)/(name+'.bsg')
        source=Path(record['prepared_bsg'])
        if destination.exists() and sha(destination) != sha(source):
            raise ValueError(f'Refusing to replace different existing machine {destination}')
        shutil.copyfile(source,destination)
        attempt=len(record['attempts'])+1
        # Each attempt gets a separate full artifact set, never overwrite raw data.
        attempt_dir=new_attempt_directory(record,attempt)
        attempt_dir.mkdir(parents=True,exist_ok=False)
        for artifact in Path(record['simulation_dir']).glob('*'):
            if artifact.is_file(): shutil.copyfile(artifact,attempt_dir/artifact.name)
        preflight_csv(attempt_dir,name)
        record['attempts'].append(dict(number=attempt,directory=str(attempt_dir),started=datetime.now().astimezone().isoformat()))
        record['status']='running'
        write(target/'evaluation.json',evaluation)
        print(f"TEST {record['design']}/{evaluation['n']}: {mid}; 17 seconds of physics. Keep Besiege foreground; do not use mouse/keyboard.",flush=True)
        try:
            csv_path=Path(run_simulation_sequence(machine_name=name, output_dir=str(attempt_dir),duration=17,set_ground=False))
            record['csv_path']=str(csv_path)
            record['telemetry'],analysis=score_recorded_csv(csv_path)
            write(attempt_dir/'analysis.json',analysis)
            record.update(analysis=analysis,status='evaluated')
            record.pop('error',None)
            print(f"RESULT {record['design']}/{evaluation['n']}: pass={analysis['pass']}; load={analysis['ballast_max_weight_at_threshold']}",flush=True)
        except BaseException as error:
            record.update(status='evaluation_error',error=f'{type(error).__name__}: {error}')
            (attempt_dir/'error.txt').write_text(traceback.format_exc(),encoding='utf-8')
            report(target,evaluation)
            raise
        report(target,evaluation)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['prepare','run','analyze','report'])
    parser.add_argument('--run-dir',type=Path,default=DEFAULT_RUN)
    parser.add_argument('--game-ready',action='store_true')
    parser.add_argument('--design',type=int,choices=range(1,6))
    parser.add_argument('--retry',action='store_true')
    args=parser.parse_args(); run=args.run_dir.resolve()
    if args.retry and not args.design:
        parser.error('--retry requires --design N so only the requested test is repeated.')
    print('Evaluation API estimate: USD 0; saved machines only.',flush=True)
    if args.stage=='run': run_tests(run,args.game_ready,args.design,args.retry)
    elif args.stage=='prepare': prepare(run)
    elif args.stage=='analyze': analyze_saved(run,args.design)
    else:
        target=run/'support_evaluation'
        report(target,json.loads((target/'evaluation.json').read_text(encoding='utf-8')))


if __name__=='__main__':
    try:
        main()
    except Exception:
        # Windows PowerShell 5 can treat native stderr as a terminating error and
        # cut off the rest of a traceback. Keep the full diagnostic in the tee log.
        traceback.print_exc(file=sys.stdout)
        sys.exit(1)
