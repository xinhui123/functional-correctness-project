"""Translate benchmark actions into this game's actual control bindings."""
from contextlib import contextmanager
from pathlib import Path
import xml.etree.ElementTree as ET
from unittest.mock import patch
from field_autonomy.common import SCOPED, ROOT, check, load, digest, filehash

BINDINGS={
    SCOPED[1]:{'UpArrow':('Wheels',0),'V':('Detach',0),'M':('Rope',1),'N':('Rope',0)},
    SCOPED[2]:{'O':('FlyingBlock',0)},SCOPED[3]:{'O':('FlyingBlock',0)}
}


def keymap(path):
    root=ET.parse(path)
    def lookup(name,slot):
        nodes=root.findall(f".//ControlEntry[@Name='{name}']")
        check(len(nodes)==1,'Missing or ambiguous '+name)
        options=nodes[0].findall('./Options/ControlOption')
        check(len(options)>slot,'Missing option '+name)
        codes=options[slot].findall('./Keys/KeyCode')
        check(len(codes)==1,'Key combinations are unsupported')
        button=codes[0].text
        check(button in ('UpArrow','V','M','N','O','U','H'),'Unsupported binding '+str(button))
        return button
    out={}
    for task,keys in BINDINGS.items():
        out[task]={k:lookup(*target) for k,target in keys.items()}
        check(len(set(out[task].values()))==len(keys),'Conflicting controls')
    return out


def identity():
    path=Path(load(ROOT/'buildarena.local.json')['game_root'])/'Besiege_Data/Controls.xml'
    return dict(config_sha=filehash(path),mapping=keymap(path))


def mapped(cat,profile):
    out=cat.copy()
    for name,bindings in profile['mapping'].items():
        task=cat[name]
        check(set(bindings)==set(e['key'] for e in task['controls']),'Unexpected key roster')
        timeline=[dict(e,key=bindings[e['key']]) for e in task['controls']]
        out[name]=dict(task,controls=timeline,logical_controls=task['controls'],binding_map=bindings)
    return out


@contextmanager
def remap(profile):
    import besiegefield_windows_tasks as w
    original=w.catalog
    def actual():
        check(profile==identity(),'Input profile changed')
        return mapped(original(),profile)
    with patch.object(w,'catalog',actual):
        yield


def translated_inventory(source,profile):
    import besiegefield_windows_tasks as w
    original=w.catalog()
    cat=mapped(original,profile)
    settings={}
    for name,meta in source['settings'].items():
        check(meta['signature']==digest(original[name]),'Reference level drift')
        settings[name]=dict(meta,signature=digest(cat[name]))
    return dict(source,settings=settings)


def verify_adapter(job,setting):
    import besiegefield_tasks as native
    xml=ET.parse(job['prepared_bsg'])
    actual=xml.find(".//StringArray[@key='lua_data']").text
    check(actual==native.control_lua(job['id'],setting),'Unexpected control script')
    if setting['id'] in BINDINGS:
        for orig,real in zip(setting['logical_controls'],setting['controls'],strict=True):
            check(real==dict(orig,key=setting['binding_map'][orig['key']]),'Control schedule altered')
