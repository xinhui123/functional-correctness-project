"""Offline controls for the pre-deployment voting diagnostic."""
import sys
from pathlib import Path
from unittest.mock import patch
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import recursive_vote as v


class VoteTest(unittest.TestCase):
    def test_blind(self):
        a={'params':[3,2],'level':'medium','parts':25,'geometry':'signature','family':'lift'}
        self.assertEqual(v.blind([dict(a,ok=True,quality=1.,receipt='scored')]),[a])

    def test_flat_and_scale(self):
        table={k:[[.25]*4]*4 for k in v.MODELS}
        flat=v.weights(None,table)
        self.assertEqual(v.weights(v.p.init(),table),flat)
        k=v.MODELS[0]
        table[k]=[[.5]*4]*4
        w=v.weights(v.p.init(),table)
        self.assertGreater(w[k],.5)
        self.assertAlmostEqual(sum(w.values()),1.)
        self.assertEqual(v.weights(v.p.init(),{m:[[x*.5 for x in r] for r in cases] for m,cases in table.items()}),w)

    def test_vote_ties_and_invalid_permutations(self):
        order={m:list(range(8)) if i%2 else list(reversed(range(8))) for i,m in enumerate(v.MODELS)}
        flat=v.weights(None,{m:[[.25]*4]*4 for m in v.MODELS})
        self.assertEqual(v.vote(flat,order),list(range(8)))
        order[v.MODELS[1]][1]=2
        with self.assertRaises(ValueError):
            v.vote(flat,order)

    def test_precommit_excludes_earlier_blocks(self):
        self.assertEqual(v.BLOCKS,tuple(range(6,12)))
        with patch.object(v.x,'roster',return_value=[dict(receipt='x')]),patch.object(v,'read',return_value=dict(status='pending')):
            with self.assertRaises(ValueError):
                v.unstarted()


if __name__=='__main__':
    unittest.main()
