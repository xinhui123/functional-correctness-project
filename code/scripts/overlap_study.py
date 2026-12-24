"""Check measured structural matches separately from performance and label exposure."""
from collections import Counter,defaultdict
from datetime import datetime

from package_study import as_csv
from search_results import FAST, ROOT, REPORT, BFSOL, read, csv_text, write
from budget_sensitivity import SKIP
from machine_estimator import geometry,car_features


def references():
    control=defaultdict(list)
    older=defaultdict(list)
    for r in read(FAST/'fit1'/'observations.json'):
        older[r['geometry']].append('fit1/'+r['source'])
    for name in ('r1','flight','sky1','sky17','cars'):
        for r in read(FAST/name/'plan.json')['entries']:
            if r.get('geometry'):
                older[r['geometry']].append(name+'/'+r['slot'])
    for path in sorted((FAST/'all1').glob('*/receipt.json')):
        older[geometry(read(path)['job']['machine_bsg'])[0]].append('all1/'+path.parent.name)
    for name in ('chiral','xbrace'):
        older[geometry(FAST/name/'source.bsg')[0]].append(name+'/source.bsg')
    for header in sorted((FAST/'n8').glob('*/plan.json')):
        for r in read(header)['entries']:
            if r.get('geometry'):
                control[r['geometry']].append('n8/'+header.parent.name+'/'+r['slot'])
    for job in read(BFSOL)['jobs']:
        for rev in job['revisions']:
            if not rev.get('analysis'):
                continue
            key=car_features(rev['program'])[0]
            control[key].append(job['task']+'/'+str(rev['id']))
    if sum(map(len,control.values()))!=43+410:
        raise ValueError('Missing controls')
    return older,control


def discovery():
    plans={}
    for row in as_csv('trials'):
        label=row['group']
        if row['status']!='scored' or label in SKIP or label.split('/')[0] in ('phase0','n8','n9'):
            continue
        if label not in plans:
            plans[label]={q['slot']:q for q in read(FAST/label/'plan.json')['entries'] if 'skip' not in q}
        entry=plans[label][row['slot']]
        if entry['prepared_sha256']!=row['blueprint_sha256']:
            raise ValueError('Unexpected blueprint')
        key=row['setting']
        bench='BuildArena'
        if key.startswith('movement_'):
            key='car/car_level'+key.rsplit('_',1)[1]
            bench='BesiegeField'
        yield bench,key,row['receipt'],row['started'],entry['geometry']
    for row in as_csv('field'):
        if row['status']!='scored' or row['series'].startswith('confirm'):
            continue
        item=read(ROOT/row['receipt'])
        if car_features(item['job']['program'])[0]!=row['geometry']:
            raise ValueError('Field geometry')
        yield 'BesiegeField',row['task'],row['receipt'],item['started_at'],row['geometry']


def sensitivity(rows):
    """Remove exact references and later repetitions in chronological order."""
    trials={q['receipt']:q for q in as_csv('trials')+as_csv('field')}
    arena={r['setting']:r for r in as_csv('best')}
    field={r['setting']:r for r in as_csv('field_best')}
    out=[]
    for bench,table in [('BuildArena',arena),('BesiegeField',field)]:
        for key,original in table.items():
            subset=[r for r in rows if r['setting']==key and r['benchmark']==bench]
            clean=[r for r in subset if not any(r[col] for col in
                       ('archive','sol','first_in_setting','first_elsewhere'))]
            clean_inputs=[trials[q['receipt']] for q in clean]
            low=original.get('lower_is_better')=='True'
            def score(q):
                return q['eligible'] if bench=='BuildArena' else q.get('raw',q.get('score'))
            values=[(float(score(q)),q['receipt']) for q in clean_inputs if score(q)]
            best=(min if low else max)(values,key=lambda t:t[0],default=(None,None))
            triggered=bench=='BesiegeField' and original['trigger']!='score only'
            hits=sum(q.get('win')=='True' for q in clean_inputs)
            out.append(dict(benchmark=bench,setting=key,original_n=len(subset),new_first_n=len(clean),
                original_best=original.get('best',original.get('peak')),first_best=best[0],first_receipt=best[1],
                original_wins=original.get('wins') if triggered else None,
                first_wins=hits if triggered else None))
    if len(out)!=39 or sum(q['original_n'] for q in out)!=len(rows):
        raise ValueError('Duplicate key')
    print('First uses excluding reference matches',sum(q['new_first_n'] for q in out),
          'Field settings won',sum((q['first_wins'] or 0)>0 for q in out))
    write(REPORT/'first_use.csv',csv_text(out))


def report():
    old,control=references()
    package={r['receipt']:r['role'] for r in as_csv('machines')}
    seen=defaultdict(dict)
    rows=[]
    for bench,key,receipt,start,geom in sorted(discovery(),key=lambda t:datetime.fromisoformat(t[3])):
        by_task=seen[bench,geom]
        repeat=by_task.get(key)
        other=next((v for k,v in by_task.items() if k!=key),None)
        rows.append(dict(benchmark=bench,setting=key,receipt=receipt,start=start,geometry=geom,
                         archive='|'.join(old.get(geom,[])),sol='|'.join(control.get(geom,[])),
                         first_in_setting=repeat,first_elsewhere=other,archive_role=package.get(receipt)))
        by_task.setdefault(key,receipt)
    if len({r['receipt'] for r in rows})!=1074:
        raise ValueError('Discovery ledger')
    for bench in ('BuildArena','BesiegeField'):
        data=[r for r in rows if r['benchmark']==bench]
        print(bench,len(data),'unique',len({r['geometry'] for r in data}),'by task',
              len({(r['setting'],r['geometry']) for r in data}))
        for k in ('archive','sol','first_in_setting','first_elsewhere'):
            a=[r for r in data if r[k]]
            print(k,len(a),dict(Counter(r['setting'] for r in a)),
                  'packaged',dict(Counter(r['archive_role'] for r in a if r['archive_role'])))
    write(REPORT/'overlap.csv',csv_text(rows))
    sensitivity(rows)


if __name__=='__main__':
    report()
