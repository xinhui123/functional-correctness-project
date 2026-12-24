"""Build linked engineering leaderboards. Scored flags, references and retests never replace search outcomes."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean,median
import math
import csv
from xml.etree import ElementTree as ET
from search_results import ROOT, FAST, SOL, BFSOL, REPORT, read, write, csv_text, fmt, sha, collect, names

LOWER='terminal_boulder_trigger_separation'
LADDER=('soft','medium','hard')


def best(rows,metric='score',lower=False):
    scored=[x for x in rows if x.get(metric) is not None and math.isfinite(float(x[metric]))]
    return (min if lower else max)(scored,key=lambda r:r[metric],default={})


def avg(values):
    values=[v for v in values if v is not None and math.isfinite(v)]
    return mean(values) if values else None


def link(r,label=None):
    if not r:
        return '—'
    return '[%s](../../%s)'%(label or fmt(r['score']),r['bsg'])


def tagged(folder,r):
    job=r['job']
    path=Path(job['prepared_bsg'])
    if sha(path)!=job['prepared_sha256']:
        raise ValueError('Input hash mismatch at '+str(path))
    return dict(receipt=folder.relative_to(ROOT).as_posix(),bsg=path.relative_to(ROOT).as_posix(),
                sha256=job['prepared_sha256'],parts=job['parts'])


def study_rows():
    ba=defaultdict(list)
    bf=defaultdict(list)
    for label,path,slot,arm in names():
        r=read(path)
        if r['status'] not in ('scored','unscored') or label.startswith('phase0/'):
            continue
        if label in ('n3/bridgecheck','n3/softcheck','n3/bridgebox'):
            continue
        c=collect(label,path,slot,arm)
        j=r['job']
        a=j.get('analysis',{})
        tag=tagged(path,r)
        if j['category']=='movement':
            bf['car/car_level'+str(j['level'])].append(dict(**tag,group=label,slot=slot,
                metric=a.get('score_name'),score=a.get('score'),win=c['scene_win'],overlap=False))
            continue
        final_error=None
        if c['status']=='scored' and j['category']=='transport':
            from transport_study import stats
            final_error=stats(j)['final_error']
        ba[c['setting']].append(dict(**tag,group=label,slot=slot,
            final_error=final_error,hold=c['hold_s'],minimum_height=a.get('ballast_min_height'),
            status=c['status'],raw=c['raw'],score=c['eligible'],flag=c['flagged'],metric=c['metric'],
            passed=c['passed'],route=c['route_complete'],design=c['design'],csv_hash=j.get('csv_sha256')))
    for p in sorted((FAST/'field').glob('*/plan.json')):
        plan=read(p)
        for entry in plan['entries']:
            path=p.parent/str(entry['index'])/'receipt.json'
            r=read(path)
            if r['status'] not in ('scored','unscored'):
                continue
            a=r['job'].get('analysis',{})
            series=plan.get('series') or 'initial'
            bf[plan['task']].append(dict(**tagged(path,r),group='field/'+series,slot=entry['index'],
                metric=a.get('score_name'),score=a.get('score'),win=a.get('native_scene_win'),
                overlap=bool(entry['historical_matches']),confirmation=series.startswith('confirm')))
    return ba,bf


def ba_results(ba):
    refs=read(SOL)
    out=[]
    lines=[]
    for entry in refs['settings']:
        key=entry['category']+'_'+entry['level']
        group=ba[key]
        sol=[r for r in group if r['group'].startswith('n8/')]
        diagnostics=[r for r in group if r['group']=='n7/ranges']
        search=[r for r in group if not r['group'].startswith(('n8/','n9/')) and r['group']!='n7/ranges']
        scored=[r for r in search if r['status']=='scored']
        valid=[r for r in scored if r['score'] is not None]
        route=[r for r in valid if r['route']]
        stopped=[r for r in route if r['final_error'] is not None and r['final_error']<=2]
        closest=best(stopped,'final_error',lower=True)
        peak=best(valid)
        outcome=best(route)
        arm=best([r for r in valid if r['group'].startswith(('n1/','n2/','n3/','n6/'))])
        ctrl=best(sol)
        if peak:
            evidence={k:peak[k] for k in ('receipt','bsg','sha256','group','slot','parts')}
        else:
            evidence={k:None for k in ('receipt','bsg','sha256','group','slot','parts')}
        out.append(dict(setting=key,metric=search[0]['metric'] if search else None,
            launches=len(search),scored=len(scored),passed=sum(x['passed'] for x in scored),
            flagged=sum(x['flag'] for x in scored),eligible=len(valid),raw_best=best(scored,'raw').get('raw'),
            best=peak.get('score'),**evidence,matched_arms_best=arm.get('score'),
            route_passes=len(route) if key.startswith('transport_') else None,
            route_peak=outcome.get('score'),route_bsg=outcome.get('bsg'),
            route_ends_in_zone=len(stopped) if key.startswith('transport_') else None,
            lowest_final_error=closest.get('final_error'),endpoint_bsg=closest.get('bsg'),
            peak_min_load_height=peak.get('minimum_height'),peak_hold_s=peak.get('hold'),
            sol_reference_inputs=entry['requested'],sol_archived_invalid=sum(not v['final_physics_scored'] for v in entry['designs']),
            sol_scored=sum(r['status']=='scored' for r in sol),sol_eligible=sum(r['score'] is not None for r in sol),
            sol_native_mean=avg([r['raw'] for r in sol]),sol_best=ctrl.get('score'),
            sol_route_passes=sum(r['route'] is True for r in sol) if key.startswith('transport_') else None,
            sol_bsg=ctrl.get('bsg'),sustained_drive_n=len(diagnostics),
            sustained_drive_peak=best(diagnostics).get('score'),sustained_drive_bsg=best(diagnostics).get('bsg')))
        routes=(str(len(route))+' · '+link(outcome)) if key.startswith('transport_') else '—'
        lines.append(f"| {key} | {len(valid)}/{len(search)} | {link(peak)} | {peak.get('parts','—')} | {routes} | {link(ctrl)} |")
    return out,lines


def confirms(ba):
    out=[]
    lines=[]
    for key,group in ba.items():
        studies=defaultdict(list)
        for r in group:
            if r['group'].startswith('n9/'):
                studies[r['group']].append(r)
        for label,repeats in sorted(studies.items()):
            source=read(FAST/label/'request.json')['source']
            path=(FAST/source/'receipt.json').relative_to(ROOT).as_posix()
            initial=next((r for r in group if r['receipt']==path),None)
            if initial is None:
                raise ValueError('Missing source trial '+source)
            valid=[r for r in repeats if r['score'] is not None]
            scores=[r['score'] for r in valid]
            target=median(scores) if scores else None
            n_unique=len({r['csv_hash'] for r in repeats if r['csv_hash']})
            stop_count=sum(bool(r['route']) and r['final_error'] is not None and r['final_error']<=2 for r in valid)
            highest_error=max((r['final_error'] for r in valid if r['final_error'] is not None),default=None)
            full=sum(r['minimum_height']>=4 for r in valid if r['minimum_height'] is not None)
            check='—'
            if key.startswith('transport_'):
                check=f'{stop_count} end in zone · worst error {fmt(highest_error)} m'
            if key.startswith('support_'):
                check=f'{full} held throughout'
            out.append(dict(setting=key,source=source,initial=initial['score'],group=label,
                attempts=len(repeats),eligible=len(valid),unique_traces=n_unique,
                stops=stop_count if key.startswith('transport_') else None,worst_endpoint_error=highest_error,
                full_holds=full if key.startswith('support_') else None,
                median=target,minimum=min(scores,default=None),maximum=max(scores,default=None),
                values='|'.join(str(x['score']) for x in repeats),blueprint=initial['bsg']))
            lines.append(f"| {key} | {link(initial,source)} | {fmt(initial['score'])} | {len(valid)}/{len(repeats)} | "
                         f"{fmt(target)} | {fmt(min(scores,default=None))} – {fmt(max(scores,default=None))} | {n_unique} | {check} |")
    return out,lines


def field_results(bf):
    sol=read(BFSOL)
    jobs=defaultdict(list)
    for item in sol['jobs']:
        jobs[item['task']].append(item)
    out=[]
    lines=[]
    for key,history in jobs.items():
        refs=[v['analysis'] for k in history for v in k['revisions'] if v.get('analysis')]
        setting=sol['settings'][key]
        src=Path(setting['source_level'])
        if sha(src)!=setting['level_sha256']:
            raise ValueError('Archive uses a different level '+key)
        triggers=ET.parse(src).findall('./Objects/Object[@Prefab="9003"]')
        events=[v.text or '' for trigger in triggers for v in trigger.findall('Data/StringArray/String')]
        mode=('GameWin' if any('|GameWin|' in t for t in events) else
              'Progress' if any('|Progress|' in t for t in events) else 'score only')
        if triggers and mode=='score only':
            raise ValueError('Inspect unclassified scene trigger '+key)
        trials=[row for row in bf[key] if not row.get('confirmation')]
        repeat=[row for row in bf[key] if row.get('confirmation')]
        metrics={v['score_name'] for v in refs}|{v['metric'] for v in trials if v['metric']}
        if len(metrics)!=1:
            raise ValueError(f"Expected one metric for {key}, got {metrics}")
        metric=next(iter(metrics))
        low=metric==LOWER
        reference=best(refs,lower=low)
        peak=best(trials,lower=low)
        clean=best([r for r in trials if not r['overlap']],lower=low)
        wins=[q for q in trials if q['win']]
        solved=best(wins,lower=low)
        model_wins=sum(any(rev.get('analysis',{}).get('native_scene_win') for rev in k['revisions'])
                       for k in history)
        if (wins or model_wins) and mode=='score only':
            raise ValueError('Win on score-only asset '+key)
        out.append(dict(setting=key,metric=metric,lower_is_better=low,attempts=len(trials),
             trigger=mode,trigger_objects=len(triggers),confirmations=len(repeat),confirmed_wins=sum(bool(r['win']) for r in repeat),
             measured=sum(r['score'] is not None for r in trials),wins=len(wins),
             independent_wins=sum(not q['overlap'] for q in wins),
             with_archive_overlap=sum(r['overlap'] for r in trials),
             peak=peak.get('score'),peak_independent=clean.get('score'),mean=avg([r['score'] for r in trials]),
             **{k:peak.get(k) for k in ('group','slot','parts','receipt','bsg','sha256')},
             best_win=solved.get('score'),win_bsg=(solved or next(iter(wins),{})).get('bsg'),
             sol_samples=len(history),sol_scored_revisions=len(refs),sol_samples_with_win=model_wins,
             sol_peak=reference.get('score'),sol_mean=avg([v.get('score') for v in refs])))
        value=link(peak)
        tag=' ↓' if low else ''
        if peak.get('overlap'):
            value+=' *'
        win_link=link(solved or wins[0],str(len(wins))) if wins else '0'
        trial_count=f"{model_wins}/{len(history)}"
        if mode=='score only':
            win_link=trial_count='—'
        lines.append(f"| {key.split('/')[1]}{tag} | {len(trials)} | {win_link} | {value} | "
                     f"{fmt(reference.get('score'))} | {trial_count} |")
    return out,lines


def report():
    ba,bf=study_rows()
    main,b_lines=ba_results(ba)
    confirmations,c_lines=confirms(ba)
    field,f_lines=field_results(bf)
    for file,data in [('best',main),('confirmations',confirmations),('field_best',field)]:
        if data:
            write(REPORT/(file+'.csv'),csv_text(data))
    wins=sum(r['wins']>0 for r in field)
    solwins=sum(r['sol_samples_with_win']>0 for r in field)
    count=sum(r['attempts']>0 for r in field)
    trigger_count=sum(r['trigger']!='score only' for r in field)
    clean=sum(r['independent_wins']>0 for r in field)
    sections=['# Besiege development results and blueprints','',
        'Links on numbers open the exact evaluation blueprint, including its instrumentation. Use the original game setup and assigned level. Check the linked ledger for phase, repeats, rejected starts and individual results.','',
        '## BuildArena','',
        'Each row pools search and guided engineering trials on familiar settings. It excludes equipment checks, sustained-drive diagnostics, model replays and confirmation trials. Eligible means a native pass without a flag. The comparison uses five archived final instructions per setting, reconstructed on this machine. Two historical Transport L2 inputs were unbuildable. The search usually has more launches than the controls. Compare policies separately at fixed budgets.','',
        'Lift L1 reports effective propulsion. Lift L2 and L3 report height in metres. Support reports threshold load. Transport reports maximum displacement in metres. Its route column shows eligible arrivals within 2 m and the best distance among those arrivals. L3 requires a subsequent return within 2 m.','',
        '| Setting | Eligible / launched | Peak | Parts | Routes · peak | Sol peak |',
        '|---|---:|---:|---:|---:|---:|',*b_lines,'',
        '## Exact-input confirmation','',
        'The median and range use eligible repeats only. The discovery run is excluded. Identical numerical traces can occur under distinct launch IDs.','',
        'Transport checks count eligible routes ending within 2 m of the requested endpoint. Support checks count eligible repeats that never dropped below 4 m. The load can reach 1,500 before the end of the run.','',
        '| Setting | Source | Discovery | Valid repeats | Median | Range | Distinct traces | Additional check |',
        '|---|---|---:|---:|---:|---:|---:|---|',*c_lines,'',
        '## BesiegeField','',
        f'Attempted {count} of {len(field)} settings. Of the {trigger_count} supplied levels with win or progress triggers, search has wins on {wins} ({clean} excluding exact archive matches). Archived Sol has wins on {solwins}. Movement L1–4 and Catapult L1–7 lack win triggers. A dash in the win column marks these score-only levels.','',
        'Review [Catapult L9 through L11](rings.csv) separately. These levels produced native wins, but the trajectories do not confirm a centered forward crossing at every ring before the capture ends. Excluding these levels leaves 10 winning settings.','',
        'Each Sol sample allowed repairs. The Sol peak uses all measured revisions. A peak score can occur on a failed run. Win counts link to an actual scene win. A down arrow indicates that a smaller value is better. An asterisk marks a design also present in the archive. Confirmation launches are excluded from discovery scores.','',
        '| Level | Launches | Wins | Peak | Sol peak | Sol samples with win |',
        '|---|---:|---:|---:|---:|---:|',*f_lines,'',
        '[Per-setting CSV](best.csv) · [Repeats](confirmations.csv) · [Field CSV](field_best.csv) · [Comparisons](comparisons.md) · [Trial ledger](trials.csv) · [Protocol](protocol.md)']
    write(REPORT/'blueprints.md','\n'.join(sections)+'\n')
    print('BuildArena',sum(r['launches'] for r in main),'search launches. Field',wins,'/',count,'settings won. Sol',solwins)


if __name__=='__main__':
    report()
