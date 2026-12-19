import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave
import xml.etree.ElementTree as ET

from studio.runner import StudioError
from studio.voiceover import speech_generate, ssml, validated_lines, verify_voiceover


class VoiceoverTests(unittest.TestCase):
    def test_ssml_preserves_locale_and_escapes_text(self):
        document = ET.fromstring(ssml({"azure": "en-US-AndrewMultilingualNeural"}, [
            {"locale": "hi-IN", "text": "अरे!", "pause_ms": 150},
            {"locale": "en-IN", "text": "A & B", "rate": 85},
            {"locale": "en-IN", "text": "m", "ipa": "m"},
        ]))
        namespace = {"s": "http://www.w3.org/2001/10/synthesis"}
        self.assertEqual([x.text for x in document.findall(".//s:prosody", namespace)][:2], ["अरे!", "A & B"])
        self.assertEqual(document.find(".//s:phoneme", namespace).attrib["ph"], "m")
        self.assertEqual(document.find(".//s:break", namespace).attrib["time"], "150ms")

    def test_phoneme_requires_ipa_or_recording(self):
        spec = {"version": 1, "provider": "local", "voices": {"sparky": {"local": {"en-IN": "Aman"}}},
                "lines": [{"id": "sound-m", "speaker": "sparky", "text": "m", "role": "phoneme",
                           "segments": [{"locale": "en-IN", "text": "m"}]}]}
        with self.assertRaisesRegex(StudioError, "Isolated sound models"):
            validated_lines(spec)

    def test_recorded_speech_import_and_stale_asset_rejection(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / "run"
            work.mkdir()
            (root / "production").mkdir()
            (root / "game").mkdir()
            recording = root / "production/m.wav"
            with wave.open(str(recording), "wb") as clip:
                clip.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                clip.writeframes(b"\x01\x10" * 2400)
            spec = {"version": 1, "provider": "recorded",
                    "lines": [{"id":"sound-m","text":"m","role":"phoneme","recording":"production/m.wav"}]}
            (root / "production/voice.json").write_text(json.dumps(spec))
            with patch("studio.voiceover.normalize", side_effect=lambda source, dest, log: shutil.copyfile(source, dest)):
                outputs, report = speech_generate(root,spec,work,work/"log")
            self.assertEqual(report["voiceover"]["lines"][0]["duration_seconds"], .1)
            self.assertTrue(any(out[0] == "voiceover_bundle" for out in outputs))
            shutil.copytree(work/"voiceover",root/"game/voices")
            entry = {"source":"production/voice.json","integration":"voices"}
            self.assertEqual(verify_voiceover(root,entry), report["voiceover"])
            (root/"game/voices/sound-m.wav").write_bytes(b"changed")
            with self.assertRaisesRegex(StudioError, "clip changed"):
                verify_voiceover(root,entry)
            recording.write_bytes(b"changed")
            with self.assertRaisesRegex(StudioError, "script changed"):
                verify_voiceover(root,entry)


if __name__ == "__main__":
    unittest.main()
