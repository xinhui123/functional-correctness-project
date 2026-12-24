"""Checks on chronological caps, flags and independent result interpretation."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import budget_sensitivity as b
from package_study import overview
from study_review import describe, link


class ResultChecks(unittest.TestCase):
    def test_single_edit_means_one_changed_parameter(self):
        from edit_review import edit
        self.assertEqual(edit((1,2),(1,7)),1)
        self.assertIsNone(edit((1,2),(1,2)))
        self.assertIsNone(edit((1,2),(3,4)))
        with self.assertRaises(ValueError):
            edit((1,2),(3,))

    def test_training_rejects_mixed_trackers(self):
        import geometry_learning as learn
        from unittest.mock import patch
        entry={'slot':'lh0','setting':'lift_hard'}
        with patch.object(learn.campaign,'verified',return_value={'entries':[entry]}) as plan, \
                patch.object(learn.native,'read',side_effect=[{'keys':[],'geometries':[]},{'tracking_seed':63}]):
            with self.assertRaisesRegex(ValueError,'Unexpected tracking seed'):
                learn.read_training('lift')
        self.assertEqual(plan.call_args.args[0],learn.BASE/'n1'/'lu')

    def test_order_and_eligibility(self):
        data = [(4,900.,True,'later'),(1,None,False,'flag'),(3,13.,False,'drift')]
        row = b.capped(data, [(0,14.,True,'ok'),(1,0.,False,'zero')], 2)
        self.assertEqual(row['search_trials'],'flag|drift')
        self.assertEqual(row['peak_leader'],'sol')
        self.assertEqual(row['search_goal_hits'],0)
        self.assertEqual(row['search_metric_n'],1)
        self.assertEqual(row['sol_metric_n'],2)

    def test_none_and_zero(self):
        self.assertEqual(b.compare(None,None),'neither')
        self.assertEqual(b.compare(0.,None),'search')
        self.assertEqual(b.compare(None,0.),'sol')
        self.assertEqual(b.compare(0.,0.),'tie')

    def test_smaller_is_better_for_target(self):
        self.assertEqual(b.compare(3.,4.,lower=True),'search')
        values=[{'score':v} for v in [3.,None,0.,21.,float('nan')]]
        self.assertEqual(overview.best(values,lower=True)['score'],0.)
        self.assertEqual(overview.best(values)['score'],21.)

    def test_fail_on_unorderable_history(self):
        x = (1,23.,True,'foo')
        with self.assertRaises(ValueError):
            b.capped([x,x],[x],1)
        with self.assertRaises(ValueError):
            b.capped([x],[x],2)
        with self.assertRaises(ValueError):
            b.moment('2026-12-22T12:12:00')

    def test_field_labels_and_local_links(self):
        self.assertEqual(describe('car_level5'),'Movement L5')
        self.assertEqual(describe('cogplate_level0'),'Gearing L0')
        with self.assertRaises(ValueError):
            link('../unknown.bsg','invalid')
        self.assertEqual(link('', '<text>'),'&lt;text&gt;')


if __name__=='__main__':
    unittest.main()
