import tempfile
import unittest
import xml.etree.ElementTree as ET

from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.sustain import (
    validate_loop,
    create_sustain
)


class TestSustain(unittest.TestCase):

    def setUp(self):

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.folder = Path(self.tmp.name)

        self.fast = self.folder / "Fast.dspreset"
        self.output = self.folder / "Sustain.dspreset"

        self.audio = self.folder / "tone.wav"

        t = np.arange(44100 * 3) / 44100

        sf.write(
            self.audio,
            0.5 * np.sin(2 * np.pi * 440 * t),
            44100,
            subtype="PCM_24"
        )

        self.fast.write_text(
            '<DecentSampler>'
            '<groups><group>'
            '<sample path="tone.wav" '
            'rootNote="69" loNote="69" hiNote="69" '
            'loVel="1" hiVel="127" start="100"/>'
            '</group></groups>'
            '</DecentSampler>',
            encoding="utf-8"
        )

        self.loop = {
            "file": "tone.wav",
            "loop_status": "candidate",
            "loop_start": 30000,
            "loop_end": 90000,
            "loop_crossfade": 6615
        }

    def generate(self):

        return create_sustain(
            self.fast,
            [self.loop],
            self.output
        )

    def test_valid_loop(self):

        result = validate_loop(
            self.loop, 132300, 100
        )

        self.assertEqual(
            result["loopEnabled"], "true"
        )

    def test_invalid_end(self):

        self.loop["loop_end"] = 999999

        with self.assertRaises(ValueError):
            self.generate()

    def test_invalid_start(self):

        self.loop["loop_start"] = 50

        with self.assertRaises(ValueError):
            self.generate()

    def test_invalid_crossfade(self):

        self.loop["loop_crossfade"] = 999999

        with self.assertRaises(ValueError):
            self.generate()

    def test_crossfade_before_start(self):

        self.loop["loop_start"] = 1000

        with self.assertRaises(ValueError):
            self.generate()

    def test_unreliable_loop(self):

        self.loop["loop_status"] = "review_required"

        with self.assertRaises(ValueError):
            self.generate()

        self.assertFalse(self.output.exists())

    def test_export(self):

        result = self.generate()

        self.assertEqual(result["loops_applied"], 1)

        root = ET.parse(self.output).getroot()
        sample = root.find(".//sample")

        self.assertEqual(
            sample.get("loopStart"), "30000"
        )

        self.assertEqual(
            sample.get("loopEnd"), "90000"
        )

        self.assertEqual(
            sample.get("loopCrossfade"), "6615"
        )

        self.assertEqual(
            sample.get("start"), "100"
        )

    def test_original_unchanged(self):

        original = self.fast.read_bytes()
        audio = self.audio.read_bytes()

        self.generate()

        self.assertEqual(
            self.fast.read_bytes(), original
        )

        self.assertEqual(
            self.audio.read_bytes(), audio
        )

    def test_existing_output(self):

        self.generate()

        with self.assertRaises(FileExistsError):
            self.generate()

    def test_missing_loop(self):

        with self.assertRaises(ValueError):

            create_sustain(
                self.fast,
                [],
                self.output
            )


if __name__ == "__main__":
    unittest.main()
