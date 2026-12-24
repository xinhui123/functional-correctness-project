"""Publish a local copy of selected machines and their provenance after audit."""
import csv
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from recursive_trials import ROOT, LAB, DOC, read, sha, csv_text

DEST=DOC/'finalists'
ARCHIVE=DOC/'finalists.zip'


def save(folder,name,content):
    p=folder/name
    if p.exists() and p.read_bytes()!=content:
        raise ValueError('Preserving an existing file at '+str(p))
    if not p.exists():
        with p.open('xb') as f:
            f.write(content)
    return p


def bundle():
    audit=read(DOC/'audit.json')
    if audit['files']['machines.csv']!=sha(DOC/'machines.csv') or audit['release']!=sha(LAB/'release.json'):
        raise ValueError('Analysis or release changed')
    with (DOC/'machines.csv').open(encoding='utf-8-sig',newline='') as f:
        picks=[r for r in csv.DictReader(f) if r['policy']=='M2']
    with (DOC/'confirmations.csv').open(encoding='utf-8-sig',newline='') as f:
        flights=list(csv.DictReader(f))
    labels={'lift_hard':'lift-l3','lift_medium':'lift-l2'}
    names=[]
    paths=[]
    for pick in picks:
        key=pick['setting']
        if key.startswith('delivery/delivery_level'):
            label='delivery-l'+key.split('level')[-1]
        else:
            label=labels[key]
        if not re.fullmatch(r'(lift|delivery)-l[2348]',label):
            raise ValueError('Unexpected case')
        path=ROOT/pick['receipt']
        r=read(path)
        j=r['job']
        source=Path(j['prepared_bsg'])
        if r['status']!='scored' or sha(source)!=j['prepared_sha256'] or sha(source)!=pick['blueprint']:
            raise ValueError('Unverified input')
        target=DEST/label
        target.mkdir(parents=True,exist_ok=True)
        files=[]
        for k in ('machine_bsg','machine_json','prepared_bsg'):
            if k not in j:
                continue
            src=Path(j[k])
            files.append(save(target,src.name,src.read_bytes()))
        if label.startswith('delivery'):
            if not j['analysis']['native_scene_win']:
                raise ValueError('Missing native win')
            files.append(save(target,'program.json',(json.dumps(j['program'],indent=2)+'\n').encode()))
        else:
            confirmations=[f for f in flights if f['setting']==key]
            if len(confirmations)!=6 or confirmations[0]['receipt']!=pick['receipt'] or not j['analysis']['pass'] or j['analysis']['hacked']:
                raise ValueError('Confirmation mismatch')
            files.append(save(target,'confirmation.csv',csv_text(confirmations).encode()))
        data=dict(setting=key,score=float(pick['raw']),parts=int(pick['parts']),audit_release=audit['release'],
                  block=int(pick['block']),slot=pick['slot'],rank_M0=int(pick['rank_M0']),rank_M2=int(pick['rank_M2']),
                  original_receipt=pick['receipt'],evaluated_file=source.name,
                  files={f.name:sha(f) for f in files})
        files.append(save(target,'evidence.json',(json.dumps(data,indent=2)+'\n').encode()))
        names.append(f"| {label} | [{source.name}]({label}/{source.name}) | {data['parts']} | {data['score']:,.2f} m |")
        paths.extend(files)
    msg=[
        '# Shared top-two selections','',
        'These are the best eligible machines per setting from the first two choices of both the unedited updater and the two-edit research copy. Settings without a successful pick are omitted. All measurements used Windows Besiege 1.90-25333.','',
        '| Setting | Evaluated machine | Blocks | Original score |','|---|---|---:|---:|',*names,'',
        'Each Lift folder includes the original construction JSON, ordinary BSG, and instrumented BSG ending in _sim.bsg. The latter was tested in Barren Expanse for 30 seconds using the benchmark observer, water strength 4 and tracking seed 20261222. The confirmation file records five additional launches. The original measurement is excluded from their median. The game slider can change the benchmark strength if edited manually.','',
        'Delivery folders contain the machine with embedded controls and its program. Scores are payload endpoint displacement on the named released level. Only a game-confirmed win can appear here. These are single observations.','',
        'Use the existing project runner for instrumented files, which contain Lua and identifiers used by the scorer. To avoid reusing measurement identifiers, start fresh trials from copies. Reading a BSG alone does not reproduce these metrics. The evidence files include checksums and original receipt paths relative to the research checkout.','']
    paths.append(save(DEST,'README.md','\n'.join(msg).encode()))
    temp=ARCHIVE.with_suffix('.zip.pending')
    with ZipFile(temp,'w',compression=ZIP_DEFLATED) as z:
        for path in sorted(paths):
            z.writestr(ZipInfo(path.relative_to(DEST).as_posix()),path.read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(temp) as z:
        if z.testzip() or any(z.read(p.relative_to(DEST).as_posix())!=p.read_bytes() for p in paths):
            raise ValueError('Bundle validation failed')
    temp.replace(ARCHIVE)
    print(len(picks),'machines',len(paths),'files',sha(ARCHIVE))


if __name__=='__main__':
    bundle()
