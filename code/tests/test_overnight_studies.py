from pathlib import Path
import sys
import unittest
import json
import tempfile
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import mechanism_search as g
import geometry_learning as learn
import movement_study as road
from machine_campaign import observed


class Designs(unittest.TestCase):
    def test_mirror_drive(self):
        from transport_study import proposals
        for level in ('soft','medium','hard'):
            for params in proposals(level):
                d=g.program('transport',level,params)
                wheels=[x for x in d['nodes'] if x.get('block')=='Powered Wheel']
                self.assertEqual(2*sum(v.get('reverse_spin',False) for v in wheels),len(wheels))
                self.assertEqual({v['key'] for v in d['control_config'] if v['action']=='spinning_forward'},
                                 {'Alpha1'})
                self.assertEqual(len(d['control_sequence']),2 if level=='hard' else 1)
                self.assertEqual(d['control_sequence'][0]['hold_for'],params[5]/100)
        self.assertRaises(ValueError,g.aligned_transport,'hard',[2,3,2,1,45,150,0,0,0])

    def test_shared_bindings(self):
        from transport_study import bindings
        with tempfile.TemporaryDirectory() as tmp:
            bsg=Path(tmp)/'fixture.bsg'
            ctrl=Path(tmp)/'controls.json'
            keys=['Alpha1','Alpha2']
            ctrl.write_text(json.dumps(dict(control_config=[
                dict(block_id=i,action='spinning_forward',key=k) for i,k in enumerate(keys,2)])))
            wheel='<Block id="2"><Data><Array key="bmt-forward"><String>Alpha1</String><String>Alpha2</String></Array></Data></Block>'
            bsg.write_text('<Machine><Blocks><Block id="0"/>'+wheel*2+'</Blocks></Machine>')
            b=bindings(dict(prepared_bsg=str(bsg),control_path=str(ctrl)))
            self.assertEqual(b['missing_keys'],0)
            self.assertEqual(b['extra_keys'],2)

    def test_integral_uses_correct_heater(self):
        s=g.program('lift','medium',[2,1,0,-3,175,0,0])
        self.assertEqual(s,g.engine_program([2,175,0,0,0,90,1]))
        self.assertEqual(len(s['nodes']),6)

    def test_engine_masts(self):
        for h in (165,175,185):
            d=g.engine_program([2,h,0,0,0,90,1])
            self.assertEqual(len(d["nodes"]),6)
            self.assertEqual([n["twist"] for n in d["nodes"] if n.get("block")=="Torch"],[270,90])
            self.assertTrue(all(abs(v)<=.5 for n in d['nodes'] for v in n.get("offset",())))
        self.assertEqual(observed(dict(status='scored',job=dict(category='lift',level='soft',
            analysis={'effective_propulsion_force':3,'max_height':92,'pass':True})))['score'],3)

    def test_transport(self):
        v=g.program("transport","hard",[4,4,3,1,-6,55,0])
        self.assertEqual(len([p for p in v['nodes'] if p.get('block')=='Powered Wheel']),6)
        self.assertEqual(len(v['control_config']),12)
        self.assertEqual([r['time'] for r in v["control_sequence"]],[2,2.6,16,16])
        self.assertRaises(ValueError,g.transport_program,'hard',[1,1,2,0,0,23,0])

    def test_road(self):
        p=[1,1,1,1,2,2,5,5]
        self.assertEqual(g.movement_program(p),g.movement_program(p+[0,0]))
        car=g.movement_program(p+[3,16])
        self.assertEqual(sum(v['id']=='2' for v in car),26)
        self.assertEqual(road.feature(car)[10],4)
        self.assertEqual(road.feature(car)[-2],6)

    def test_rank_uses_measurements(self):
        rows=[dict(params=[i,2,i-1,2,175,-5,-4],y=float(i)*1000,geometry=str(i)) for i in range(2,7)]
        X=[r["params"] for r in rows]
        estimate=learn.predict("lift",X,learn.fit("lift",rows))
        self.assertGreater(estimate[-1],estimate[0])
        self.assertEqual(learn.cv("lift",rows)["n"],5)
        for r in rows:
            r["y"]=8000-r["y"]
        self.assertLess(learn.predict("lift",X,learn.fit("lift",rows))[-1],
                        learn.predict("lift",X,learn.fit("lift",rows))[0])

    def test_support_features(self):
        v=learn.features("support",[[12,6,5,0,3,k,0,1,1] for k in [3,4]])
        self.assertTrue(np.isfinite(v).all())
        self.assertFalse(np.array_equal(v[0],v[1]))
