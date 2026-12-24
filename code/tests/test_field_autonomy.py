import copy
import unittest
from pathlib import Path
import sys
import tempfile
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from field_autonomy.common import SCOPED
from field_autonomy.controller import Ledger, measure, curriculum, fake, visible
from field_autonomy.learn import decisions, train
from field_autonomy.updater import qualify, neighbors, BASE
from field_autonomy.signals import turn, delta_angle


def item(i):
    return dict(geometry=str(i), x=[float(i%7)]*32, action=i%5, prior=i/100., tree=[])


class Fake:
    def __init__(self,win=False):
        self.n=0
        self.win=win

    def launch(self,key,c,name,charge):
        self.n+=1
        charge({})
        return dict(fake(key,c,name),win=self.win)

    def recover(self,*args):
        return None


class Control(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run=Path(self.temp.name)
        self.l=Ledger(self.run)
        self.addCleanup(self.l.db.close)

    def test_charge_and_recover(self):
        self.l.reserve("x",dict(setting=SCOPED[0]))
        agent=Fake()
        record=measure(self.l,agent,SCOPED[0],'A','x',item(1))
        self.assertTrue(record['missing'])
        self.assertEqual(agent.n,0)
        self.assertEqual(len(self.l.all('start/')),1)

    def test_stop(self):
        (self.run/'STOP').touch()
        with self.assertRaises(InterruptedError):
            self.l.reserve('x',dict(setting=SCOPED[0]))

    def test_scope_and_budget(self):
        with self.assertRaises(ValueError):
            self.l.reserve('x',dict(setting='fly/fly_level3'))
        for i in range(64):
            self.l.reserve(str(i),dict(setting=SCOPED[0]))
        with self.assertRaises(ValueError):
            self.l.reserve('again',dict(setting=SCOPED[0]))

    def test_restart_and_retire(self):
        tests=[dict(template='x',parent=item(i),pool=[item(i+10)]) for i in range(10)]
        agent=Fake(True)
        for _ in range(2):
            r=curriculum(self.l,{SCOPED[0]:tests},agent)
            self.assertEqual(r['solved'],1)
        self.assertEqual(agent.n,1)

    def test_no_labels(self):
        model=train([])
        with self.assertRaises(ValueError):
            decisions(dict(U0=model),{},[dict(visible(item(1)),win=True)],'x','A',0)
        with self.assertRaises(ValueError):
            train([dict(wave='E2')])

    def test_gate(self):
        groups=[dict(kind=k,picks=dict(U1=1,U0=0,tuning1=0),kids=[
           dict(idx=j,win=j==1,progress=.1) for j in range(3)]) for k in ('turn','ascent') for _ in range(2)]
        trace=[dict(meta=dict(top=[2]))]
        self.assertTrue(qualify('E1',groups,trace)['accepted'])
        self.assertFalse(qualify('E1',groups,[dict(meta=dict(top=[1,2]))])['accepted'])
        for g in groups:
            g['kids'][1]['win']=False
        self.assertFalse(qualify('E1',groups,trace)['accepted'])
        self.assertEqual(len(neighbors(BASE)),8)

    def test_ambiguity(self):
        from field_autonomy.updater import comparison
        g=dict(kind='turn',picks={'U0':2,'U1':0},kids=[dict(idx=0,win=True,progress=.8)])
        r=comparison([g],'U1','U0')
        self.assertEqual(r['unresolved'],1)
        self.assertEqual(r['by_kind']['turn']['low'],0)
        self.assertFalse(r['passes'])

    def test_tamper(self):
        self.l.put('foo',1)
        with self.assertRaises(ValueError):
            self.l.put('foo',2)

    def test_progress(self):
        self.assertLess(turn([(0,3,15),(28,3,2)]),.25)
        self.assertGreater(turn([(0,3,15),(0,3,20),(2,3,25),(7,3,30),(14,3,31),(21,3,30),
                                 (28,3,28),(33,3,24),(33,3,18),(31,3,12),(29,3,7),(28,3,2)]),.9)
        q=dict(qx=0,qy=0,qz=0,qw=1)
        self.assertAlmostEqual(delta_angle(q,dict(q,qw=-1)),0.)

    def test_no_second_promotion_after_failed_first(self):
        groups=[dict(kind=k,picks=dict(U2=1,U1=2,U0=0,tuning2=0,disabled=2),kids=[
            dict(idx=j,win=j==1,progress=.3) for j in range(3)]) for k in ('turn','extract') for _ in range(2)]
        lineage=[dict(meta=dict(top=[0]),changed=True),dict(meta=dict(top=[1]),changed=True)]
        self.assertFalse(qualify('E2',groups,lineage,previous=False)['accepted'])
        self.assertTrue(qualify('E2',groups,lineage,previous=True)['accepted'])
        lineage[-1]['changed']=False
        self.assertFalse(qualify('E2',groups,lineage,previous=True)['accepted'])

    def test_no_promotion_on_loss_in_one_family(self):
        groups=[dict(kind=k,picks=dict(U1=1,U0=0,tuning1=0),kids=[
            dict(idx=j,win=j==int(k!='ascent'),progress=.1) for j in range(3)])
            for k in ('turn','extract','ascent') for _ in range(2)]
        self.assertFalse(qualify('E1',groups,[dict(meta=dict(top=[0]))])['accepted'])

    def test_order_and_model_reconstruction(self):
        from field_autonomy.updater import generations
        inputs=[]
        for i in range(12):
            def observation(j):
                c=item(j)
                return dict(visible(c),trace=[.05*(i+1)]*6,win=False,progress=(j%7)/8)
            inputs.append(dict(wave='A',p=observation(4*i),key=str(i),kind='turn',template='t'+str(i),
                               kids=[observation(4*i+j) for j in (1,2,3)]))
        a=train(inputs)
        self.assertTrue(a['supported'])
        self.assertEqual(a,train(copy.deepcopy(inputs)))
        u,history=generations(inputs,'E2')
        self.assertEqual(len(history),2)
        self.assertEqual(u, generations(copy.deepcopy(inputs),'audit')[0])
        self.assertEqual(history[1]['parent'],u['U1'])
        m={k:train(inputs,v) for k,v in u.items()}
        p=inputs[-1]['p']
        options=[visible(item(j)) for j in (5,6,7)]
        x=decisions(m,p,options,'E2-0-12','E2',12)
        self.assertEqual(sorted(x['order']),[0,1,2])
        self.assertTrue(all(y['via']=='fixed' for y in x['choices']))
        self.l.put('model',m)
        self.assertEqual(x,decisions(self.l.read('model'),p,options,'E2-0-12','E2',12))

    def test_crash_after_launch_with_valid_capture(self):
        class Paused(Fake):
            def launch(self,key,c,name,charge):
                self.n+=1
                charge({})
                raise RuntimeError('injected interruption')
            def recover(self,key,c,name):
                return dict(fake(key,c,name),win=True)
        agent=Paused()
        args=(self.l,agent,SCOPED[1],'A','started',item(3))
        with self.assertRaises(RuntimeError):
            measure(*args)
        self.assertTrue(measure(*args)['win'])
        self.assertTrue(measure(*args)['win'])
        self.assertEqual(agent.n,1)
        self.assertEqual(len(self.l.all('start/')),1)
        self.assertEqual(len(self.l.all('out/')),1)

    def test_zero_labels_retain_fixed_policy(self):
        h=[dict(key=str(i),p=dict(visible(item(i)),win=False,progress=0,trace=[0.]*6),
                template=str(i),kind='ascent',wave='A',
                kids=[dict(visible(item(j)),progress=0,win=False) for j in (1,2,3)])
           for i in range(5)]
        self.assertFalse(train(h)['supported'])
        m={'U0':train(h)}
        d=decisions(m,h[0]['p'],[visible(item(j)) for j in (1,2,3)],'D-1-09','D',9)
        self.assertEqual(d['scores']['D'],d['scores']['A'])
        self.assertEqual(d['picks']['D'],d['picks']['A'])

if __name__=='__main__':
    unittest.main()
