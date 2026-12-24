"""Export verified designs with IDs, controls and a map back to unmodified local evidence."""
from pathlib import Path
import hashlib
import io
import csv
import json
import zipfile
from collections import Counter
from search_results import FAST,ROOT,REPORT,read,sha,csv_text,write
import overnight_report as overview


def as_csv(stem):
    with (REPORT/(stem+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))


def choose(ba,bf):
    # Prefer a working control trajectory over the largest displacement on Transport.
    # Keep the measurement used in the displacement column available for inspection.
    for row in as_csv('best'):
        key=row['setting']
        group=ba[key]
        def find(name):
            return next(r for r in group if r['bsg']==name)
        peak=find(row['bsg'])
        if row['endpoint_bsg']:
            yield 'BuildArena',key,'stops_at_goal',find(row['endpoint_bsg'])
        yield 'BuildArena',key,'measured_peak',peak
    for row in as_csv('confirmations'):
        if row['group'] not in ('n9/stop1','n9/stop2','n9/stop3','n9/towers1','n9/span2','n9/towers3',
                                 'n9/star','n9/radial','n9/micro','n9/spacer','n9/besth','n9/bestm'):
            continue
        parent='outputs/fast/'+row['source']+'/receipt.json'
        original=next(r for r in ba[row['setting']] if r['receipt']==parent)
        if original['score'] is not None:
            yield 'BuildArena',row['setting'],'repeat_source_'+row['group'][3:],original
    for key,group in ba.items():
        if key.startswith('support_'):
            full=[r for r in group if r['group'].startswith('n9/') and r['score'] is not None
                  and r['minimum_height'] is not None and r['minimum_height']>=4]
            if full:
                yield 'BuildArena',key,'held_throughout',overview.best(full)
    ring={q['source']:q for q in as_csv('rings')}
    for row in as_csv('field_best'):
        key=row['setting']
        pool=[r for r in bf[key] if not r.get('confirmation') and r['score'] is not None]
        low=row['lower_is_better']=='True'
        wins=[r for r in pool if r['win']]
        if wins:
            good=[r for r in wins if r['receipt'] not in ring or ring[r['receipt']]['within_5m']=='True']
            role='native_win' if good else 'native_win_review_path'
            trial=overview.best(good or wins,lower=low)
        elif row['trigger']=='score only':
            role='score_only'
            trial=overview.best(pool,lower=low)
        else:
            role='unsolved_attempt'
            trial=overview.best(pool,lower=low)
        if trial:
            yield 'BesiegeField',key.split('/')[-1],role,trial


def package():
    ba,bf=overview.study_rows()
    verified={q['receipt']:q for q in as_csv('recheck')}
    retests={q['blueprint']:q for q in as_csv('confirmations')}
    files={}
    rows=[]
    existing=set()
    for bench,key,role,r in choose(ba,bf):
        name=r['receipt']
        if name in existing:
            continue
        existing.add(name)
        if verified[name]['blueprint']!=r['sha256'] or verified[name]['verified']!='True':
            raise ValueError('Unverified selection '+name)
        item=read(ROOT/name)
        job=item['job']
        bp=ROOT/r['bsg']
        if sha(bp)!=r['sha256'] or item['status']!='scored':
            raise ValueError('Altered selection')
        folder='/'.join((bench,key,role))
        keypath=folder+'/'+bp.name
        files[keypath]=bp.read_bytes()
        if bench=='BuildArena':
            if job['analysis']['hacked'] or not job['analysis']['pass']:
                raise ValueError('Ineligible input')
            env=job['scene_proof']['environment']
            files[folder+'/construction.json']=Path(job['machine_json']).read_bytes()
            files[folder+'/construction/'+Path(job['machine_bsg']).name]=Path(job['machine_bsg']).read_bytes()
            if 'control_path' in job:
                files[folder+'/control.json']=Path(job['control_path']).read_bytes()
        else:
            env=key+'.blv'
            files[folder+'/program.json']=json.dumps(job['program'],indent=2).encode()
        repeats=retests.get(r['bsg'],{})
        rows.append(dict(benchmark=bench,setting=key,role=role,environment=env,parts=r['parts'],
                         repeat_group=repeats.get('group'),repeats=repeats.get('attempts'),
                         eligible_repeats=repeats.get('eligible'),eligible_median=repeats.get('median'),
                         min_load_height=r.get('minimum_height'),
                         metric=r['metric'],score=r['score'],native_win=r.get('win'),
                         route_complete=r.get('route'),final_error=r.get('final_error'),
                         archive_geometry_match=r.get('overlap'),blueprint=keypath,sha256=r['sha256'],
                         raw_sha256=verified[name]['trace'],receipt=name))
    files['index.csv']=csv_text(rows).encode()
    files['README.md']=(
        '# Local Besiege 1.90-25333 experiments\n\n'
        'Use index.csv to choose a machine and locate the exact scored blueprint. Keep its filename and controls. '
        'The root blueprint in each design directory is the instrumented input. '
        'BuildArena construction/ contains the design before instrumentation. '
        'Raw measurements and protocol checks live alongside the receipts in the repository.\n\n'
        'Use Barren Expanse for BuildArena Lift and Transport. Use the exact named level in the Level Editor for '
        'Support and each BesiegeField machine. Use the repository observer and original timing and scoring for '
        'measurements. A manual launch does not reproduce the evaluation protocol.\n\n'
        'Measured peaks are individual trials. The repeat_source folders identify inputs to separate confirmation '
        'campaigns. Identical receipts are stored only once. Compare stopping error before choosing a Transport vehicle. '
        'For Support a reading of 1500 can precede later collapse. The held_throughout folder contains '
        'the sole eligible confirmation with the ballast at or above 4 m in every sample. It repeated '
        'the towers3 design. Use the repeat_group column to identify tested parents, including the two '
        'Lift record machines in measured_peak. No trial labeled unsolved_attempt is a win. '
        'A native_win_review_path indicates a trigger with insufficient evidence of a centered crossing at every ring. '
        'All experiments used familiar tasks and the search and Sol budgets differ.\n').encode()
    for name in ('confirmations.csv','field_confirmations.csv','flight_checks.csv','rings.csv','study_means.csv'):
        files['results/'+name]=(REPORT/name).read_bytes()
    files['SHA256SUMS.txt']=''.join(hashlib.sha256(b).hexdigest()+'  '+n+'\n' for n,b in sorted(files.items())).encode()
    path=REPORT/'machines.zip'
    tmp=path.with_suffix('.zip.pending')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for key,blob in sorted(files.items()):
            info=zipfile.ZipInfo(key,date_time=(2026,12,23,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,blob)
    with zipfile.ZipFile(tmp) as archive:
        if archive.testzip() is not None or any(archive.read(k)!=v for k,v in files.items()):
            raise ValueError('Packaged bytes differ')
    if len({(r['benchmark'],r['setting']) for r in rows})!=39:
        raise ValueError('Expected all 39 settings')
    tmp.replace(path)
    write(REPORT/'machines.csv',csv_text(rows))
    write(REPORT/'machines.sha256',sha(path)+'  machines.zip\n')
    print(path,len(rows),'designs',dict(Counter(q['role'] for q in rows)),sha(path))


if __name__=='__main__':
    package()
