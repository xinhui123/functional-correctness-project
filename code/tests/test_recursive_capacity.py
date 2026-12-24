"""Offline checks of capacity enumeration and exact uniform controls."""
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import recursive_capacity as c


class CapacityTest(unittest.TestCase):
    def test_count_and_ties(self):
        evidence={name:[[1.]*4]*4 for name in c.pol.MODELS}
        actors=c.decisions(evidence)
        self.assertEqual(Counter(a['distance'] for a in actors),{0:1,1:15,2:75,3:125})
        self.assertEqual(len(set(a['program'] for a in actors)),216)
        self.assertTrue(all(a['model']=='mechanical' for a in actors))
        self.assertEqual(actors[0]['tied'],list(c.pol.MODELS))

    def test_bounds_are_distinct_from_performance(self):
        evidence={name:[[1.]*4]*4 for name in c.pol.MODELS}
        order={name:list(range(8)) if name=='ridge' else list(reversed(range(8))) for name in c.pol.MODELS}
        table=dict(baseline='mechanical',programs=c.decisions(evidence),orders={str(i):order for i in range(4,12)})
        pools=[[dict(ok=int(j==0),eligible_value=72.*(j==0)) for j in range(8)] for i in range(8)]
        stats=c.exam(table,pools,2)
        self.assertEqual(stats['expected_random'],(.25,18.))
        self.assertEqual(stats['pool_ceiling'],(1.,72.))
        scopes=list(c.scope(table,stats,2))
        self.assertEqual(scopes[2]['programs'],91)
        self.assertEqual(scopes[2]['success_bound'],0.)
        self.assertEqual(scopes[2]['any_tie_success_bound'],1.)
        self.assertEqual(scopes[-1]['success_bound'],1.)
        self.assertEqual(scopes[-1]['distinct_allocations'],2)


if __name__=='__main__':
    unittest.main()
