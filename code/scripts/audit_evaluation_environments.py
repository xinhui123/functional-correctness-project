"""Read-only environment audit of archived BuildArena CSVs and BesiegeField monitor captures."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess

import besiegefield_windows_tasks as field

ROOT = Path(__file__).resolve().parents[2]
BA = ROOT / 'baseline/BuildArena'
OUT = ROOT / 'reports/environment_audit_20261221'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def paths(*patterns):
    roots = [ROOT/'outputs', BA/'datacache']
    if shutil.which('rg'):
        args = ['rg', '--files', '-uu', *[arg for pat in patterns for arg in ('-g', pat)],
                '-g', '!**/lua_check_lib/**', *map(str, roots)]
        return sorted(Path(f) for f in subprocess.check_output(args).decode().splitlines())
    return sorted(path for root in roots for pat in patterns for path in root.rglob(pat))


def normalized(path):
    if path.is_file():
        return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def bounds(points):
    # Screen for proximity. A coordinate alone does not establish a collision.
    peak, lateral, n = -math.inf, 0, 0
    for x, y, z in points:
        if not all(map(math.isfinite, (x,y,z))):
            continue
        peak, lateral, n = max(peak,y), max(lateral,abs(x),abs(z)), n+1
    return dict(samples_xyz=n, max_y=round(peak,3) if n else None,
                max_abs_xz=round(lateral,3) if n else None,
                near_1490=1480 <= peak <= 1505, above_band=peak>1505)


def reversals(path):
    """A large one-sample speed change is stronger evidence than proximity alone."""
    history = defaultdict(list)
    peaks = []
    with path.open(encoding='utf-8-sig', newline='') as f:
        for r in csv.reader(f):
            if len(r)!=5 or not r[3]:
                continue
            t,y = float(r[0]),float(r[3])
            h = history[r[1]]
            if len(h)==2:
                (a,ya),(b,yb) = h
                if 1480<=yb<=1505 and .039<=b-a<=.041 and .039<=t-b<=.041:
                    up,down = (yb-ya)/(b-a),(y-yb)/(t-b)
                    if up>10 and down < -10 and up-down>=40:
                        peaks.append((up-down,b,r[1],up,down))
                h.pop(0)
            h.append((t,y))
    return max(peaks) if peaks else (None,)*5


def buildarena(files, observed):
    rows = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        m = re.search(r'/(lift|support|transport)_(soft|medium|hard)_', rel)
        if not m:
            print('Outside task folders', rel)
            continue
        task, level = m.groups()
        # There are two scored projections and an all-block export per diagnostic flight.
        projection = bool(re.search(r'/lift_hard_(?:17|63|all)_bsg_0_sim/',rel))
        machine = p.parent.name
        scene = ('Playground (visual)' if '/fast/playground/' in rel else
                 'editor (visual)' if '/fast/barren/' in rel else
                 'support_'+level if task == 'support' else 'legacy flat (inferred)')
        machine_name = p.stem.removeprefix('simulation_log_')
        if machine_name in observed:
            scene = observed[machine_name]+' (observer)'
        malformed = 0
        def positions(stream):
            nonlocal malformed
            for row in csv.reader(stream):
                if len(row)==5:
                    try:
                        yield tuple(map(float, row[2:]))
                    except ValueError:
                        malformed += 1
        with p.open(encoding='utf-8-sig', newline='') as f:
            measures = bounds(positions(f))
        measures['malformed_xyz'] = malformed
        delta,t,block,up,down = reversals(p) if measures['near_1490'] else (None,)*5
        measures.update(sharp_reversal=delta is not None, reversal_time=t, block=block,
                        speed_before=round(up,2) if up else None, speed_after=round(down,2) if down else None)
        rows.append(dict(task=task, level=level, machine=machine, scene=scene,
                         diagnostic=projection, **measures, path=rel))
    save('buildarena.csv', rows)
    return rows


def job_lookup(run):
    path = run/'manifest.json'
    if not path.is_file():
        return {}
    result = {}
    def collect(o, key=None):
        if isinstance(o, list):
            for item in o:
                collect(item,key)
        if isinstance(o, dict):
            key = o.get('task',key)
            if isinstance(key,str) and '/' in key and isinstance(o.get('id'),str):
                result[o['id']] = key
            for name,item in o.items():
                if isinstance(item,(list,dict)):
                    collect(item,name if '/' in name else key)
    collect(read(path))
    return result


def live_samples(path, stats):
    if not path.exists():
        return
    with path.open(encoding='utf-8-sig') as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if r['alive']:
                if r['kind']=='part':
                    stats['max_part_y']=max(stats['max_part_y'],r['y'])
                    if r['index']==0:
                        stats['max_root_y']=max(stats['max_root_y'],r['y'])
                yield r['x'],r['y'],r['z']


def besiegefield(files, catalog):
    lookup, signatures, rows = {}, defaultdict(list), []
    for key, s in catalog.items():
        signatures[s['scene_signature']].append(key)
    for p in files:
        folder, run = p.parent, p.parents[2]
        o = read(p)
        if 'scene_signature' not in o or o['token'].startswith('bfprobe_'):
            continue
        if run not in lookup:
            lookup[run] = job_lookup(run)
        options = signatures[o['scene_signature']]
        declared = lookup[run].get(o['token'])
        key = declared if declared in catalog else options[0] if len(options)==1 else None
        s = catalog.get(key, {})
        analysis_path = folder/'analysis.json'
        a = read(analysis_path) if analysis_path.exists() else {}
        ticks = o['ticks']
        commands = [f"{e['key']} {'start' if e['down'] else 'stop'} {e['tick']}"
                    for e in s.get('controls',[]) if e['tick'] < ticks]
        markers = [line.removeprefix('BF_CONTROL '+o['token']+' ') for line in o['control_log'].splitlines()]
        horizon = s.get('duration_ticks')
        heights = dict(max_part_y=-math.inf,max_root_y=-math.inf)
        measures = bounds(live_samples(folder/'samples.jsonl',heights))
        rescored = None
        if a.get('score_name') and key:
            recalculated = field.score(folder,s,a)
            rescored = (a['score_name']==recalculated['score_name'] and
                        (a['score']==recalculated['score'] or
                         (None not in (a['score'],recalculated['score']) and
                          math.isclose(a['score'],recalculated['score'],abs_tol=1e-6))))
        rows.append(dict(task=key or '|'.join(options) or 'unknown', token=o['token'],
                         signature_match=key in options, declared=declared, reason=o['reason'],
                         complete=o['complete'], fixed_delta_ok=abs(o['fixed_delta']-.01)<1e-6,
                         ticks=ticks, expected=horizon, horizon_ok=horizon==o['duration_ticks'] and
                         (ticks==horizon if o['reason']=='horizon' else ticks<=horizon),
                         play='PLAY' in markers, controls_ok=all(cmd in markers for cmd in commands),
                         scorer=a.get('score_name'), expected_scorer=s.get('score_name'), won=o['won'],
                         rescored_match=rescored, **measures, **{k:round(v,3) for k,v in heights.items()},
                         path=p.relative_to(ROOT).as_posix()))
    save('besiegefield.csv', rows)
    return rows


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUT,help='Use a fresh folder for later campaigns.')
    OUT = parser.parse_args().output.resolve()
    OUT.mkdir(parents=True,exist_ok=True)
    menu = field.catalog()
    game = Path(read(ROOT/'buildarena.local.json')['game_root'])/'Besiege_Data'
    levels = []
    for key, s in list(menu.items())+[(f'support_{l}', dict(source_level=BA/f'asset/support_{l}.blv',
            level_name='support_'+l)) for l in ('soft','medium','hard')]:
        src = Path(s['source_level'])
        dest = game/'CustomLevels'/(s['level_name']+'.blv')
        levels.append(dict(task=key, name=dest.name, installed=dest.is_file(),
                           match=normalized(src)==normalized(dest), sha256_lf=normalized(src),
                           horizon=s.get('duration_ticks'), scorer=s.get('score_name')))
    save('levels.csv', levels)
    files = paths('simulation_log*.csv','outcome.json','**/physics_evaluation/scenes/*.json')
    observed = {}
    for path in files:
        if path.parent.name!='scenes':
            continue
        proof = read(path)
        if proof.get('stage')=='before upstream import':
            continue
        name = proof['observed']['machine']
        if observed.setdefault(name,proof['environment'])!=proof['environment']:
            raise ValueError('Ambiguous environment history for '+name)
    ba = buildarena([p for p in files if p.suffix=='.csv'],observed)
    print('BuildArena logs',len(ba),flush=True)
    bf = besiegefield([p for p in files if p.name=='outcome.json' and p.parents[1].name=='captures'],menu)
    print('BesiegeField traces',len(bf),flush=True)
    summary = []
    for name, rows in [('BuildArena',ba),('BesiegeField',bf)]:
        groups = defaultdict(list)
        for r in rows:
            k = r['task'] if name=='BesiegeField' else r['task']+'_'+r['level']+(' diagnostic' if r['diagnostic'] else '')
            groups[k].append(r)
        for key, group in sorted(groups.items()):
            summary.append(dict(suite=name,setting=key,files=len(group),
                missing_xyz=sum(not r['samples_xyz'] for r in group),
                peak_y=max((r['max_y'] for r in group if r['samples_xyz']),default=None),
                largest_abs_xz=max((r['max_abs_xz'] for r in group if r['samples_xyz']),default=None),
                near_1490=sum(r['near_1490'] for r in group), above=sum(r['above_band'] for r in group)))
    save('summary.csv', summary)
    print('BLVs matched',sum(l['match'] for l in levels),'/',len(levels))
    for k in ['signature_match','complete','horizon_ok','fixed_delta_ok','play','controls_ok','reason','rescored_match']:
        print(k,Counter(r[k] for r in bf))
    print('Distinct tokens',len({r['token'] for r in bf}))


if __name__=='__main__':
    main()
