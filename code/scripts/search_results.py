"""Report verified and flagged trials separately. No game access or model requests."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import io
import json
import os
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
FAST = ROOT/'outputs/fast'
REPORT = ROOT/'reports/overnight_20261222'
QUEUE = ROOT/'reports/search_plan_20261222/queue.csv'
SOL = ROOT/'outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/summary.json'
BFSOL = ROOT/'outputs/bf30/20261202_172036_647e6e/manifest.json'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix+'.pending')
    tmp.write_text(data, encoding="utf-8",newline="")
    tmp.replace(p)


def names():
    with QUEUE.open(encoding="utf-8-sig",newline="") as f:
        for q in csv.DictReader(f):
            yield "phase0/"+q["plan"], ROOT/q["receipt"],q['slot'],q['source']
    for header in sorted(FAST.glob("n[1-9]/*/plan.json")):
        run=header.parent
        for row in read(header)["entries"]:
            if not row.get('skip'):
                yield run.relative_to(FAST).as_posix(),run/row['slot']/'receipt.json',row['slot'],row['arm']


def collect(label, path, slot, arm):
    receipt=read(path)
    j=receipt["job"]
    a=j.get("analysis") or {}
    task=j["category"]
    key=task+"_"+str(j["level"])
    bf=task=="movement"
    proof=j.get('scene_proof',{})
    flags=bool(a.get('hacked',False))
    measured=receipt["status"]=="scored"
    raw=eligible=passed=win=None
    evidence="pending"
    metric=("score" if bf else ("ballast_max_weight_at_threshold" if task=="support" else
            "max_transport_distance" if task=="transport" else "effective_propulsion_force" if j["level"]=="soft" else "max_height"))
    if measured:
        if sha(j["prepared_bsg"])!=j["prepared_sha256"]:
            raise ValueError("Input mismatch "+str(path))
        if bf:
            win=a['native_scene_win']
            folder=Path(j['capture_dir'])
            outcome=read(folder/'outcome.json')
            if read(folder/'analysis.json')!=a or not (folder/'scene.jsonl').exists() and not outcome.get("capture_profile"):
                raise ValueError("Incomplete BesiegeField evidence "+str(path))
            evidence="monitor"
        else:
            target=key if task=='support' else 'barren_expanse'
            if not (proof.get('environment')==target and proof['observed']['machine']==j['machine_name'] and
                    sha(Path(j["capture_dir"])/"raw_telemetry.txt")==j["raw_sha256"] and
                    sha(j["csv_path"])==j["csv_sha256"]):
                raise ValueError("Scene or telemetry mismatch "+str(path))
            if task=='support' and proof.get('blv_sha256')!=sha(ROOT/'baseline/BuildArena/asset'/(key+'.blv')):
                raise ValueError("Level mismatch "+str(path))
            evidence="observer"
            passed=bool(a["pass"])
        raw=float(a[metric])
        eligible=raw if (bf or passed) and not flags else None
    route=(receipt.get("result") or {}).get("route") or {}
    return dict(group=label,slot=slot,setting=key,selection=arm,status=receipt['status'],parts=j['parts'],
        route_complete=route.get("route_complete"),route_progress=route.get("progress"),
        metric=metric,raw=raw,passed=passed,flagged=flags if measured else None,eligible=eligible,scene_win=win,
        height_gain=a.get("elevation_change"),hold_s=a.get("hold_time_above_threshold"),
        tracking_seed=None if bf else receipt["tracking_seed"],cannons_on=a.get("water_cannon_active"),
        scene=proof.get('observed',{}).get('name',('car/car_level'+str(j["level"])) if bf else ''),
        game_version=proof.get('observed',{}).get('game_version',''),evidence=evidence,
        started=receipt.get('launched_at',receipt.get('started_at')),finished=receipt.get('scored_at'),
        design=receipt.get('design_key'),blueprint_sha256=j['prepared_sha256'],
        prepared_blueprint=Path(j['prepared_bsg']).relative_to(ROOT).as_posix(),
        receipt=path.relative_to(ROOT).as_posix())


def fmt(n):
    return '—' if n is None else f'{n:,.2f}'


def csv_text(rows):
    f=io.StringIO(newline='')
    w=csv.DictWriter(f,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    return f.getvalue()


def references():
    sol={}
    for v in read(SOL)['settings']:
        values=[r['final_indicator'] for r in v['designs'] if r.get('final_indicator') is not None]
        sol[v['category']+'_'+v['level']]=(v['mean_indicator'],max(values,default=None))
    for level in range(1,5):
        values=[r['analysis']['score'] for j in read(BFSOL)['jobs'] if j['task']==f'car/car_level{level}'
                for r in j['revisions'] if r.get('analysis')]
        sol[f'movement_{level}']=(mean(values),max(values))
    return sol


def report():
    rows=[collect(*row) for row in names()]
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    grouped=defaultdict(list)
    for r in rows:
        grouped[(r["group"],r["setting"])].append(r)
    completed=sum(r['status']=='scored' for r in rows)
    phase0=sum(r['group'].startswith('phase0/') and r['status']=='scored' for r in rows)
    lines=["# Besiege search results","",f"Updated {stamp}. {phase0}/26 Phase 0 launches scored. "
           f"{completed} scores across all recorded groups. Only completed plan files enter this table.",
           "", "[Trial ledger](trials.csv) · [Reference measurements](references.csv) · [Study plan](../search_plan_20261222/roadmap.md)",
           "", "The scorer determines eligibility for BuildArena. BesiegeField Movement uses displacement, with the scene win recorded independently. Each row has its own units. Seed 63 is a visibility diagnostic. Seed 17 checks sensitivity. Neither selects the tracking schedule for the new comparison.",
           "", "| Group | Task | Scored / listed | Pass | Flags | Raw best | Eligible best | Slot |",
           "|---|---|---:|---:|---:|---:|---:|---|"]
    for (label,key),grp in grouped.items():
        done=[r for r in grp if r['status']=="scored"]
        valid=[r for r in done if r["eligible"] is not None]
        win=max(valid,key=lambda r:r['eligible'],default={})
        path=('[%s](../../%s)'%(win['slot'],win['receipt'])) if win else '—'
        n_ok='—' if key.startswith('movement') else sum(r['passed'] for r in done)
        lines.append(f"| {label} | {key} | {len(done)} / {len(grp)} | {n_ok} | {sum(r['flagged'] for r in done)} | "
                     f"{fmt(max((r['raw'] for r in done),default=None))} | {fmt(win.get('eligible'))} | {path} |")
    lines+=["","Group n1 uses the original grid and n2 uses the expanded grid. The first letter in a comparison identifies Lift or Support. The second identifies uniform sampling (u), the original ranking (r) or revised ranking (v). Plans may be at different stages of completion. Missing values represent no qualifying measurement yet.",
            "", "Archived GPT-6.1 Sol numbers are descriptive. BuildArena uses five final designs per setting and the older Lift runs were ceiling-limited. BesiegeField uses scored revisions, including repairs. These budgets differ from the new eight-launch searches. Colleague figures are reported targets. Local measurements alone do not establish a leaderboard record.",""]
    targets={'lift_hard':9444.3,'lift_medium':4529.3,'support_soft':1301.35,'support_medium':1129.01,'support_hard':639.60}
    refs=[dict(setting=k,sol_mean=v[0],sol_max=v[1],colleague_reported=targets.get(k),
               sol_source=(BFSOL if k.startswith('movement') else SOL).relative_to(ROOT).as_posix())
          for k,v in references().items()]
    write(REPORT/'references.csv',csv_text(refs))
    write(REPORT/'trials.csv',csv_text(rows))
    write(REPORT/'status.md','\n'.join(lines))
    print('\n'.join(l for l in lines if l.startswith(('Updated','| ')) and not l.startswith('| Group')))
    return rows


if __name__=="__main__":
    report()
