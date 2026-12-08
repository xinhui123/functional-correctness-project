"""Offline preparation, telemetry capture and upstream scoring for the 90-design matrix.

This module never calls a model or sends mouse/keyboard input. The game is
operated separately. Buffered Lua changes logging only; original controls,
ballast ramp, tracked blocks and 25 Hz sampling are preserved.
"""
import argparse
from collections import defaultdict
from contextlib import redirect_stdout
import csv
from datetime import datetime
import hashlib
import importlib
import io
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import sys
import tempfile
import time
import traceback
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'baseline/BuildArena'
DEFAULT = ROOT / 'outputs/buildarena/oneshot_matrix_20261105_1453ddf44b'
LEVELS = ['soft', 'medium', 'hard']


def file_path(path):
    """Use the extended Windows namespace at filesystem boundaries only."""
    if os.name != 'nt':
        return Path(path)
    filename = os.path.abspath(path)
    if filename.startswith('\\\\?\\'):
        return Path(filename)
    if filename.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + filename[2:])
    return Path('\\\\?\\' + filename)


def read(path):
    return json.loads(file_path(path).read_text(encoding='utf-8'))


def write(path, data):
    # The temporary filename can exceed MAX_PATH even when the final name fits.
    path = file_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, default=str) + '\n'
    # Unique temporary files avoid collisions with another report writer. On
    # Windows a reader/indexer can briefly deny replacement of the destination.
    # Retry this local save only; never repeat game physics or an API request.
    fd, name = tempfile.mkstemp(prefix=path.name+'.', suffix='.tmp', dir=path.parent)
    tmp = Path(name)
    with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    for attempt in range(12):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as exc:
            if attempt == 11:
                # Preserve both the old authoritative file and this complete
                # pending snapshot for inspection/recovery; never delete first.
                raise PermissionError(f'Windows still denies saving {path} after 12 attempts. '
                                      f'Existing file preserved; complete pending JSON: {tmp}') from exc
            if attempt == 0:
                print(f'Waiting for Windows to release {path.name}; retrying file save only.', flush=True)
            time.sleep(min(.05 * (2 ** attempt), .8))


def sha(path):
    return hashlib.sha256(file_path(path).read_bytes()).hexdigest()


def setup():
    sys.path.insert(0, str(BASE))
    os.chdir(BASE)
    for name in list(os.environ):
        if name.endswith('_API_KEY'):
            os.environ.pop(name, None)


def buffered_lua(script, identifier, duration):
    """Retain each original print payload, then publish one lossless log entry.

    Lua Scripting's 301-entry queue otherwise discards early samples. Fixed
    update/control code remains unchanged. Time precision is raised to .01s
    so separate 25 Hz samples do not collapse to a single .1s timestamp.
    """
    if 'matrix_emit' in script:
        raise ValueError('Logging has already been instrumented.')
    header = (
        'local matrix_rows = {}\nlocal matrix_done = false\n'
        'local function matrix_emit(value)\n'
        '  if not matrix_done then table.insert(matrix_rows, value) end\nend\n'
    )
    script = re.sub(r'\bprint\(string\.format\(', 'matrix_emit(string.format(', script)
    script = script.replace('"%.1f, %s,', '"%.2f, %s,')
    old = '  current_time = frame_count / 100'
    if script.count(old) != 1:
        raise ValueError('Unexpected upstream clock code.')
    # Original controls and logging run through the fixed scoring horizon.
    script = header + script.replace(old, old + '\n  if matrix_done then return end')
    end = "\n  end\nlocal function on_gui()"
    if end not in script:
        raise ValueError('Unexpected upstream fixed_update boundary.')
    dump = (
        f'\n  if frame_count >= {duration * 100} and not matrix_done then\n'
        '    matrix_done = true\n'
        f'    print("MATRIX_BEGIN {identifier}\\n" .. table.concat(matrix_rows, "\\n") .. "\\nMATRIX_END {identifier}")\n'
        '    for matrix_pad = 1, 22 do print(" ") end\n'
        '  end'
    )
    # After the dump, physics continues while this Lua callback returns early.
    # Controls and the ballast command are frozen only outside the scored horizon.
    return script.replace(end, dump + end, 1)


def prepare(run):
    target = run / 'physics_evaluation'
    ep = target / 'evaluation.json'
    if ep.exists():
        print('Preserving existing evaluation:', ep)
        return read(ep)
    generation = read(run / 'manifest.json')
    if generation['status'] != 'generation_finished' or len(generation['jobs']) != 90:
        raise ValueError('Expected the finished 90-attempt matrix.')
    setup()
    from analyze.sim_common import load_block_data
    saved = target / 'prepared_saved_machines'
    saved.mkdir(parents=True, exist_ok=True)
    records = []
    for job in generation['jobs']:
        r = {k: job[k] for k in ('id', 'model', 'category', 'level', 'design', 'machine_id')}
        r.update(generation_status=job['status'], construction_parts=job.get('parts'), attempts=[])
        if job['status'] != 'ready_for_simulation':
            r.update(status='construction_failed', error=job.get('error'))
            records.append(r)
            continue
        cat, level, mid = r['category'], r['level'], r['machine_id']
        slug = 'g5' if r['model'] == 'openai/gpt-5' else 'sol'
        project = BASE / 'datacache' / f'{cat}_{level}_{slug}-mx_20261105_1453_sim'
        source = Path(job['machine_json'])
        staged = project / 'machine' / mid / (mid + '.json')
        staged.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, staged)
        for component in job.get('components', []):
            src = Path(component['machine_json'])
            dst = project / 'machine' / src.parent.name / src.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        duration = 17 if cat == 'support' else 10 if cat == 'lift' and level == 'soft' else 30
        name = mid + ('_sim_1' if cat == 'transport' else '_sim')
        module = importlib.import_module('simulation.simulation_' + cat)
        seed = int(hashlib.sha256(r['id'].encode()).hexdigest()[:8], 16)
        random.seed(seed)
        try:
            with (target / (r['id'] + '_prepare.log')).open('w', encoding='utf-8') as log, redirect_stdout(log), \
                    patch.object(module, 'SavedMachines', str(saved)), \
                    patch.object(module, 'run_simulation_sequence', return_value=None):
                kwargs = dict(machine_json=str(staged), level=level)
                if cat == 'transport':
                    kwargs['control_path'] = job['control_path']
                module.main(**kwargs)
            directory = project / 'simulation' / mid
            bsg = directory / (name + '.bsg')
            original = target / 'original_prepared' / (name + '.bsg')
            original.parent.mkdir(exist_ok=True)
            shutil.copyfile(bsg, original)
            xml = ET.parse(bsg)
            lua = xml.find("./Data/StringArray[@key='lua_data']")
            if lua is None or not lua.text:
                raise ValueError('Missing embedded Lua.')
            tracked = sorted(set(re.findall(r'position_(\w+) =', lua.text)))
            bool_ids = sorted(set(re.findall(r'burn_(\w+) =', lua.text)))
            mass_ids = sorted(set(re.findall(r'"ID_(\w+)", mass_value', lua.text)))
            lua.text = buffered_lua(lua.text, r['id'], duration)
            xml.write(bsg, encoding='utf-8', xml_declaration=True)
            shutil.copyfile(bsg, saved / bsg.name)
            r.update(status='prepared', source_json=str(source), source_sha256=sha(source),
                     source_bsg_sha256=sha(job['machine_bsg']), simulation_dir=str(directory),
                     prepared_bsg=str(bsg), prepared_sha256=sha(bsg), original_prepared_bsg=str(original),
                     machine_name=name, duration_seconds=duration, parts=len(load_block_data(directory / ('block_id_' + name + '.json'))),
                     tracked_ids=tracked, boolean_ids=bool_ids, mass_ids=mass_ids, tracking_seed=seed,
                     environment='support_' + level if cat == 'support' else 'matrix_flat',
                     csv_path=str(directory / ('simulation_log_' + name + '.csv')))
        except Exception:
            r.update(status='preparation_error', error=traceback.format_exc())
        records.append(r)
        print(r['id'], r['status'], flush=True)
    # Same supplied support terrain/settings with the obstacles removed provides
    # a normal-gravity, unbounded, flat sandbox for Transport and Lift.
    levels = target / 'prepared_levels'
    levels.mkdir(exist_ok=True)
    for level in LEVELS:
        shutil.copyfile(BASE / 'asset' / ('support_' + level + '.blv'), levels / ('support_' + level + '.blv'))
    flat = ET.parse(BASE / 'asset/support_hard.blv')
    flat.find('Objects').clear()
    flat.write(levels / 'matrix_flat.blv', encoding='utf-8', xml_declaration=True)
    evaluation = dict(schema='buildarena-matrix-physics-v1', source_run=str(run), records=records,
                      api_calls=0, game_version='standalone 1.90-25333', paper_game_version='Steam 1.75 build 23370',
                      created=datetime.now().astimezone().isoformat(),
                      instrumentation='Original per-task preprocess/scorers, deterministic lift tracking seed; original 25 Hz data buffered in Lua and dumped once at fixed simulation horizon; timestamps .01s. No change to construction, ballast ramp or scheduled controls within the scored horizon.',
                      flat_environment='Original support level settings with Objects cleared; normal gravity, no obstacles, bounds disabled.',
                      cleanup='No Delete UI action; opening next prepared saved machine replaces the current test.')
    write(ep, evaluation)
    report(run, evaluation)
    return evaluation


def validate_and_extract(text, record):
    identifier = record['id']
    begin, end = 'MATRIX_BEGIN ' + identifier, 'MATRIX_END ' + identifier
    if begin not in text or end not in text:
        raise ValueError('Missing matching complete test markers; no physical score assigned.')
    payload = text.split(begin, 1)[1].split(end, 1)[0].strip()
    rows = []
    times = defaultdict(list)
    for row in csv.reader(io.StringIO(payload)):
        row = [v.strip() for v in row]
        if len(row) not in (3, 5) or not row[1].startswith('ID_'):
            raise ValueError('Malformed telemetry row: ' + repr(row))
        numeric = [row[0]] + row[2:]
        kind = 'position' if len(row) == 5 else 'boolean' if row[2] in ('true', 'false') else 'mass'
        if kind == 'boolean':
            numeric = [row[0]]
        if not all(math.isfinite(float(v)) for v in numeric):
            raise ValueError('Nonfinite telemetry.')
        times[(row[1][3:], kind)].append(float(row[0]))
        rows.append(row)
    expected = [(i, 'position') for i in record['tracked_ids']] + [(i, 'boolean') for i in record['boolean_ids']] + [(i, 'mass') for i in record['mass_ids']]
    if not expected:
        raise ValueError('No tracked blocks.')
    for key in expected:
        ts = sorted(set(times[key]))
        if len(ts) < 2 or ts[0] > .1 or ts[-1] < record['duration_seconds'] - .1 or max(b-a for a,b in zip(ts, ts[1:])) > .1:
            raise ValueError('Incomplete 25 Hz coverage for ' + str(key))
    return rows, dict(rows=len(rows), streams=len(expected), first_time=min(float(r[0]) for r in rows), last_time=max(float(r[0]) for r in rows), markers_valid=True)


def capture(run, identifier, environment, clipboard_path=None, *, wall_seconds=None):
    ep = run / 'physics_evaluation/evaluation.json'
    evaluation = read(ep)
    r = next(r for r in evaluation['records'] if r['id'] == identifier)
    if r['environment'] != environment:
        raise ValueError('The declared game environment does not match this test.')
    if r['status'] == 'evaluated':
        raise ValueError('Already evaluated; preserving the recorded test.')
    setup()
    if clipboard_path:
        text = Path(clipboard_path).read_text(encoding='utf-8-sig')
    else:
        import pyperclip
        text = pyperclip.paste()  # Read only: this module sends no UI input.
    # Do not persist unrelated clipboard contents if the expected copy failed.
    if 'MATRIX_BEGIN ' + identifier not in text:
        raise ValueError('Clipboard does not contain this test. No unrelated clipboard data was saved.')
    raw = run / 'physics_evaluation/raw' / (identifier + f'_{len(r["attempts"])+1:02}.txt')
    raw.parent.mkdir(exist_ok=True)
    raw.write_text(text, encoding='utf-8')
    attempt = dict(captured=datetime.now().astimezone().isoformat(), environment=environment, raw=str(raw), raw_sha256=sha(raw))
    r['attempts'].append(attempt)
    try:
        if sha(r['prepared_bsg']) != r['prepared_sha256']:
            raise ValueError('Prepared saved machine changed.')
        rows, telemetry = validate_and_extract(text, r)
        csv_path = Path(r['csv_path'])
        output = io.StringIO(newline='')
        csv.writer(output).writerows(rows)
        if csv_path.exists():
            # Allow offline recovery from a scorer exception, never replace data
            # with a different trajectory.
            if csv_path.read_text(encoding='utf-8').splitlines() != output.getvalue().splitlines():
                raise ValueError('A different CSV already exists; preserve it and inspect before retrying physics.')
        else:
            csv_path.write_text(output.getvalue(), encoding='utf-8', newline='')
        module = importlib.import_module('analyze.sim_' + r['category'])
        scorer = getattr(module, 'analyze_simulation_' + r['category'])
        kwargs = dict(machine_dir=r['simulation_dir'], verbose=True)
        if r['category'] == 'transport':
            kwargs['sim_round'] = 1
        with (raw.parent / (identifier + '_analysis.log')).open('w', encoding='utf-8') as log, redirect_stdout(log):
            analysis = scorer(**kwargs)
        write(Path(r['simulation_dir']) / 'analysis.json', analysis)
        r.update(status='evaluated', telemetry=telemetry, analysis=analysis)
        if wall_seconds is not None:
            r['last_wall_seconds'] = wall_seconds
        r.pop('error', None)
        attempt['status'] = 'evaluated'
        print(identifier, 'pass=', analysis['pass'], flush=True)
    except Exception:
        r.update(status='telemetry_error', error=traceback.format_exc())
        attempt.update(status='telemetry_error', error=r['error'])
        print(r['error'], flush=True)
    report(run, evaluation)
    return r


def report(run, evaluation=None):
    ep = run / 'physics_evaluation/evaluation.json'
    evaluation = evaluation or read(ep)
    records = evaluation['records']
    groups = []
    for model in ('openai/gpt-5', 'openai/gpt-6.1-sol'):
        for cat in ('transport', 'support', 'lift'):
            for level in LEVELS:
                rs = [r for r in records if (r['model'], r['category'], r['level']) == (model, cat, level)]
                done = [r for r in rs if r['status'] == 'evaluated']
                failed = [r for r in rs if r['status'] == 'construction_failed']
                complete = len(done) + len(failed) == len(rs)
                key = 'ballast_max_weight_at_threshold' if cat == 'support' else 'max_transport_distance' if cat == 'transport' else 'effective_propulsion_force' if level == 'soft' else 'max_height'
                # Construction failures have no complete-machine part count.
                exported = [r for r in rs if r.get('parts') is not None]
                groups.append(dict(model=model, task=cat, level=LEVELS.index(level)+1, n=len(rs),
                                   physically_evaluated=len(done), construction_failed=len(failed),
                                   mean_parts_exported=sum(r['parts'] for r in exported)/len(exported) if exported else None,
                                   success_rate_percent=100*sum(bool(r['analysis']['pass']) for r in done)/len(rs) if complete else None,
                                   mean_indicator=sum(float(r['analysis'][key]) for r in done)/len(rs) if complete else None,
                                   indicator_key=key, complete=complete))
    evaluation['summary'] = dict(requested=len(records), evaluated=sum(r['status']=='evaluated' for r in records),
                                 construction_failed=sum(r['status']=='construction_failed' for r in records),
                                 pending=sum(r['status']=='prepared' for r in records),
                                 running=sum(r['status']=='running' for r in records),
                                 infrastructure_errors=sum(r['status'] in ('preparation_error','telemetry_error','interrupted') for r in records))
    evaluation['groups'] = groups
    write(ep, evaluation)
    with (ep.parent / 'results.csv').open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(groups[0])); writer.writeheader(); writer.writerows(groups)
    text = '# One-shot matrix physical evaluation\n\n' + str(evaluation['summary']) + '\n\n'
    text += '| Model | Task | Level | n | Physics done | Construction failures | Mean exported parts | Success (%) | Mean indicator |\n|---|---|---|---|---|---|---|---|---|\n'
    def fmt(v):
        return '—' if v is None else f'{v:.2f}' if isinstance(v, float) else str(v)
    for g in groups:
        text += '| ' + ' | '.join(fmt(g[k]) for k in ('model','task','level','n','physically_evaluated','construction_failed','mean_parts_exported','success_rate_percent','mean_indicator')) + ' |\n'
    text += ('\nAll five requested samples remain in each setting. Construction failures count as unsuccessful attempts with zero indicator, without claiming a physics measurement. '
             'Incomplete/invalid telemetry remains unscored. Parts are averaged over completed exports only, excluding added evaluation ballast; this conditional denominator is explicit. '
             'Indicator: Transport = maximum target displacement; Support = upstream maximum supported load; Lift Lv.1 = modeled TWR, Lv.2/3 = maximum logged height. '
             'Standalone Besiege 1.90 differs from paper 1.75; n=5 differs from paper n=64.\n\n' + evaluation['instrumentation'] + '\n')
    (ep.parent / 'results.md').write_text(text, encoding='utf-8')
    print(json.dumps(evaluation['summary'], indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=['prepare','capture','report'])
    p.add_argument('--run-dir', type=Path, default=DEFAULT)
    p.add_argument('--id')
    p.add_argument('--environment')
    p.add_argument('--clipboard-file', type=Path)
    a = p.parse_args()
    run = a.run_dir.resolve()
    if a.stage == 'prepare': prepare(run)
    elif a.stage == 'capture': capture(run, a.id, a.environment, a.clipboard_file)
    else: report(run)


if __name__ == '__main__':
    main()
