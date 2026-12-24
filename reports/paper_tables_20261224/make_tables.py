"""Regenerate the paper tables from the recorded fast-search campaigns. No live trials."""
import csv
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
O = HERE.parent / 'overnight_20261222'
R = HERE.parent / 'rsi_20261223'
F = HERE.parent / 'field_free_20261224'
P = HERE.parent / 'field_autonomy_20261223'
BUILD = 'BuildArena'
FIELD = 'BesiegeField'
NAMES = dict(car='Movement', catapult='Catapult', delivery='Delivery', fetch='Fetch',
             fly='Fly', cogplate='Gearing', jump='Jump', lift='Lift')
PAPER = [4.3, 890.6, 366.2, 324.9, 178.4, 24.9, 34.9, 14.6, 21.5]


def rows(folder, name):
    with (folder / (name + '.csv')).open(encoding='utf-8-sig') as source:
        return list(csv.DictReader(source))


def save(name, data):
    with (HERE / name).open('w', newline='', encoding='utf-8') as out:
        writer = csv.DictWriter(out, list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


def yes(value):
    assert value in ('1', '0', 'True', 'False'), value
    return value in ('1', 'True')


def fmt(x):
    return f'{float(x):,.2f}' if x not in ('', None) else '-'


def label(k):
    if '/' in k:
        family, level = k.split('/')
        return NAMES[family] + ' L' + level.split('level')[1]
    family, level = k.split('_')
    return family.title() + ' L' + str(['soft', 'medium', 'hard'].index(level) + 1)


def add(kind, setting, phase, path, value, passed, repeat=False, route='', flagged=''):
    record = dict(benchmark=kind, setting=setting, phase=phase, repeat=repeat, value=float(value),
                  valid=passed, flagged=flagged, route=route, receipt=path)
    assert math.isfinite(record['value']) and path not in observed, path
    observed.add(path)
    runs.append(record)


def best(items, low=False):
    return (min if low else max)(items, key=lambda x: x['value'], default={})


def verify(entry, metric):
    if not entry:
        return
    path = entry['receipt']
    if path in verified:
        return
    doc = json.loads((ROOT / path).read_text(encoding='utf-8-sig'))
    a = doc['job']['analysis']
    assert doc['status'] == 'scored', path
    if entry['benchmark'] == BUILD:
        score = a[metric]
        assert (doc['result']['passed'] and not doc['result']['flagged']) == entry['valid'], path
    else:
        score = a['score']
        assert a['score_name'] == metric, path
        if entry['valid'] != '':
            assert a['native_scene_win'] == entry['valid'], path
    assert math.isclose(score, entry['value'], abs_tol=.00501), (path, score, entry['value'])
    verified.add(path)


def phase_rows():
    for t in rows(O, 'trials'):
        if t['status'] != 'scored':
            continue
        g = t['group']
        if g.startswith(('phase0/', 'n8/')) or g in (
                'n3/bridgecheck', 'n3/softcheck', 'n3/bridgebox', 'n7/ranges'):
            continue
        if g.startswith('n4/'):
            add(FIELD, t['scene'], 'Survey', t['receipt'], t['raw'], '')
        else:
            add(BUILD, t['setting'], g, t['receipt'], t['raw'], yes(t['passed']) and not yes(t['flagged']),
                g.startswith('n9/'), t['route_complete'], yes(t['flagged']))
    for t in rows(O, 'field'):
        add(FIELD, t['task'], 'Survey', t['receipt'], t['score'],
            '' if t['task'] in no_trigger else yes(t['win']), t['series'].startswith('confirm'))
    for t in rows(R, 'trials'):
        lift = t['family'] == 'lift'
        add(BUILD if lift else FIELD, t['setting'], 'Ranker pools', t['receipt'], t['raw'],
            yes(t['ok']), flagged=yes(t['flagged']) if lift else '')
    for t in rows(R, 'confirmations'):
        if not yes(t['discovery']):
            add(BUILD, t['setting'], 'Lift confirmation', t['receipt'], t['max_height'],
                yes(t['eligible']), True, flagged=yes(t['flagged']))
    for t in rows(P, 'measurements'):
        add(FIELD, t['setting'], 'Corrected pilot', t['receipt'], t['score'], yes(t['native_win']))
    for t in rows(F, 'measurements'):
        if yes(t['design_trial']):
            assert yes(t['free_build'])
            add(FIELD, t['setting'], 'Free Build ' + t['phase'], t['receipt'], t['score'], yes(t['native_win']))


runs, verified, observed = [], set(), set()
ba, bf = rows(O, 'best'), rows(O, 'field_best')
assert [label(t['setting']) for t in ba] == [
    f'{name} L{i}' for name in ('Lift', 'Support', 'Transport') for i in range(1, 4)]
no_trigger = {t['setting'] for t in bf if t['trigger'] == 'score only'}
phase_rows()
print('Distinct simulations', Counter((t['benchmark'], t['repeat']) for t in runs))
routes = {(t['group'], t['slot']): t for t in rows(O, 'transport')}
summary = []
for ref in ba + bf:
    k = ref['setting']
    is_ba = '/' not in k
    low = ref.get('lower_is_better') == 'True'
    group = [t for t in runs if t['setting'] == k]
    primary = [t for t in group if not t['repeat']]
    retests = [t for t in group if t['repeat']]
    successes = [t for t in primary if t['valid'] is True]
    checks = [t for t in retests if t['valid'] is True]
    records = [t for t in group if t['valid'] is not False]
    if is_ba:
        original = [t for t in primary if t['phase'] != 'Ranker pools']
        assert len(original) == int(ref['launches']) and sum(t['valid'] for t in original) == int(ref['eligible'])
        assert math.isclose(best([t for t in original if t['valid']])['value'], float(ref['best']))
    else:
        original = [t for t in primary if t['phase'] == 'Survey']
        assert len(original) == int(ref['attempts']) and sum(t['valid'] is True for t in original) == int(ref['wins'])
        assert math.isclose(best(original, low)['value'], float(ref['peak']))
    top = best(records, low)
    selected = best([t for t in primary if t['valid'] is not False], low)
    failed = best([t for t in primary if t['valid'] is False], low)
    raw = best(primary, low)
    route = best([t for t in primary if t['route'] == 'True' and t['valid']])
    stop = best([t for t in primary if t['route'] == 'True' and t['valid'] and
                 float(routes[t['phase'], Path(t['receipt']).parent.name]['final_error']) <= 2])
    for entry in (top, selected, failed, raw, route, stop):
        verify(entry, ref['metric'])
    extension = [t for t in primary if t['phase'].startswith('Free Build')]
    row = dict(benchmark=group[0]['benchmark'], level=label(k), setting=k, metric=ref['metric'],
               direction='min' if low else 'max', event=ref.get('trigger', 'pass and no flag'),
               n=len(primary), eligible_or_native=len(successes) if k not in no_trigger else '',
               best_discovery=selected.get('value',''), best_including_repeats=top.get('value',''),
               best_raw_discovery=raw['value'], best_failed_or_flagged=failed.get('value',''),
               route_peak=route.get('value',''), stopped_peak=stop.get('value',''),
               n_repeats=len(retests), eligible_or_native_repeats=len(checks) if k not in no_trigger else '',
               free_build_n=len(extension) if not is_ba else '',
               free_build_wins=sum(t['valid'] is True for t in extension) if extension else '',
               paper_v7_best_mean=PAPER[ba.index(ref)] if is_ba else '',
               sol_peak=ref['sol_best'] if is_ba else ref['sol_peak'],
               sol_with_win=ref.get('sol_samples_with_win',''),
               discovery_receipt=selected.get('receipt',''), best_receipt=top.get('receipt',''),
               failed_receipt=failed.get('receipt',''), route_receipt=route.get('receipt',''),
               stopped_receipt=stop.get('receipt',''))
    summary.append(row)
    print(row['level'], len(primary), row['eligible_or_native'], fmt(row['best_discovery']),
          fmt(row['best_including_repeats']), fmt(row['best_failed_or_flagged']), fmt(row['stopped_peak']))
assert len(summary) == 39 and len(no_trigger) == 11
assert sum(bool(t['eligible_or_native']) for t in summary[9:]) == 18
assert sum(t['n'] for t in summary[:9]) == 597
assert sum(t['n'] for t in summary[9:]) == 1148
save('results.csv', summary)
save('observations.csv', runs)
print('Verified peak receipts', len(verified))
