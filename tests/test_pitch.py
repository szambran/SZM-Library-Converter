import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.pitch import analyze_pitch


class TestPitch(unittest.TestCase):

    def check_frequency(self, frequency, expected_midi):
        sr = 22050
        t = np.arange(sr * 2) / sr

        audio = 0.5 * np.sin(
            2 * np.pi * frequency * t
        )

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.wav"
            sf.write(path, audio, sr)

            result = analyze_pitch(path)

            self.assertEqual(
                result["pitch_status"],
                "stable_candidate",
                result
            )

            self.assertEqual(
                result["acoustic_midi"],
                expected_midi
            )

            self.assertLess(
                abs(result["tuning_cents"]),
                15
            )

    def test_a4(self):
        self.check_frequency(440.0, 69)

    def test_c4(self):
        self.check_frequency(261.625565, 60)

    def test_g2(self):
        self.check_frequency(97.998859, 43)

    def test_a2(self):
        self.check_frequency(110.0, 45)

    def test_silence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "silence.wav"

            sf.write(
                path,
                np.zeros(22050),
                22050
            )

            result = analyze_pitch(path)

            self.assertIsNone(result["acoustic_midi"])

            self.assertEqual(
                result["pitch_status"],
                "silent_or_invalid"
            )


if __name__ == "__main__":
    unittest.main()
