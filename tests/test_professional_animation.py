import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
from studio.art_registration import registration_review
from studio.animation_editors import rigby_review_settings
from studio.character import professional_actions
from studio.runner import StudioError


class ProfessionalAnimationTests(unittest.TestCase):
    def test_action_plan_is_required_and_timing_beats_are_ordered(self):
        action = {"clip":"reach", "intent":"Reach for the handle",
                  "phases":[{"time":0, "pose":"ready"},{"time":.4, "pose":"contact"}]}
        self.assertEqual(professional_actions({"actions":[action]}), {"reach"})
        for example in ({}, {"actions":[action,action]},
                        {"actions":[{**action,"phases":list(reversed(action["phases"]))}]}):
            with self.assertRaises(StudioError):
                professional_actions(example)

    def test_registered_art_catches_misplaced_part_and_wrong_color(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            master = Image.new("RGBA", (96, 96))
            draw = ImageDraw.Draw(master)
            draw.rectangle((22, 20, 73, 72), fill="orange")
            draw.rectangle((38, 32, 56, 64), fill="blue")
            master.save(root / "master.png")
            Image.new("RGBA", (52, 53), "orange").save(root / "base.png")
            Image.new("RGBA", (19, 33), "blue").save(root / "feature.png")
            spec = {"master": "master.png", "layers": [
                {"name": "base", "image": "base.png", "offset": [22, 20]},
                {"name": "feature", "image": "feature.png", "offset": [38, 32]},
            ]}
            _, good = registration_review(root, spec, root)
            self.assertTrue(all(check["passed"] for check in good["checks"]))
            spec["layers"][0]["offset"] = [6, 20]
            _, bad = registration_review(root, spec, root)
            self.assertFalse(next(check for check in bad["checks"] if check["id"] == "master_silhouette")["passed"])
            spec["layers"][0]["offset"] = [22, 20]
            Image.new("RGBA", (52, 53), "purple").save(root / "base.png")
            _, bad = registration_review(root, spec, root)
            self.assertFalse(next(check for check in bad["checks"] if check["id"] == "master_paint_match")["passed"])

    def test_motion_configuration_rejects_missing_anchor_and_bad_interval(self):
        inspection = {"animations": [{"name": "Reach", "duration": 1}]}
        exported = {"bones": [{"name": "hand"}, {"name": "cuff"}]}
        case = {"id": "continuity", "clip": "Reach", "metric": "maximum_separation",
                "anchor": "hand", "other": "cuff", "start": 0, "end": 1, "limit": 2}
        self.assertEqual(rigby_review_settings({"review": {"motion": [case]}}, inspection, exported)["motion"], [case])
        for changed in ({"other": "hand"}, {"other": "missing"}, {"end": 2}, {"limit": -1}):
            with self.assertRaises(StudioError):
                rigby_review_settings({"review": {"motion": [case | changed]}}, inspection, exported)

    def test_motion_review_detects_stiff_motion_snap_loop_and_separation(self):
        root = Path(__file__).resolve().parents[1]
        script = """
import assert from 'node:assert/strict';
import {reviewMotion} from './adapters/rigby/mesh-review.mjs';
let time = 0;
const character = {sample(name, t) {time=t;}, anchor(name) {
    return name === 'hand' ? [time < .5 ? 0 : 15,0] : [0,0];
}};
const base = {clip:'Reach', anchor:'hand', start:0, end:1};
const cases = [
    {...base, id:'travel', metric:'minimum_travel', limit:10},
    {...base, id:'stiff', anchor:'cuff', metric:'minimum_travel', limit:1},
    {...base, id:'snap', metric:'maximum_speed', limit:30},
    {...base, id:'loop', metric:'loop_gap', limit:1},
    {...base, id:'gap', metric:'maximum_separation', other:'cuff', limit:2}
];
assert.deepEqual(reviewMotion(character,cases).map(r=>r.passed), [true,false,false,false,false]);
"""
        subprocess.run(["node", "--input-type=module", "-e", script], cwd=root, check=True)
