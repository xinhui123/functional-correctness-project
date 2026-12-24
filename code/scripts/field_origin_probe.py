"""Unscored L0 coordinate sensitivity, after the main study. No changes to levels or physics."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import argparse
import xml.etree.ElementTree as ET
from field_ground import (FAST, Ledger, measure, opened, load, write, snapshot, filehash, check,
                          inventory, remap, physical)
from field_probes import L0, retired, excluded_reason
from field_input_adapter import verify_adapter
from run_field_free import Free, PAIR, PROBE, SEARCH, contract

RUN=FAST/'free3'/'excluded'
SOURCES={'legal':PAIR/'trials/check-1-0', 'meshed':PROBE/'excluded/trials/probe-00',
         'mirror':PROBE/'excluded/trials/probe-01'}


def case(key):
    src=SOURCES[key]
    receipt=load(src/'receipt.json')
    check(receipt['task']==L0 and receipt['status']=='scored','Invalid reference')
    job=receipt['job']
    check(filehash(job['prepared_bsg'])==job['prepared_sha256'] and not receipt['result']['win'],'Bad source')
    place=load(src/'placement.json')
    check(place['grounded'] and place['physical']==physical(job),'Placement mismatch')
    return dict(tree=job['program'],geometry=receipt['geometry'],source_key=key,source_file=job['prepared_bsg'],
                source_fingerprint=place['physical'],source_sha256=job['prepared_sha256'])


def export(item):
    def isolated(tree,setting,directory,token,*,ground=0.):
        import besiegefield_tasks as native
        import besiegefield_core as core
        path=Path(directory)
        check(RUN.resolve() in path.resolve().parents and ground==0. and setting['id']==L0,'Quarantine')
        check(tree==item['tree'] and tree[:len(setting['base_program'])]==setting['base_program'],'Wrong reference')
        reason='Translated original board, unscored'
        if item['source_key']=='legal':
            native.validate(tree,setting)
        else:
            reason+=' and '+excluded_reason(tree,setting)
        path.mkdir(parents=True,exist_ok=True)
        xml=ET.parse(item['source_file'])
        root=xml.getroot()
        old=root.get('name')
        root.set('name',token)
        lua=root.find(".//StringArray[@key='lua_data']")
        check(lua.text==native.control_lua(old,setting),'Changed timing')
        lua.text=native.control_lua(token,setting)
        blocks=root.findall('./Blocks/Block')
        cc=core.upstream()[1]
        for b in blocks:
            b.set('guid',str(cc.generate_guid()))
        before=path/'verify.xml'
        xml.write(before,encoding='utf-8',xml_declaration=True)
        check(physical(dict(id=token,prepared_bsg=before))==item['source_fingerprint'],'Changed machine')
        pos=root.find('./Global/Position')
        for k in ('x','z'):
            check(float(pos.get(k))==-.75,'Unanticipated board coordinates')
            pos.set(k,'0.0')
        dst=path/(token+'.bsg')
        xml.write(dst,encoding='utf-8',xml_declaration=True)
        write(path/'EXCLUDED.json',dict(eligible=False,reason=reason,original=item['source_sha256']))
        return dict(id=token,machine_name=token,prepared_bsg=str(dst),prepared_sha256=filehash(dst),
                    parts=len(tree),guid_order=','.join(b.get('guid') for b in blocks),
                    program=tree,status='ready',eligible=False,diagnostic_xz_shift=[.75,.75])
    return isolated


def offline():
    import besiegefield_windows_tasks as w
    RUN.mkdir(parents=True,exist_ok=True)
    plan=dict(items=[case(k) for k in SOURCES],scope=L0,eligible=False,script=filehash(__file__),policy=contract())
    with remap(inventory()['bindings']),TemporaryDirectory(dir=RUN) as d:
        setting=w.catalog()[L0]
        for i,item in enumerate(plan['items']):
            job=export(item)(item['tree'],setting,Path(d)/str(i),f'ms{i:012x}')
            verify_adapter(job,setting)
    snapshot(RUN/'offline.json',plan)
    print('Verified three matched L0 controls for horizontal alignment, unscored',flush=True)
    return plan


def run():
    import besiegefield_tasks as native
    plan=offline()
    for root in (PAIR,PROBE/'controls',SEARCH):
        check((root/'ledger.sqlite').exists(),'Previous stage missing')
        if L0 in retired(root):
            print('L0 retired, skipping diagnostics')
            return
    db=Ledger(RUN)
    try:
        if db.read('complete'):
            return
        db.stop()
        with opened(RUN) as engine:
            for item in plan['items']:
                with patch.object(native,'compile_candidate',export(item)):
                    obs=measure(db,Free(engine),L0,'excluded_xz','origin-'+item['source_key'],item)
                check(not obs.get('missing') and max(map(abs,obs['pose']['start_xz']))<.10,'Translation unconfirmed')
                if obs['win']:
                    break
        db.put('complete',dict(eligible=False,count=len(db.all('out/'))))
    finally:
        write(RUN/'results.json',dict(eligible=False,observations=db.all('out/')))
        db.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['offline','run'])
    (offline if parser.parse_args().mode=='offline' else run)()
