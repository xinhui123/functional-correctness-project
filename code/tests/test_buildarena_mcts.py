import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import buildarena_mcts as mcts
import buildarena_mcts_campaign as campaign
import buildarena_mcts_physics as physics
import buildarena_tree as compiler
from buildarena_mcts_design import LEVELS, TASKS, TaskSpace


def outcome(proposal):
    # A deterministic test double, never an experiment score.
    score = int(proposal.key[:6], 16) / 16**6
    parts = len(proposal.design.get("nodes", [])) or 7
    return dict(passed=score > .65, reward=score, parts=parts, flagged=False,
                route={"route_complete": False})


class SearchTests(unittest.TestCase):
    def test_replay_real_tree_and_flat_random(self):
        calls = []
        def fake(n, slot, p):
            calls.append((n, slot, p.key))
            return {"status":"scored", "result":outcome(p)}
        def run(arm):
            return campaign.run_search(TaskSpace("support", "hard"), arm, 441, [], 8, fake)
        fixed = run("fixed_rule")
        self.assertEqual(fixed, run("fixed_rule"))
        self.assertTrue(fixed["complete"])
        self.assertGreater(max(r["tree_depth"] for r in fixed["trace"]), 1)
        self.assertNotEqual(fixed["final_weights"], mcts.INITIAL)
        self.assertEqual(run("static_heuristic")["final_weights"], mcts.INITIAL)
        self.assertTrue(all(row["tree_depth"] == 0 for row in run("random")["trace"]))

    def test_rule_memory_and_mutations(self):
        x = (1., -.7, .4, .1)
        immediate = mcts.update(mcts.INITIAL, {}, [], x, 1.)
        state = {}
        smoothed = mcts.update(mcts.INITIAL, state, ["ema85"], x, 1.)
        self.assertNotEqual(immediate, smoothed)
        self.assertNotEqual(mcts.update(smoothed, state, ["ema85"], x, .1),
                            mcts.update(smoothed, {}, ["ema85"], x, .1))
        rng, rule = random.Random(77), []
        for _ in range(100):
            mutated = mcts.mutate(rule, rng)
            self.assertNotEqual(mutated, rule)
            self.assertLessEqual(len(mutated), 4)
            rule = mutated
        with self.assertRaises(ValueError):
            mcts.update(mcts.INITIAL, {}, ["unknown"], x, 1.)

    def test_trees_validate_at_all_levels_and_transport_controls(self):
        for task in TASKS:
            for level in LEVELS:
                space = TaskSpace(task, level)
                search = mcts.Search(space, "fixed_rule", 39)
                with self.subTest(task=task, level=level):
                    valid = 0
                    for _ in range(12):
                        p = search.propose()
                        if p.design is None:
                            search.observe(p, 0., learn=False)
                            continue
                        compiled = compiler.parse_response(json.dumps(p.design), task, level)
                        self.assertGreater(compiled["expected_parts"], 1)
                        if task == "transport" and level == "hard":
                            self.assertEqual({"outbound","return"}, {s["motion_action"] for s in p.design["control_sequence"]})
                        if task == "lift" and level == "hard":
                            self.assertEqual(set(p.design["components"]), {"engine","chassis"})
                        search.observe(p, .43)
                        valid += 1
                        if valid == 3:
                            break
                    self.assertEqual(valid, 3)

    def test_canonical_key_and_control_identity(self):
        wood = lambda i, face: dict(id=i, block="Small Wooden Block", parent=1, face=face)
        a = {"nodes":[{"id":1}, wood(2,"west"), wood(3,"east")]}
        b = {"nodes":[{"id":1}, wood(2,"east"), wood(3,"west")]}
        self.assertEqual(mcts.design_key(a), mcts.design_key(b))
        a["control_sequence"] = [{"time": 1}]
        self.assertNotEqual(mcts.design_key(a), mcts.design_key(b))

    def test_native_progress_and_ordered_route(self):
        rows = [["0","ID_Ballast","0","99","0"], ["1","ID_Ballast","10","99","10"],
                ["2","ID_Ballast","0","99","0"], ["1","ID_1","6","99","3"]]
        outward = mcts.transport_route(rows[:2], "ID_Ballast", "hard")
        both = mcts.transport_route(rows, "ID_Ballast", "hard")
        self.assertEqual((outward["route_complete"],outward["progress"]), (False,.5))
        self.assertEqual((both["returned_at"],both["progress"]), (2.,1.))
        with self.assertRaises(ValueError):
            mcts.transport_route(rows, "missing", "hard")
        failed = mcts.objective("support","hard",dict(hold_time_above_threshold=1.99, **{"pass":False}),15,48)
        passed = mcts.objective("support","hard",dict(hold_time_above_threshold=2., **{"pass":True}),40,48)
        self.assertGreater(passed["reward"], failed["reward"])

    def test_missing_launches_do_not_promote_and_rejections_are_bounded(self):
        space = TaskSpace("support", "soft")
        rejected = campaign.run_search(space,"uct",22,[],2,lambda *args: {"status":"invalid"})
        self.assertFalse(rejected["complete"])
        self.assertEqual(rejected["launches"], 0)
        self.assertEqual(len(rejected["trace"]), 2*campaign.PROPOSALS_PER_SLOT)
        missing = campaign.run_search(space,"evolved_rule",22,["sign"],2,lambda *args: {"status":"unscored"})
        self.assertEqual((missing["launches"], missing["scored"]), (2, 0))
        self.assertEqual(campaign.select([], ["sign"], missing, rejected)[0], [])


class ProtocolTests(unittest.TestCase):
    def test_budget_and_test_scores_cannot_select_rule(self):
        self.assertEqual(campaign.budget(10,4), dict(development_launches=240, l3_launches=600,
                         total_launches=840, simulated_seconds=20760, api_usd=0))
        config = {"seed":7,"cycles":2,"rollouts":2}
        def sequence(root, test_pass):
            rule = []
            result = []
            def fake(run, directory, space, proposal, tracking_seed):
                r = outcome(proposal)
                if space.level == "hard":
                    r.update(passed=test_pass, reward=float(test_pass))
                return {"status":"scored", "result":r}
            for cycle in (1,2):
                rule = campaign.run_cycle(root,config,"support",cycle,rule,fake,False)
                result.append(rule)
            self.assertEqual(rule, campaign.run_cycle(root, config,"support",2,result[0],
                                                       Mock(side_effect=AssertionError("Repeated rollout")),False))
            return result
        with tempfile.TemporaryDirectory() as aa, tempfile.TemporaryDirectory() as bb:
            self.assertEqual(sequence(Path(aa),True), sequence(Path(bb),False))

    def test_completed_native_capture_scored_once_after_interruption(self):
        with tempfile.TemporaryDirectory() as td:
            run = Path(td)
            directory, raw = run/"p001", run/"native_raw.txt"
            space = TaskSpace("lift","hard")
            proposal = mcts.Search(space,"uct",451).propose()
            stage = {"status":"prepared","directory":str(run),"parts":9}
            def measure(job, commit):
                commit(str(raw))
                raw.write_text("test capture", encoding="utf-8")
                raise KeyboardInterrupt
            game = Mock()
            game.measure.side_effect = measure
            def prepare(*args):
                directory.mkdir()
                return stage
            with patch.object(physics, "prepare", side_effect=prepare), patch.object(physics,"score",return_value=outcome(proposal)) as score:
                with self.assertRaises(KeyboardInterrupt):
                    physics.evaluate(run, directory, space, proposal, 127, lambda:game)
                for _ in range(2):
                    receipt = physics.evaluate(run, directory, space, proposal, 127, Mock(side_effect=AssertionError))
                    self.assertEqual(receipt["status"], "scored")
                self.assertEqual(score.call_count,1)
                self.assertEqual(game.measure.call_count,1)
                with self.assertRaisesRegex(ValueError,"diverged"):
                    physics.evaluate(run, directory, space, proposal, 128, Mock(side_effect=AssertionError))


if __name__ == "__main__":
    unittest.main()
