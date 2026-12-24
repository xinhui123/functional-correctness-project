"""Check the December 24 handoff with no game, UI, paid services or new trials."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'outputs/fast'
REPORTS = ROOT / 'reports'
FREE = REPORTS / 'field_free_20261224'
PAPER = REPORTS / 'paper_tables_20261224'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def table(path):
    with path.open(encoding='utf-8-sig') as source:
        return list(csv.DictReader(source))


def validate():
    require(load(FREE / 'remaining.json')['settings'] == ['cogplate/cogplate_level0'],
            'Unexpected historical open level')
    rows = table(PAPER / 'results.csv')
    trials = table(PAPER / 'observations.csv')
    require(len(rows) == 39 and len(trials) == 1905, 'Incomplete paper tables')
    receipts = {value for row in rows for key, value in row.items() if key.endswith('_receipt') and value}
    require(len(receipts) == 75, 'Incomplete peak evidence')
    for path in receipts:
        require(load(ROOT / path)['status'] == 'scored', path)
    for rec in load(FREE / 'verified/index.json'):
        bp = FREE / 'verified' / rec['setting'].split('/')[1] / Path(rec['source']).name
        require(hashlib.sha256(bp.read_bytes()).hexdigest() == rec['blueprint_sha256'], str(bp))
    paired = table(FREE / 'paired_gears.csv')
    require(len({t['geometry'] for t in paired}) == 11 and
            all(t['off_win'] == t['on_win'] == 'False' for t in paired), 'L0 control mismatch')
    for run, n in [('fa2', 233), ('free2', 202), ('free4', 17), ('free7', 10)]:
        uri = (DATA / run / 'ledger.sqlite').as_uri() + '?mode=ro'
        with closing(sqlite3.connect(uri, uri=True)) as db:
            require(db.execute('PRAGMA quick_check').fetchone()[0] == 'ok', run)
            require(db.execute("SELECT count(*) FROM log WHERE k LIKE 'out/%'").fetchone()[0] == n, run)
            require(db.execute("SELECT v FROM log WHERE k='complete'").fetchone(), run)
    print('OK: 39 settings, 1,905 observations, 75 peak receipts, four verified winners, 11 paired L0 layouts.')
    print('December 24 snapshot: only Gearing L0 open. No game or model call made.')


def replay():
    for variable in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
        os.environ[variable] = '1'
    sys.path.insert(0, str(ROOT / 'code/scripts'))
    from field_autonomy.common import SCOPED, digest, filehash
    from field_autonomy.controller import Ledger, curriculum
    from field_promotion_eval import evaluate
    import run_field_goal_refine as refinement

    reference = load(REPORTS / 'field_promotion_20261224/results.json')['campaigns']
    for run in ('fa2', 'free2'):
        root = DATA / run
        result, _ = evaluate(root, run == 'free2')
        require(result == reference[run], f'{run} promotion comparison changed')
        plans = {}
        for i, name in enumerate(SCOPED):
            p = root / 'pools' / str(i) / 'pool.json'
            if p.exists():
                plans[name] = load(p)
        if run == 'free2':
            manifest = load(root / 'proposals.json')
            for name, pool in plans.items():
                require(digest(pool) == manifest['pools'][name]['hash'], name)
            for name in load(root / 'lock.json')['retired']:
                plans.pop(name, None)
        ledger = Ledger(root, replay=True)
        with closing(ledger.db):
            result = curriculum(ledger, plans)
            require(result == ledger.read('complete'), run + ' curriculum changed')
            print(run, result['starts'], 'starts, retained', result['retained'])
            if run == 'free2':
                observations = ledger.all('out/')

    root = DATA / 'free4'
    lock, spec = load(root / 'lock.json'), load(root / 'offline.json')
    dev, plans = {}, {}
    for i, name in enumerate(refinement.ACTIVE):
        if name in lock['settings']:
            path = root / 'pools' / str(i) / 'plan.json'
            require(filehash(path) == spec['pool'][name]['hash'], str(path))
            plans[name] = load(path)['items']
            dev[name] = refinement.development(name, observations)
    require(digest(dev) == lock['dev'], 'Refinement history differs')
    ledger = Ledger(root, replay=True)
    with closing(ledger.db):
        result = refinement.loop(ledger, plans, dev)
        require(result == ledger.read('complete'), 'Refinement decisions changed')
        print('free4', result['starts'], 'starts,', result['solved'], 'levels reached.')
    print('Replay agrees with the saved decisions. No simulation or physical recertification.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', action='store_true', help='Recompute policy decisions using saved evidence.')
    args = parser.parse_args()
    validate()
    if args.replay:
        replay()
