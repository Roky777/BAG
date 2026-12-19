import json
from pathlib import Path
import tempfile
import unittest

from studio.runner import Studio, StudioError, now
from studio.animation_editors import rigby_review_settings
from studio.pipeline import cinematic_fingerprint, design_fingerprint, game_fingerprint, route_fingerprint, selected_plan, verify_animation_integration

ROOT = Path(__file__).resolve().parents[1]


class ProductionPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.studio = Studio(self.temp.name)
        self.studio.start_project("pipeline", "Pipeline", "Original browser puzzle with a clear goal.")
        self.source = self.studio.project_path("pipeline")/"source"
        self.game = self.source/"game"
        (self.game/"index.html").write_text("<title>Pipeline fixture</title>")
        (self.source/"board.png").write_bytes((ROOT/"examples/character-development/pip-model-sheet.png").read_bytes())
        self.plan = {
            "version":1,"art_direction":"Flat original cartoon art","reference_qualities":"Readable motion",
            "target_devices":"Landscape browser","budgets":{"max_package_bytes":1000000,"max_ready_ms":5000},
            "design":{"kind":"environment","source":"board.png"},
            "animation":{"method":"custom","source":"future-motion.zip","reason":"Procedural motion","checks":["contact","recovery"]},
            "routes":[{"name":"normal","source":"production/future-route.json",
                       "coverage":["launch","core_action","success","failure","retry"]}],
            "persistence":"not_applicable"}
        self.write_plan()

    def write_plan(self):
        (self.source/"production/pipeline.json").write_text(json.dumps(self.plan))

    def test_rigby_review_validates_contacts_and_transition_timing_against_export(self):
        inspection = {"animations": [{"name": "Jump", "duration": 0.5}, {"name": "Grab", "duration": 0.7}]}
        exported = {"bones": [{"name": "grip_socket"}]}
        transition = {"from": "Jump", "to": "Grab", "at": 0.2, "mix": 0.1}
        contact = {"clip": "Grab", "anchor": "grip_socket", "target": [16, 58],
                   "start": 0.1, "end": 0.4, "tolerance": 1.5}
        review = {"contacts": [contact], "transitions": [transition]}
        self.assertEqual(rigby_review_settings({"review": review}, inspection, exported), review)
        transition["at"] = 0.6
        with self.assertRaisesRegex(StudioError, "valid source time"):
            rigby_review_settings({"review": review}, inspection, exported)
        transition["at"] = 0.2
        contact["anchor"] = "missing_bone"
        with self.assertRaisesRegex(StudioError, "exported clip and bone"):
            rigby_review_settings({"review": review}, inspection, exported)

    def approved(self, task, **details):
        run="approved-"+task
        with self.studio.connection(write=True) as db:
            db.execute("INSERT INTO runs VALUES (?,?,?,?,?,?,?,?)",
                       (run,"pipeline",task,"approved",now(),now(),0,json.dumps(details)))
            db.execute("UPDATE tasks SET status='approved',current=? WHERE project=? AND task=?",(run,"pipeline",task))

    def test_design_can_be_reviewed_before_rig_and_routes_exist(self):
        self.assertEqual(selected_plan(self.source)["animation"]["method"],"custom")
        self.approved("brief")
        self.approved("prototype")
        result=self.studio.run_task("pipeline","character_design")
        self.assertEqual(result["status"],"needs_review")
        self.assertEqual(result["design_fingerprint"],design_fingerprint(self.source))
        self.assertTrue(result["artifacts"])
        self.assertNotEqual(self.studio.next_task("pipeline")["action"],"complete")

    def test_selection_requires_coverage(self):
        self.plan["routes"][0]["coverage"].remove("retry")
        self.write_plan()
        with self.assertRaisesRegex(StudioError,"failure and retry"):
            selected_plan(self.source)

    def test_release_rejects_changed_build_and_plan(self):
        self.approved("character_design",design_fingerprint=design_fingerprint(self.source))
        fingerprint=game_fingerprint(self.game)
        self.approved("capture",game_fingerprint=fingerprint)
        self.approved("playtest",game_fingerprint=fingerprint)
        (self.game/"notes.md").write_text("Excluded from game bundle")
        self.assertEqual(game_fingerprint(self.game),fingerprint)
        (self.game/"index.html").write_text("<title>Unreviewed change</title>")
        with self.assertRaisesRegex(StudioError,"game changed after capture"):
            self.studio.run_task("pipeline","release")
        self.plan["animation"]["method"]="drawn"
        self.write_plan()
        with self.assertRaisesRegex(StudioError,"approved design or animation method changed"):
            self.studio.run_task("pipeline","release")

    def test_release_rejects_changed_test_route(self):
        route=self.source/"production/future-route.json"
        route.write_text('{"steps":[{"action":"assert_text","selector":"#state","text":"ready"}]}')
        self.approved("character_design",design_fingerprint=design_fingerprint(self.source))
        fingerprint=game_fingerprint(self.game)
        self.approved("capture",game_fingerprint=fingerprint)
        self.approved("playtest",game_fingerprint=fingerprint,route_fingerprint=route_fingerprint(self.source))
        route.write_text('{"steps":[{"action":"assert_text","selector":"#state","text":"changed"}]}')
        with self.assertRaisesRegex(StudioError,"independent test routes changed"):
            self.studio.run_task("pipeline","release")

    def test_character_plan_requires_editable_rig(self):
        self.plan["design"]["kind"]="character"
        self.plan["animation"]["method"]="drawn"
        self.write_plan()
        with self.assertRaisesRegex(StudioError,"editable skeletal rig"):
            selected_plan(self.source)

    def test_export_must_match_packaged_game_assets(self):
        work=self.source/"export"
        web=work/"web"
        web.mkdir(parents=True)
        destination=self.game/"characters"/"hero"
        destination.mkdir(parents=True)
        (web/"review.json").write_text('{"pose_targets":[]}')
        for name in ("character.json","character.atlas","character.png"):
            (web/name).write_bytes(b"authored fixture")
            (destination/name).write_bytes(b"authored fixture")
        motion={"method":"rigby","integration":"characters/hero"}
        self.assertTrue(all(c["passed"] for c in verify_animation_integration(self.game,motion,work)))
        (destination/"character.json").write_bytes(b"stale fixture")
        self.assertTrue(any(not c["passed"] for c in verify_animation_integration(self.game,motion,work)))

    def test_cinematic_source_change_requires_capture_review(self):
        scene=self.source/"intro.sif"
        scene.write_text("<canvas/>")
        spec=self.source/"production/intro.json"
        spec.write_text(json.dumps({"source":"intro.sif","fps":24,"frames":[1,2]}))
        self.plan["cinematics"]=[{"name":"intro","editor":"synfig","source":"production/intro.json",
                                  "integration":"video/intro.mp4"}]
        self.write_plan()
        self.approved("character_design",design_fingerprint=design_fingerprint(self.source))
        self.approved("capture",game_fingerprint=game_fingerprint(self.game),
                      cinematic_fingerprint=cinematic_fingerprint(self.source))
        scene.write_text("<canvas><name>Revised</name></canvas>")
        with self.assertRaisesRegex(StudioError,"cinematic sources changed"):
            self.studio.run_task("pipeline","playtest")

    def test_motion_review_requires_valid_reference_and_real_input_rehearsal(self):
        from studio.motion_review import motion_review_plan, rehearsal_routes
        self.plan["motion_review"] = {
            "references": [{"id": 131, "principle": "Visible contact", "adaptation": "Fixed grab anchor"}],
            "cases": [{"id": "grab", "action": "Grab", "route": "normal",
                       "criteria": {"contact": "Hand stays on ledge"}}],
        }
        self.write_plan()
        plan = selected_plan(self.source)
        review = motion_review_plan(plan)
        self.assertEqual(review["references"][0]["title"], "James Gun")
        route = self.source / "production/future-route.json"
        steps = [{"action": "motion_samples", "case": "grab"}]
        route.write_text(json.dumps({"steps": steps}))
        with self.assertRaisesRegex(StudioError, "actual browser input"):
            list(rehearsal_routes(self.source, plan, review))
        steps.insert(0, {"action": "key_down", "key": "Space"})
        route.write_text(json.dumps({"steps": steps}))
        self.assertEqual(len(list(rehearsal_routes(self.source, plan, review))), 1)
        self.plan["motion_review"]["references"][0]["id"] = 301
        self.write_plan()
        with self.assertRaisesRegex(StudioError, "distinct game IDs"):
            selected_plan(self.source)

    def test_capture_rehearsal_change_blocks_playtest(self):
        self.plan["motion_review"] = {
            "references": [{"id": 131, "principle": "Visible contact", "adaptation": "Fixed grab anchor"}],
            "cases": [{"id": "grab", "action": "Grab", "route": "normal",
                       "criteria": {"contact": "Hand stays on ledge"}}],
        }
        self.write_plan()
        route = self.source / "production/future-route.json"
        route.write_text('{"steps":[]}')
        self.approved("character_design", design_fingerprint=design_fingerprint(self.source))
        self.approved("capture", game_fingerprint=game_fingerprint(self.game),
                      motion_route_fingerprint=route_fingerprint(self.source))
        route.write_text('{"steps":[{"action":"wait","ms":100}]}')
        with self.assertRaisesRegex(StudioError, "Motion rehearsal routes changed"):
            self.studio.run_task("pipeline", "playtest")

    def test_production_pose_targets_are_fixed_at_design(self):
        from PIL import Image
        from studio.character_production import approved_poses, validate_recipe, verify_pose_targets
        self.plan.update(animation_quality="production",
                         character_production={"representation": "layered_2d", "art_editor": "Krita",
                                               "art_source": "hero.ora", "runtime": "Rigby2D"})
        self.plan["design"]["kind"] = "character"
        self.plan["animation"]["method"] = "rigby"
        self.plan["motion_review"] = {"cases": [{"id": "climb", "clip": "climb",
            "criteria": {"silhouette": "Face the wall", "timing": "Pull then settle",
                         "transitions": "Shift weight to feet", "acting": "Eyes lead the reach",
                         "contact": "Hand stays on the hold"}, "contacts": ["near_hand"]}]}
        (self.source / "hero.ora").write_bytes(b"editable fixture")
        frames = [{"time": 0, "pose": "reach", "target_image": "reach.png"},
                  {"time": .2, "pose": "pull", "target_image": "pull.png"}]
        for index, frame in enumerate(frames):
            art = Image.new("RGBA", (32,32))
            art.paste("orange", (index+2,2,12,20))
            art.save(self.source / frame["target_image"])
        character = {"actions": [{"clip": "climb", "intent": "Look up and pull", "phases": frames}]}
        validate_recipe(self.plan)
        with self.assertRaisesRegex(StudioError, "Install or configure"):
            validate_recipe(self.plan, {"rigby2d": {"available": False}})
        approved = approved_poses(self.source, self.plan, character)
        review = {"pose_targets": [{"clip": "climb", "time": phase["time"], "image": phase["target_image"]}
                                   for phase in frames]}
        verify_pose_targets(self.source, approved, review)
        review["pose_targets"][1]["image"] = "reach.png"
        with self.assertRaisesRegex(StudioError, "missing approved pose targets"):
            verify_pose_targets(self.source, approved, review)

    def test_production_contact_route_and_visual_review_are_separate_gates(self):
        from studio.character_production import verify_visual_assessment
        from studio.motion_review import rehearsal_routes
        self.plan["animation_quality"] = "production"
        self.plan["design"]["kind"] = "character"
        review = {"cases": [{"id": "grab", "route": "normal", "contacts": ["near_hand"]}]}
        path = self.source/"production/future-route.json"
        steps = [{"action": "key_down", "key": "Space"}, {"action": "motion_samples", "case": "grab"}]
        path.write_text(json.dumps({"steps": steps}))
        with self.assertRaisesRegex(StudioError, "Add live contact assertions"):
            list(rehearsal_routes(self.source, self.plan, review))
        steps.append({"action": "assert_contacts", "channel": "near_hand", "min_samples": 4})
        path.write_text(json.dumps({"steps": steps}))
        self.assertEqual(len(list(rehearsal_routes(self.source, self.plan, review))), 1)
        observed = [{"samples": [{"case": "grab", "frames": [{"elapsed_ms": 120}]}]}]
        criteria = {"grab": ["acting"]}
        assessment = {"run": "old", "cases": [{"case": "grab", "decision": "pass",
                      "elapsed_ms": 120, "findings": {"acting": "Gaze leads the reach."}}]}
        file = self.source/"production/animation-assessment.json"
        file.write_text(json.dumps(assessment))
        with self.assertRaisesRegex(StudioError, "exact capture run"):
            verify_visual_assessment(self.source, "current", observed, criteria)
        assessment["run"] = "current"
        file.write_text(json.dumps(assessment))
        verify_visual_assessment(self.source, "current", observed, criteria)
        assessment["cases"][0]["decision"] = "changes"
        file.write_text(json.dumps(assessment))
        with self.assertRaisesRegex(StudioError, "Fix and recapture"):
            verify_visual_assessment(self.source, "current", observed, criteria)

    def test_legacy_reference_workflow_kept(self):
        self.studio.start_project("legacy", "Legacy", "Original demo.", "web-2d")
        self.assertNotIn("character_design",{t["id"] for t in self.studio.snapshot("legacy")["tasks"]})


if __name__=="__main__":
    unittest.main()
