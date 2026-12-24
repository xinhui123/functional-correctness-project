"""Retrospective comparison of the earliest measured attempts at a common count.

The cap is applied within each level, not across tasks. These are development
histories, which differ in training cost, repair availability and initial priors.
Do not use later successes to reorder the attempts.
"""
from collections import Counter, defaultdict
from datetime import datetime
import math

from package_study import as_csv
from search_results import ROOT, REPORT, BFSOL, csv_text, read, write

SKIP = {'n3/bridgecheck', 'n3/softcheck', 'n3/bridgebox', 'n7/ranges'}


def compare(search, reference, lower=False):
    if search is None and reference is None:
        return 'neither'
    if search is None:
        return 'sol'
    if reference is None:
        return 'search'
    if math.isclose(search, reference):
        return 'tie'
    return 'search' if (search < reference) == lower else 'sol'


def moment(s):
    t = datetime.fromisoformat(s)
    if t.tzinfo is None:
        raise ValueError('Receipt has no time zone')
    return t


def capped(pool, control, n, lower=False):
    out = {}
    for arm, seq in [('search', pool), ('sol', control)]:
        trials = sorted(seq, key=lambda x: x[0])[:n]
        if len(trials) != n or len({t[0] for t in seq}) != len(seq) or n < 1:
            raise ValueError('Insufficient or ambiguous ordering')
        eligible = [t[1] for t in trials if t[1] is not None]
        if any(not math.isfinite(v) for v in eligible):
            raise ValueError('Invalid score')
        out[arm+'_best'] = (min if lower else max)(eligible, default=None)
        out[arm+'_metric_n'] = len(eligible)
        out[arm+'_goal_hits'] = sum(t[2] for t in trials)
        out[arm+'_trials'] = '|'.join(t[3] for t in trials)
    out['peak_leader'] = compare(out['search_best'], out['sol_best'], lower)
    return out


def study():
    run, sol = defaultdict(list), defaultdict(list)
    movement = defaultdict(list)
    for r in as_csv('trials'):
        if r['status'] != 'scored' or r['group'] in SKIP:
            continue
        family = r['group'].split('/')[0]
        if family in ('phase0', 'n9'):
            continue
        key = r['setting']
        stamp = moment(r['started'])
        if family == 'n4':
            movement['car/car_level'+key.rsplit('_',1)[1]].append((stamp, float(r['raw']), False, r['receipt']))
            continue
        if family not in ('n1','n2','n3','n5','n6','n7','n8'):
            raise ValueError(r['group'])
        score = float(r['eligible']) if r['eligible'] else None
        ok = score is not None and (not key.startswith('transport_') or r['route_complete']=='True')
        (sol if family == 'n8' else run)[key].append((stamp, score, ok, r['receipt']))
    rows = []
    for r in as_csv('best'):
        k = r['setting']
        a, b = run[k], sol[k]
        if (len(a), len(b)) != (int(r['launches']), int(r['sol_scored'])):
            raise ValueError('Counts differ '+k)
        n = min(len(a),len(b))
        rows.append(dict(benchmark='BuildArena', setting=k, search_n=len(a), sol_n=len(b), cap_each=n,
                         goal='eligible route' if k.startswith('transport_') else 'eligible',
                         lower_is_better=False, **capped(a,b,n)))
    history = defaultdict(list)
    for j in read(BFSOL)['jobs']:
        for rev in j['revisions']:
            if not rev.get('analysis'):
                continue
            order = (int(j['sample']),int(rev['index']))
            a = rev['analysis']
            history[j['task']].append((order,float(a['score']),bool(a['native_scene_win']),
                                       str(j['id'])+'/'+str(rev['index'])))
    for r in as_csv('field'):
        if r['status'] != 'scored' or r['series'].startswith('confirm'):
            continue
        t = moment(read(ROOT / r['receipt'])['started_at'])
        movement[r['task']].append((t,float(r['score']),r['win']=='True',r['receipt']))
    for r in as_csv('field_best'):
        k = r['setting']
        a, b = movement[k], history[k]
        if (len(a), len(b)) != (int(r['attempts']), int(r['sol_scored_revisions'])):
            raise ValueError('Field counts differ '+k)
        n = min(len(a),len(b))
        low = r['lower_is_better']=='True'
        summary = capped(a,b,n,low)
        trigger = r['trigger'] != 'score only'
        if not trigger:
            summary['search_goal_hits'] = summary['sol_goal_hits'] = None
        rows.append(dict(benchmark='BesiegeField', setting=k, search_n=len(a), sol_n=len(b), cap_each=n,
                         goal='native win' if trigger else 'score only', lower_is_better=low, **summary))
    if len({(r['benchmark'],r['setting']) for r in rows}) != 39:
        raise ValueError('Missing settings')
    write(REPORT / 'capped.csv',csv_text(rows))
    for bench in ('BuildArena','BesiegeField'):
        data = [r for r in rows if r['benchmark']==bench]
        print(bench, sum(r['cap_each'] for r in data), Counter(r['peak_leader'] for r in data))
        for side in ('search','sol'):
            print(side,[r['setting'] for r in data if r[side+'_goal_hits']])
        print('score only', Counter(r['peak_leader'] for r in data if r['goal']=='score only'))
    return rows


if __name__ == '__main__':
    study()
