"""One Lift/Easy generation -> one machine simulation -> upstream scoring.

Run stages separately so game UI readiness is checked before automation.
"""
import argparse
from contextlib import closing
from datetime import datetime
from decimal import Decimal
import json
import os
from pathlib import Path
import sqlite3
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / 'baseline' / 'BuildArena'
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'outputs/buildarena/matplotlib'))
os.chdir(BASELINE)
sys.path.insert(0, str(BASELINE))
sys.path.insert(0, str(ROOT))
from local_config import get_openai_api_key


def write(path, value):
    path.write_text(json.dumps(value, indent=2, default=str) + '\n', encoding='utf-8')


def select_completed_machine(db_path):
    # Upstream run_build deliberately sets approved=False for non-spinful builds.
    # add_simulation_task does not require approved=True; it is not physics success.
    with closing(sqlite3.connect('file:' + str(Path(db_path).resolve()) + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = [dict(row) for row in db.execute(
            "SELECT * FROM machine WHERE status='completed' ORDER BY approved DESC, updated_at DESC")]
    for row in rows:
        path = Path(row.get('file_path') or '')
        if not path.is_absolute():
            path = BASELINE / path
        if row.get('file_path') and path.is_file():
            return row, path.resolve()
    return None, None


def prepare(run, manifest):
    if manifest.get('status') in ('ready_for_analysis', 'completed'):
        raise SystemExit('Simulation already recorded; continue with Analyze or Status.')
    row, path = select_completed_machine(manifest['construction_db'])
    if row is None:
        raise SystemExit('No completed exported machine exists in the saved run.')
    manifest.setdefault('previous_generation_status', manifest['status'])
    manifest.update(machine_json=str(path), machine_id=row['id'],
                    construction_approval_flag=bool(row['approved']),
                    selection_policy='completed export; approved is not a simulation prerequisite upstream',
                    status='ready_for_simulation')
    write(run / 'manifest.json', manifest)
    return manifest


def generate(args):
    try:
        os.environ['OPENAI_API_KEY'] = get_openai_api_key()
    except RuntimeError as error:
        raise SystemExit(str(error))
    budget = Decimal(str(args.budget))
    if not Decimal('0.021') <= budget <= Decimal('1'):
        raise SystemExit('This launcher accepts a budget between $0.021 and $1 only.')
    run = ROOT / 'outputs/buildarena' / ('one_case_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:6])
    run.mkdir(parents=True)
    ledger = run / 'budget.db'
    attempts = min(40, int(budget / Decimal('0.021')))
    with sqlite3.connect(ledger) as db:
        db.execute('CREATE TABLE budget (id INTEGER PRIMARY KEY, attempts INTEGER, max_attempts INTEGER)')
        db.execute('INSERT INTO budget VALUES (1,0,?)', (attempts,))
    manifest = {'model': 'gpt-4o-mini', 'category': 'lift', 'level': 'soft',
                'n_sample': 1, 'n_worker': 1, 'max_requests': attempts,
                'max_output_tokens_per_request': 2048, 'sdk_retries': 0,
                'authorized_budget_usd': str(budget), 'reserved_per_attempt_usd': '0.021',
                'conservative_total_bound_usd': str(Decimal(attempts) * Decimal('0.021')),
                'pricing_source': 'https://developers.openai.com/api/docs/models/gpt-4o-mini',
                'pricing_checked': '2026-10-21', 'budget_ledger': str(ledger),
                'status': 'generating', 'benchmark_reproduction': False}
    write(run / 'manifest.json', manifest)
    before = set((BASELINE / 'datacache').glob('lift_soft_gpt-4o-mini_*/task_database.db'))
    minute_target = BASELINE / 'datacache' / ('lift_soft_gpt-4o-mini_' + datetime.now().strftime('%Y%m%d_%H%M'))
    if minute_target.exists():
        raise SystemExit('An upstream run already exists for this minute. Refusing to overwrite; wait for the next minute.')
    env = os.environ.copy()
    env['BUILDARENA_PILOT_BUDGET_DB'] = str(ledger)
    command = [sys.executable, '-X', 'utf8', '-m', 'script.run_construction', '--model', 'gpt-4o-mini',
               '--category', 'lift', '--level', 'soft', '--n_sample', '1', '--n_worker', '1']
    print('Run directory:', run, flush=True)
    print('Request cap:', attempts, '; conservative price bound: $' + manifest['conservative_total_bound_usd'], flush=True)
    with (run / 'generation.log').open('w', encoding='utf-8') as log:
        proc = subprocess.Popen(command, cwd=BASELINE, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            manifest['generation_exit_code'] = proc.wait(timeout=600)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait()
            manifest['status'] = 'stopped_timeout_or_interrupt'
    after = set((BASELINE / 'datacache').glob('lift_soft_gpt-4o-mini_*/task_database.db'))
    new_dbs = sorted(after - before)
    if len(new_dbs) == 1:
        manifest['construction_db'] = str(new_dbs[0])
        candidate, path = select_completed_machine(new_dbs[0])
        if candidate:
            manifest['machine_json'] = str(path)
            manifest['machine_id'] = candidate['id']
            manifest['construction_approval_flag'] = bool(candidate['approved'])
            manifest['status'] = 'ready_for_simulation'
        else:
            manifest['status'] = 'generation_failed_no_approved_machine'
    else:
        manifest['status'] = 'generation_failed_no_unique_database'
    with sqlite3.connect(ledger) as db:
        manifest['attempted_requests'] = db.execute('SELECT attempts FROM budget WHERE id=1').fetchone()[0]
    write(run / 'manifest.json', manifest)
    print(json.dumps(manifest, indent=2))
    print('Generation log:', run / 'generation.log')
    if manifest['status'] != 'ready_for_simulation':
        raise SystemExit('No completed machine export to test. Stop here; do not automatically buy another run.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['generate', 'prepare', 'simulate', 'analyze', 'status'])
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--budget', type=float, default=1.0)
    args = parser.parse_args()
    if args.stage == 'generate':
        generate(args)
        return
    if args.run_dir is None:
        parser.error('--run-dir is required for this stage')
    run = args.run_dir.resolve()
    manifest = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
    if args.stage == 'prepare':
        print(json.dumps(prepare(run, manifest), indent=2))
    elif args.stage == 'status':
        print(json.dumps(manifest, indent=2))
    elif args.stage == 'simulate':
        if manifest['status'] != 'ready_for_simulation':
            raise SystemExit('Run Prepare to select a completed export first. Refusing a duplicate simulation.')
        # Direct original task runner selects exactly ONE final machine. No model call.
        from simulation.simulation_lift import main as simulate
        # Match upstream *_sim directory naming so scoring parses model metadata correctly.
        original = Path(manifest['machine_json'])
        project = Path(manifest['construction_db']).parent
        sim_json = project.with_name(project.name + '_sim') / 'machine' / manifest['machine_id'] / original.name
        sim_json.parent.mkdir(parents=True, exist_ok=True)
        if sim_json.exists() and sim_json.read_bytes() != original.read_bytes():
            raise SystemExit('Simulation history differs from the original. Refusing to overwrite it.')
        shutil.copyfile(original, sim_json)
        manifest['simulation_machine_json'] = str(sim_json)
        write(run / 'manifest.json', manifest)
        csv_path = simulate(machine_json=str(sim_json), level='soft')
        manifest.update(csv_path=str(Path(csv_path).resolve()), status='ready_for_analysis')
        write(run / 'manifest.json', manifest)
        print('Trajectory CSV:', manifest['csv_path'])
    else:
        if not manifest.get('csv_path'):
            raise SystemExit('No real simulation CSV exists. Complete simulation first.')
        from analyze.sim_lift import main as analyze
        result = analyze(str(Path(manifest['csv_path']).parent), verbose=True)
        write(run / 'analysis.json', result)
        manifest.update(status='completed', pipeline_completed=True, physics_pass=result.get('pass'))
        write(run / 'manifest.json', manifest)
        print('Full-circle result:', run / 'analysis.json')


if __name__ == '__main__':
    main()
