"""Offline guards for the matched searches and unattended trials."""
from contextlib import nullcontext,redirect_stdout
import io
from itertools import islice
from pathlib import Path
import sys
import tempfile
from unittest import TestCase
from unittest.mock import patch,Mock

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import machine_campaign as campaign
import run_search_group as runner
import field_confirm as confirmation
import field_mobility as mobility
import field_refine
import field_haul
import field_pivot
import field_angle
import field_thrust
from field_rings import crossing
import field_release
import teacher_screen
import transport_precision


class Matching(TestCase):
    def test_zero_label_ties(self):
        rows=[dict(geometry=i,value=v,receipts=str(i)) for i,v in enumerate((3.,9.,0.))]
        result=teacher_screen.choose(rows,[1.,1.,1.])
        self.assertEqual(result['one'],4.)
        self.assertEqual(result['two'],7.)
        self.assertEqual(result['first_ties'],3)
        self.assertEqual(teacher_screen.choose(rows,[2.,1.,1.])['two'],6.)
        with self.assertRaises(ValueError):
            teacher_screen.combine([dict(geometry='copied')],{'copied'})

    def test_true_winner_and_no_selection_from_confirmations(self):
        rows=[dict(score=v,won=w,series=s) for v,w,s in
              [(530,False,'a'),(46,True,'a'),(30,True,'a'),(100,True,'confirm1')]]
        self.assertEqual(confirmation.choose(rows)['score'],46)
        self.assertEqual(confirmation.choose(rows,low=True)['score'],30)
        with self.assertRaises(ValueError):
            confirmation.choose(rows[:1],require_win=True)

    def test_one_ring_cannot_prove_two(self):
        points=[(35,0,15),(50,0,15)]
        samples=[[0,14,34,1],[0,16,36,1.1]]
        self.assertEqual(crossing(samples,points),[(1.05,0.)])
        samples.append([0,16,51,1.4])
        self.assertEqual(len(crossing(samples,points)),2)
        self.assertEqual(crossing(samples,points)[1][1],1)
        self.assertEqual(crossing(samples[::-1],points),[])

    def test_ring_trajectory(self):
        with patch.object(field_release,'load',return_value=np.asarray([[0,3,-6,0],[0,15,36,1],[0,15,51,2]])):
            stats=field_release.metrics({})
            self.assertEqual(stats['both'],0)
            self.assertEqual(stats['first'],3)
        with patch.object(field_release,'load',return_value=np.zeros((10,4))):
            self.assertIsNone(field_release.metrics({}))

    def test_road_pool(self):
        params=list(mobility.pool())
        self.assertEqual(len(params),19584)
        self.assertEqual(len(set(params)),len(params))
        train=[dict(level=1,y=v,params=p) for p,v in zip(params,[0.,1.,10.,30.])]
        outputs=mobility.forecast(train,params[:6],1)
        self.assertTrue(np.isfinite(outputs).all())
        self.assertTrue((outputs[1]>=0).all())
        for p in params[::2100]:
            self.assertTrue(mobility.make(p))

    def test_valid_block_references(self):
        for fn,batch in [(field_refine.footed,field_refine.braces()),(field_pivot.pivot,field_pivot.choices()),
                         (field_haul.truck,field_haul.variants()),(field_angle.struts,field_angle.inputs()),
                         (field_thrust.array,field_thrust.options())]:
            for p in islice(batch,24):
                rows=fn(*p)
                for i,b in enumerate(rows):
                    self.assertEqual(b['order_id'],i)
                    for key in ('parent','parent_a','parent_b'):
                        if key in b:
                            self.assertLess(b[key],i)

    def test_steering_pair(self):
        a,b,c=transport_precision.studies()
        for p,q in zip(a[2],b[2]):
            self.assertEqual(p[:5]+p[6:],q[:5]+q[6:])
            self.assertGreater(q[5],p[5])
            self.assertTrue(p[-1])


class Safety(TestCase):
    def build(self,tmp,session,exc):
        session.run=Path(tmp)
        session.bridge.root=Path(tmp)/'bridge'
        session.bridge.command.return_value={'simulating':False}
        session.prepare_candidate.side_effect=exc
        with patch('besiege_machine_import.ObserverVerifiedGame') as loader:
            loader.return_value.dialog_open.return_value=False
            campaign.checked_movement_input(session)

    def test_retry_only_before_arming(self):
        err=RuntimeError('Machine loader still open before arm')
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign.time,'sleep'),redirect_stdout(io.StringIO()):
            for cap,live,ok in [(False,False,True),(True,False,False),(False,True,False)]:
                session=Mock()
                initial=session.prepare_candidate
                self.build(tmp,session,[err,'ready'])
                session.bridge.command.return_value={'simulating':live}
                job={'id':'ms123456789012'}
                if cap:
                    job['capture_dir']=tmp
                if ok:
                    self.assertEqual(session.prepare_candidate(job,{},already_loaded=True),'ready')
                    self.assertFalse(initial.call_args.kwargs['already_loaded'])
                else:
                    with self.assertRaises(RuntimeError):
                        session.prepare_candidate(job,{})
                self.assertEqual(initial.call_count,2 if ok else 1)

    def test_runner_wait(self):
        err=RuntimeError('Another physics runner holds this batch.')
        with tempfile.TemporaryDirectory() as tmp,patch.object(runner,'check_deadline'),patch.object(runner.time,'sleep'):
            with patch.object(runner.m.native.console,'exclusive_runner',side_effect=[err,nullcontext()]) as lock:
                with runner.take_runner(None,(float('inf'),Path(tmp))):
                    self.assertEqual(lock.call_count,2)
            with patch.object(runner.m.native.console,'exclusive_runner',side_effect=err):
                with self.assertRaises(RuntimeError),runner.take_runner(None):
                    pass
