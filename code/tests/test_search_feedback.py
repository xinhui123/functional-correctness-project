from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import search_feedback as f


class Feedback(unittest.TestCase):
    def parents(self):
        return [dict(parent=str(i),params=[6-i,2,5-i,3,175,-5,-4],outcome=dict(eligible=i!=1,score=s))
                for i,s in enumerate((6000,11000,9000,5000))]

    def test_verified_before_flagged_and_siblings(self):
        rows=self.parents()
        choices=f.select("lift",rows,1)
        self.assertEqual([p["parent"] for p in choices[:2]],["2","0"])
        self.assertEqual(len(choices),len({tuple(p["params"]) for p in choices}))
        self.assertTrue(all(p["params"] not in [r["params"] for r in rows] for p in choices))
        rows[2]["outcome"]["score"]=100
        self.assertEqual(f.select("lift",rows,1)[0]["parent"],"0")

    def test_no_invented_evidence(self):
        rows=self.parents()
        for row in rows[1:]:
            row['outcome']=None
        with self.assertRaises(ValueError):
            f.select("lift",rows,2)

    def test_bridge_filter_and_tiebreak(self):
        rows=[dict(parent=str(i),params=[12,6,5,i,3,4,0,1,1],hold_s=1+i*.2,
              outcome=dict(score=0,eligible=False)) for i in range(2)]
        choices=f.select("support",rows,2)
        self.assertEqual(choices[0]["parent"],"1")
        self.assertTrue(all(len(f.support_program(c["params"])["nodes"])<=400 for c in choices))
