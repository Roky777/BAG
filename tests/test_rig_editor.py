import unittest

from studio.rig_editor import operations
from studio.runner import StudioError


class RigEditorTests(unittest.TestCase):
    def setUp(self):
        self.rig = {"bones": [{"name": "hand"}], "animations": {"grab": {}}}
        self.pose = {"x": 12, "y": 8, "rotation": -15, "bone": "hand"}

    def test_rest_placement_maps_to_an_authoring_operation(self):
        self.assertEqual(operations(self.pose, self.rig), [{"op": "set_bone_setup", **self.pose}])

    def test_animation_key_is_written_as_translate_and_rotate(self):
        draft = {**self.pose, "animation": "grab", "time": 0.2}
        translate, rotate = operations(draft, self.rig)
        self.assertEqual((translate["channel"], translate["x"], translate["y"]), ("translate", 12, 8))
        self.assertEqual((rotate["channel"], rotate["time"], rotate["value"]), ("rotate", 0.2, -15))

    def test_a_rotation_edit_keeps_the_translation_track(self):
        draft = {**self.pose, "animation": "grab", "time": 0.2,
                 "curve": "easeInOut", "channels": ["rotate"]}
        self.assertEqual([key["channel"] for key in operations(draft, self.rig)], ["rotate"])

    def test_wrong_bone_and_non_finite_placement_are_rejected(self):
        with self.assertRaises(StudioError):
            operations({**self.pose, "bone": "missing"}, self.rig)
        with self.assertRaises(StudioError):
            operations({**self.pose, "x": float("inf")}, self.rig)
