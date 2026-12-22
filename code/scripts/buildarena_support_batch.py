"""Five independent, guarded Support/Hard baseline attempts; no RSI sharing."""
from contextlib import closing
import argparse
import asyncio
from datetime import datetime
from decimal import Decimal
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'baseline/BuildArena'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BASE))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, default=str), encoding='utf-8')


def worker(settings_path):
    os.environ['BUILDARENA_OPENROUTER_SETTINGS'] = str(settings_path)
    os.environ.pop('BUILDARENA_PILOT_BUDGET_DB', None)
    os.chdir(BASE)
    from scheduler.task_db import init_db, insert_config, load_config
    from scheduler.scheduler import Scheduler
    from script.run_construction import load_levels_yaml, find_level_task
    settings = json.loads(Path(settings_path).read_text(encoding='utf-8'))
    config = load_config('prompt.yaml')
    task = find_level_task(load_levels_yaml(), 'support', 'hard')
    config['project'] = {'name': settings['project'], 'goal': task}
    for agent in config['agents'].values():
        agent['model'] = 'gpt-6-1-sol'
    global_config = {'name': settings['project'], 'goal': task, 'n_sample': 1, 'max_workers': 1}
    # Upstream config-path normalization mishandles Windows absolute drive paths.
    database = './' + Path(settings['database']).relative_to(BASE).as_posix()
    init_db(database)
    insert_config(config=config, global_config=global_config, bind_task='root', db_path=database)
    scheduler = Scheduler(config=global_config, db_path=database, timeout=1800)
    try:
        scheduler.run(break_on_complete=True)
    finally:
        for process in scheduler.active_processes:
            if process.is_alive():
                process.terminate()
            process.join(timeout=5)


def select_final(database):
    with closing(sqlite3.connect(database)) as db, db:
        db.row_factory = sqlite3.Row
        rows = [dict(r) for r in db.execute("SELECT m.*, t.stage FROM machine m JOIN task t ON m.bind_task=t.id WHERE m.status IN ('completed','unverified') AND t.status='completed' ORDER BY m.updated_at DESC")]
        plans = db.execute("SELECT result_path FROM task WHERE stage='plan' AND status='completed'").fetchall()
    if not plans:
        return None
    plan_path = Path(plans[0][0])
    if not plan_path.is_absolute():
        plan_path = BASE / plan_path
    plan_path = plan_path.with_suffix('.json')
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    multiple = len(plan['sub_structures']) > 1
    for row in rows:
        if multiple and row['stage'] != 'assemble':
            continue
        path = Path(row['file_path'])
        if not path.is_absolute():
            path = BASE / path
        if path.is_file():
            return {'id': row['id'], 'json': str(path.resolve()), 'stage': row['stage']}
    return None


async def preflight(settings_path):
    os.environ['BUILDARENA_OPENROUTER_SETTINGS'] = str(settings_path)
    from agents.openrouter_guard import make_client
    from autogen_core.models import UserMessage, AssistantMessage, FunctionExecutionResult, FunctionExecutionResultMessage
    client = make_client()
    tools = [{'name': 'probe', 'description': 'Return the supplied integer.', 'parameters':
              {'type': 'object', 'properties': {'value': {'type': 'integer'}}, 'required': ['value']}}]
    messages = [UserMessage(content='Call probe with value 7, then after its result reply Hello.', source='user')]
    try:
        result = await client.create(messages, tools=tools, extra_create_args={'tool_choice': 'required'})
        if not isinstance(result.content, list) or len(result.content) != 1:
            raise RuntimeError('Tool calling preflight did not return exactly one tool call')
        call = result.content[0]
        if call.name != 'probe' or json.loads(call.arguments) != {'value': 7}:
            raise RuntimeError('Tool calling preflight returned unexpected arguments')
        messages.extend([AssistantMessage(content=result.content, source='assistant'),
                         FunctionExecutionResultMessage(content=[FunctionExecutionResult(content='7', name='probe', call_id=call.id, is_error=False)])])
        result = await client.create(messages, tools=tools)
        if not isinstance(result.content, str) or not result.content.strip():
            raise RuntimeError('Tool result preflight returned no text')
        print('Tool-calling round trip passed:', result.content[:100], flush=True)
    finally:
        await client.close()


def generate(args):
    import experiment_api
    key = experiment_api.api_key('openai')
    os.environ['OPENAI_API_KEY'] = key
    run = ROOT / 'outputs/buildarena' / ('support_hard_sol_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:6])
    run.mkdir(parents=True)
    ledger = run / 'api_costs.db'
    with closing(sqlite3.connect(ledger)) as db, db:
        db.execute('CREATE TABLE calls(id TEXT PRIMARY KEY,sample INTEGER,charge TEXT,actual TEXT,status TEXT)')
    estimate = {'model': 'openai/gpt-6.1-sol', 'api_provider':'openai','category': 'support', 'level': 'hard', 'design_attempts': 5,
                'scenario_estimate_usd': '5-30 (unmeasured Hard-task estimate, not a quote)',
                'batch_cap': str(args.max_cost), 'sample_cap': str(Decimal(str(args.max_cost))/5),
                'max_requests_per_design': 500, 'max_output_tokens': 8192, 'reasoning_effort': 'medium',
                'price_usd_per_million': {'input': 2, 'output_including_reasoning': 10, 'cache_write': 2.5},
                'sdk_retries': 0, 'rsi': False, 'samples': [], 'run': str(run),
                'deviations': ['Standalone Besiege 1.90', 'Direct OpenAI route', 'per-design budget/request/time caps', 'n=5 exploratory, not paper n=64']}
    write(run/'manifest.json', estimate)
    print('PRE-RUN COST ESTIMATE:', json.dumps(estimate, indent=2), flush=True)
    print('Estimate is printed before the first inference. Reserved uncertainty counts against caps.', flush=True)
    settings = {'ledger': str(ledger), 'api_provider':'openai','sample': 0, 'evidence': str(run/'preflight'),
                'sample_cap': '1', 'batch_cap': str(args.max_cost), 'max_requests': 2,
                'stop_file': str(run/'STOP_HTTP_ERROR')}
    write(run/'preflight_settings.json', settings)
    asyncio.run(preflight(run/'preflight_settings.json'))
    os.environ.pop('BUILDARENA_OPENROUTER_SETTINGS', None)
    for sample in range(1, 6):
        if (run/'STOP_HTTP_ERROR').exists():
            break
        sample_dir = run/f'design_{sample:02}'
        sample_dir.mkdir()
        project = f'support_hard_gpt-6-1-sol_{run.name.split("sol_")[1]}_d{sample:02}'
        database = BASE/'datacache'/project/'task_database.db'
        settings = {'ledger': str(ledger), 'api_provider':'openai','sample': sample, 'evidence': str(sample_dir/'api'),
                    'sample_cap': estimate['sample_cap'], 'batch_cap': str(args.max_cost), 'max_requests': 500,
                    'project': project, 'database': str(database), 'stop_file': str(run/'STOP_HTTP_ERROR')}
        write(sample_dir/'settings.json', settings)
        env = os.environ.copy()
        env['OPENAI_API_KEY'] = key
        env.pop('BUILDARENA_PILOT_BUDGET_DB', None)
        env.pop('BUILDARENA_OPENROUTER_SETTINGS', None)
        print(f'Starting independent design {sample}/5; log: {sample_dir / "generation.log"}', flush=True)
        with (sample_dir/'generation.log').open('w', encoding='utf-8') as log:
            proc = subprocess.Popen([sys.executable, '-X', 'utf8', __file__, 'worker', '--settings', str(sample_dir/'settings.json')], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            deadline = time.monotonic()+1850
            try:
                while proc.poll() is None:
                    if time.monotonic()>deadline or (run/'STOP_HTTP_ERROR').exists():
                        subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'], capture_output=True)
                        break
                    time.sleep(2)
            finally:
                if proc.poll() is None:
                    subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'], capture_output=True)
                proc.wait()
        record = {'sample': sample, 'database': str(database), 'generation_exit_code': proc.returncode}
        try:
            record['machine'] = select_final(database) if database.exists() else None
        except Exception as error:
            record['selection_error'] = type(error).__name__
        record['status'] = 'ready_for_simulation' if record.get('machine') else 'generation_failed_or_capped'
        estimate['samples'].append(record)
        with closing(sqlite3.connect(ledger)) as db, db:
            charges = db.execute('SELECT charge,actual FROM calls').fetchall()
        estimate['accounted_or_reserved_usd'] = str(sum((Decimal(x[0]) for x in charges), Decimal(0)))
        estimate['attempted_requests'] = len(charges)
        write(run/'manifest.json', estimate)
        print(json.dumps(record), flush=True)
        if (run/'STOP_HTTP_ERROR').exists():
            print('Stopped remaining batch after an HTTP error; inspect logs before further paid calls.', flush=True)
            break
    print('Batch manifest:', run/'manifest.json', flush=True)


def evaluate(args):
    run = args.run_dir.resolve()
    os.chdir(BASE)
    manifest = json.loads((run/'manifest.json').read_text(encoding='utf-8'))
    if args.stage == 'status':
        with closing(sqlite3.connect(run/'api_costs.db')) as db:
            rows = db.execute('SELECT sample,count(*),sum(CAST(charge AS REAL)),sum(CAST(actual AS REAL)) FROM calls GROUP BY sample').fetchall()
        print('Accounting by design (0 = compatibility preflight):')
        print(json.dumps([{'design': r[0], 'attempted_requests': r[1], 'accounted_or_reserved_usd': r[2], 'reported_cost_usd': r[3]} for r in rows], indent=2))
        for path in sorted(run.glob('design_*/settings.json')):
            settings = json.loads(path.read_text(encoding='utf-8'))
            if Path(settings['database']).exists():
                with closing(sqlite3.connect(settings['database'])) as db:
                    print('Design', settings['sample'], db.execute('SELECT stage,status,count(*) FROM task GROUP BY stage,status').fetchall())
        print('Manifest:', run/'manifest.json')
        return
    if args.stage == 'simulate' and not args.support_level_ready:
        raise SystemExit('Open the provided support_hard.blv in Level Editor, stop simulation, hide Lua, then pass --support-level-ready.')
    for record in manifest['samples']:
        if args.stage == 'simulate' and record['status'] == 'ready_for_simulation':
            from benchmark_scenes import legacy_support_setup
            from simulation import simulation_support
            from unittest.mock import patch
            original = Path(record['machine']['json'])
            project = Path(record['database']).parent
            # Upstream analysis expects exactly date/time/sim suffix fields.
            stamp = run.name.split('sol_')[1].split('_')
            sim_project = BASE/'datacache'/f'support_hard_gpt-6-1-sol_{stamp[0]}_{stamp[1]}{stamp[2]}d{record["sample"]:02}_sim'
            staged = sim_project/'machine'/record['machine']['id']/original.name
            staged.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, staged)
            with patch.object(simulation_support, 'SavedMachines', str(legacy_support_setup(run))):
                csv = simulation_support.main(str(staged), level='hard')
            record.update(csv_path=str(Path(csv).resolve()), status='ready_for_analysis')
            write(run/'manifest.json', manifest)
        elif args.stage == 'analyze' and record['status'] == 'ready_for_analysis':
            import csv
            with open(record['csv_path'], encoding='utf-8', newline='') as source:
                ballast = [row for row in csv.reader(source) if len(row)>1 and row[1].strip()=='ID_Ballast']
            if not any(len(r)>=5 for r in ballast) or not any(len(r)==3 for r in ballast):
                record.update(status='evaluation_telemetry_error', error='Missing ballast position or mass rows; no physical score assigned')
                write(run/'manifest.json', manifest)
                continue
            from analyze.sim_support import main as analyze
            result = analyze(str(Path(record['csv_path']).parent), verbose=True)
            write(run/f'design_{record["sample"]:02}'/'analysis.json', result)
            record.update(analysis=result, status='completed')
            write(run/'manifest.json', manifest)
    print(json.dumps(manifest, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['generate','worker','simulate','analyze','status'])
    parser.add_argument('--max-cost', type=float, default=30)
    parser.add_argument('--settings', type=Path)
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--support-level-ready', action='store_true')
    args = parser.parse_args()
    if args.stage == 'worker':
        worker(args.settings)
    elif args.stage == 'generate':
        if not 0 < args.max_cost <= 30:
            parser.error('This exploration launcher accepts a batch safeguard up to $30.')
        generate(args)
    else:
        if not args.run_dir:
            parser.error('--run-dir is required')
        evaluate(args)


if __name__ == '__main__':
    main()
