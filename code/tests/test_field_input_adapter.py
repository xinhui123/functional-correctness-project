import copy
from pathlib import Path
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))

from field_input_adapter import BINDINGS, SCOPED, keymap, mapped


class Bindings(unittest.TestCase):
    def make(self,keys):
        controls=ET.Element('ControlScheme')
        for name,options in keys.items():
            node=ET.SubElement(ET.SubElement(controls,'ControlEntry',Name=name),'Options')
            for keys in options:
                slot=ET.SubElement(ET.SubElement(node,'ControlOption'),'Keys')
                for k in keys.split('+'):
                    ET.SubElement(slot,'KeyCode').text=k
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'Controls.xml'
            ET.ElementTree(controls).write(path,encoding='utf-8')
            return keymap(path)

    def setUp(self):
        self.local={'Rope':['N','H'],'Detach':['V'],'Wheels':['UpArrow','DownArrow'],'FlyingBlock':['U']}

    def test_installed_layout(self):
        result=self.make(self.local)
        self.assertEqual(result[SCOPED[1]],dict(M='H',N='N',V='V',UpArrow='UpArrow'))
        for name in SCOPED[2:4]:
            self.assertEqual(result[name],{'O':'U'})

    def test_standard_layout(self):
        result=self.make(dict(self.local,FlyingBlock=['O'],Rope=['N','M']))
        self.assertTrue(all(a==b for m in result.values() for a,b in m.items()))

    def test_missing_or_ambiguous(self):
        for bad in (dict(self.local,Rope=['N']),dict(self.local,Rope=['N','N']),
                    dict(self.local,FlyingBlock=['LeftControl+U']),dict(self.local,FlyingBlock=['Escape'])):
            with self.assertRaises(ValueError):
                self.make(bad)

    def test_only_key_changes(self):
        profiles=dict(mapping=self.make(self.local))
        cat={name:dict(id=name,controls=[dict(key=k,tick=100+i,down=bool(i%2))
                     for i,k in enumerate(BINDINGS.get(name,{}))]) for name in SCOPED}
        src=copy.deepcopy(cat)
        dst=mapped(cat,profiles)
        self.assertEqual(src,cat)
        for name in SCOPED:
            if name not in BINDINGS:
                self.assertEqual(cat[name],dst[name])
            for old,new in zip(cat[name]['controls'],dst[name]['controls'],strict=True):
                self.assertEqual(old,dict(new,key=old['key']))
        cat[SCOPED[2]]['controls'].append(dict(key='X',tick=300,down=True))
        with self.assertRaises(ValueError):
            mapped(cat,profiles)


if __name__=='__main__':
    unittest.main()
