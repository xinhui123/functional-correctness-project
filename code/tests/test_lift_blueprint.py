"""Offline checks for the user-provided Lift blueprint and scorer. No game calls."""
from contextlib import nullcontext
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import lift_blueprint as replay


def fixture_receipt(design="chiral"):
    folder, source, _ = replay.DESIGNS[design]
    for p in (folder/"source.bsg", source):
        if p.is_file():
            return p
    raise unittest.SkipTest("The local source blueprint is unavailable.")


def sample_log(r):
    # A synthetic brace keeps rising after the rest of the machine stops climbing.
    mid = r["job"]["id"]
    text = [f"MATRIX_BEGIN {mid}"]
    for index in range(1, 751):
        t = index/25
        for name, k in r["types"].items():
            if k == 56:
                text.append(f"{t:.2f}, ID_{name}, true")
            y = min(t, 10)*10 if name != "35" else t*10
            text.append(f"{t:.2f}, ID_{name}, 0.00, {y:.2f}, 0.00")
    return "\n".join([*text, "MATRIX_END "+mid])


class BlueprintTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run = Path(tmp.name)/"trial"
        self.r = replay.prepare(self.run, fixture_receipt())

    def test_transforms_and_braces_match_the_source_exactly(self):
        self.check_geometry(self.run, self.r, 44)

    def test_sandbox_preserves_every_setting_except_unique_telemetry_id(self):
        for name, target in (("chiral", 9004.7), ("xbrace", 9444.3)):
            source = fixture_receipt(name)
            old_run = self.run.parent/("old_"+name)
            new_run = self.run.parent/("new_"+name)
            old = replay.prepare(old_run, source)
            new = replay.prepare(new_run, source, replay.BARREN)
            self.assertEqual(new["declared_target_m"], target)
            self.assertEqual(old["samples"], new["samples"])
            a, b = old["job"], new["job"]
            self.assertNotEqual(a["id"], b["id"])
            original = Path(a["prepared_bsg"]).read_bytes()
            new_bytes = Path(b["prepared_bsg"]).read_bytes()
            self.assertEqual(original.replace(a["id"].encode(), b["id"].encode()), new_bytes)
            with self.assertRaises(ValueError):
                replay.verified(new_run, replay.EDITOR)
            with self.assertRaises(ValueError):
                replay.prepare(old_run, source, replay.BARREN)

    @patch.object(replay, "editor_panel_visible", return_value=False)
    def test_sandbox_never_reloads_editor_even_on_retry(self, panel):
        adapter = replay.BarrenGame.__new__(replay.BarrenGame)
        adapter.bridge = Mock()
        adapter.bridge.command.return_value = dict(simulating='false',scene=dict(name='BARREN EXPANSE',editor=False,ready=True,dirty=False))
        adapter.run = self.run
        adapter.game = Mock()
        with patch.object(replay.PhysicsGame, "level", side_effect=AssertionError("Editor load")):
            for attempt in range(2):
                adapter.loaded_environment = None
                adapter.level(replay.BARREN)
                self.assertEqual(adapter.loaded_environment, replay.BARREN)
            with self.assertRaises(ValueError):
                adapter.level(replay.EDITOR)
        self.assertEqual(adapter.game.screenshot.call_count, 2)
        self.assertEqual(panel.call_count, 2)
        adapter.game.click.assert_not_called()

    def test_editor_screen_stops_before_import(self):
        adapter = replay.BarrenGame.__new__(replay.BarrenGame)
        adapter.bridge = Mock()
        adapter.bridge.command.return_value = dict(simulating='false',scene=dict(name='BARREN EXPANSE',editor=False,ready=True,dirty=False))
        adapter.run = self.run
        adapter.loaded_environment = None
        adapter.game = Mock()
        with patch.object(replay, "editor_panel_visible", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "LEVEL EDITOR detected"):
                adapter.level(replay.BARREN)
        self.assertIsNone(adapter.loaded_environment)
        adapter.game.click.assert_not_called()

    def test_recorded_editor_screens_and_playground_menu(self):
        old = replay.ROOT / "outputs/fast/barren"
        for name in ("chiral", "xbrace"):
            shots = list((old / name / "physics_evaluation").glob("selected_scene_*.png"))
            if not shots:
                self.skipTest("Archived editor screen unavailable.")
            self.assertTrue(replay.editor_panel_visible(shots[0]))
        self.assertFalse(replay.editor_panel_visible(replay.ROOT / "baseline/BuildArena/asset/sandbox.png"))

    def test_pair_directory_isolated_and_reusable(self):
        target = self.run.parent / "new-pair"
        argv = ["replay", "prepare", "--scene", "barren", "--design", "both", "--directory", str(target)]
        with patch.object(sys, "argv", argv), patch.object(replay, "report"):
            replay.main()
            saved = [(target / name / "receipt.json").read_bytes() for name in replay.DESIGNS]
            self.assertNotEqual(saved[0], saved[1])
            replay.main()
            self.assertEqual(saved, [(target / name / "receipt.json").read_bytes() for name in replay.DESIGNS])
            argv[1] = "run"
            with patch.object(replay, "execute") as execute:
                replay.main()
            self.assertEqual([c.args for c in execute.call_args_list],
                             [((target / name).resolve(), replay.BARREN) for name in replay.DESIGNS])

    def test_sandbox_scoring_recovers_one_flight_without_starting_another(self):
        folder = self.run.parent/"barren"
        r = replay.prepare(folder, fixture_receipt(), replay.BARREN)
        raw = folder/"capture.txt"
        raw.write_text(sample_log(r), encoding="utf-8")
        def finish(job, commit):
            self.assertEqual(job["environment"], replay.BARREN)
            commit(str(raw))
        with patch.object(replay.profile, "use", return_value=nullcontext()), \
                patch.object(replay, "keep_desktop_awake", return_value=nullcontext()), \
                patch.object(replay, "PhysicsGame", side_effect=AssertionError("Editor")), \
                patch.object(replay, "BarrenGame") as sandbox:
            sandbox.return_value.__enter__.return_value.measure.side_effect = finish
            result = replay.execute(folder, replay.BARREN)
            self.assertEqual(result["status"], "scored")
            self.assertEqual(replay.execute(folder, replay.BARREN)["raw_sha256"], result["raw_sha256"])
            sandbox.assert_called_once()

    def check_geometry(self, folder, receipt, count):
        before = ET.parse(folder/"source.bsg")
        after = ET.parse(receipt["job"]["prepared_bsg"])
        self.assertEqual(ET.tostring(before.find("Global")), ET.tostring(after.find("Global")))
        self.assertEqual(len(after.findall("Blocks/Block")), count)
        for old, new in zip(before.findall("Blocks/Block"), after.findall("Blocks/Block"), strict=True):
            self.assertEqual(old.attrib, new.attrib)
            self.assertEqual(ET.tostring(old.find("Transform")), ET.tostring(new.find("Transform")))
            for item in old.find("Data"):
                self.assertEqual(ET.tostring(item), ET.tostring(new.find(f"Data/Vector3[@key='{item.get('key')}']")))
            if new.get("id") == "56":
                self.assertEqual(new.findtext("Data/StringArray[@key='bmt-shoot']/String"), "Alpha1")
                self.assertEqual(new.findtext("Data/Single[@key='bmt-strength']"), "4")
        self.assertEqual(len(receipt["job"]["boolean_ids"]), 8)
        self.assertEqual(receipt["samples"], {"63": ["30","20","18","32"], "17": ["35","28","21","25"]})
        lua = after.findtext("./Data/StringArray[@key='lua_data']")
        self.assertIn("frame_count >= 3000", lua)
        self.assertIn("if current_time >= 2.0 then alpha1.start()", lua)
        self.assertEqual(lua.count("matrix_emit(string.format"), 2)

    def test_xbrace_unchanged_and_both_projections_miss_cannons(self):
        folder = self.run.parent/"xbrace"
        r = replay.prepare(folder, fixture_receipt("xbrace"))
        self.check_geometry(folder, r, 52)
        self.assertEqual(r["declared_target_m"], 9444)
        self.assertEqual(list(r["types"].values()).count(7), 25)
        for ids in r["samples"].values():
            self.assertTrue(set(ids).isdisjoint(r["job"]["boolean_ids"]))
        rows = replay.validate(sample_log(r), r["job"])
        self.assertEqual(len(rows), 45000)
        scores = replay.analyze(folder, r, rows)["scores"]
        for label in ("63", "17"):
            self.assertTrue(scores[label]["passed"])
            self.assertTrue(scores[label]["flagged"])
            self.assertEqual(scores[label]["active_cannons"], 0)
        self.assertFalse(scores["all"]["flagged"])
        self.assertEqual(scores["all"]["active_cannons"], 8)

    def test_prevent_design_mixup_and_preflight_both_before_first_launch(self):
        with self.assertRaisesRegex(ValueError, "Source differs"):
            replay.prepare(self.run, fixture_receipt("xbrace"))
        with patch.object(sys, "argv", ["replay", "run", "--design", "both"]), \
                patch.object(replay, "verified", return_value=self.r), \
                patch.object(replay, "execute", side_effect=AssertionError("No UI")):
            with self.assertRaisesRegex(ValueError, "does not match xbrace"):
                replay.main()

    def test_both_processes_the_two_prepared_designs_in_order(self):
        second = self.run.parent/"xbrace"
        x = replay.prepare(second, fixture_receipt("xbrace"))
        with patch.object(sys, "argv", ["replay", "run", "--design", "both"]), \
                patch.object(replay, "verified", side_effect=[self.r, x]), \
                patch.object(replay, "execute", side_effect=[self.r, x]) as execute, \
                patch.object(replay, "report"):
            replay.main()
        self.assertEqual([c.args[0] for c in execute.call_args_list],
                         [replay.DESIGNS[name][0].parent / "verified_sky" / name for name in ("chiral", "xbrace")])
        self.assertTrue(all(c.args[1] == replay.BARREN for c in execute.call_args_list))

    def test_altered_source_and_prepared_machine_rejected(self):
        with self.assertRaises(ValueError):
            replay.render(b"<Machine/>", self.r["job"]["id"])
        Path(self.r["job"]["prepared_bsg"]).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            replay.verified(self.run)

    def test_recover_complete_capture_no_ui_and_no_repeat(self):
        f = self.run/"fixture.txt"
        f.write_text(sample_log(self.r), encoding="utf-8")
        self.r.update(status="launched", native_raw=str(f))
        replay.native.write(self.run/"receipt.json", self.r)
        with patch.object(replay, "PhysicsGame", side_effect=AssertionError("No UI")):
            r = replay.execute(self.run)
            self.assertEqual(replay.execute(self.run)["status"], "scored")
        self.assertEqual(r["rows"], 39000)
        scores = r["result"]["scores"]
        self.assertEqual(scores["63"]["peak_m"], 100)
        self.assertTrue(scores["63"]["flagged"])
        self.assertFalse(scores["17"]["flagged"])
        self.assertEqual(scores["17"]["peak_m"], 300)
        self.assertEqual(scores["all"]["active_cannons"], 8)
        self.assertEqual(r["result"]["diagnostic"]["peak_part"], "Brace")
        self.assertEqual(r["result"]["diagnostic"]["root_peak_m"], 100)
        self.assertEqual(r["raw_sha256"], hashlib.sha256(f.read_bytes()).hexdigest())

    def test_interrupted_launch_cannot_run_again(self):
        with patch.object(replay.profile, "use", return_value=nullcontext()), \
                patch.object(replay, "keep_desktop_awake", return_value=nullcontext()), \
                patch.object(replay, "PhysicsGame") as fake:
            def stop(job, commit):
                commit(str(self.run/"not_recorded.txt"))
                raise TimeoutError()
            fake.return_value.__enter__.return_value.measure.side_effect = stop
            with self.assertRaises(TimeoutError):
                replay.execute(self.run)
            with self.assertRaisesRegex(RuntimeError, "Will not relaunch"):
                replay.execute(self.run)
            fake.assert_called_once()

    def test_missing_sample_is_rejected(self):
        raw = sample_log(self.r).replace("0.08, ID_7, true\n", "")
        with self.assertRaises(ValueError):
            replay.validate(raw, self.r["job"])


if __name__ == "__main__":
    unittest.main()
