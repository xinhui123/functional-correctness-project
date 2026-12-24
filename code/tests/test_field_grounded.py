"""Offline checks for native placement controls and goal-directed feedback."""
import math
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ["OPENBLAS_NUM_THREADS"]="1"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from PIL import Image
from field_ground import physical, SCOPE, SCOPED, write
from field_probes import DELIVERY, FLY, FETCH, L0, L1, contact_export, retired
from field_proximity import evaluate_samples
from field_grounded_designs import FAMILIES, axes
from run_field_free import bounds_proof, Ledger


def entity(kind,lo,hi):
    return dict(prefab=kind,**{k+"_"+axis:v for k,p in (("min",lo),("max",hi))
                for axis,v in zip("xyz",p)})


def pos(tick,x,y,z,ix=0,kind=0):
    return dict(kind="part" if ix>=0 else "object", entity_id="cargo", alive=True,
                index=ix,block_type=kind,tick=tick,x=x,y=y,z=z,qw=1.,qx=0.,qy=0.,qz=0.)


def feedback(name,rows,goal):
    base=dict(diag=dict(motion=1.,rotation=math.pi,pole=math.pi),progress=.875,trace=[0.]*6)
    setting=dict(id=name,score_targets=["cargo"],base_program=[dict(id="0"),dict(id="41")])
    return evaluate_samples(rows,setting,[entity(9003,*goal),entity(7014,(-3,0,12),(3,6,18))],base)


class TestFreeBuild(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)

    def test_control_normalization(self):
        def body(token,y="1",control="U"):
            data=f'<Machine name="{token}"><Global><Position y="{y}"/></Global><Blocks><Block guid="{token}"/></Blocks><Data><StringArray key="lua_data">{token} {control}</StringArray></Data></Machine>'
            p=self.path/"trial.bsg"
            p.write_text(data,encoding="utf8")
            return physical(dict(id=token,prepared_bsg=p))
        self.assertEqual(body("trial1"),body("trial2"))
        self.assertNotEqual(body("trial1"),body("trial2","2"))
        self.assertNotEqual(body("trial1"),body("trial2",control="H"))

    def test_evidence_both_required(self):
        def receipt(enabled):
            write(self.path/"receipt.json",dict(job=dict(capture_dir=str(self.path),
                  editor_free_build=dict(enabled_after=enabled))))
        Image.new("RGB",(1920,1080),"black").save(self.path/"before_screen.png")
        receipt(False)
        with self.assertRaises(ValueError):
            bounds_proof(self.path)
        receipt(True)
        with self.assertRaises(RuntimeError):
            bounds_proof(self.path)
        with patch("support_bounds.selected",return_value=False),self.assertRaises(ValueError):
            bounds_proof(self.path)
        with patch("support_bounds.selected",return_value=True):
            self.assertTrue(bounds_proof(self.path)["at_start"])

    def test_quarantine_only(self):
        with self.assertRaisesRegex(ValueError,"Quarantine"):
            contact_export([],{},self.path,"bogus")

    def test_only_valid_win_retires(self):
        db=Ledger(self.path)
        db.put("out/one",dict(setting=FLY,win=True))
        db.put("out/two",dict(setting=L1,win=False))
        db.put("out/three",dict(setting=L0,win=True,missing=True))
        with self.assertRaises(ValueError):
            retired(self.path)
        db.put("complete",dict(count=3))
        db.db.close()
        self.assertEqual(retired(self.path),{FLY})

    def test_deck_rule_is_used_on_resume(self):
        from run_field_surface import ByScene, PLACEMENT
        class Sim:
            def launch(self,*args):
                return self.ground
            def recover(self,*args):
                return self.ground
        class Paired(ByScene,Sim):
            pass
        engine=Paired()
        self.assertEqual(set(PLACEMENT),set(SCOPE))
        for name in (FETCH,FLY,L1,L0,DELIVERY,FETCH):
            self.assertEqual(engine.launch("x",{},name,None),name!=FETCH)
            engine.ground=None
            self.assertEqual(engine.recover("x",{},name),name!=FETCH)
        with self.assertRaises(KeyError):
            engine.launch("x",{},SCOPED[2],None)

    def test_origin_and_elevation_exclusions(self):
        from field_origin_probe import export
        from run_field_surface import diagnostic_compiler
        with self.assertRaises(ValueError):
            export({})([],{"id":L0},self.path,"msab")
        with self.assertRaises(ValueError):
            diagnostic_compiler(None)([],{"id":FETCH},self.path,"msab")

    def test_refinement_selection_only_uses_past_measurements(self):
        from field_goal_refine import pick
        designs=[dict(geometry=str(i),arm=i%3,x=[float(i==k) for k in range(9)],prior=.5) for i in range(9)]
        seen=[]
        for i in range(6):
            q,result=pick(designs,seen,i)
            self.assertEqual(result,pick(designs,seen,i)[1])
            self.assertEqual(q["arm"],i%3)
            self.assertEqual(result["n"],len(seen))
            self.assertNotIn(q["geometry"],[m["geometry"] for m in seen])
            seen.append(dict(geometry=q["geometry"],x=q["x"],progress=i/10.))
        from run_field_goal_refine import development
        sealed={"out/"+x+"-0":dict(wave=x,setting=DELIVERY) for x in ("E1","E2","audit")}
        self.assertEqual(development(DELIVERY,sealed),[])

    def test_screen_recovery_requires_no_charge_and_no_physics(self):
        from run_field_study_continuation import unstarted
        run=self.path
        db=Ledger(run)
        cap=run/'captures/ms123'
        cap.mkdir(parents=True)
        screen=cap/'before_screen.png'
        state=dict(status='released',token='ms123',machine='ms123',ticks=0,simulating=False)
        write(run/'trials/example/receipt.json',dict(status='pending',job=dict(id='ms123',capture_dir=str(cap))))
        Image.new("RGB",(1920,1080),"white").save(screen)
        with self.assertRaises(ValueError):
            unstarted(run,state)
        Image.new("RGB",(1920,1080),"black").save(screen)
        with self.assertRaises(ValueError):
            unstarted(run,dict(state,ticks=1))
        self.assertEqual(unstarted(run,state),'example')
        db.put('start/example',dict(setting=DELIVERY))
        db.db.close()
        with self.assertRaises(ValueError):
            unstarted(run,state)

    def test_unarmed_requires_no_toolbar_action_or_charge(self):
        from run_field_study_continuation import unarmed
        db=Ledger(self.path)
        state=dict(status='released',simulating=False,token='older',machine='ms123')
        p=self.path/'trials/example'
        write(p/'receipt.json',dict(status='prepared',job=dict(id='ms123')))
        with self.assertRaises(ValueError):
            unarmed(self.path,dict(state,token='ms123'))
        self.assertEqual(unarmed(self.path,state),'example')
        cap=self.path/'captures/ms123'
        cap.mkdir(parents=True)
        self.assertEqual(unarmed(self.path,state),'example')
        write(cap/'outcome.json',dict(ticks=1))
        with self.assertRaises(ValueError):
            unarmed(self.path,state)
        write(p/'placement.json',dict(grounded=True))
        with self.assertRaises(ValueError):
            unarmed(self.path,state)
        db.db.close()

    def test_clearance_never_uses_qualification(self):
        from field_crane_clearance import near,variations
        item=dict(setting=FETCH,progress=.99,win=False,
                  diag=dict(needed_rise=7.,late_proximity=1.,ball_gap=.05,ball_rise=6.95))
        r={"out/"+x:dict(item,wave=x) for x in ("E1","E2","audit")}
        self.assertIsNone(near(r))
        r["out/dev"]=dict(item,wave="B")
        self.assertEqual(near(r),"dev")
        p=[10,3,3,2,5,2,15,1,0]
        cases=[tuple(q) for cost,q in variations(p)]
        self.assertGreater(len(cases),16)
        self.assertEqual(len(cases),len(set(cases)))
        self.assertNotIn(tuple(p),cases)

    def test_flight_followup_excludes_winners_and_holdouts(self):
        from field_flight_trim import reference,changes
        r=dict(setting=FLY,wave="refinement",score=180,win=False,geometry="a",diag={"root_gap":4.})
        self.assertEqual(reference({"a":r}),"a")
        self.assertIsNone(reference({"a":dict(r,win=True),"b":dict(r,wave="audit"),
                                    "c":dict(r,score=120),"d":dict(r,diag={"root_gap":11.})}))
        p=[2,2,2,2,2,1,0,0,2,0]
        cases=changes(p)
        self.assertGreaterEqual(len(cases),20)
        self.assertEqual(len(cases),len({tuple(c) for c in cases}))
        self.assertTrue(all(q!=p and q[:2]==p[:2] and q[3]==p[3] and q[8:]==p[8:] for q in cases))

    def test_scope_and_holdout(self):
        self.assertEqual(set(SCOPE),set(SCOPED)-{SCOPED[2]})
        for name,rows in FAMILIES.items():
            self.assertFalse(set(rows[:5])&set(rows[5:]))
            self.assertEqual(len(set(rows[5:])),3)
            for i in range(16):
                self.assertTrue(all(axes(name,i)[1]))

    def test_flight_rewards_aim(self):
        def travel(x):
            return feedback(FLY,[pos(0,0,1,0),pos(1200,x,149,0)],((-10,140,-10),(10,160,10)))
        near,far=travel(0),travel(60)
        self.assertGreater(near["progress"],far["progress"])
        self.assertEqual(far["diag"]["root_gap"],50.)
        self.assertEqual(near["prior_progress"],.875)
        self.assertNotIn("win",near)

    def test_same_turn_different_pole_gaps(self):
        def rotate(x):
            a=[pos(0,0,.5,0),pos(400,0,.5,0),pos(0,0,3,0,1,41),pos(400,x,3,0,1,41)]
            return feedback(L1,a,((3,2,.5),(4,4,1.5)))
        self.assertGreater(rotate(3)["progress"],rotate(0)["progress"])
        self.assertNotIn("win",rotate(3))

    def test_delivery_gate_over_distance(self):
        def carry(x):
            return feedback(DELIVERY,[pos(0,0,0,0),pos(0,0,3,15,-1),pos(500,x,3,3,-1)],
                            ((20,0,0),(36,8,4)))
        self.assertGreater(carry(28)["progress"],carry(-100)["progress"])

    def test_fetch_rewards_height_and_contact(self):
        def lift(h,z):
            return feedback(FETCH,[pos(0,0,16,0),pos(0,0,3,16,-1),pos(1200,0,h,16,-1),
                pos(1200,0,h+3,z,1,27)],((-8,13,11),(8,18,25)))
        a,b,c=lift(10,15),lift(3,15),lift(3,-9)
        self.assertEqual(a["diag"]["needed_rise"],7)
        self.assertGreater(a["progress"],b["progress"])
        self.assertGreater(b["progress"],c["progress"])
        self.assertEqual(a["diag"]["late_proximity"],1.)
        self.assertEqual(len(a["trace"]),6)


if __name__=="__main__":
    unittest.main()
