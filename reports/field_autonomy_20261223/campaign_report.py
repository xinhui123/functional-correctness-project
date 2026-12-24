"""Read-only audit of the frozen pilot. No input to generation or learning."""
import sys
import os
from pathlib import Path
import csv
import json
import math
import statistics
from collections import defaultdict,Counter
from datetime import datetime
from argparse import ArgumentParser

os.environ['OPENBLAS_NUM_THREADS']='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN=ROOT/'outputs/fast/fa2'
sys.path.insert(0,str(ROOT/'code/scripts'))
from field_autonomy.common import SCOPED,check,filehash,load,write,digest
from field_autonomy.controller import Ledger
from field_autonomy.updater import comparison

TITLES=['Delivery L9','Fetch L1','Fly L1','Fly L2','Gearing L0','Gearing L1']


def fmt(x,precision=2):
    return f'{x:.{precision}f}' if x is not None else '—'


def as_csv(name,items):
    if items:
        with (HERE/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)


def audit(ledger,verify):
    starts=ledger.all('start/')
    outputs=ledger.all('out/')
    checked=[]
    if verify:
        from field_autonomy.live import receipt_summary
        import besiegefield_windows_tasks as w
        from field_input_adapter import mapped, verify_adapter
        cat=mapped(w.catalog(),load(RUN/'inventory.json')['bindings'])
    for k,data in outputs.items():
        key=k[4:]
        st=starts['start/'+key]
        if data.get('missing'):
            continue
        check(data['setting'] in SCOPED and st['setting']==data['setting'],'Wrong setting')
        path=RUN/'trials'/key/'receipt.json'
        rec=load(path)
        job=rec['job']
        scene=rec['scene']
        check(rec['status']=='scored' and rec['task']==data['setting'],'Receipt mismatch')
        check(st['geometry']==data['geometry']==rec['geometry'],'Design mismatch')
        check(st['token']==data['token']==job['id'],'Token mismatch')
        check(st['blueprint']==data['blueprint']==job['prepared_sha256'],'Blueprint mismatch')
        check(scene['name']=='MasterSceneMultiplayer' and math.isclose(scene['fixed_delta'],.01,abs_tol=1.e-6)
              and scene['slider']==scene['time_scale']==1.,'Scene mismatch')
        if verify:
            verify_adapter(job,cat[rec['task']])
            reconstructed=receipt_summary(job,cat[rec['task']])
            check(all(digest(data[f])==digest(v) for f,v in reconstructed.items()),'Rescore mismatch '+key)
        checked.append(dict(key=key,wave=data['wave'],source=st.get('source','fa2'),setting=data['setting'],score=data['score'],
            native_win=int(data['win']),progress=round(data['progress'],6),parts=job['parts'],
            game=scene['game_version'],physics_seconds=data['simulated'],geometry=data['geometry'],
            blueprint=data['blueprint'],trace=data['raw'],receipt=path.relative_to(ROOT).as_posix(),
            machine=Path(job['prepared_bsg']).relative_to(ROOT).as_posix(),diagnostics=json.dumps(data['diag'])))
    check(len(set(r['geometry'] for r in checked))==len(checked),'Exact repeat')
    for task in SCOPED:
        indices=[q['native_win'] for q in checked if q['setting']==task]
        check(not any(indices[:-1]),'Retirement violation')
    return checked


def build(verify=False):
    ledger=Ledger(RUN,True)
    # Copy under a short read lock. Recomputing trajectories can take minutes.
    import sqlite3
    copy=sqlite3.connect(':memory:')
    ledger.db.backup(copy,pages=64)
    ledger.db.close()
    ledger.db=copy
    rows=audit(ledger,verify)
    done=ledger.read('complete')
    starts=ledger.all('start/')
    counts=Counter(v['setting'] for v in starts.values())
    charge=len(starts)
    budget=load(RUN/'inventory.json')['budgets']
    reused=Counter(r['setting'] for r in starts.values() if r.get('source')=='fa1')
    combined={s:v['first']+v['probes']+counts[s]-reused[s] for s,v in budget.items()}
    check(all(v<=64 for v in combined.values()) and sum(combined.values())<=384,'Combined limit')
    pairs=list(ledger.all('pairs/').values())
    gates=ledger.all('gate/')
    waves=list(ledger.all('end/'))
    choices=ledger.all('choose/')
    proposals=ledger.read('lineage/E2')
    ledger.db.close()
    with (ROOT/'reports/overnight_20261222/field_best.csv').open(encoding='utf-8-sig') as f:
        old={r['setting']:r for r in csv.DictReader(f)}
    summary=[]
    for name,title in zip(SCOPED,TITLES):
        group=[r for r in rows if r['setting']==name]
        peak=max(group,key=lambda r:r['score'],default=None)
        best=max(group,key=lambda r:(r['native_win'],r['progress']),default=None)
        summary.append(dict(setting=name,title=title,starts=counts[name],measured=len(group),combined=combined[name],
                            reused=reused[name],new_starts=counts[name]-reused[name],
                            native_wins=sum(r['native_win'] for r in group),previous_peak=float(old[name]['peak']),
                            peak=peak['score'] if peak else None,mean=statistics.mean(r['score'] for r in group) if group else None,
                            peak_machine=peak['machine'] if peak else '',candidate=best['machine'] if best else '',
                            diagnostics=best['diagnostics'] if best else ''))
    as_csv('measurements',rows)
    as_csv('coverage',summary)
    contrasts=[]
    for wave in ('B','C','D','E1','E2','audit'):
        sub=[r for r in pairs if r['wave']==wave]
        if not sub:
            continue
        for a,b in [('B','A'),('C','B'),('C','permuted'),('D','C'),('U1','U0'),('U1','tuning1'),('U2','A'),('U2','U1'),
                    ('U2','U0'),('U2','disabled'),('U2','tuning2')]:
            if a not in sub[0]['picks'] or b not in sub[0]['picks']:
                continue
            comp=comparison(sub,a,b)
            contrasts.append(dict(wave=wave,method=a,control=b,groups=len(sub),
                                   changed=comp['changed'],missing=comp['unresolved'],
                                   tied_top=sum(choices['choose/'+r['key']]['ties'][a]>1 for r in sub),
                                   lower_net_wins=sum(x['low'] for x in comp['by_kind'].values()),
                                   upper_net_wins=sum(x['high'] for x in comp['by_kind'].values()),
                                   mean_progress_delta=comp['mean_progress_gain']))
    as_csv('paired',contrasts)
    wins=sum(r['native_wins'] for r in summary)
    report=['# Six-level BesiegeField campaign','',
            f'**{"Complete" if done else "In progress"}** · {charge} slots · {len(rows)} verified measurements · {wins}/6 levels won · {len(waves)}/7 waves closed.',
            '',f"The corrected comparison includes {sum(reused.values())} carried observations and {charge-sum(reused.values())} new starts. Across the original run, three diagnostics and the corrected version, the experiment used {sum(combined.values())} physical starts. All starts count against the per-level limit of 64.",
            '', 'The original pilot stopped after 91 starts. Wrong flight and winch keys affected 48 measurements. Three Stage B Delivery runs were also excluded because their group was incomplete and the model had seen affected outcomes. The other 40 were verified, fixed Stage A trials. [Input check and budget](controls.md) · [Physical diagnostics](diagnostics.md).',
            '', 'Only a native win solves a level. The first win retires it. The best score and the best diagnostic candidate may differ.',
            '', '| Level | Measured / slots | Wins | Survey peak | New mean | New peak | Design |',
            '|---|---:|---:|---:|---:|---:|---|']
    for r in summary:
        link=('[Winner' if r['native_wins'] else '[Progress leader')+'](../../'+r['candidate']+')' if r['candidate'] else '—'
        score='[{}](../../{})'.format(fmt(r['peak']),r['peak_machine']) if r['peak_machine'] else '—'
        report.append(f"| {r['title']} | {r['measured']} / {r['starts']} | {r['native_wins']} | {fmt(r['previous_peak'])} | {fmt(r['mean'])} | {score} | {link} |")
    report+=['','## Learning evidence','',
        f'{len(pairs)} parent groups with choices. {sum(len(p["kids"]) for p in pairs)} measured repairs. The first four waves supply training. Qualification and audit outcomes are excluded from learning. All versions see the same legal construction vocabulary.',
        '', 'Each row in [paired comparisons](paired.csv) gives a virtual choice among physically measured alternatives in that wave. A different top choice can change progress even with zero extra wins. Development groups are selected adaptively. Compare choices within groups and avoid comparing raw success rates across surviving tasks.']
    if done:
        report.insert(report.index('## Learning evidence'),'![Measured trajectories and supplied target positions](paths.png)\n')
        marker=report.index('## Learning evidence')
        entries=[]
        for r in rows:
            if not r['native_win']:
                continue
            key,suffix=r['key'].rsplit('-',1)
            job=load(ROOT/r['receipt'])['job']
            events=(Path(job['capture_dir'])/'events.jsonl').relative_to(ROOT).as_posix()
            title=TITLES[SCOPED.index(r['setting'])]
            entries+=['',f"### {title} entered its target",'',
                f"[{r['parts']}-block winner](../../{r['machine']}) · [Native event](../../{events}) · {r['physics_seconds']:.2f} s · {r['score']:.2f} m."]
            if suffix.startswith('c'):
                voters=choices['choose/'+key]['picks']
                good=', '.join(k for k,v in voters.items() if v==int(suffix[1:]))
                others=', '.join(k for k,v in voters.items() if v!=int(suffix[1:]))
                entries+=['',f"The policies that picked this child were {good}. Other choices came from {others or 'none of the policies'}. Physical testing used a separate seeded order."]
            if r['key']=='audit-2-14-c0':
                entries+=['','The parent peaked at 1.02 m. Reversing the eight arm-mounted flying blocks left the central flying block and frame unchanged. The root entered the trigger at tick 539. The higher-scoring 241.65 m machine missed the trigger.']
        if entries:
            report[marker:marker]=entries+['']
    if not contrasts:
        report[-1]='There are no completed paired policy comparisons yet.'
    if proposals:
        for t in proposals['trace']:
            if 'selected' in t:
                q=t['menu'][t['selected']]
                changes=', '.join(f"{k} {t['parent'][k]} to {v}" for k,v in q.items() if t['parent'][k]!=v)
                statement=f"Generation {t['round']} proposed {changes}."
                if t['round']>1:
                    statement+=f" Disabling the first edit {'changed' if t['changed'] else 'preserved'} the second nomination."
                statement+=' The proposal ranked first without a tie.' if len(t['meta']['top'])==1 else ' The top rank was tied.'
                report+=['',statement]
    if done:
        report+=['',f"Retained **{done['retained']}**. A promotion requires a unique proposal and positive native success gains against all matched controls. Two generations also require a changed second decision under ablation. Neither progress nor the best machine can substitute for that evidence."]
        report+=['','### Independent audit choices','',
                 '| Ranking vs fixed A | Groups | Different choices | Net win range | Mean progress difference |',
                 '|---|---:|---:|---:|---:|']
        for name,c in sorted(gates['gate/audit'].items()):
            by=c['by_kind'].values()
            report.append(f"| {name} | {sum(x['n'] for x in by)} | {c['changed']} | {sum(x['low'] for x in by)} to {sum(x['high'] for x in by)} | {fmt(c['mean_progress_gain'],5)} |")
        report+=['','The audit covers only settings still active with available designs. Net wins compare the two policies on identical alternatives. An incomplete pair contributes conservative bounds. Mean progress differences use observed pairs and are descriptive.']
    report+=['','## Comparability','',
        'The [paper, Appendix C.3, Table 4](https://arxiv.org/html/2510.14980v4) reports family summaries. Its highest model mean and maximum were 31.09 m and 39.20 m for Flying, and 32.57 m and 45.80 m for Delivery. Gearing reports up to 45 successes per 50 attempts. Picking was excluded from the main benchmark. No separate published baseline for this exact six-level subset was identified.',
        '', 'Our deployment uses the supplied Windows levels and controls. Delivery and Fetch measure payload displacement, Fly measures maximum root height, and Gearing uses a binary win. These known levels have different difficulty, budgets and early termination from the paper. Treat its figures as references only.',
        '', '[Reproduce](REPRODUCE.md) · [Plan](README.md) · [Machines](machines.zip) · [Decision replay](choices.zip) · [Per launch](measurements.csv) · [Level summary](coverage.csv) · [Local run](../../outputs/fast/fa2/)']
    if done:
        flying=[r['score'] for r in rows if r['setting'] in SCOPED[2:4]]
        if flying:
            report.insert(-2,f"Across {len(flying)} corrected flight trials, the attempt-weighted mean height was {statistics.mean(flying):.2f} m and the peak was {max(flying):.2f} m. A selected maximum and an average over attempts answer different questions. The number of launch opportunities also varied by task.")
            report.insert(-3,'')
    if not done:
        report[-1]=report[-1].replace('[Machines](machines.zip) · [Decision replay](choices.zip) · ','')
    if verify:
        report+=['',f'{len(rows)} measurements checked against raw telemetry, game events and scene records.']
    (HERE/'results.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    print('Verified' if verify else 'Summarized',len(rows), 'of',charge,'starts,',wins,'wins')
    for r in summary:
        print(r['title'],r['measured'],r['native_wins'],r['peak'],fmt(r['mean']))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    build(parser.parse_args().verify)
