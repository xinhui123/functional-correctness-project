"""Controls for crane reach, launch attitude and the rectangular gear filter.

An overlap-only diagnostic uses the upstream XML exporter and a separate
ledger. It must never become a benchmark measurement or a training label.
"""
from field_ground import (FAST, REFERENCE, SCOPE, RUN as PAIRS, Grounded, opened, load, write,
                          inventory, remap, filehash, snapshot, check, digest, Ledger, measure)
import argparse
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import nullcontext
import xml.etree.ElementTree as ET

from field_autonomy.common import contract
from field_autonomy.designs import crane, aircraft, cart
from field_generation import Frame

ROOT=FAST/'g1'
DELIVERY,FETCH,FLY,L0,L1=SCOPE
DESC='Physical contact experiment only. Upstream overlap rejection. Ineligible for score or training.'


def gear_sites(s):
    import besiegefield_core as c
    cc=c.upstream()[1]
    f=Frame(s['base_program'])
    n=len(f.rows)
    for i,b in enumerate(s['base_program']):
        if b['id'] in ('0','1','63'):
            for j in range(len(cc.BLOCKPROPERTY[b['id']]['bc_bp'])):
                f.add(38,i,j)
    poses=cc.get_3Dinfos_from_json(f.rows)
    return {(round(v['abs']['center'][0]),round(v['abs']['center'][2])):(r['parent'],r['bp_id'])
            for r,v in zip(f.rows[n:],poses[n:],strict=True) if v['abs']['orient']=='y+'}


def gear(s,changes):
    f=Frame(s['base_program'])
    sites=gear_sites(s)
    for x,z,k in changes:
        f.add(k,*sites[x,z])
    return f.rows


def excluded_reason(tree,s):
    import besiegefield_tasks as native
    check(s['id'] in (L0,L1),'Gear probe only')
    try:
        native.validate(tree,s)
    except ValueError as err:
        reason=str(err)
        check(reason.startswith('Original geometric validator: overlap error:') and
              'size error' not in reason,'Unexpected rejection '+reason)
        return reason
    raise ValueError('Unexpectedly valid probe')


def contact_export(tree,s,directory,token,*,ground=0):
    """Standard raw exporter for explicitly rejected placement diagnostics only."""
    import besiegefield_core as c
    import besiegefield_tasks as native
    folder=Path(directory)
    check((ROOT/'excluded').resolve() in folder.resolve().parents and not ground,'Quarantine required')
    reason=excluded_reason(tree,s)
    folder.mkdir(parents=True,exist_ok=True)
    write(folder/'EXCLUDED.json',dict(reason=reason,description=DESC,eligible=False))
    cc=c.upstream()[1]
    path=folder/(token+'.bsg')
    xml=ET.fromstring(cc.json_to_xml(deepcopy(tree),str(path),s))
    xml.set('name',token)
    blocks=xml.findall('./Blocks/Block')
    base=ET.fromstring(cc.json_to_xml(deepcopy(s['base_program']),str(folder/'board.bsg'),s))
    check(len(blocks)==len(tree),'Lost blocks')
    for kind in ('Position','Rotation'):
        check(xml.find('./Global/'+kind).attrib==base.find('./Global/'+kind).attrib,'Global shift')
    for old,new in zip(base.findall('./Blocks/Block'),blocks):
        check(ET.tostring(old.find('Transform'))==ET.tostring(new.find('Transform')),'Altered board')
    for i,b in enumerate(blocks):
        ET.SubElement(b.find('Data'),'String',key='bmt-lua_ref_key').text='bf_'+str(i)
    data=xml.find('Data')
    for k,v in [('lua_files','LuaRoot/main.lua'),('lua_modules_paths','LuaRoot/main.lua'),('lua_data',native.control_lua(token,s))]:
        ET.SubElement(data,'StringArray',key=k).text=v
    ET.SubElement(data,'Boolean',key='lua').text='True'
    ET.ElementTree(xml).write(path,encoding='utf-8',xml_declaration=True)
    return dict(id=token,machine_name=token,prepared_bsg=str(path),prepared_sha256=filehash(path),
                parts=len(tree),guid_order=','.join(b.attrib['guid'] for b in blocks),
                program=tree,status='ready',eligible=False,validation_error=reason)


def contact_cases(cat):
    for name,paths in [
        (L0,[[(-2,0),(0,0)],[(0,-2),(0,0)],[(-2,0),(0,-1)],[(0,-2),(-1,0)]]),
        (L1,[[(-3,-1),(-1,-1),(-1,1),(1,1)],[(-1,-3),(-1,-1),(1,-1),(1,1)],
             [(-3,-1),(-3,1),(-1,1),(1,1)],[(-1,-3),(1,-3),(1,-1),(1,1)]])]:
        for path in paths:
            yield name,'contact',path,gear(cat[name],[(x,z,38) for x,z in path])


def controls(cat):
    from field_autonomy.designs import gear_menu
    from machine_estimator import car_features
    import besiegefield_tasks as native
    previous=load(REFERENCE/'trials/A-4-00-c0/receipt.json')['geometry']
    for p,tree,err in gear_menu(cat[L0]):
        try:
            native.validate(tree,cat[L0])
        except ValueError:
            continue
        if car_features(tree)[0]!=previous:
            yield L0,'remaining legal pair',p,tree
    # Vary mixed-size support paths on the allowed tabletop without touching the board.
    for path in [[(-3,-1,38),(-1,-1,38),(-1,1,38),(3,-2,51)],
                 [(-1,-3,38),(-1,-1,38),(1,-1,38),(-2,3,51)],
                 [(-3,-1,38),(-1,-1,38),(1,-1,38),(-2,3,51)],
                 [(-1,-3,38),(-1,-1,38),(-1,1,38),(3,-2,51)]]:
        yield L1,'mixed cogs',path,gear(cat[L1],path)
    for reach,h,depth,twin,mass in [(10,4,4,0,15),(11,4,4,0,15),(12,4,4,0,15),
                                    (11,3,4,0,15),(11,4,4,1,15),(11,4,4,0,35),
                                    (11,4,5,0,15),(11,4,3,0,15)]:
        p=[reach,h-1,3,3,depth,2,mass,twin,0]
        yield FETCH,'reach, mast, payout and traction',p,crane(*p)
    for side in [0,2,1]:
        p=[2,2,0,1,1,side,0,1,0]
        yield FLY,'symmetric lift and wing direction',p,aircraft(*p)
    for diff in (0,-1,-2):
        p=[3,2,8,diff,0,0,16,15,1]
        yield DELIVERY,'left-right wheel count',p,cart(*p)


def retired(run):
    if not (run/'ledger.sqlite').is_file():
        return set()
    db=Ledger(run,True)
    try:
        check(db.read('complete') is not None,'Previous phase incomplete '+str(run))
        return {v['setting'] for v in db.all('out/').values() if v.get('win') and not v.get('missing')}
    finally:
        db.db.close()


def pins():
    return digest([contract(),inventory()['bindings'],filehash(__file__),
                   filehash(Path(__file__).with_name('field_ground.py'))])


def prepare():
    import besiegefield_tasks as native
    import besiegefield_windows_tasks as w
    from machine_estimator import car_features
    with remap(inventory()['bindings']):
        cat=w.catalog()
        rows=[]
        for excluded in (True,False):
            proposals=contact_cases(cat) if excluded else controls(cat)
            (ROOT/'excluded').mkdir(parents=True,exist_ok=True)
            with TemporaryDirectory(dir=ROOT/'excluded') as tmp:
                for i,(name,kind,p,tree) in enumerate(proposals):
                    fn=contact_export if excluded else native.compile_candidate
                    try:
                        job=fn(tree,cat[name],Path(tmp)/str(i),f'ms{i:012x}')
                    except ValueError as exc:
                        if excluded or name==L0:
                            raise
                        print('Removed invalid proposal',name,kind,p,str(exc)[:100],flush=True)
                        continue
                    rows.append(dict(name=name,params=p,kind=kind,eligible=not excluded,
                               exclusion=job.get('validation_error'),tree=tree,geometry=car_features(tree)[0]))
        check(len(set(r['geometry'] for r in rows))==len(rows),'Duplicate probe')
        check(sum(r['eligible'] and r['name']==L0 for r in rows)==10,'L0 coverage')
        check({r['name'] for r in rows if r['eligible']}==set(SCOPE),'Empty eligible group')
        snapshot(ROOT/'offline.json',dict(source=pins(),rows=rows))
        print('Verified',len(rows),'probes, including',sum(not r['eligible'] for r in rows),'excluded contacts')


def run():
    import besiegefield_tasks as native
    plan=load(ROOT/'offline.json')
    check(plan['source']==pins(),'Sealed sources changed')
    won=retired(PAIRS)
    for mode in ('excluded','controls'):
        quarantine=mode=='excluded'
        parent=ROOT/mode
        snapshot(parent/'manifest.json',dict(plan=digest(plan),eligible=not quarantine,retired=sorted(won)))
        ledger=Ledger(parent)
        try:
            if ledger.read('complete'):
                continue
            with opened(parent) as e:
                skip=won.copy()
                for i,r in enumerate(plan['rows']):
                    name=r['name']
                    if name in skip or r['eligible']==quarantine:
                        continue
                    if (ROOT/'STOP').exists() or (FAST/'STOP').exists():
                        raise InterruptedError('STOP requested')
                    print(mode,name,r['kind'],r['params'],flush=True)
                    with patch.object(native,'compile_candidate',contact_export) if quarantine else nullcontext():
                        row=measure(ledger,Grounded(e),name,mode,f'probe-{i:02d}',r)
                    check(not row.get('missing'),'Lost measurement')
                    if row['win']:
                        skip.add(name)
            ledger.put('complete',dict(count=len(ledger.all('out/'))))
        finally:
            write(parent/'results.json',dict(eligible=not quarantine,observations=ledger.all('out/')))
            ledger.db.close()


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['offline','run'])
    (prepare if cli.parse_args().mode=='offline' else run)()
