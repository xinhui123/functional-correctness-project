"""Create evidence packages outside the frozen search. Replay choices using only model inputs."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import os
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN=ROOT/'outputs/fast/fa2'
ARCHIVE=HERE/'choices.zip'
MACHINES=HERE/'machines.zip'
sys.path.insert(0,str(ROOT/'code/scripts'))
from field_autonomy.common import SCOPED, check, load, digest, encode, filehash
from field_autonomy.learn import decisions


def add(archive,name,body):
    item=ZipInfo(name)
    item.compress_type=ZIP_DEFLATED
    archive.writestr(item,body)


def batch(ledger):
    from field_autonomy.controller import visible, histories
    pools=histories(RUN,load(RUN/'inventory.json'))
    inputs=[]
    models={}
    for name,expected in ledger.all('choose/').items():
        key=name.split('/')[1]
        wave,level,ordinal=key.split('-')
        group=pools[SCOPED[int(level)]][int(ordinal)]
        checkpoint=wave if wave in ('E1','E2','audit') else key
        if checkpoint not in models:
            models[checkpoint]=ledger.read('checkpoint/'+checkpoint)
        parent=visible(group['parent'])
        parent['trace']=ledger.read('out/'+key+'-p')['trace']
        options=[visible(child) for child in group['pool']]
        check(digest(options)==expected['query'],'Options fingerprint '+key)
        check(all(k in expected for k in ('parent','query')),'Missing decision hash')
        target={k:v for k,v in expected.items() if k not in ('parent','query')}
        inputs.append(dict(key=key,model=checkpoint,parent=parent,options=options,hash=digest(target)))
    return dict(schema=1,models=models,inputs=inputs)


def replay(info):
    check(info['schema']==1 and info['inputs'],'Unexpected schema or empty data')
    seen=set()
    for item in info['inputs']:
        key=item['key']
        wave,level,ordinal=key.split('-')
        check(key not in seen and 0<=int(level)<len(SCOPED),'Out of scope or duplicate '+key)
        seen.add(key)
        parent=item['parent']
        check(set(parent)=={'action','x','prior','geometry','trace'},'Unexpected parent field')
        result=decisions(info['models'][item['model']],parent,item['options'],key,wave,int(ordinal))
        check(digest(result)==item['hash'],'Decision mismatch '+key)
    print('Verified',len(seen),'rankings and schedules from features and checkpoints.')


def machines(ledger):
    with (HERE/'coverage.csv').open(encoding='utf-8-sig',newline='') as f:
        coverage=list(csv.DictReader(f))
    with (HERE/'measurements.csv').open(encoding='utf-8-sig',newline='') as f:
        measured={row['machine']:row for row in csv.DictReader(f)}
    legitimate=[r for r in ledger.all('out/').values() if not r.get('missing')]
    check(len(measured)==len(legitimate) and {r['blueprint'] for r in legitimate}==
          {r['blueprint'] for r in measured.values()},'Rerun the evidence reporter')
    details=[]
    with ZipFile(MACHINES,'w') as z:
        for setting in coverage:
            cases={}
            for column,tag in [('candidate','win' if int(setting['native_wins']) else 'progress'),
                               ('peak_machine','score')]:
                if setting[column]:
                    cases.setdefault(setting[column],[]).append(tag)
            for path,tags in cases.items():
                row=measured[path]
                src=(ROOT/path).resolve()
                check((src.is_relative_to(RUN) or src.is_relative_to(RUN.parent/'fa1')) and src.suffix=='.bsg','Unexpected artifact location')
                check(row['setting']==setting['setting'] and filehash(src)==row['blueprint'],'Blueprint mismatch')
                name=setting['title'].replace(' ','_')+'/'+'-'.join(tags)+'/'+src.name
                add(z,name,src.read_bytes())
                details.append(dict(file=name,setting=row['setting'],trial=row['key'],wave=row['wave'],
                              win=bool(int(row['native_win'])),score=float(row['score']),
                              diagnostic_progress=float(row['progress']),sha256=row['blueprint'],
                              diagnostics=json.loads(row['diagnostics'])))
        add(z,'index.json',json.dumps(details,indent=2)+'\n')
        add(z,'README.txt','Recorded BesiegeField machines. Each file retains the original automatic inputs.\n'
            'Use the supplied level and monitor. The local bindings use U for flight and H to unwind. See index.json for trial IDs and hashes.\n'
            'Only win=true means that a level was solved. Score is the raw level metric.\n'
            'Progress is a diagnostic used to train the controller. Spawn height or off-course travel can inflate a score.\n')
    with ZipFile(MACHINES) as z:
        check(z.testzip() is None,'Damaged machine archive')
    print('Packaged',len(details),'unique machines,',sum(d['win'] for d in details),'winners.')


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['build','verify','check-live'])
    args=parser.parse_args()
    if args.command=='verify':
        with ZipFile(ARCHIVE) as z:
            replay(json.loads(z.read('inputs.json')))
        return
    from field_autonomy.controller import Ledger
    ledger=Ledger(RUN,True)
    try:
        import sqlite3
        copy=sqlite3.connect(':memory:')
        ledger.db.backup(copy,pages=64)
        ledger.db.close()
        ledger.db=copy
        complete=ledger.read('complete')
        info=batch(ledger)
        if args.command=='build':
            check(complete is not None,'Campaign incomplete')
            machines(ledger)
    finally:
        ledger.db.close()
    replay(info)
    if args.command=='build':
        with ZipFile(ARCHIVE,'w') as z:
            add(z,'inputs.json',encode(info)+'\n')
            add(z,'README.txt','Frozen BesiegeField decision inputs. Each parent includes its trace.\n'
                'Children have no outcome, trace or score fields. Model checkpoints include training statistics.\n'
                'Run decision_bundle.py verify from this checkout. This does not launch Besiege.\n')


if __name__=='__main__':
    main()
