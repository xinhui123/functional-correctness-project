"""Offline tests for event extraction, routing and both live entry points."""
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code/scripts"))
import adaptive_game
import besiegefield_suite as bf
import buildarena_adaptive as a
import buildarena_gpt_matrix as matrix
import jev_frame_selection as frames
import phase_evidence as phase
import phase_router as router
import strategy_workflow as workflow
from test_one_shot_matrix import modular
from test_strategy_workflow import program


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=ROOT / "outputs")
        self.addCleanup(temporary.cleanup)
        self.run = Path(temporary.name)

    def image(self, phase_name, time, name=None, revision=0):
        path = self.run / ((name or phase_name + str(time)) + ".png")
        Image.new("RGB", (16, 16), "white").save(path)
        return dict(path=str(path), sha256=a.digest(path), phase=phase_name, view="isometric",
                    source_time=time, revision=revision)

    def test_support_threshold_and_first_failure_bracket(self):
        path = self.run / "ballast.csv"
        path.write_text("1.80,ID_Ballast,134.57\n1.80,ID_Ballast,0.26,4.09,0.09\n"
                        "1.84,ID_Ballast,138.55\n1.84,ID_Ballast,0.28,3.89,0.10\n")
        revision = dict(index=0, status="evaluated", csv_path=str(path), category="support",
                        analysis=dict(hyperparameters={"HEIGHT_THRESHOLD": 4.0},
                                      ballast_max_weight_at_threshold=0.0, **{"pass": False}))
        series, controls = phase.buildarena_trace(revision, {})
        event = phase.describe(revision, "Support L3", series, controls)["events"][0]
        self.assertEqual((event["last_above"], event["first_below"]), ([1.8, 4.09], [1.84, 3.89]))

    def test_transport_tracks_original_target_and_control_phase(self):
        path = self.run / "transport.csv"
        path.write_text("0.0,ID_1,0,1,0\n1.0,ID_1,3,1,4\n")
        rev = dict(index=0, status="evaluated", csv_path=str(path), category="transport", tracked_ids=["1"],
                   physics_prediction=dict(metric="target.horizontal_displacement", window="after_forward",
                                           reducer="max", operator=">=", value=4, status="pending"))
        series, controls = phase.buildarena_trace(rev, {"control_sequence": [{"key": "Forward", "time": 0.5}]})
        result = phase.describe(rev, "Transport L2", series, controls)
        self.assertEqual(result["prediction_check"]["measured"], 5)
        self.assertEqual(result["prediction_check"]["status"], "met")
        self.assertEqual(result["control_checkpoints"]["after_forward"]["target.horizontal_displacement"]["last_before"], [0., 0.])

    def test_prediction_reports_first_violation_and_unreached_control(self):
        spec = dict(metric="target.height", window="before_h", reducer="min", operator=">=", value=5, status="pending")
        revision = dict(index=1, status="evaluated", physics_prediction=spec,
                        analysis={"success": False, "simulated_seconds": 8, "control_log": "demo H start 450"})
        series = {"target.height": [(0, 6), (1, 4), (2, 3), (5, 8)]}
        result = phase.describe(revision, "Lift", series, [("H", 4.5)])
        self.assertEqual((result["prediction_check"]["status"], result["prediction_check"]["evidence_time_s"]), ("not_met", 1))
        revision["analysis"].update(success=True, simulated_seconds=2.28, control_log="demo UpArrow start 100")
        result = phase.describe(revision, "Lift", series, [("H", 4.5)])
        self.assertEqual(result["prediction_check"]["status"], "unobservable")
        self.assertTrue(result["passed"])

    def test_prediction_line_keeps_original_design_parser(self):
        schema = {"metrics": ["target.height"], "windows": ["whole"]}
        candidate = '[{"id":"0"}]'
        prediction = {"metric": "target.height", "window": "whole", "reducer": "max", "operator": ">=", "value": 7.5}
        content, check = phase.split_prediction(candidate + "\nREPAIR_PREDICTION: " + json.dumps(prediction), schema)
        self.assertEqual(json.loads(content), [{"id": "0"}])
        self.assertEqual(check, dict(prediction, status="pending"))
        content, check = phase.split_prediction(candidate + "\nREPAIR_PREDICTION: [broken", schema)
        self.assertEqual((content, check["status"]), (candidate, "invalid"))

    def test_native_gearing_and_part_identity_without_double_terminal_count(self):
        def row(tick, index, alive=True, q=(0, 0, 0, 1)):
            return dict(kind="part", index=index, tick=tick, alive=alive,
                        x=0, y=0, z=0, qx=q[0], qy=q[1], qz=q[2], qw=q[3], angular_speed=0)
        rows = [row(0, 0), row(0, 1), row(4, 0, False), row(4, 1, q=(0, 0, 1, 0)),
                row(4, 0, False), row(4, 1, q=(0, 0, 1, 0))]
        (self.run / "samples.jsonl").write_text("\n".join(map(json.dumps, rows)))
        rev = dict(index=0, status="evaluated", capture_dir=str(self.run),
                   analysis=dict(success=False, initial_parts=2, parts_alive_at_end=1, simulated_seconds=.04))
        series, controls = phase.besiegefield_trace(rev, {"base_program": [{"id": "0"}, {"id": "51"}]})
        result = phase.describe(rev, "cogplate/L1", series, controls)
        self.assertEqual(result["metrics"]["machine.alive_parts"]["final"], 1)
        self.assertEqual(result["metrics"]["target.rotation_degrees"]["max"], 180)
        self.assertEqual(result["events"][0]["block_indices"], [0])
        self.assertEqual(result["connection_observations"], "unavailable")

    def test_routing_uses_event_frames_cap_and_reuses_saved_selection(self):
        diagnostics = phase.describe(dict(index=0, status="evaluated"), "Support", {}, [])
        diagnostics["events"] = [dict(event="ballast_below_threshold", time_s=5.3)]
        photos = [self.image("before", 0), self.image("after", 10)]
        photos.extend(self.image("during", t) for t in range(1, 10))
        ask = Mock(return_value={"answers": {"evidence_bundle": {"choice": "FIRST_EVENT"}}})
        first, bundle = router.resolve_selection(self.run / "review", diagnostics, photos, phase.JEV_MODEL, ask)
        self.assertEqual(first["status"], "jev_selected")
        self.assertEqual([f["source_time"] for f in bundle["frames"]], [0, 5, 6, 10])
        self.assertLessEqual(len(ask.call_args.args[0]["state"]["preview_images"]), 2)
        self.assertEqual(router.resolve_selection(self.run / "review", diagnostics, photos, phase.JEV_MODEL, ask),
                         (first, bundle))
        ask.assert_called_once()

    def test_router_fallback_for_missing_photos_and_unresolved_provider(self):
        diagnostics = phase.describe(dict(index=0, status="construction_failed"), "Support", {}, [])
        ask = Mock(side_effect=TimeoutError())
        result, _ = router.resolve_selection(self.run / "no_photos", diagnostics, [], phase.JEV_MODEL, ask)
        self.assertEqual(result["bundle"], "TEXT_ONLY")
        ask.assert_not_called()
        photos = [self.image("before", 0)]
        result, option = router.resolve_selection(self.run / "timeout", diagnostics, photos, phase.JEV_MODEL, ask)
        self.assertEqual((result["bundle"], result["status"], len(option["frames"])), ("OVERVIEW", "decision_unavailable", 1))
        ask.assert_called_once()

    def test_buildarena_workflow_keeps_direct_repair_and_checks_prediction_at_win(self):
        self.check_buildarena_routing(phase.POLICY)

    def test_buildarena_frame_selection_sends_only_approved_frames_and_skips_prediction(self):
        self.check_buildarena_routing(frames.POLICY)

    def check_buildarena_routing(self, policy):
        base = self.run / "r0"
        base.mkdir()
        dialogue = self.run / "combined_prompt.txt"
        dialogue.write_text("Fixture task.")
        a.write(base / "design.json", program())
        revision = dict(index=0, id="r0", status="evaluated", parts=1, directory=str(base),
                        design_path=str(base / "design.json"), analysis={"pass": False, "max_height": 1})
        fixture = dict(status="planned", task="Lift", category="lift", level="hard", model=a.MODEL,
                       decision_policy=policy, api_provider="openai",
                       reviews_used=0, max_rounds=3, max_tokens=1024, max_sol_images=4, revisions=[revision],
                       reviews=[], requests=[])
        a.write(self.run / "manifest.json", fixture)
        photo = self.image("before", 0)
        during = self.image("during", 5)
        calls = []

        def request(run, manifest, name, endpoint, payload, key):
            calls.append((name, key))
            if name.endswith("_jev"):
                if policy == frames.POLICY:
                    self.assertNotIn("data:image", json.dumps(payload))
                    return {"answers": {
                        key: {"choice": "INCLUDE" if item["phase"] == "during" else "SKIP"}
                        for key, item in payload["state"]["frames"].items()
                    }}
                return {"answers": {"evidence_bundle": {"choice": "OVERVIEW"}}}
            parts = payload["messages"][0]["content"]
            self.assertEqual("REPAIR_PREDICTION:" in parts[0]["text"], policy == phase.POLICY)
            self.assertEqual(sum(item["type"] == "image_url" for item in parts), 1)
            repair = modular()
            repair.update({key: program(10)[key] for key in ("repair_notes", "repair_contract")})
            content = json.dumps(repair)
            if policy == phase.POLICY:
                content += "\nREPAIR_PREDICTION: " + json.dumps(
                    dict(metric="score.max_height", window="whole", reducer="max", operator=">=", value=2))
            return {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}

        def build(run, manifest, index, design):
            path = self.run / "r1" / "design.json"
            a.write(path, design)
            new = dict(index=index, id="r1", status="prepared", directory=str(path.parent), design_path=str(path))
            manifest["revisions"].append(new)
            return new

        def score(run, revision):
            revision.update(status="evaluated", analysis={"pass": True, "max_height": 3})

        with ExitStack() as stack:
            for module, name, effects in [
                (a, "verify", {}), (a, "print_estimate", {}), (a, "report", {}),
                (workflow.experiment_api, "api_key", {"side_effect": str}),
                (adaptive_game, "AdaptiveGame", {}),
                (a, "request", {"side_effect": request}),
                (a, "build_revision", {"side_effect": build}),
                (a, "score_revision", {"side_effect": score}),
                (a, "image_inventory", {"return_value": []}),
                (workflow.e, "make_review_evidence", {"return_value": ({}, {"TEXT_ONLY": []}, [])}),
                (workflow.e, "inventory", {"return_value": [photo, during] if policy == frames.POLICY else [photo]}),
            ]:
                stack.enter_context(patch.object(module, name, **effects))
            workflow.run_strategy(self.run, game_ready=True)
        reviews = a.read(self.run / "manifest.json")["reviews"]
        self.assertFalse(any("repair_error" in review for review in reviews), reviews)
        self.assertEqual(calls, [("review_01_jev", "openrouter"), ("review_01_sol", "openai")])
        self.assertEqual(a.read(self.run / "manifest.json")["status"], "passed")
        prediction = a.read(self.run / "r1/phase_diagnostics.json")["prediction_check"]
        if policy == frames.POLICY:
            self.assertIsNone(prediction)
            self.assertEqual(reviews[0]["attached_images"], [during])
        else:
            self.assertEqual(prediction["status"], "met")

    def test_frame_selection_passes_event_offsets_and_honors_skip(self):
        photos = [self.image("before", 0), self.image("during", 5), self.image("after", 17)]
        event = dict(event="ballast_below_threshold", time_s=1.84,
                     last_above=[1.8, 4.09], first_below=[1.84, 3.89])
        diagnostic = dict(task="Support L3", events=[event])

        def reply(payload):
            state = payload["state"]
            self.assertEqual(state["event"], event)
            self.assertEqual(state["frames"]["frame_01"]["seconds_from_event"], 3.16)
            self.assertNotIn("preview_images", state)
            return {"answers": {key: {"choice": "SKIP"} for key in payload["questions"]}}

        ask = Mock(side_effect=reply)
        for _ in range(2):
            decision, selected = frames.select(self.run, diagnostic, photos, phase.JEV_MODEL, ask)
            self.assertEqual(decision["status"], "jev_selected")
            self.assertEqual(selected, [])
        ask.assert_called_once()

    def test_matrix_plans_every_setting_for_both_representations(self):
        with patch.object(matrix, "STORE", self.run), patch.object(matrix, "print_estimate"):
            for flags in ({}, {"all_levels_tree": True}):
                run, manifest = matrix.plan(jev_evidence=True, **flags)
                matrix.verify(run, manifest)
                self.assertEqual(len(manifest["groups"]), 9)
                self.assertEqual(matrix.estimate(manifest)["max_jev_calls"], 135)

    def test_transport_only_plans_match_scope_for_both_models(self):
        expected = [("transport", level) for level in ("soft", "medium", "hard")]
        with patch.object(matrix, "STORE", self.run), patch.object(matrix, "print_estimate"):
            for model, tree in ((a.MODEL, False), ("openai/gpt-5", True)):
                run, manifest = matrix.plan(model=model, jev_evidence=True, transport_only=True,
                                            construction_tree=tree)
                matrix.verify(run, manifest)
                self.assertEqual(manifest["model"], model)
                self.assertEqual([(g["category"], g["level"]) for g in manifest["groups"]], expected)
                self.assertEqual(matrix.estimate(manifest)["new_designs"], 15)
                self.assertEqual(matrix.estimate(manifest)["max_jev_calls"], 45)

    def test_transport_text_frame_plan_pins_zero_previews(self):
        with patch.object(matrix, "STORE", self.run), patch.object(matrix, "print_estimate"):
            run, manifest = matrix.plan(jev_frames=True, transport_only=True)
            matrix.verify(run, manifest)
        self.assertEqual(manifest["decision_policy"], frames.RICH_POLICY)
        self.assertEqual(matrix.estimate(manifest)["max_jev_calls"], 45)
        self.assertIn("every Jev-approved original", (run / "report.md").read_text(encoding="utf-8"))
        for group in manifest["groups"]:
            batch = a.read(Path(group["run"]) / "batch.json")
            self.assertEqual(batch["max_jev_preview_images"], 0)
            self.assertEqual(batch["max_sol_images"], frames.MAX_CANDIDATES)
            self.assertIn(str(Path(frames.__file__)), batch["implementation_hashes"])

    def test_rich_frame_route_keeps_all_eight_and_records_confidence(self):
        images = []
        for phase_name, time in (("before", 0), ("during", 5), ("during", 25), ("after", 30)):
            for view in ("isometric", "front"):
                frame = self.image(phase_name, time, f"{phase_name}_{time}_{view}")
                images.append(dict(frame, view=view))
        diagnostic = dict(task="Transport", events=[], passed=False, terminal_time_s=30,
                          control_checkpoints={}, sample_counts={"target.x": 2}, connection_observations="unavailable")
        revision = dict(index=0, analysis={"max_transport_distance": 1.38,
                                         "hyperparameters": {"DISTANCE_THRESHOLD": 10}})
        series = {"target.x": [(0.04, 0), (30, -0.86)], "target.y": [(0.04, 0), (30, -1.08)]}
        schedule = {"control_sequence": [{"key": "UpArrow", "time": 2.25, "hold_for": 1.35}],
                    "control_config": [{"key": "UpArrow", "block_id": 38, "action": "spinning_forward"}]}
        context = frames.run_context(revision, diagnostic, series, schedule, images)

        def reply(payload):
            state = payload["state"]
            self.assertEqual(state["outcome"]["max_transport_distance"], 1.38)
            self.assertEqual(state["motion_trace"]["selected_samples"][-1][3:5], [-0.86, -1.08])
            self.assertEqual(state["scheduled_controls"][0]["bindings"][0]["block_id"], 38)
            self.assertEqual(state["capture_inventory"]["during"]["count"], 4)
            self.assertNotIn("max_selected_frames", state)
            return {"answers": {key: {"choice": "INCLUDE", "confidence": 0.64}
                                for key in payload["questions"]}}

        selection, selected = frames.select(self.run, diagnostic, images, phase.JEV_MODEL, reply, context)
        self.assertEqual(len(selected), 8)
        self.assertEqual(set(selection["confidence_by_frame"].values()), {0.64})
        self.assertEqual(a.read(self.run / "jev_selection.json"), selection)

    def test_besiegefield_campaign_uses_selected_frames_and_checks_terminal_prediction(self):
        job = dict(id="jump_fixture", task="jump/L1", status="pending", revisions=[])
        setting = dict(id="jump/L1", ground_offset=0, controls=[], target_ids=[])
        manifest = dict(smokes=[{"passed": True}] * 5, positive_probe=True, api_provider="openai",
                        jev_evidence=True, jev_model=phase.JEV_MODEL, jobs=[job], settings={job["task"]: setting})
        picture = self.image("before", 0)
        inference_calls = []

        def inference(run, m, job, index, prompt, images, *, key):
            inference_calls.append((index, len(images), key))
            if index:
                self.assertIn("REPAIR_PREDICTION:", prompt)
            content = '[{"id":"0"}]'
            if index:
                content += '\nREPAIR_PREDICTION: {"metric":"root.height","window":"whole","reducer":"max","operator":">=","value":2}'
            return {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}

        def evaluate(rev, setting):
            capture = self.run / ("archive_" + str(rev["index"]))
            capture.mkdir()
            (capture / "samples.jsonl").write_text(json.dumps(dict(
                kind="part", index=0, tick=0, alive=True, x=0, y=1 + 2*rev["index"], z=0)))
            rev.update(status="evaluated", capture_dir=str(capture), analysis=dict(
                success=rev["index"] == 1, simulated_seconds=1.0))
        with ExitStack() as stack:
            for module, name, effects in [
                (bf, "check_api_access", {"return_value": ("gpt", {})}),
                (bf.experiment_api, "api_key", {"return_value": "jev"}),
                (bf, "inference", {"side_effect": inference}),
                (bf, "jev_request", {"return_value": {"answers": {"evidence_bundle": {"choice": "OVERVIEW"}}}}),
                (bf, "Game", {}), (bf, "report", {}), (bf.t, "task_prompt", {"return_value": "fixture"}),
                (bf.t, "compile_candidate", {"return_value": {"status": "ready"}}),
                (router, "native_images", {"return_value": [picture]}),
            ]:
                mocked = stack.enter_context(patch.object(module, name, **effects))
                if name == "Game":
                    mocked.return_value.__enter__.return_value.evaluate.side_effect = evaluate
            bf.run_campaign(self.run, manifest)
        self.assertEqual(inference_calls, [(0, 0, "gpt"), (1, 1, "gpt")])
        self.assertEqual(job["status"], "passed")
        path = self.run / "designs/jump_fixture/revisions/1/phase_diagnostics.json"
        self.assertEqual(bf.read(path)["prediction_check"]["status"], "met")


if __name__ == "__main__":
    unittest.main()

