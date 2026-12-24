"""Read-only replay of promotion rules on frozen BesiegeField policy slates.

Run with the BuildArena venv from the research root. No physics, fitting, or
writes to the source ledgers. The audit and refinement are never qualifiers.
"""
import argparse
import csv
import json
import math
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from statistics import fmean

from field_autonomy.common import FAST, ROOT, check, digest
from field_autonomy.learn import order
from field_autonomy.updater import comparison, qualify

REPORT = ROOT / 'reports/field_promotion_20261224'
CONTROLS = {'E1': ('U0', 'tuning1'), 'E2': ('U0', 'U1', 'disabled', 'tuning2')}
EPS = 1e-10


def ledger(run):
    uri = (Path(run) / 'ledger.sqlite').resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        rows = {k: json.loads(v) for k, v in conn.execute('SELECT k,v FROM log ORDER BY rowid')}
    check('complete' in rows and rows['complete']['starts'] == rows['complete']['finished']
          == sum(k.startswith('out/') for k in rows) == sum(k.startswith('start/') for k in rows),
          'Incomplete campaign')
    return rows


def first_win(flags):
    """One-based starts. None means right censored at the observed budget."""
    return next((i for i, flag in enumerate(flags, 1) if flag), None)


def replay_group(log, positions, group, free_build):
    key = group['key']
    setting = log['group/' + key]['setting']
    saved = log['choose/' + key]
    kids = sorted(group['kids'], key=lambda c: c['idx'])
    check([c['idx'] for c in kids] == [0, 1, 2] and not group['p']['win'],
          'Incomplete slate or successful parent ' + key)
    check(saved['choices'] == [dict(index=i, via='fixed', probability=1.) for i in range(3)]
          and saved['order'] == [c['idx'] for c in group['kids']], 'Non-fixed slate ' + key)
    options = [{k: c[k] for k in ('action', 'prior', 'x', 'geometry')} for c in kids]
    check(saved['query'] == digest(options) and saved['parent'] == digest(group['p'])
          and saved['picks'] == group['picks'], 'Decision mismatch ' + key)
    events = ['start/' + key + '-p', 'out/' + key + '-p', 'choose/' + key]
    for i in saved['order']:
        events.extend([f'start/{key}-c{i}', f'out/{key}-c{i}'])
    events.append('pairs/' + key)
    indices = [positions[k] for k in events]
    check(indices == sorted(indices), 'Labels available before choice ' + key)
    for suffix, record in [('p', group['p'])] + [(f'c{i}', c) for i, c in enumerate(kids)]:
        token = key + '-' + suffix
        start, outcome = log['start/' + token], log['out/' + token]
        check(outcome['setting'] == setting and outcome['wave'] == group['wave']
              and all(start[k] == outcome[k] for k in ('token', 'blueprint', 'setting', 'geometry'))
              and all(record[k] == outcome[k] for k in ('win', 'geometry', 'progress', 'trace'))
              and isinstance(record['win'], bool) and 0 <= record['progress'] <= 1,
              'Trial record mismatch ' + token)
        if free_build:
            check(outcome['free_build'] and start['free_build']['at_start']
                  and start['free_build']['after_import'], 'Free Build unverified ' + token)
    rankings = {}
    for name, pick in saved['picks'].items():
        scores = saved['scores'][name]
        check(len(scores) == 3 and all(map(math.isfinite, scores)), 'Invalid scores ' + key)
        rankings[name] = order(scores, key, options)
        check(rankings[name][0] == pick, 'Cannot reproduce committed pick ' + key)
    return dict(key=key, setting=setting, kind=group['kind'], parent=group['p']['progress'],
                progress=[c['progress'] for c in kids], wins=[c['win'] for c in kids],
                physical=saved['order'], ranks=rankings)


def measure(slates, policy):
    """One top-pick vote per slate. Time counts each shared parent and ranked edits."""
    tasks = defaultdict(list)
    for slate in slates:
        tasks[slate['setting']].append(slate)
    by_task = {}
    for setting, rows in tasks.items():
        picks, stream, actual = [], [], []
        for row in rows:
            rank = row['ranks'][policy]
            picks.append(rank[0])
            stream.extend([False] + [row['wins'][i] for i in rank])
            actual.extend([False] + [row['wins'][i] for i in row['physical']])
        wins = sum(row['wins'][i] for row, i in zip(rows, picks))
        by_task[setting] = dict(groups=len(rows), wins=wins, rate=wins / len(rows),
                                progress=fmean(row['progress'][i] - row['parent']
                                               for row, i in zip(rows, picks)),
                                first=first_win(stream), actual_first=first_win(actual),
                                budget=len(stream))
    return dict(groups=len(slates), wins=sum(t['wins'] for t in by_task.values()),
                rate=fmean(t['rate'] for t in by_task.values()),
                progress=fmean(t['progress'] for t in by_task.values()), by_task=by_task)


def compare(slates, metrics, challenger, base):
    """Pareto comparison. Progress alone is tested as a separate sensitivity check."""
    left, right = metrics[challenger]['by_task'], metrics[base]['by_task']
    check(left.keys() == right.keys() and left, 'Missing matched tasks')
    details = {}
    for task, a in left.items():
        b = right[task]
        check(a['budget'] == b['budget'] and (a['first'] is None) == (b['first'] is None),
              'Unmatched exposures')
        details[task] = dict(rate=a['rate'] - b['rate'], progress=a['progress'] - b['progress'],
                             saved=None if a['first'] is None else b['first'] - a['first'])
    changed = sum(s['ranks'][challenger][0] != s['ranks'][base][0] for s in slates)
    reordered = sum(s['ranks'][challenger] != s['ranks'][base] for s in slates)
    rates = [d['rate'] for d in details.values()]
    times = [d['saved'] for d in details.values() if d['saved'] is not None]
    progress = fmean(d['progress'] for d in details.values())
    coverage = sum(n >= 2 for n in Counter(s['kind'] for s in slates).values()) >= 2
    veto = []
    if not coverage:
        veto.append('insufficient family coverage')
    if not reordered:
        veto.append('identical order')
    if min(rates) < -EPS:
        veto.append('fewer top-pick wins on a task')
    if min(times, default=0) < 0:
        veto.append('later first win on a task')
    if progress < -EPS:
        veto.append('lower mean progress')
    evidence = max(rates) > EPS or max(times, default=0) > 0
    return dict(base=base, changed=changed, reordered=reordered, rate=fmean(rates),
                saved=fmean(times) if times else None, timed_tasks=len(times), progress=progress,
                by_task=details, veto=veto, functional_or_speed_gain=evidence,
                passes=not veto and evidence, relaxed=not veto and (evidence or progress > EPS))


def decide(stage, lineage, comparisons, previous, rule):
    """Only qualification phases can promote. Require every prescribed control."""
    check(stage in CONTROLS and rule in ('passes', 'relaxed'), 'Invalid promotion request')
    check([c['base'] for c in comparisons] == list(CONTROLS[stage]), 'Missing controls')
    reasons = []
    if len(lineage) != (1 if stage == 'E1' else 2) or any(
            len(t.get('meta', {}).get('top', [])) != 1 for t in lineage):
        reasons.append('ambiguous or missing nomination')
    if stage == 'E2':
        if not previous:
            reasons.append('E1 not accepted')
        if not lineage or not lineage[-1].get('changed'):
            reasons.append('same proposal with recursion off')
    for c in comparisons:
        if not c[rule]:
            reasons.append('no qualifying gain vs ' + c['base'])
    return dict(accepted=not reasons, reasons=reasons)


def evaluate(run, free_build):
    log = ledger(run)
    positions = {k: i for i, k in enumerate(log)}
    results, records = {}, []
    for stage in ('E1', 'E2', 'audit'):
        groups = [v for k, v in log.items() if k.startswith('pairs/' + stage + '-')]
        check(groups and len(groups) == log['end/' + stage]['count']
              and all(g['wave'] == stage for g in groups), 'Incomplete stage ' + stage)
        slates = [replay_group(log, positions, g, free_build) for g in groups]
        expected = {s['key'] + '-' + suffix for s in slates for suffix in ('p', 'c0', 'c1', 'c2')}
        check(expected == {k[4:] for k in log if k.startswith('out/' + stage + '-')},
              'Unmatched physical starts ' + stage)
        line = log['lineage/' + stage]
        policy = 'U1' if stage == 'E1' else 'U2'
        names = sorted(slates[0]['ranks'])
        metrics = {name: measure(slates, name) for name in names}
        bases = CONTROLS[stage] if stage != 'audit' else (*CONTROLS['E2'], 'A', 'B')
        checks = [compare(slates, metrics, policy, b) for b in bases]
        info = dict(slates=len(groups), starts=4 * len(groups), native=sum(sum(s['wins']) for s in slates),
                    challenger=policy, policies=line['policies'], metrics=metrics, comparisons=checks)
        if stage != 'audit':
            previous = results.get('E1', {})
            original = qualify(stage, groups, line['trace'], previous.get('original', False))
            info['original'] = original['accepted']
            for rule in ('passes', 'relaxed'):
                accepted = previous.get(rule, {}).get('accepted', False)
                info[rule] = decide(stage, line['trace'], checks, accepted, rule)
        else:
            original = {p: comparison(groups, p, 'A') for p in log['gate/audit']}
            check(line['policies'] == results['E2']['policies'], 'Audit policies changed')
        check(original == log['gate/' + stage] == log['complete']['gates']['gate/' + stage],
              'Original replay did not match ' + stage)
        results[stage] = info
        for s in slates:
            for name in names:
                ranking = s['ranks'][name]
                best = ranking[0]
                records.append(dict(run=run.name, wave=stage, group=s['key'], setting=s['setting'],
                                    policy=name, order=' '.join(map(str, ranking)), pick=best,
                                    native_win=s['wins'][best], parent=s['parent'], progress=s['progress'][best],
                                    gain=s['progress'][best] - s['parent'],
                                    physical_order=' '.join(map(str, s['physical'])),
                                    winning_edits=' '.join(str(i) for i, w in enumerate(s['wins']) if w)))
    retained = {}
    for rule in ('original', 'passes', 'relaxed'):
        incumbent = 'U0'
        for stage in CONTROLS:
            info = results[stage]
            accepted = info[rule] if rule == 'original' else info[rule]['accepted']
            if accepted:
                incumbent = info['challenger']
        retained[rule] = incumbent
    check(retained['original'] == log['complete']['retained'], 'Original retention mismatch')
    return dict(input_digest=digest(list(log.items())), retained=retained, waves=results), records


def refinement(run):
    """Actual chronological first wins for a different search, never policy labels."""
    log = ledger(run)
    streams = defaultdict(list)
    for key, trial in log.items():
        if key.startswith('out/'):
            check(key.startswith('out/refine-') and trial['free_build']
                  and trial['token'] == log['start/' + key[4:]]['token'], 'Invalid refinement trial')
            streams[trial['setting']].append(trial['win'])
    return {task: dict(first=first_win(flags), observed=len(flags)) for task, flags in streams.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=REPORT)
    args = parser.parse_args()
    check(FAST.resolve() not in (args.out.resolve(), *args.out.resolve().parents),
          'Keep replay output outside physics folders')
    report = {'version': 1, 'campaigns': {}}
    rows = []
    for folder in ('free2', 'fa2'):
        result, picks = evaluate(FAST / folder, folder == 'free2')
        report['campaigns'][folder] = result
        rows.extend(picks)
        print(folder, result['retained'])
        for stage, x in result['waves'].items():
            print(stage, x['native'], '/', x['starts'], x.get('passes', {}).get('reasons', 'audit'))
            for c in x['comparisons']:
                print(' ', x['challenger'], 'vs', c['base'], c['changed'], c['reordered'],
                      f"{c['progress']:+.6f}", c['saved'], 'relaxed', c['relaxed'])
    report['refinement_only'] = refinement(FAST / 'free4')
    print('Independent positive checks', report['refinement_only'])
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out / 'results.json').write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n', encoding='utf-8')
    with (args.out / 'rankings.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
