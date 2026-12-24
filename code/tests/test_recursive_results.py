"""Statistical checks for paired evaluation, independent of any game outcomes."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import recursive_results as r


def item(slot,ok,raw,flag=False):
    return dict(slot=slot,ok=ok,raw=raw,quality=raw/100,eligible_value=raw if ok else 0,flagged=flag)


class PairedTest(unittest.TestCase):
    def test_ineligible_high_score(self):
        pool=[item('a',0,99,True),item('b',1,37),item('c',1,49),item('d',0,23)]
        order=[0,1,2,3]
        a,b,c=[r.prefix(pool,order,k) for k in [1,2,4]]
        self.assertEqual((a['solved'],a['successes'],a['best'],a['flags']),(0,0,0.,1))
        self.assertEqual((b['solved'],b['successes'],b['best'],b['raw_max']),(1,1,37,99))
        self.assertEqual((c['solved'],c['successes'],c['best'],c['best_slot']),(1,2,49,'c'))
        with self.assertRaises(ValueError):
            r.prefix(pool,[0,1,2,2],2)
        with self.assertRaises(ValueError):
            r.prefix(pool,order,5)

    def test_sign_and_pairs(self):
        self.assertEqual(r.sign_test(0,0),1.)
        self.assertEqual(r.sign_test(3,4),1.)
        self.assertEqual(r.sign_test(0,6),.03125)
        self.assertEqual(r.sign_test(7,1),r.sign_test(1,7))
        def sample(i,success,picks):
            return dict(family='lift',block=i,seed=3,level='hard',k=2,solved=success,picks=picks,best=35*success)
        a=[sample(1,1,'a b'),sample(2,0,'c d'),sample(3,1,'e f')]
        b=[sample(3,1,'f e'),sample(2,0,'c d'),sample(1,0,'a d')]
        out=r.paired(a,b)
        self.assertEqual((out['wins'],out['losses'],out['ties']),(1,0,2))
        self.assertEqual((out['changed_set'],out['changed_order']),(1,2))
        self.assertAlmostEqual(out['gain'],1/3)
        self.assertAlmostEqual(out['best_delta'],35/3)
        with self.assertRaises(ValueError):
            r.paired(a,b[:2])

    def test_shared_limit(self):
        groups={}
        documents={}
        for family in r.ALLOWED:
            blocks={}
            for i in range(4,12):
                groups[family,i]=[dict(item(str(j),int(j==0),99-j),level=r.LEVELS[family][i]) for j in range(8)]
                ranks={m:list(range(8)) if m=='M2' else list(range(7,-1,-1)) for m in r.METHODS}
                blocks[str(i)]=dict(orders={str(seed):ranks for seed in r.SEEDS})
            choices={str(s):dict(models={m:'mechanical' for m in r.METHODS}) for s in r.SEEDS}
            documents[family]=dict(blocks=blocks,learning=dict(selection=choices))
        results,models=r.scores(groups,documents)
        summary,pairs=r.summarize(results)
        self.assertEqual(len(models),90)
        self.assertEqual(len(results),2880)
        p=[v for v in pairs if v['seed']==r.SEEDS[0] and v['domain']=='both' and v['base']=='M0' and v['challenger']=='M2']
        self.assertEqual([v['wins'] for v in p],[16,16,16,0])
        self.assertTrue(all(s['rate']==1 for s in summary if s['k']==8))
        self.assertTrue(all(s['mean_best']=='' for s in summary if s['domain']=='both'))
        with patch.object(r,'read',return_value={'changed_nomination':False}):
            self.assertIn('16/16',r.markdown(summary,pairs,models,[],[]))


if __name__=='__main__':
    unittest.main()
