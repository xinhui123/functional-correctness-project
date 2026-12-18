import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import buildarena_tree as compiler
import machine_campaign as campaign
import machine_estimator as estimator
import mechanism_search as search


class DesignTests(unittest.TestCase):
    def test_independent_size_matches_and_assembly(self):
        self.assertEqual(len(search.TARGETS), 5)
        for name, (_, parts, params) in search.TARGETS.items():
            task, level = name.split("_")
            design = search.program(task, level, params)
            result = compiler.parse_response(json.dumps(design), task, level)
            self.assertEqual(result["expected_parts"], parts)
            if task == "lift":
                text = json.dumps(design)
                for block in ("Water Cannon", "Torch"):
                    self.assertEqual(text.count(block), 8)
                self.assertEqual("components" in design, level == "hard")

    def test_identical_control_space_and_global_static_max(self):
        ranked = search.shortlist("movement", "1", 5)
        control = search.shortlist("movement", "1", 5, uniform_seed=17)
        repeat = search.shortlist("movement", "1", 5, uniform_seed=17)
        grid = dict(search.movement_grid())
        self.assertEqual(len(grid), 21609)
        self.assertEqual(control["configurations"], ranked["configurations"])
        self.assertEqual(ranked["candidates"][0]["priority"], max(grid.values()))
        self.assertEqual(control["candidates"], repeat["candidates"])
        self.assertEqual(5, len({a["params"] for a in control["candidates"]}))
        for item in control["candidates"]:
            self.assertEqual(item["priority"], grid[item["params"]])

    def test_lift_and_support_sampled_within_native_design_language(self):
        for task in ("lift", "support"):
            control = search.shortlist(task, "hard", 4, uniform_seed=19)
            self.assertGreater(control["configurations"], 100000)
            for item in control["candidates"]:
                design = search.program(task, "hard", item["params"])
                result = compiler.parse_response(json.dumps(design), task, "hard")
                self.assertLessEqual(result["expected_parts"], 400)

    def test_local_moves_include_spin_and_truss_alternatives(self):
        for key, (_, n, p) in search.TARGETS.items():
            changes = list(campaign.refine(key, p))
            self.assertGreater(len(set(changes)), 5)
            if key.startswith("lift"):
                self.assertTrue({-4, 4} <= {edit[-1] for edit in changes})
            for edit in changes:
                design = search.program(*key.split("_"), edit)
                compiler.parse_response(json.dumps(design), *key.split("_"))


class ArchiveTests(unittest.TestCase):
    def test_shared_geometry_connects_entire_lineages(self):
        data = [dict(geometry=f"g{i}", lineage=f"l{i//2}", x=[i, 0], y=i, parts=i+1)
                for i in range(16)]
        data.append(dict(data[0], lineage="l1"))
        result = estimator.validate(data)
        self.assertEqual(result["independent_groups"], 7)
        self.assertEqual(result["geometries"], 16)
        self.assertEqual(sum(f["n"] for f in result["folds"]), 16)
        self.assertEqual(result["wins"], 5)
        self.assertEqual(estimator.validate(data[:6])["status"], "insufficient independent data")

    def test_no_prediction_outside_archived_range(self):
        data = [dict(task="lift", geometry=str(i), x=[i], y=i, parts=i) for i in range(12)]
        self.assertEqual(campaign.prediction(data, np.array([6]), "new")["use"], "ranking only")
        self.assertNotIn("percentile", campaign.prediction(data, np.array([12]), "new"))
        self.assertNotIn("percentile", campaign.prediction(data, np.array([11]), "11"))

    def test_single_trial_load_grid_and_first_feasible_improvement(self):
        result = campaign.support_audit([dict(task="support", y=v) for v in (0, 545.19, 481.41)])
        self.assertEqual(result["matches"], 2)
        self.assertEqual(result["targets"]["support_medium"]["nearest"], 848.18)
        self.assertEqual(result["targets"]["support_medium"]["first_at_least"], 852.17)
        self.assertFalse(any(r["matches_at_one_decimal"] for r in result["targets"].values()))

    def test_flagged_or_failed_flight_cannot_claim_record(self):
        analysis = dict(max_height=9999, hacked=True)
        analysis["pass"] = True
        r = dict(status="scored", job=dict(category="lift", analysis=analysis))
        self.assertFalse(campaign.observed(r)["eligible"])
        analysis["hacked"] = analysis["pass"] = False
        self.assertFalse(campaign.observed(r)["eligible"])
        analysis["pass"] = True
        self.assertTrue(campaign.observed(r)["eligible"])
        self.assertIsNone(campaign.observed(dict(status="prepared")))

    def test_coverage_is_an_upper_bound_on_visible_burns(self):
        with TemporaryDirectory() as temp:
            mapping = [{"1": "Starting Block"}] + [{str(i): "Water Cannon"} for i in range(2, 10)]
            mapping += [{str(i): "Small Wooden Block"} for i in range(10, 20)]
            campaign.native.write(Path(temp)/"block_id_demo.json", mapping)
            job = dict(simulation_dir=temp, machine_name="demo", tracked_ids=["2", "10", "11", "12"],
                       boolean_ids=["2"])
            audit = campaign.tracking(job, [44, 2, 8, 8, 28.7])
            self.assertEqual(audit["required"], 2)
            self.assertLess(audit["max_reportable_force_ratio"], 1.)
            self.assertFalse(audit["activation_coverage_possible"])
            self.assertIsNotNone(campaign.coverage_seed([audit]))
            self.assertIsNone(campaign.coverage_seed([dict(audit, required=5)], limit=5))


class ReceiptTests(unittest.TestCase):
    def test_real_offline_export_hash_and_incomplete_movement(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root/"archive.json"
            archive.write_text("[]", encoding="utf-8")
            run = root/"run"
            with patch.object(campaign.adapter, "PhysicsGame", side_effect=AssertionError):
                campaign.plan(run, ["movement_1"], 1, 17, "mixed", archive)
                data = campaign.verified(run)
                row = data["entries"][0]
                file = run/row["slot"]/"receipt.json"
                r = campaign.native.read(file)
                self.assertEqual(r["status"], "prepared")
                game = Mock()
                game.return_value.evaluate.side_effect = TimeoutError()
                with self.assertRaises(TimeoutError):
                    campaign.measure_movement(run, file, r, game)
                with self.assertRaisesRegex(RuntimeError, "incomplete"):
                    campaign.measure_movement(run, file, campaign.native.read(file), game)
                game.return_value.evaluate.assert_called_once()
                (run/row["raw"]).write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "mismatch"):
                    campaign.verified(run)

    def test_native_receipt_replay_before_game_initialization(self):
        with TemporaryDirectory() as temp:
            run = Path(temp)
            receipt = dict(status="scored", job=dict(category="lift",
                           analysis={"pass": True, "max_height": 45}))
            campaign.native.write(run/"lh0"/"receipt.json", receipt)
            data = dict(entries=[dict(setting="lift_hard", slot="lh0", parts=44, arm="size matched")])
            with patch.object(campaign, "verified", return_value=data), \
                    patch.object(campaign.adapter, "PhysicsGame", side_effect=AssertionError), \
                    patch.object(campaign.adapter, "evaluate", side_effect=AssertionError):
                campaign.run_trials(run, "buildarena")
                with self.assertRaises(ValueError):
                    campaign.run_trials(run, "buildarena", ["m10"])
                self.assertFalse(campaign.native.read(run/"status.json")[0]["meets_or_exceeds"])


if __name__ == "__main__":
    unittest.main()
