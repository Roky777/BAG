import tempfile
import unittest

from studio.runner import Studio, StudioError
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
