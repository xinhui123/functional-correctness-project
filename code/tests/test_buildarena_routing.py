"""Test archive eligibility, prompt isolation and saved decisions without network access."""
import base64
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "scripts"))
import buildarena_routing_archive as archive
import evaluate_buildarena_routing as evaluator


def revision(index, passed):
    return dict(index=index, status="evaluated", analysis={"pass": passed})


class RoutingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=ROOT / "outputs")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, relative, body):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body if isinstance(body, str) else json.dumps(body), encoding="utf-8")
        return path

    def adaptive_archive(self, name, initial, repairs, **extra):
        directory = Path("outputs/buildarena_observer") / name
        self.write(directory / "revisions/r00/design.json", {"operations": [{"op": "start", "params": {}}]})
        initial = {
            **initial, "id": name, "machine_bsg": f"{directory.as_posix()}/initial.bsg",
            "csv_path": f"{directory.as_posix()}/initial.csv",
            "capture_dir": f"{directory.as_posix()}/capture",
            "telemetry": {"markers_valid": True},
        }
        self.write(directory / "initial.bsg",
                   '<Machine name="internal"><Data>REPAIR_HISTORY_SENTINEL</Data><Global/>'
                   '<Blocks><Block id="0"/></Blocks></Machine>')
        self.write(directory / "initial.csv", "0.04,ID_1,0.00,2.34,0.00\n")
        capture = self.root / directory / "capture"
        capture.mkdir()
        Image.new("RGB", (16, 16), "white").save(capture / "before_front.png")
        self.write(directory / "revisions/r01/analysis.json", {"outcome": "FUTURE_VERDICT_SENTINEL"})
        return self.write(directory / "manifest.json", dict(
            schema="buildarena-adaptive-v1", category="lift", level="hard",
            status="round_limit", revisions=[initial, *repairs], **extra))

    def test_three_completed_repairs_and_infrastructure(self):
        manifest = dict(
            status="round_limit",
            revisions=[revision(0, False), revision(1, False), dict(index=2, status="construction_failed")],
            reviews=[dict(round=3, completed="now", repair_error="unchanged")],
            requests=[dict(name="review_03_sol", status="returned")],
        )
        self.assertEqual(archive.repair_history(manifest), (
            True, ["physics_failed", "construction_failed", "invalid_or_unchanged_repair"]))
        manifest["infrastructure_consumed_attempts"] = [dict(round=3)]
        self.assertIsNone(archive.repair_history(manifest)[0])
        manifest["revisions"][2] = revision(2, True)
        self.assertEqual(archive.repair_history(manifest), (False, ["physics_failed", "passed"]))

    def test_replays_count_once_and_only_complete_labels_are_scored(self):
        original = self.adaptive_archive("original", revision(0, False), [revision(i, False) for i in (1, 2, 3)])
        self.adaptive_archive("replay", revision(0, False), [revision(1, True)], initial_generation_reused=True)
        cases, audit = archive.select_cases(archive.discover(self.root))
        self.assertEqual(len(audit), 1)
        self.assertTrue(audit[0]["repair_conflict"])
        self.assertEqual([(row.question, row.truth, row.observation.source) for row in cases],
                         [(archive.NEEDED, True, original), (archive.CHALLENGING, True, original)])
        original_data = archive.read(original)
        original_data["revisions"] = original_data["revisions"][:2]
        original.write_text(json.dumps(original_data), encoding="utf-8")
        cases, _ = archive.select_cases(archive.discover(self.root))
        self.assertEqual([row.truth for row in cases], [True, False])
        self.assertEqual(cases[1].observation.source.parent.name, "replay")

    def test_historical_one_shot_with_integer_level_has_no_difficulty_label(self):
        self.write("baseline/BuildArena/datacache/machine/bridge.bsg",
                   '<Machine><Global/><Blocks><Block id="0"/></Blocks></Machine>')
        record = dict(design=1, machine_id="bridge", status="evaluated", analysis={"pass": True},
                      source_json=r"C:\OldUser\project\research\baseline\BuildArena\datacache\machine\bridge.json")
        self.write("outputs/buildarena/old_support/support_evaluation/evaluation.json",
                   dict(task="Support", level=3, records=[record]))
        cases, _ = archive.select_cases(archive.discover(self.root))
        self.assertEqual([(case.question, case.observation.task, case.observation.level, case.truth) for case in cases],
                         [(archive.NEEDED, "support", "hard", False)])

    def test_only_difficulty_receives_initial_physics_and_images(self):
        self.adaptive_archive("original", revision(0, False), [revision(1, True)])
        cases, _ = archive.select_cases(archive.discover(self.root))
        catalog = ({("lift", "hard"): "Test the lift machine."}, {"0": "Starting Block"})
        first, second = [evaluator.request_for(case, catalog) for case in cases]
        self.assertIn('<Block id="0"', first["state"])
        self.assertNotIn("telemetry", first["state"])
        self.assertNotIn("2.34", first["state"])
        text, picture = second["state"]
        self.assertIn('"pass":false', text)
        self.assertIn("0.04,ID_1,0.00,2.34,0.00", text)
        self.assertTrue(picture["image_url"]["url"].startswith("data:image/jpeg;base64,"))
        for request in (first, second):
            self.assertNotIn("SENTINEL", archive.json_text(request))
            self.assertNotIn("repair_attempts", archive.json_text(request))

    def test_paired_scoring_and_response_recovery(self):
        self.adaptive_archive("original", revision(0, False), [])
        cases, audit = archive.select_cases(archive.discover(self.root))
        case, = cases
        directory = evaluator.case_directory(self.root, case)
        directory.mkdir(parents=True)
        catalog = ({("lift", "hard"): "Test the lift machine."}, {"0": "Starting Block"})
        request = evaluator.request_for(case, catalog)
        mock = Mock(side_effect=[
            (200, json.dumps({"answers": {case.question: dict(choice="YES", confidence=0.8)}})),
            (200, json.dumps({"answers": {case.question: dict(choice="NO", confidence=0.7)}})),
        ])
        evaluator.query(directory, request, "jev", case.question, "fake-key", mock)
        evaluator.query(directory, request, "gemini", case.question, "fake-key", mock)
        self.assertEqual([call.args[0] for call in mock.call_args_list],
                         [dict(model=slug, **request) for slug, _ in evaluator.MODELS.values()])
        (directory / "gemini_result.json").unlink()
        evaluator.query(directory, request, "gemini", case.question, "fake-key", mock)
        self.assertEqual(mock.call_count, 2)
        self.assertEqual(evaluator.summarize(self.root, cases, archive.inventory(cases, audit)), {"answered": 2})
        summary = archive.read(self.root / "summary.json")
        self.assertEqual(summary["paired"][archive.NEEDED]["jev_only_correct"], 1)
        with (self.root / "predictions.csv").open(encoding="utf-8", newline="") as stream:
            self.assertEqual([row["correct"] for row in csv.DictReader(stream)], ["True", "False"])

    def test_invalid_image_dimensions_resume_with_original_attempt_retained(self):
        sheet = io.BytesIO()
        Image.new("RGB", (1440, 157), "#905020").save(sheet, format="JPEG")
        url = "data:image/jpeg;base64," + base64.b64encode(sheet.getvalue()).decode("ascii")
        request = dict(state=["initial evidence", dict(type="image_url", image_url=dict(url=url))],
                       questions={archive.CHALLENGING: evaluator.QUESTIONS[archive.CHALLENGING]})
        original = self.write("case/request.json", request)
        self.write("case/jev_started.json", {"model": evaluator.MODELS["jev"][0]})
        failure = {"http_status": 400, "body": '{"error":{"message":"Invalid image dimensions."}}'}
        failed = self.write("case/jev_response.json", failure)
        self.write("case/jev_result.json", {"status": "http_error", "http_status": 400})
        folder = original.parent

        revised = evaluator.prepare_saved_request(folder, None, None)
        self.assertEqual(revised["questions"], request["questions"])
        self.assertEqual(revised["state"][0], request["state"][0])
        encoded = revised["state"][1]["image_url"]["url"].split(",", 1)[1]
        with Image.open(io.BytesIO(base64.b64decode(encoded))) as padded:
            self.assertEqual(padded.size, (1440, 314))
            with Image.open(sheet) as previous:
                self.assertEqual(padded.crop((0, 0, 1440, 157)).tobytes(), previous.tobytes())
        post = Mock(return_value=(200, json.dumps({"answers": {archive.CHALLENGING: {"choice": "YES"}}})))
        evaluator.query(folder, revised, "jev", archive.CHALLENGING, "fake-key", post)
        evaluator.query(folder, revised, "jev", archive.CHALLENGING, "fake-key", post)
        post.assert_called_once()
        self.assertEqual(archive.read(original), request)
        self.assertEqual(archive.read(failed), failure)
        self.assertEqual(archive.read(folder / "jev_padded_result.json")["status"], "answered")

        accepted = self.write("accepted/request.json", request)
        self.write("accepted/gemini_response.json", {"http_status": 200, "body": "{}"})
        self.assertEqual(evaluator.prepare_saved_request(accepted.parent, None, None), request)
        self.assertEqual(evaluator.active_request_path(accepted.parent), accepted)

    def test_provider_content_refusal_preserves_pair_and_allows_following_requests(self):
        self.adaptive_archive("original", revision(0, False), [revision(1, True)])
        cases, audit = archive.select_cases(archive.discover(self.root))
        needed, difficulty = cases
        folder = evaluator.case_directory(self.root, difficulty)
        folder.mkdir(parents=True)
        upstream = json.dumps({"error": {"code": "prohibited_content", "message": "Input blocked"}})
        rejected = json.dumps({"error": {"code": 400, "message": "HTTP 400: " + upstream}})
        difficult = Mock(side_effect=[
            (200, json.dumps({"answers": {difficulty.question: {"choice": "NO"}}})),
            (400, rejected),
        ])
        request = {"state": "initial state", "questions": {difficulty.question: {}}}
        for alias in ("jev", "gemini", "gemini"):
            evaluator.query(folder, request, alias, difficulty.question, "fake-key", difficult)
        self.assertEqual(difficult.call_count, 2)
        self.assertEqual(archive.read(folder / "gemini_response.json")["body"], rejected)
        self.assertEqual(evaluator.saved_outcome(folder, "gemini")["status"], "provider_refusal")

        # Nested refusal codes are also recognized on checkpoints from the older runner.
        prior = {"status": "http_error", "http_status": 400}
        evaluator.write_json(folder / "gemini_result.json", prior)
        self.assertEqual(evaluator.saved_outcome(folder, "gemini")["status"], "provider_refusal")
        self.assertEqual(archive.read(folder / "gemini_result.json"), prior)

        later = evaluator.case_directory(self.root, needed)
        later.mkdir(parents=True)
        allowed = Mock(return_value=(200, json.dumps({"answers": {needed.question: {"choice": "YES"}}})))
        evaluator.query(later, request, "gemini", needed.question, "fake-key", allowed)
        statuses = evaluator.summarize(self.root, cases, archive.inventory(cases, audit))
        self.assertEqual(statuses, {"answered": 2, "provider_refusal": 1, "pending": 1})
        latest = archive.read(self.root / "summary.json")
        difficulty_gemini = next(row for row in latest["evaluations"]
                                 if row["question"] == difficulty.question and row["model"] == evaluator.MODELS["gemini"][0])
        self.assertIsNone(difficulty_gemini["overall"]["accuracy"])
        self.assertEqual(difficulty_gemini["overall"]["statuses"], {"provider_refusal": 1})

    def test_bad_request_is_saved_and_the_batch_finishes_offline(self):
        self.adaptive_archive("original", revision(0, False), [revision(1, True)])
        cases, audit = archive.select_cases(archive.discover(self.root))
        output = self.root / "run"
        output.mkdir()
        upstream = json.dumps({"error": {"code": "invalid_request",
                                        "message": "User location is not supported for the API use."}})
        rejected = json.dumps({"error": {"code": 400, "message": "HTTP 400: " + upstream}})

        def post(payload, _key):
            question, = payload["questions"]
            if payload["model"] == evaluator.MODELS["gemini"][0] and question == archive.NEEDED:
                return 400, rejected
            return 200, json.dumps({"answers": {question: {"choice": "YES"}}})

        counts = archive.inventory(cases, audit)
        with patch.object(evaluator.experiment_api, "api_key", return_value="fake-key"), \
             patch("phase_router.decision_http", side_effect=post) as sender, patch("builtins.print"):
            self.assertEqual(evaluator.run(output, cases, audit, counts), 0)
            self.assertEqual(sender.call_count, 4)
            sender.reset_mock()
            folder = evaluator.case_directory(output, cases[0])
            self.assertEqual(evaluator.saved_outcome(folder, "gemini"),
                             {"status": "request_error", "http_status": 400, "error_type": "invalid_request"})
            self.assertEqual(archive.read(folder / "gemini_response.json")["body"], rejected)
            legacy = {"status": "http_error", "http_status": 400}
            evaluator.write_json(folder / "gemini_result.json", legacy)
            self.assertEqual(evaluator.run(output, cases, audit, counts), 0)
            sender.assert_not_called()
            self.assertEqual(archive.read(folder / "gemini_result.json"), legacy)
        self.assertEqual(archive.read(output / "summary.json")["statuses"],
                         {"answered": 3, "request_error": 1})

    def test_billing_error_still_stops(self):
        unavailable = Mock(return_value=(402, '{"error":{"message":"Insufficient credits","code":402}}'))
        with self.assertRaisesRegex(RuntimeError, "OpenRouter returned HTTP 402"):
            evaluator.query(self.root, {}, "gemini", archive.NEEDED, "fake-key", unavailable)
        self.assertEqual(evaluator.saved_outcome(self.root, "gemini")["status"], "http_error")


if __name__ == "__main__":
    unittest.main()
