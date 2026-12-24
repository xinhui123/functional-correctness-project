"""Calculate proposed future scope and copy byte-exact eligible winners after deep verification."""
from field_autonomy.common import check, filehash, load, write, ROOT
from field_ground import SCOPE
from field_surface_report import DEST, RUNS, DIAGNOSTICS, check_receipt
from field_input_adapter import mapped
from run_field_free import PAIR, Ledger
from pathlib import Path
from tempfile import TemporaryDirectory
from field_autofit_probe import generated


def verify():
    import besiegefield_windows_tasks as w
    import besiegefield_tasks as native
    cat=mapped(w.catalog(),load(PAIR/'offline.json')['plan']['bindings'])
    out=DEST/'verified'
    out.mkdir(parents=True,exist_ok=True)
    wins=[]
    for phase,root in RUNS.items():
        if phase in DIAGNOSTICS or not (root/'ledger.sqlite').exists():
            continue
        db=Ledger(root,True)
        try:
            for full,event in db.all('out/').items():
                if not event.get('win') or event.get('missing'):
                    continue
                key=full[4:]
                s=cat[event['setting']]
                check(s['id'] in SCOPE,'Out of scope')
                rec,fb=check_receipt(root,key,event,db.read('start/'+key),s,True)
                j=rec['job']
                native.validate(j['program'],s)
                from xml.etree import ElementTree as ET
                tree=ET.parse(j['prepared_bsg'])
                with TemporaryDirectory() as d:
                    original=generated(j['program'],s,Path(d))
                match=all(tree.find('./Global/'+tag).attrib==original.find('./Global/'+tag).attrib
                          for tag in ('Position','Rotation'))
                body=all(old.get('id')==new.get('id') and
                         ET.tostring(old.find('Transform'))==ET.tostring(new.find('Transform'))
                         for old,new in zip(tree.findall('./Blocks/Block'),original.findall('./Blocks/Block'),strict=True))
                check(body,'Local block mismatch')
                folder=Path(j['capture_dir'])
                ev=next(e for e in native.jsonl(folder/'events.jsonl') if e['event']=='native_level_won')
                source=Path(j['prepared_bsg'])
                base=out/s['id'].split('/')[1]
                base.mkdir(exist_ok=True)
                target=base/source.name
                if not target.exists():
                    target.write_bytes(source.read_bytes())
                check(filehash(target)==j['prepared_sha256'],'Copy changed')
                row=dict(setting=s['id'],phase=phase,key=key,native_tick=ev['tick'],
                         game=rec['scene']['game_version'],score=event['score'],parts=j['parts'],
                         grounded=event['grounded'],free_build=event['free_build'],
                         position_matches_exporter=match,local_transforms_match=body,
                         source=source.relative_to(ROOT).as_posix(),blueprint_sha256=j['prepared_sha256'],
                         telemetry_sha256=event['raw'],receipt=(root/'trials'/key/'receipt.json').relative_to(ROOT).as_posix(),
                         capture=folder.relative_to(ROOT).as_posix())
                write(base/'proof.json',row)
                write(base/'program.json',j['program'])
                wins.append(row)
                print(s['id'],phase,key,'tick',ev['tick'],'original placement',match)
        finally:
            db.db.close()
    write(out/'index.json',wins)
    remaining=[q for q in SCOPE if q not in {r['setting'] for r in wins}]
    write(DEST/'remaining.json',dict(benchmark='BesiegeField',as_of='2026-12-24',settings=remaining))
    return remaining


if __name__=='__main__':
    print('Open levels',verify())
