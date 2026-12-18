import itertools
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import machine_search_preview as search


class PreviewTests(unittest.TestCase):
    def test_branch_merges_and_edit_replay(self):
        for root in (search.Bridge(), search.Car()):
            ranked, trace = search.beam(root, depth=5, width=6)
            self.assertEqual(len(ranked), len({state for state, _ in ranked}))
            self.assertTrue(any(row["duplicates"] for row in trace))
            self.assertTrue(all(row["kept"] <= 6 for row in trace))
            for state, path in ranked:
                node = root
                for action in path:
                    node = dict(node.moves())[action]
                self.assertEqual(node, state)
                self.assertLessEqual(len(path), 5)

    def test_best_static_priority_matches_small_exhaustive_grid(self):
        # This tests the ordering of our small examples, never a physical optimum.
        bridges = (search.Bridge(*p) for p in itertools.product(range(10, 13), (False, True), (False, True)))
        cars = (search.Car(*p) for p in itertools.product(range(1, 6), range(1, 6), (False, True)))
        for root, grid in ((search.Bridge(), bridges), (search.Car(), cars)):
            best = max(state.priority() for state in grid if state.complete())
            ranked, _ = search.beam(root, depth=5, width=6)
            self.assertEqual(ranked[0][0].priority(), best)

    def test_partial_bridges_are_never_sent_for_validation(self):
        compiler = Mock(side_effect=AssertionError("premature export"))
        result = search.preview(search.Bridge(), width=6, depth=1, limit=2, compiler=compiler)
        self.assertEqual(result["shortlist"], [])
        compiler.assert_not_called()

    def test_rejection_does_not_consume_slot_or_mask_errors(self):
        compiler = Mock(side_effect=[None, 19, 15])
        result = search.preview(search.Car(), width=6, depth=5, limit=2, compiler=compiler)
        self.assertEqual(result["native_rejections"], 1)
        self.assertEqual([r["parts"] for r in result["shortlist"]], [19, 15])
        with self.assertRaisesRegex(RuntimeError, "I/O"):
            search.preview(search.Car(), width=2, depth=1, limit=1,
                           compiler=Mock(side_effect=RuntimeError("I/O error")))

    def test_native_exports_match_designed_parts(self):
        for root in (search.Bridge(), search.Car()):
            result = search.preview(root, width=6, depth=5, limit=2)
            designs = result["shortlist"]
            self.assertEqual(len({item["program_sha256"] for item in designs}), 2)
            self.assertEqual(len({type(root)(**item["parameters"]).family() for item in designs}), 2)
            for item in designs:
                program = item["program"]
                nodes = program["nodes"] if isinstance(root, search.Bridge) else program
                self.assertEqual(len(nodes), item["parts"])
                self.assertNotIn("score", item)

    def test_invalid_budgets(self):
        for width, depth, limit in ((0, 1, 1), (1, -1, 1), (1, 1, 0)):
            with self.assertRaises(ValueError):
                search.preview(search.Car(), width=width, depth=depth, limit=limit)


if __name__ == "__main__":
    unittest.main()
