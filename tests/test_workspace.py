import json
import os
import tempfile
import unittest

from studio.runner import Studio, StudioError, now
from studio.workspace import available, file_payload, revise


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.studio = Studio(directory.name)
        self.studio.start_project("sample", "Sample", "A browser game.")
        self.root = self.studio.project_path("sample")
        self.game = self.root / "source" / "game"
        (self.game / "index.html").write_text("<p>Play</p>")
        self.settings = self.game / "settings.json"
        self.settings.write_text('{"speed": 1}')

    def test_save_and_undo_invalidate_reviews(self):
        with self.studio.connection(write=True) as db:
            db.execute("UPDATE tasks SET status='approved' WHERE project='sample'")
        original = file_payload(self.root, "settings.json")
        edited = revise(self.studio, "sample", "settings.json", original["digest"], b'{"speed": 2}')
        self.assertEqual(self.settings.read_text(), '{"speed": 2}')
        self.assertTrue(edited["can_undo"])
        state = self.studio.snapshot("sample")
        self.assertIn("Edited working file settings.json", state["events"][0]["message"])
        self.assertNotEqual(next(task for task in state["tasks"] if task["id"] == "rig")["status"], "approved")
        restored = revise(self.studio, "sample", "settings.json", edited["digest"])
        self.assertEqual(restored["digest"], original["digest"])
        self.assertFalse(restored["can_undo"])

    def test_stale_edits_traversal_and_invalid_json_are_rejected(self):
        original = file_payload(self.root, "settings.json")
        with self.assertRaises(StudioError):
            revise(self.studio, "sample", "../GDD.md", original["digest"], b"edited")
        with self.assertRaises(ValueError):
            revise(self.studio, "sample", "settings.json", original["digest"], b"{")
        self.settings.write_text('{"speed": 3}')
        with self.assertRaisesRegex(StudioError, "changed on disk"):
            revise(self.studio, "sample", "settings.json", original["digest"], b'{"speed": 2}')
        (self.game / "private.json").symlink_to(self.root / "source" / "GDD.md")
        self.assertNotIn("private.json", {file["path"] for file in available(self.root)})

    def test_declared_production_inputs_keep_their_scope_and_stage(self):
        source = self.root / "source"
        route_name = "production/playtest.json"
        (source / route_name).write_text('{"steps":[]}')
        (source / "production/private.json").write_text("{}")
        files = available(self.root)
        self.assertIn({"path": route_name, "mode": "text", "scope": "production",
                       "section": "quality", "operation": "browser_route"}, files)
        self.assertNotIn("production/private.json", {file["path"] for file in files})
        original = file_payload(self.root, route_name, "production")
        with self.studio.connection(write=True) as db:
            db.execute("UPDATE tasks SET status='approved' WHERE project='sample'")
        revised = revise(self.studio, "sample", route_name, original["digest"],
                         b'{"steps":[{"action":"wait","ms":100}]}', scope="production")
        self.assertTrue(revised["can_undo"])
        tasks = {task["id"]: task["status"] for task in self.studio.snapshot("sample")["tasks"]}
        self.assertEqual(tasks["capture"], "approved")
        self.assertNotEqual(tasks["playtest"], "approved")
        self.assertNotEqual(tasks["release"], "approved")

    def test_native_scene_replacement_requires_same_format(self):
        source = self.root / "source"
        plan_path = source / "production/pipeline.json"
        plan = json.loads(plan_path.read_text())
        plan["cinematics"] = [{"editor": "synfig", "source": "production/scene.json"}]
        plan_path.write_text(json.dumps(plan))
        (source / "production/scene.json").write_text('{"source":"production/scene.sif"}')
        name = "production/scene.sif"
        (source / name).write_bytes(b"<canvas version='1.0'/>")
        original = file_payload(self.root, name, "production")
        self.assertEqual(original["mode"], "native")
        with self.assertRaisesRegex(StudioError, "same authoring tool"):
            revise(self.studio, "sample", name, original["digest"], b"changed", scope="production",
                   replacement_name="scene.png")
        edited = revise(self.studio, "sample", name, original["digest"], b"<canvas version='1.2'/>",
                        scope="production", replacement_name="new-scene.sif")
        self.assertTrue(edited["can_undo"])

    def test_active_auxiliary_tool_blocks_source_edits_and_stage_runs(self):
        with self.studio.connection(write=True) as db:
            db.execute("INSERT INTO runs VALUES (?,?,?,?,?,?,?,?)",
                       ("tool-run", "sample", "rig", "running", now(), None, os.getpid(), "{}"))
        original = file_payload(self.root, "settings.json")
        with self.assertRaisesRegex(StudioError, "active tool job"):
            revise(self.studio, "sample", "settings.json", original["digest"], b'{"speed": 2}')
        with self.assertRaisesRegex(StudioError, "already running"):
            self.studio.run_task("sample", "brief")
        self.assertEqual(self.studio.next_task("sample")["action"], "wait")
