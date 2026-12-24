"""Independent repeats for the strongest shared Lift selections. No search credit."""
import argparse
from contextlib import redirect_stdout
from pathlib import Path
from statistics import median
from unittest.mock import patch

from recursive_trials import LAB,FAST,DOC,ROOT,read,write,sha,stop,m,csv_text,run_lift,record
import recursive_experiment as exp
from recursive_results import rescore, checked
import repeat_search
from flight_evidence import measurements

COUNT=5
LEVELS=('hard','medium')
REPS=LAB/'n9'
PLAN=REPS/'finalists.json'


def finalists():
    m.native.bootstrap_core()
    candidates={k:[] for k in LEVELS}
    choices=read(exp.decision_path('lift'))['blocks']
    for block in range(4,12):
        query=exp.roster('lift',block)
        exp.verify_commit('lift',block,query)
        pool=rescore('lift',block,True)
        orders=choices[str(block)]['orders'][str(exp.SEEDS[0])]
        for rank,index in enumerate(orders['M2'][:2],1):
            row=pool[index]
            if row['ok'] and index in orders['M0'][:2]:
                candidates[row['level']].append(dict(rank=rank,level=row['level'],block=block,slot=row['slot'],
                        receipt=row['receipt'],measurement=row['measured_sha'],blueprint=row['blueprint'],
                        height=row['raw'],geometry=row['geometry'],parts=row['parts'],params=row['params']))
    return {k:max(v,key=lambda r:r['height']) for k,v in candidates.items()}


def prepare():
    targets=finalists()
    REPS.mkdir(parents=True,exist_ok=True)
    exp.locked(PLAN,dict(selected=targets,count=COUNT,release=sha(LAB/'release.json'),
                         created=read(PLAN)['created'] if PLAN.exists() else m.native.now()))
    with patch.object(repeat_search,'BASE',LAB):
        for k,item in targets.items():
            src=(ROOT/item['receipt']).parent.relative_to(LAB).as_posix()
            repeat_search.prepare(k,src,COUNT)
            print(k,item['height'],item['parts'],item['params'],flush=True)


def verify():
    data=read(PLAN)
    checked(data['release']==sha(LAB/'release.json') and data['count']==COUNT,'Mismatched confirmation')
    for k,v in data['selected'].items():
        parent=ROOT/v['receipt']
        checked(sha(parent)==v['measurement'],'Discovery changed')
        original=read(parent)
        j=original['job']
        checked(sha(j['prepared_bsg'])==v['blueprint'],'Discovery changed')
        group=REPS/k
        doc=m.verified(group)
        checked(len(doc['entries'])==COUNT,'Wrong repeat count')
        for index,e in enumerate(doc['entries']):
            checked(e['slot']=='rep'+str(index) and e['geometry']==v['geometry'],'Unrecognized repeat')
            rec=read(group/e['slot']/'receipt.json')
            job=rec['job']
            checked(rec['tracking_seed']==original['tracking_seed'] and job['tracked_ids']==j['tracked_ids'],
                    'Tracker changed')
            checked(job['level']==k and job['category']=='lift','Task changed')
            for f in ('machine_bsg','prepared_bsg','machine_json'):
                restored=Path(job[f]).read_bytes().replace(job['id'].encode(),j['id'].encode())
                checked(restored==Path(j[f]).read_bytes(),'Repeat changed beyond telemetry ID')
    return data['selected']


def run():
    verify()
    with m.native.console.exclusive_runner(FAST),m.keep_desktop_awake(),m.scenes.automatic(True),\
         (REPS/'engine.txt').open('a',encoding='utf8') as f:
        for i in range(COUNT):
            for k in LEVELS:
                group=REPS/k
                stop(group)
                slot=f'rep{i}'
                name=group/slot/'receipt.json'
                if read(name)['status']=='scored':
                    continue
                checked(read(name)['status']=='prepared','Review unfinished repeat')
                row=dict(receipt=name.relative_to(ROOT).as_posix(),slot=slot)
                record(f'Starting confirmation {k} {slot}')
                with redirect_stdout(f):
                    run_lift(group,row)
                f.flush()
                checked(read(name)['status']=='scored','Unscored repeat')
                record(f'Recorded confirmation {k} {slot}')


def report():
    m.native.bootstrap_core()
    data=verify()
    checked(finalists()==data,'Choice changed')
    rows=[]
    for k,item in data.items():
        paths=[ROOT/item['receipt']]+[REPS/k/f'rep{i}'/'receipt.json' for i in range(COUNT)]
        for i,path in enumerate(paths):
            rec=read(path)
            j=rec['job']
            row=dict(receipt=path.relative_to(ROOT).as_posix(),blueprint=j['prepared_sha256'],family='lift',level=k)
            checked(exp.calibration_input(row,True)['trace']==j['raw_sha256'],'Trace mismatch')
            metrics=measurements(path)
            metrics['receipt']=row['receipt']
            rows.append(dict(discovery=i==0,trial=i,**metrics,when=rec['launched_at'],
                       finished=rec['scored_at'],flagged=bool(j['analysis'].get('hacked')),blueprint=row['blueprint']))
        v=[r for r in rows if r['setting']=='lift_'+k and not r['discovery']]
        heights=[r['max_height'] if r['eligible'] else 0. for r in v]
        print(k,sum(r['eligible'] for r in v),min(heights),median(heights),max(heights),
              'tracked',v[0]['tracked'],'max separation',max(r['max_separation'] for r in v))
    write(DOC/'confirmations.csv',csv_text(rows))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['plan','run','report'])
    {'plan':prepare,'run':run,'report':report}[cli.parse_args().action]()
