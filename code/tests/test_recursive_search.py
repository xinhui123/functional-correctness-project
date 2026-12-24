"""No running game or archived measurements required for these tests."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import recursive_experiment as exp
import recursive_lineage as line
import recursive_policy as pol


def builds(i,labels=True):
    out=[]
    for j in range(8):
        r=dict(family='lift',level='hard',parts=9+j,geometry=f'{i}-{j}',block=i,
               params=[1+j%2,2,i%4,1,165+j*4,1-i%3,j*.5])
        if labels:
            r.update(ok=int(j%3!=0),quality=(i+j)%10/10.)
        out.append(r)
    return out


def scores(x):
    return [[x]*4]*4


class SelfEditTest(unittest.TestCase):
    def test_bounded_menu(self):
        start=pol.init()
        self.assertEqual(pol.signature(start),'balanced/uniform/mean')
        children=dict(pol.edits(start))
        self.assertEqual(len(children),15)
        self.assertEqual(len({pol.signature(p) for p in children.values()}),15)
        for k,child in children.items():
            self.assertEqual([n for n in start['nodes'] if child['nodes'][n]!=start['nodes'][n]],
                             [k.split('=')[0]])
            self.assertEqual(pol.select(child,{'a':scores(.2),'b':scores(.8)})[0],'b')

    def test_program_guard(self):
        for key,option,value in [('nominate','limit',2),('focus','op','score'),
                                 ('reduce','input','reduce'),('merit','op','mean'),
                                 ('focus','input','cases'),('reduce','payload',0)]:
            actor=pol.init()
            actor['nodes'][key][option]=value
            with self.assertRaises(ValueError):
                pol.validate(actor)

    def test_immutable_rejection_and_shadow_candidate(self):
        parent=pol.init()
        h=exp.digest(parent)
        table={k:scores(float(k=='focus=hard')) for k,_ in pol.edits(parent)}
        shadow,log=pol.propose_edit(parent,table,lambda a,b: False)
        self.assertEqual(log['outcome'],'rejected')
        self.assertEqual(log['retained'],h)
        self.assertEqual(log['target_sha256'],h)
        self.assertEqual(exp.digest(parent),h)
        self.assertNotEqual(exp.digest(shadow),h)
        self.assertEqual(exp.digest(shadow),log['candidate_sha256'])
        for role in ['builder','policy']:
            choice,a=pol.select(parent,table,role)
            self.assertEqual(choice,'focus=hard')
            self.assertEqual(a['executed_nodes'],log['executed_nodes'])
            self.assertEqual(a['evidence'],log['evidence'])
        _,accept=pol.propose_edit(parent,table,lambda a,b: True)
        self.assertEqual(accept['retained'],exp.digest(shadow))
        table.pop('reduce=trim')
        with self.assertRaises(ValueError):
            pol.propose_edit(parent,table,lambda a,b: True)

    def test_disabled_uses_identical_evidence(self):
        parent=pol.init()
        v=dict(pol.edits(parent))['reduce=worst']
        table={k:scores(0.) for k,_ in pol.edits(v)}
        table['merit=goal']=[[1.]*4]*3+[[.0]*4]
        table['merit=quality']=scores(.5)
        child,log=pol.propose_edit(v,table,lambda a,b: False)
        alt,replay=pol.ablate(parent,v,table)
        self.assertEqual(replay['evidence'],log['evidence'])
        self.assertEqual(log['selected_cases'],['merit=quality'])
        self.assertEqual(alt,'merit=goal')
        self.assertNotEqual(exp.digest(child),replay['candidate_sha256'])
        self.assertEqual(replay['actor_sha256'],exp.digest(parent))
        with self.assertRaises(ValueError):
            pol.ablate(parent,parent,table)

    def test_nonfinite_and_bounds(self):
        for x in [float('nan'),float('inf'),-.1,1.1]:
            with self.assertRaises(ValueError):
                pol.select(pol.init(),{'x':scores(x)})


class AcquisitionTest(unittest.TestCase):
    def setUp(self):
        self.train=[builds(i) for i in range(4)]
        self.query=builds(4,False)
        self.choices={'0':dict(models={'M0':'kernel','M1':'ridge'})}

    def test_labels_hidden_from_builder(self):
        expected=pol.rankings(self.train,self.query)
        decoy=builds(4,True)
        self.assertEqual(pol.rankings(self.train,decoy),expected)
        self.assertEqual(tuple(expected),pol.MODELS)
        for order in expected.values():
            self.assertEqual(sorted(order),list(range(8)))
        for k in ('quality','ok','raw','analysis','trace','eligible_value','flagged','score'):
            pool=deepcopy(self.query)
            pool[1][k]=1
            with self.assertRaises(ValueError):
                exp.order_block(self.train,pool,self.choices)

    def test_seed_and_pool(self):
        order=exp.order_block(self.train,self.query,self.choices)
        self.assertEqual(order,exp.order_block(self.train,self.query,self.choices))
        self.assertEqual(sorted(order['0']['uniform']),list(range(8)))
        with self.assertRaises(ValueError):
            exp.order_block(self.train,self.query[:-1],self.choices)
        with self.assertRaises(ValueError):
            exp.order_block(self.train,self.query[:-1]+[self.query[0]],self.choices)
        self.query[0]['geometry']=self.train[1][0]['geometry']
        with self.assertRaises(ValueError):
            pol.rankings(self.train,self.query)

    def test_episodes_without_target_labels(self):
        original=line.episodes(self.train+[builds(4)])
        test=builds(4)
        for r in test:
            r.update(ok=0,quality=0.)
        updated=line.episodes(self.train+[test])
        self.assertEqual(original[4]['probes'],updated[4]['probes'])
        self.assertNotEqual(original[4]['query'],updated[4]['query'])
        for episode in original:
            self.assertNotIn(episode['block'],episode['calibration'])
            self.assertEqual(len(set(episode['calibration'])),4)
        self.assertEqual(original[4]['probes'],pol.acquisition(self.train))

    def test_qualification(self):
        def run(a,b):
            xa=[[0,0,k,0] for k in a]
            xb=[[0,0,k,0] for k in b]
            return [(xa,['a']*len(xa)),(xb,['b']*len(xb))]
        def result(rows):
            with patch.object(line,'probe',side_effect=rows):
                return line.judge('a','b',{},['one','two'])['accepted']
        self.assertFalse(result(run([1],[1])+run([1],[1])))
        self.assertTrue(result(run([0],[1])+run([1],[1])))
        self.assertFalse(result(run([0],[1])+run([1,1],[0,1])))

    def test_commit_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            lab=Path(tmp)
            manifest=lab/'contract.json'
            decision=lab/'lift_locked.json'
            data={'code.py':'abc'}
            manifest.write_text(json.dumps(dict(files=data)))
            methods=('mechanical','direct_reuse','fixed_ridge','history_fixed','M0','M1','M2','disabled','uniform')
            orders={str(k):{m:list(range(8)) for m in methods} for k in exp.SEEDS}
            block={'roster':exp.digest(self.query),'orders':orders}
            decision.write_text(json.dumps(dict(contract=exp.sha(manifest),blocks={'4':block})))
            (lab/'release.json').write_text(json.dumps(dict(contract=exp.sha(manifest),decisions={'lift':exp.sha(decision)})))
            with patch.multiple(exp,LAB=lab,ANCHOR=manifest),patch.object(exp,'files',return_value=data):
                exp.verify_commit('lift',4,self.query)
                with self.assertRaises(ValueError):
                    exp.verify_commit('lift',4,self.query[::-1])
                data['code.py']='modified'
                with self.assertRaises(ValueError):
                    exp.verify_commit('lift',4,self.query)
                data['code.py']='abc'
                decision.write_text('{}')
                with self.assertRaises(ValueError):
                    exp.verify_commit('lift',4,self.query)


if __name__=='__main__':
    unittest.main()
