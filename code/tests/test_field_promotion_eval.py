"""Offline policy replay tests. Artificial outcomes stay outside campaign data."""
import copy
import os
from pathlib import Path
import sys
import unittest

os.environ['OPENBLAS_NUM_THREADS'] = '1'
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from field_promotion_eval import (CONTROLS, FAST, compare, decide, evaluate, first_win,
                                  ledger, measure, refinement, replay_group)


def slates():
    return [dict(setting=name, kind=name, parent=.2, progress=[.3, .6, .4],
                 wins=[False, False, False], physical=[2, 1, 0],
                 ranks={'base': [0, 1, 2], 'new': [1, 0, 2]})
            for name in ('x', 'x', 'y', 'y')]


def compare_pair(rows):
    return compare(rows, {p: measure(rows, p) for p in ('base', 'new')}, 'new', 'base')


class PromotionTests(unittest.TestCase):
    def test_none_is_censored(self):
        self.assertIsNone(first_win([False] * 8))
        self.assertEqual(first_win([False, True, True]), 2)
        result = compare_pair(slates())
        self.assertIsNone(result['saved'])
        self.assertEqual(result['timed_tasks'], 0)
        self.assertAlmostEqual(result['progress'], .3)
        self.assertFalse(result['passes'])
        self.assertTrue(result['relaxed'])

    def test_parent_included_and_actual_order_separate(self):
        rows = slates()
        rows[1]['wins'][1] = True
        x = measure(rows, 'new')['by_task']['x']
        self.assertEqual((x['first'], x['actual_first'], x['budget']), (6, 7, 8))
        result = compare_pair(rows)
        self.assertEqual(result['rate'], .25)
        self.assertEqual(result['saved'], 1)
        self.assertTrue(result['passes'])

    def test_faster_with_identical_first_choice(self):
        rows = slates()
        for s in rows:
            s['ranks']['new'] = [0, 2, 1]
        rows[0]['wins'][2] = True
        result = compare_pair(rows)
        self.assertEqual(result['changed'], 0)
        self.assertEqual(result['saved'], 1)
        self.assertTrue(result['passes'])

    def test_speed_regression_blocks_progress(self):
        rows = slates()
        rows[0]['wins'][2] = True
        rows[0]['ranks']['base'] = [0, 2, 1]
        result = compare_pair(rows)
        self.assertEqual(result['saved'], -1)
        self.assertGreater(result['progress'], 0)
        self.assertFalse(result['relaxed'])

    def test_native_regression_on_one_task_blocks_net_gain(self):
        rows = slates()
        rows[0]['wins'][0] = True
        rows[2]['wins'][1] = rows[3]['wins'][1] = True
        result = compare_pair(rows)
        self.assertGreater(result['rate'], 0)
        self.assertIn('fewer top-pick wins on a task', result['veto'])
        self.assertFalse(result['relaxed'])

    def test_progress_regression_blocks_earlier_win(self):
        rows = slates()
        rows[0]['wins'][1] = True
        for s in rows:
            s['progress'][0] = .9
        self.assertFalse(compare_pair(rows)['passes'])

    def test_coverage_and_equal_task_weights(self):
        rows = slates()[:3]
        rows[2]['wins'][1] = True
        self.assertEqual(measure(rows, 'new')['rate'], .5)
        self.assertFalse(compare_pair(rows)['passes'])

    def test_full_promotion_and_recursion_checks(self):
        rows = slates()
        rows[0]['wins'][1] = True
        unique = dict(meta={'top': [1]}, changed=True)
        def gate(stage, trace, previous=False):
            comparisons = [dict(compare_pair(rows), base=b) for b in CONTROLS[stage]]
            return decide(stage, trace, comparisons, previous, 'passes')['accepted']
        self.assertTrue(gate('E1', [unique]))
        self.assertFalse(gate('E1', [dict(meta={'top': [1, 2]})]))
        self.assertFalse(gate('E2', [unique, unique]))
        self.assertFalse(gate('E2', [unique, dict(unique, changed=False)], True))
        self.assertTrue(gate('E2', [unique, unique], True))

    def test_no_promotion_from_audit_or_missing_control(self):
        with self.assertRaises(ValueError):
            decide('audit', [], [], True, 'relaxed')
        with self.assertRaises(ValueError):
            decide('E1', [], [{'base': 'U0'}], True, 'passes')

    def test_same_controls_veto_even_relaxed(self):
        rows = slates()
        result = compare_pair(rows)
        for s in rows:
            s['ranks']['new'] = s['ranks']['base']
        identical = compare_pair(rows)
        self.assertFalse(identical['relaxed'])
        decision = decide('E1', [dict(meta={'top': [1]})],
                          [dict(result, base='U0'), dict(identical, base='tuning1')], False, 'relaxed')
        self.assertFalse(decision['accepted'])


@unittest.skipUnless(all((FAST / p / 'ledger.sqlite').is_file() for p in ('free2', 'fa2', 'free4')),
                     'Local campaign ledgers unavailable')
class CampaignTests(unittest.TestCase):
    def test_real_winner_and_shared_ranking(self):
        pilot, _ = evaluate(FAST / 'fa2', False)
        metrics = pilot['waves']['audit']['metrics']
        first = [metrics[p]['by_task']['fly/fly_level1']['first'] for p in ('U0', 'U1', 'U2', 'B')]
        self.assertEqual(first, [2, 2, 2, 3])
        self.assertEqual(metrics['U0']['by_task']['fly/fly_level1']['actual_first'], 4)
        self.assertEqual(set(pilot['retained'].values()), {'U0'})

    def test_free_build_and_separate_refinement(self):
        result, _ = evaluate(FAST / 'free2', True)
        self.assertEqual(set(result['retained'].values()), {'U0'})
        self.assertEqual(sum(x['starts'] for x in result['waves'].values()), 72)
        e2 = result['waves']['E2']
        self.assertAlmostEqual(e2['comparisons'][0]['progress'], .011079382126)
        self.assertTrue(e2['comparisons'][0]['relaxed'])
        self.assertEqual(e2['metrics']['U2'], e2['metrics']['disabled'])
        self.assertEqual(e2['metrics']['U2'], e2['metrics']['tuning2'])
        self.assertIsNone(e2['comparisons'][0]['saved'])
        self.assertEqual(sorted(x['first'] for x in refinement(FAST / 'free4').values()), [2, 5, 10])

    def test_missing_or_changed_labels_and_late_decisions_fail_closed(self):
        log = ledger(FAST / 'free2')
        positions = {k: i for i, k in enumerate(log)}
        group = log['pairs/E1-0-10']
        partial = copy.deepcopy(group)
        partial['kids'].pop()
        with self.assertRaises(ValueError):
            replay_group(log, positions, partial, True)
        corrupt = copy.deepcopy(group)
        corrupt['kids'][0]['win'] = True
        with self.assertRaises(ValueError):
            replay_group(log, positions, corrupt, True)
        positions['choose/E1-0-10'] = len(log)
        with self.assertRaises(ValueError):
            replay_group(log, positions, group, True)


if __name__ == '__main__':
    unittest.main()
