"""Regression tests for frame validation and editor render commands."""
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from studio.cinematics import editor_command, ordered_frames, scene_spec
from studio.runner import StudioError


class CinemaTests(unittest.TestCase):
    def test_editor_frame_numbering(self):
        root=Path("/sample")
        self.assertEqual(editor_command("opentoonz","tcomposer",root/"scene.tnz",root/"frame.png",24,[4,7])[-6:],
                         [str(root/"frame.png"),"-range","4","7","-step","1"])
        self.assertEqual(editor_command("synfig","synfig",root/"scene.sif",root/"frame.png",24,[4,7])[-7:],
                         ["24","--begin-time","3f","--end-time","6f","-o",str(root/"frame.png")])

    def test_frame_sequence_gaps_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            for number in (2,4):
                Image.new("RGBA",(32,32)).save(base/f"frame.{number:04d}.png")
            with self.assertRaisesRegex(StudioError,"gaps"):
                ordered_frames(base,2)
            (base/"frame.0004.png").rename(base/"frame.0003.png")
            files,size=ordered_frames(base,2)
            self.assertEqual(size,(32,32))
            self.assertEqual([f.name for f in files],["frame.0002.png","frame.0003.png"])

    def test_resources_must_exist_inside_project(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)
            (source/"scene.sif").write_text("<canvas/>")
            spec={"source":"scene.sif","fps":24,"frames":[1,24],"resources":["missing.png"]}
            with self.assertRaises(StudioError):
                scene_spec(source,spec,"synfig")


if __name__=="__main__":
    unittest.main()
