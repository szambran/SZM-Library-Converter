import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.loops import analyze_loop


class TestLoops(unittest.TestCase):

    def inspect(self, audio, **kwargs):

        with tempfile.TemporaryDirectory() as tmp:

            path = Path(tmp) / "synthetic.wav"

            sf.write(
                path, audio, 22050,
                subtype="FLOAT"
            )

            return analyze_loop(path, **kwargs)

    def tone(self):

        t = np.arange(22050 * 5) / 22050

        return 0.5 * np.sin(
            2 * np.pi * 440 * t
        )

    def test_sustained_tone(self):

        result = self.inspect(self.tone())

        self.assertEqual(
            result["loop_status"], "candidate"
        )

    def test_loop_bounds(self):

        result = self.inspect(self.tone())

        self.assertGreater(
            result["loop_start"], 0
        )

        self.assertGreater(
            result["loop_end"],
            result["loop_start"]
        )

        self.assertLess(
            result["loop_end"], 22050 * 5
        )

    def test_minimum_duration(self):

        result = self.inspect(self.tone())

        self.assertGreaterEqual(
            result["loop_duration_seconds"],
            0.9
        )

    def test_crossfade(self):

        result = self.inspect(self.tone())

        self.assertEqual(
            result["loop_crossfade"],
            round(22050 * 0.15)
        )

    def test_silence(self):

        result = self.inspect(
            np.zeros(22050 * 5)
        )

        self.assertEqual(
            result["loop_status"], "silent"
        )

    def test_short_sample(self):

        result = self.inspect(
            self.tone()[:2205]
        )

        self.assertEqual(
            result["loop_status"], "too_short"
        )

    def test_stereo(self):

        tone = self.tone()

        stereo = np.column_stack((
            tone, tone * 0.8
        ))

        result = self.inspect(stereo)

        self.assertEqual(
            result["loop_status"], "candidate"
        )

    def test_invalid_start(self):

        result = self.inspect(
            self.tone(),
            start_frame=999999
        )

        self.assertEqual(
            result["loop_status"], "error"
        )

    def test_short_transient(self):

        audio = np.zeros(22050 * 5)

        audio[:2205] = self.tone()[:2205]

        result = self.inspect(audio)

        self.assertNotEqual(
            result["loop_status"], "candidate"
        )


if __name__ == "__main__":
    unittest.main()
