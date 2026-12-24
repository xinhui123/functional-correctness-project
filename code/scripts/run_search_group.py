"""Run a finite list of local search plans, verifying every individual start.

Examples: python run_search_group.py n1/lu n1/lr --until 2026-12-23T14:45:00+08:00
Place STOP in outputs/fast to stop between launches. The per-plan STOP remains active.
"""
import argparse
from contextlib import redirect_stdout, ExitStack, contextmanager
from datetime import datetime, timezone
import io
from pathlib import Path
import re
import time
import traceback

import machine_campaign as m
from besiege_machine_import import keep_desktop_awake, LoaderError
import search_results as results

BASE=m.ROOT/'outputs/fast'


def check_deadline(until):
    m.native.ensure_not_stopped(BASE)
    if until.tzinfo is None:
        raise ValueError("Use an explicit time zone for the deadline")
    if (until-datetime.now(timezone.utc)).total_seconds() < 240:
        raise InterruptedError("Study time budget reached")


def resolve_run(relative):
    resolved = (BASE/relative).resolve()
    if resolved.parent.parent!=BASE.resolve() or not re.fullmatch("n[1-9]",resolved.parent.name):
        raise ValueError("Expected a search comparison directory.")
    return resolved


def wait_for_plan(previous,until,minutes):
    """Queue the next bounded batch behind a full measured plan, without opening a game."""
    if not 0<minutes<=240:
        raise ValueError("Invalid wait budget")
    source=resolve_run(previous)
    check_deadline(until)
    data=m.verified(source)
    files=[source/row['slot']/'receipt.json' for row in data['entries'] if 'skip' not in row]
    if not files or len(files)!=data['request']['count']*len(data['request']['settings']):
        raise ValueError("Incomplete predecessor")
    end=time.monotonic()+minutes*60
    record("Waiting for "+previous)
    while True:
        check_deadline(until)
        if (source/'STOP').exists() or time.monotonic()>=end:
            raise InterruptedError("Stopped before next batch")
        if all(m.native.read(path)['status']=='scored' for path in files):
            return end,source
        time.sleep(15)


@contextmanager
def take_runner(until, predecessor=None):
    """Wait for the prior report writer to release its OS lock, before entering the game."""
    with ExitStack() as stack:
        while True:
            check_deadline(until)
            if predecessor is not None:
                end,source=predecessor
                if time.monotonic()>=end or (source/'STOP').exists():
                    raise InterruptedError("Stopped while waiting for prior report")
            try:
                stack.enter_context(m.native.console.exclusive_runner(BASE))
                break
            except RuntimeError as exc:
                if predecessor is None or not str(exc).startswith('Another physics runner holds this batch.'):
                    raise
                time.sleep(3)
        yield


def record(text):
    dest=BASE/'nightlogs'
    dest.mkdir(exist_ok=True)
    message=f"{m.native.now()} {text}"
    print(message, flush=True)
    with (dest/'sessions.log').open("a",encoding='utf8') as file:
        file.write(message+"\n")


def update_report():
    with redirect_stdout(io.StringIO()):
        results.report()


def preserve_camera_failure(path,exc):
    """Accept only a complete native trace after an endpoint rendering failure."""
    if 'System.Exception: Invalid scene bounds.' not in str(exc):
        return False
    r=m.native.read(path)
    if r['status']!='launched' or 'native_raw' not in r:
        return False
    j=r['job']
    raw=Path(r['native_raw'])
    directory=Path(j['directory'])
    if (not raw.is_file() or not raw.parent.name.startswith(j['id']+'_')
            or m.native.read(raw.parent/'before.json')['machine']!=j['machine_name']
            or j['scene_proof']['observed']['machine']!=j['machine_name']
            or not m.native.read(directory/'simulation_start.json').get('confirmed')):
        return False
    _,coverage=m.native.original_physics.validate_and_extract(raw.read_text(encoding='utf8'),j)
    if (not coverage['markers_valid'] or coverage['last_time']<j['duration_seconds']-.041
            or coverage['first_time']>.041):
        return False
    m.native.write(directory/'camera_exception.json',
                   dict(error=str(exc),id=j['id'],coverage=coverage,raw_sha256=m.native.digest(raw),
                        endpoint_present=(raw.parent/'after.json').exists()))
    return True


def run_one(folder,slot,suite,until):
    """Only retry imports when a fresh receipt proves there was no start."""
    path=folder/slot/'receipt.json'
    for attempt in range(2):
        check_deadline(until)
        r=m.native.read(path)
        if r["status"] in {"scored","unscored"}:
            return
        if r["status"]=="pending":
            raise RuntimeError("An interrupted BesiegeField capture needs review.")
        output=io.StringIO()
        try:
            with redirect_stdout(output), m.scenes.automatic(True):
                m.run_trials(folder,suite,[slot])
        except (LoaderError,TimeoutError) as exc:
            record(f"{slot} {exc}")
            r=m.native.read(path)
            if r["status"]=="prepared" and attempt==0:
                time.sleep(3)
                continue
            raise
        except RuntimeError as exc:
            if suite!='buildarena' or not preserve_camera_failure(path,exc):
                raise
            record(f"{folder.name}/{slot} endpoint image failed, complete numerical trace retained")
            # Only execute the offline scoring path. Never restart on a camera exception.
            from types import SimpleNamespace as NS
            r=m.native.read(path)
            j=r['job']
            m.adapter.evaluate(folder,path.parent,NS(task=j['category'],level=j['level'],limit=400),
                               NS(key=r['design_key']),r['tracking_seed'],None)
        finally:
            with (BASE/'nightlogs'/'details.log').open("a",encoding='utf8') as out:
                out.write(output.getvalue())
        final=m.native.read(path)
        record(f"{folder.parent.name}/{folder.name}/{slot} {m.observed(final)}")
        update_report()
        return


def run_group(names,until,predecessor=None):
    folders=[resolve_run(n) for n in names]
    (BASE/'physics_evaluation').mkdir(exist_ok=True)
    with take_runner(until,predecessor),keep_desktop_awake():
        for folder in folders:
            check_deadline(until)
            m.native.ensure_not_stopped(folder)
            record(f"Checking {folder.parent.name}/{folder.name}")
            if not (folder/"plan.json").is_file():
                raise FileNotFoundError("Finish and verify the offline plan before continuing: "+str(folder))
            plan=m.verified(folder)
            rows=[r for r in plan["entries"] if "skip" not in r]
            if len(rows)!=plan["request"]["count"]*len(plan["request"]["settings"]):
                raise ValueError('Incomplete plan')
            for row in rows:
                suite="besiegefield" if row["setting"].startswith("movement_") else "buildarena"
                run_one(folder,row["slot"],suite,until)
        update_report()
    record("Completed all requested plans")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plans",nargs="+")
    parser.add_argument("--until",type=datetime.fromisoformat,required=True)
    parser.add_argument("--after",help="Wait for a previous plan to finish scoring")
    parser.add_argument("--wait-minutes",type=int,default=90)
    args=parser.parse_args()
    try:
        prior=wait_for_plan(args.after,args.until,args.wait_minutes) if args.after else None
        run_group(args.plans,args.until,prior)
    except Exception:
        record(traceback.format_exc())
        raise
