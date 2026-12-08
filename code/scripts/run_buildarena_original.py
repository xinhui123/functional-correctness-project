"""Run upstream script.run_construction unchanged, recording this visible run."""
from datetime import datetime
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'baseline/BuildArena'
sys.path.insert(0,str(ROOT))


def main():
    estimate_only = '--estimate-only' in sys.argv
    print('Original runner: python -u -m script.run_construction --model gpt-6.1-sol --category support --level hard --n_sample 5 --n_worker 1', flush=True)
    print('Wire model: gpt-6.1-sol through the official OpenAI API.', flush=True)
    print('Planning estimate: roughly USD 5-30 for five sampling paths; uncertain, NOT a cap or quote.', flush=True)
    print('No custom request/token/time limits or forced restarts. Original prompts, scheduler and stage limits apply.', flush=True)
    print('Five sampling paths can require hundreds of API calls each; five successful designs are not guaranteed.', flush=True)
    if estimate_only:
        return
    import experiment_api
    os.environ['OPENAI_API_KEY'] = experiment_api.api_key('openai')
    os.environ['BUILDARENA_RECORD_PROVIDER'] = 'openai'
    for name in ['BUILDARENA_OPENROUTER_SETTINGS','BUILDARENA_PILOT_BUDGET_DB']:
        os.environ.pop(name,None)
    run = ROOT/'outputs/buildarena'/('original_support_hard_sol_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6])
    run.mkdir(parents=True)
    os.environ['BUILDARENA_RECORD_DIR'] = str(run)
    os.environ['PYTHONUNBUFFERED'] = '1'
    os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'outputs/buildarena/matplotlib'))
    with closing(sqlite3.connect(run/'requests.db')) as db, db:
        db.execute('CREATE TABLE requests(id TEXT PRIMARY KEY,task TEXT,started TEXT,status TEXT,http_status INTEGER,cost REAL,usage TEXT)')
    manifest = {'status':'running','pid':os.getpid(),'model':'openai/gpt-6.1-sol','api_provider':'openai','task':'support/hard',
                'n_sample':5,'n_worker':1,'entrypoint':'script.run_construction','rsi':False,
                'source_commit':'c3005b90686ea6dae9a69a293e7f6395eae77c9c',
                'deviations':['Direct OpenAI model adapter/passive logging','new model and n=5','standalone game/mod environment'],
                'source_hashes':{p:hashlib.sha256((BASE/p).read_bytes()).hexdigest() for p in ['script/run_construction.py','scheduler/scheduler.py','scheduler/runner.py','spatial/agent.py','prompt.yaml','levels.yaml']}}
    path=run/'manifest.json'
    path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Run directory:',run,flush=True)
    before=set((BASE/'datacache').glob('support_hard_gpt-6-1-sol_*/task_database.db'))
    collision=BASE/'datacache'/('support_hard_gpt-6-1-sol_'+datetime.now().strftime('%Y%m%d_%H%M'))
    if collision.exists():
        raise SystemExit('An upstream run already exists for this minute; wait for the next minute before starting.')
    os.chdir(BASE)
    sys.path.insert(0,str(BASE))
    sys.argv=['script.run_construction','--model','gpt-6.1-sol','--category','support','--level','hard','--n_sample','5','--n_worker','1']
    try:
        runpy.run_module('script.run_construction',run_name='__main__')
        manifest['status']='construction_runner_finished'
    except BaseException as error:
        manifest['status']='interrupted' if isinstance(error,KeyboardInterrupt) else 'runner_error'
        manifest['error_type']=type(error).__name__
        raise
    finally:
        after=set((BASE/'datacache').glob('support_hard_gpt-6-1-sol_*/task_database.db'))
        manifest['construction_databases']=[str(p) for p in sorted(after-before)]
        path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        print('Evidence preserved in:',run,flush=True)


if __name__=='__main__':
    main()
