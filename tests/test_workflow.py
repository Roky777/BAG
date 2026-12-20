import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from studio.runner import StageError, Studio, StudioError

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.studio = Studio(self.home)
        self.studio.start_project("clockwork-garden", "Clockwork Garden",
                                  "Grow stepping stones by changing the spacing of a clockwork irrigation line.")
        self.file = self.home / "brief.md"
        self.file.write_text("Players arrange three irrigation valves while water moves across the garden.")

    def submit(self):
        return self.studio.submit_artifact("clockwork-garden", "brief", "brief", self.file)

    def run_task(self, task="brief", **kwargs):
        return self.studio.run_task("clockwork-garden", task, **kwargs)

    def test_web_package_includes_spine_runtime_binary_files(self):
        from studio.web import package_game
        game = self.home / "game"
        scratch = self.home / "package"
        game.mkdir()
        scratch.mkdir()
        (game / "index.html").write_text("<html></html>")
        (game / "hero.skel").write_bytes(b"skeleton")
        (game / "hero.skel.gz").write_bytes(b"compressed skeleton")
        (game / "LICENSE-SPINE.txt").write_text("runtime license")
        _, bundle, _ = package_game(game, scratch)
        with zipfile.ZipFile(bundle) as archive:
            self.assertEqual(archive.read("hero.skel"), b"skeleton")
            self.assertIn("hero.skel.gz", archive.namelist())
            self.assertIn("LICENSE-SPINE.txt", archive.namelist())

    def test_requires_inputs_and_persists_reviews_across_restart(self):
        self.assertEqual(self.studio.snapshot("clockwork-garden")["project"]["workflow"], "web-production")
        with self.assertRaisesRegex(StudioError, "Provide these inputs"):
            self.run_task()
        self.submit()
        original = self.run_task()
        self.assertEqual(original["status"], "needs_review")
        restarted = Studio(self.home)
        self.assertTrue(restarted.run_task("clockwork-garden", "brief")["reused"])
        restarted.record_review("clockwork-garden", "brief", original["run"], "approve", "Approved scope.")
        self.assertEqual(restarted.next_task("clockwork-garden")["task"]["id"], "prototype")
        self.assertTrue(restarted.artifact(original["artifacts"][0])[1].is_file())

    def test_request_changes_on_current_approved_version(self):
        self.submit()
        original = self.run_task()
        run = original["run"]
        self.studio.record_review("clockwork-garden", "brief", run, "approve", "Agreed opening.")
        self.studio.record_review("clockwork-garden", "brief", run, "changes", "Show the first valve sooner.")
        snapshot = self.studio.snapshot("clockwork-garden")
        self.assertEqual(self.studio.next_task("clockwork-garden")["action"], "make_changes")
        self.assertEqual([review["decision"] for review in snapshot["reviews"]], ["changes", "approve"])
        self.assertTrue(self.studio.artifact(original["artifacts"][0])[1].is_file())

    def test_changes_and_replacement_require_a_new_review(self):
        self.submit()
        version = self.run_task()
        self.studio.record_review("clockwork-garden", "brief", version["run"], "changes",
                                  "Add a visible clue for the first valve.")
        self.assertEqual(self.studio.next_task("clockwork-garden")["action"], "make_changes")
        self.file.write_text("Guide the first valve with a small water trail in the opening minute.")
        fresh = self.submit()
        self.assertFalse(fresh["reused"])
        rerun = self.run_task()
        self.assertNotEqual(version["run"], rerun["run"])
        self.assertTrue(self.studio.artifact(version["artifacts"][0])[1].is_file())
        with self.assertRaisesRegex(StudioError, "no longer"):
            self.studio.record_review("clockwork-garden", "brief", version["run"], "approve", "")

    def test_dependency_and_pause_do_not_claim_work(self):
        with self.assertRaisesRegex(StudioError, "prerequisites"):
            self.run_task("prototype")
        self.submit()
        self.studio.set_pause("clockwork-garden", True)
        with self.assertRaisesRegex(StudioError, "Resume"):
            self.run_task()
        self.studio.set_pause("clockwork-garden", False)
        claimed = self.studio._begin("clockwork-garden", "brief", False)
        other = Studio(self.home)
        with self.assertRaisesRegex(StudioError, "already running"):
            other.run_task("clockwork-garden", "brief")
        self.assertEqual(self.studio.run_task("clockwork-garden", "brief", begun=claimed)["status"], "needs_review")

    def test_worker_exit_is_recoverable_and_retry_preserves_history(self):
        self.submit()
        self.studio._begin("clockwork-garden", "brief", False)
        with patch("studio.runner.owner_exists", return_value=False):
            self.assertEqual(Studio(self.home).next_task("clockwork-garden")["action"], "inspect_failure")
        newest = self.run_task(retry=True)
        self.assertEqual(newest["status"], "needs_review")
        snapshot = self.studio.snapshot("clockwork-garden")
        self.assertEqual({attempt["status"] for attempt in snapshot["runs"]}, {"failed", "needs_review"})

    def test_failed_production_checks_remain_inspectable(self):
        self.submit()
        brief = self.run_task()
        self.studio.record_review("clockwork-garden", "brief", brief["run"], "approve", "")
        # Exercise failed-run artifact retention through the legacy preview.
        plan = self.studio.project_path("clockwork-garden") / "source/production/pipeline.json"
        plan.write_text(json.dumps({"version": 1, "design": {"kind": "character"}}))
        report = self.home / "check.json"
        report.write_text('{"checks":[{"id":"input","passed":false}]}')
        failure = StageError("Input check failed.", [("check", "check.json", "report", report)],
                             {"checks": [{"id": "input", "passed": False}]})
        with patch("studio.tools.execute_task", side_effect=failure):
            attempt = self.run_task("prototype")
        self.assertEqual(attempt["status"], "failed")
        self.assertEqual(self.studio.artifact(attempt["artifacts"][0])[1].read_text(), report.read_text())

    def test_playable_blocking_pins_review_and_blocks_stale_route(self):
        project = "clockwork-garden"
        source = self.studio.project_path(project) / "source"
        production = source / "production"
        self.submit()
        brief = self.run_task()
        self.studio.record_review(project, "brief", brief["run"], "approve", "")
        (source / "game/index.html").write_text("<title>Valve reach</title>")
        (production / "blocking.json").write_text(json.dumps({
            "action": "reach", "intent": "Reach the valve", "camera": "Side view",
            "route": "production/blocking-route.json",
        }))
        route = production / "blocking-route.json"
        route_steps = {"steps": [
            {"action": "key_down", "key": "Space"},
            {"action": "motion_samples", "case": "reach"},
            {"action": "assert_visible", "selector": "#valve-on"},
        ]}
        route.write_text(json.dumps(route_steps))

        def fake_browser(root, spec, scratch, log):
            self.assertTrue(spec["record_motion"])
            (scratch / "route.json").write_text(json.dumps(spec))
            (scratch / "Browser game.zip").write_bytes(b"package")
            return [], {"recording": {"duration_ms": 800}}

        with patch("studio.blocking.browser_route", side_effect=fake_browser):
            result = self.run_task("prototype")
            self.assertEqual(result["status"], "needs_review")
            with self.assertRaises(StudioError):
                self.studio.record_review(project, "prototype", result["run"], "approve", "")
            findings = {
                name: {"seconds": 0.4, "observation": "The reach moves toward the valve.", "result": "pass"}
                for name in result["blocking_criteria"]
            }
            assessment = production / "blocking-assessment.json"
            assessment.write_text(json.dumps({
                "run": result["run"], "action": "reach", "findings": findings,
                "diagnosis": {"area": "timing", "fix": "Bring the reach forward to the press."},
            }))
            self.studio.record_review(project, "prototype", result["run"], "changes", "Late response.")
            snapshot = self.studio.snapshot(project)
            self.assertEqual(snapshot["runs"][0]["details"]["blocking_revision"]["area"], "timing")

            result = self.run_task("prototype")
            assessment.write_text(json.dumps({"run": result["run"], "action": "reach", "findings": findings}))
            route.write_text(json.dumps(route_steps, indent=2))
            with self.assertRaisesRegex(StudioError, "route changed"):
                self.studio.record_review(project, "prototype", result["run"], "approve", "")
            route.write_text(json.dumps(route_steps))
            self.studio.record_review(project, "prototype", result["run"], "approve", "")
            route.write_text(json.dumps(route_steps, indent=2))
            with self.assertRaisesRegex(StudioError, "route changed"):
                self.run_task("character_design")

    def test_rejects_disguised_image_and_unsafe_archive(self):
        fake = self.home / "concept.png"
        fake.write_text("not a PNG")
        with self.assertRaisesRegex(StudioError, "file type"):
            self.studio.submit_artifact("clockwork-garden", "art", "concept", fake)
        archive = self.home / "parts.zip"
        with zipfile.ZipFile(archive, "w") as file:
            file.writestr("../part.png", "wrong path")
        with self.assertRaisesRegex(StudioError, "relative paths"):
            self.studio.submit_artifact("clockwork-garden", "art", "art_source", archive)

    def test_mcp_reads_the_existing_project(self):
        request = [
            {"jsonrpc":"2.0", "id":1, "method":"initialize", "params":{"protocolVersion":"2025-11-25"}},
            {"jsonrpc":"2.0", "id":2, "method":"tools/list"},
            {"jsonrpc":"2.0", "id":3, "method":"tools/call",
             "params":{"name":"next_task", "arguments":{"project":"clockwork-garden"}}}
        ]
        response = subprocess.run([sys.executable, str(ROOT / "studioctl.py"), "--home", str(self.home), "mcp"],
                                  input="\n".join(json.dumps(item) for item in request), text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=25, check=True)
        messages = [json.loads(line) for line in response.stdout.splitlines()]
        self.assertEqual(messages[0]["result"]["serverInfo"]["name"], "game-development-toolkit")
        self.assertTrue(any(tool["name"] == "record_review" for tool in messages[1]["result"]["tools"]))
        result = json.loads(messages[2]["result"]["content"][0]["text"])
        self.assertEqual(result["action"], "submit_artifact")


if __name__ == "__main__":
    unittest.main()
