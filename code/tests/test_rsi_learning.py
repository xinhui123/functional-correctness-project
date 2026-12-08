from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))

import buildarena_tree
import rsi_improver as improver
import rsi_learning as learning
import rsi_skills


FAILURE = {'pass': False, 'max_height': 61, 'elevation_change': -2}


def frame(sides):
    nodes = [{'id': 1}]
    for side in sides:
        lower = len(nodes)+1
        nodes.extend([dict(id=lower, block='Small Wooden Block', parent=1, face=side),
                      dict(id=lower+1, block='Small Wooden Block', parent=lower, face='up')])
    return dict(operations=buildarena_tree.compile_tree(nodes), expected_parts=len(nodes),
                construction_tree={'nodes': nodes})


def row(identifier, stratum, verdict='support', effect=1):
    return dict(id=identifier, topic='brace', stratum=stratum, verdict=verdict, effect=effect)


class LearningTests(unittest.TestCase):
    def setUp(self):
        before = frame(('south', 'north'))
        repaired = deepcopy(before)
        repaired['operations'].insert(-1, dict(op='connect_blocks', params=dict(
            block_a=3, face_a='south', block_b=4, face_b='north', connector='Brace')))
        repaired['expected_parts'] += 1
        self.skill = learning.extract_skill(before, repaired)
        self.library = learning.new_library()
        observed = dict(row('found', 'archive'), origin='discovery', program=self.skill)
        case, trace = learning.nominate(self.library, [observed])
        self.key = learning.remember(self.library, case, trace)

    def test_learns_an_edit_and_rebinds_after_independent_admission(self):
        target = frame(('north', 'south'))
        args = (target, FAILURE, 'lift', 'medium')
        self.assertIsNone(learning.select_active(self.library, *args))
        with self.assertRaisesRegex(ValueError, 'cannot qualify'):
            learning.record_result(self.library, self.key, 'discovery', 'archive', True)
        self.assertFalse(learning.record_result(self.library, self.key, 'test1', 'score1', True))
        self.assertFalse(learning.record_result(self.library, self.key, 'test1', 'score1', True))
        self.assertTrue(learning.record_result(self.library, self.key, 'test2', 'score2', True))
        key, patched, _ = learning.select_active(self.library, *args)
        self.assertEqual(key, self.key)
        edge = patched['operations'][-2]['params']
        self.assertEqual((edge['block_a'], edge['block_b']), (5, 2))
        self.assertEqual(patched['operations'], buildarena_tree.compile_tree(patched['construction_tree']['nodes']))
        self.assertEqual((patched['expected_parts'], target['expected_parts']), (6, 5))
        self.assertEqual(self.library['release'], 1)
        self.assertFalse(learning.record_result(self.library, self.key, 'test3', 'score3', False))
        self.assertIsNone(learning.select_active(self.library, *args))
        self.assertEqual(self.library['release'], 2)

    def test_mixed_control_or_geometry_rewrite_is_not_learned_as_brace(self):
        parent = frame(('south', 'north'))
        edited = deepcopy(parent)
        edited['operations'][1]['params']['face'] = 'east'
        with self.assertRaises(rsi_skills.Inapplicable):
            learning.extract_skill(parent, edited)


class SelfEditTests(unittest.TestCase):
    def test_successor_executes_its_changed_graph_to_generate_next_edit(self):
        cases = [row('p01', 'narrow'), row('p02', 'narrow'),
                 row('n01', 'wide', 'counterexample', 0)]
        queries = [
            [row('a01', 'narrow'), row('a02', 'narrow'), row('a03', 'wide', 'counterexample', 0)],
            [row('b01', 'short'), row('b02', 'short'), row('b03', 'long')],
        ]

        def nominate(target, selected):
            if any(c['verdict'] == 'counterexample' for c in selected):
                step, op = 'breadth', 'distinct_strata'
            else:
                step, op = 'contrast', 'with_counterexample'
            source = target['graph']['nodes']['shortlist']['input']
            return dict(base_sha256=target['base_sha256'], put_nodes={
                step: dict(op=op, input=source),
                'shortlist': dict(op='take', input=step, limit=2)})

        def score(program):
            return sum(len({c['stratum'] for c in improver.propose(
                program, {'kind': 'skill'}, examples, lambda target, selected: selected)[0]})
                for examples in queries)

        def qualify(parent, child):
            return score(child) > score(parent)

        library = learning.new_library()
        seed = deepcopy(library['policy'])
        m0 = score(seed)
        first = learning.revise_policy(library, cases, nominate, qualify)
        m1 = score(library['policy'])
        second_target = dict(kind='policy', graph=deepcopy(library['policy']),
                             base_sha256=improver.digest(library['policy']))
        bypass_edit, _ = improver.propose(seed, second_target, cases, nominate)
        second = learning.revise_policy(library, cases, nominate, qualify)
        self.assertEqual((m0, m1, score(library['policy'])), (2, 3, 4))
        self.assertEqual((first['outcome'], second['outcome']), ('accepted', 'accepted'))
        self.assertEqual(second['actor_sha256'], first['candidate_sha256'])
        self.assertEqual(second['target_sha256'], second['actor_sha256'])
        self.assertIn('contrast', second['executed_nodes'])
        self.assertEqual(second['selected_cases'], ['p01', 'n01'])
        self.assertIn('contrast', bypass_edit['put_nodes'])
        self.assertIn('breadth', second['edit']['put_nodes'])

    def test_rejected_patch_retains_parent_and_stale_patch_is_invalid(self):
        parent = deepcopy(improver.SEED)
        patch = dict(base_sha256=improver.digest(parent), put_nodes={
            'rank': dict(op='distinct_strata', input='cases')})
        candidate, trace = improver.self_edit(parent, [], lambda *_: patch, lambda *_: False)
        self.assertEqual(candidate, parent)
        self.assertEqual(trace['outcome'], 'rejected')
        patch['base_sha256'] = 'stale'
        with self.assertRaisesRegex(ValueError, 'stale'):
            improver.self_edit(parent, [], lambda *_: patch, lambda *_: True)


if __name__ == '__main__':
    unittest.main()
