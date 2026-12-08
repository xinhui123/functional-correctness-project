from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import buildarena_tree as tree
import rsi_skills as skills


def frame():
    nodes = [
        {'id': 1},
        dict(id=2, block='Small Wooden Block', parent=1, face='north'),
        dict(id=3, block='Small Wooden Block', parent=2, face='up'),
        dict(id=4, block='Small Wooden Block', parent=1, face='east'),
        dict(id=5, block='Small Wooden Block', parent=1, face='south'),
        dict(id=6, block='Small Wooden Block', parent=5, face='up'),
    ]
    return dict(name='frame', summary='Four frame anchors and a side block',
                expected_parts=len(nodes), operations=tree.compile_tree(nodes))


class BraceSkillTests(unittest.TestCase):
    def setUp(self):
        self.library = skills.load_library()
        self.parent = frame()
        self.analysis = {'pass': False, 'max_height': 40, 'elevation_change': -1}

    def test_binds_by_attachment_role_and_preserves_parent(self):
        snapshot = deepcopy(self.parent)
        roles = skills.select(self.parent, self.analysis, self.library, 'lift', 'medium')
        self.assertEqual(roles, dict(root=1, south_lower=5, south_upper=6,
                                    north_lower=2, north_upper=3))
        full = skills.make_variant(self.parent, self.library, roles, 'full')
        self.assertEqual(full['operations'][:-5], snapshot['operations'][:-1])
        self.assertEqual(full['operations'][-1], snapshot['operations'][-1])
        self.assertEqual(full['expected_parts'], 10)
        self.assertEqual([(op['params']['block_a'], op['params']['block_b'])
                          for op in full['operations'][-5:-1]], [(6, 3), (5, 2), (6, 2), (3, 5)])
        self.assertEqual(self.parent, snapshot)

    def test_keeps_native_tree_and_compiled_operations_in_sync(self):
        nodes = [{'id': 1}]
        for i, operation in enumerate(self.parent['operations'][1:-1], 2):
            p = operation['params']
            nodes.append(dict(id=i, block=p['new_block'], parent=p['base_block'], face=p['face']))
        self.parent['construction_tree'] = {'nodes': nodes}
        roles = skills.bind_roles(self.parent, self.library)
        for name in ('ties', 'diagonals'):
            candidate = skills.make_variant(self.parent, self.library, roles, name)
            self.assertEqual(candidate['operations'], tree.compile_tree(candidate['construction_tree']['nodes']))
            self.assertEqual(candidate['expected_parts'], 8)
        self.assertEqual(len(self.parent['construction_tree']['nodes']), 6)

    def test_abstains_on_ambiguous_or_already_braced_frame(self):
        roles = skills.bind_roles(self.parent, self.library)
        braced = skills.make_variant(self.parent, self.library, roles, 'ties')
        with self.assertRaisesRegex(skills.Inapplicable, 'already contains'):
            skills.bind_roles(braced, self.library)
        self.parent['operations'].insert(-1, deepcopy(self.parent['operations'][1]))
        self.parent['expected_parts'] += 1
        with self.assertRaisesRegex(skills.Inapplicable, '2 matching'):
            skills.bind_roles(self.parent, self.library)

    def test_failure_and_scope_gates(self):
        with self.assertRaisesRegex(skills.Inapplicable, 'Lift L2'):
            skills.select(self.parent, self.analysis, self.library, 'lift', 'hard')
        for metric, value in (('pass', True), ('max_height', 3), ('elevation_change', 5)):
            with self.subTest(metric=metric), self.assertRaisesRegex(skills.Inapplicable, 'failure'):
                skills.select(self.parent, dict(self.analysis, **{metric: value}), self.library, 'lift', 'medium')


if __name__ == '__main__':
    unittest.main()
