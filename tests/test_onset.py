import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.onset import analyze_onset


class TestOnset(unittest.TestCase):

    def inspect(self, audio, sr=44100, **kwargs):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.wav"

            sf.write(
                path, audio, sr,
                subtype="FLOAT"
            )

            return analyze_onset(path, **kwargs)

    def test_delayed_attack(self):
        sr = 44100
        t = np.arange(sr) / sr

        tone = 0.5 * np.sin(
            2 * np.pi * 440 * t
        )

        audio = np.concatenate((
            np.zeros(sr // 2),
            tone
        ))

        result = self.inspect(audio)

        self.assertEqual(
            result["onset_status"], "detected"
        )

        self.assertAlmostEqual(
            result["onset_ms"], 500,
            delta=15
        )

    def test_preroll(self):
        audio = np.concatenate((
            np.zeros(22050),
            np.ones(44100) * 0.5
        ))

        result = self.inspect(
            audio, preroll_ms=40
        )

        self.assertEqual(
            result["onset_frame"]
            - result["suggested_start"],
            1764
        )

    def test_immediate_attack(self):
        result = self.inspect(
            np.ones(44100) * 0.5
        )

        self.assertEqual(
            result["suggested_start"], 0
        )

    def test_silence(self):
        result = self.inspect(
            np.zeros(44100)
        )

        self.assertEqual(
            result["onset_status"], "silent"
        )

    def test_stereo(self):
        audio = np.zeros((44100, 2))
        audio[22050:, 1] = 0.5

        result = self.inspect(audio)

        self.assertAlmostEqual(
            result["onset_ms"], 500,
            delta=15
        )

    def test_short_audio(self):
        result = self.inspect(
            np.ones(20) * 0.5
        )

        self.assertEqual(
            result["onset_status"], "too_short"
        )

    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):
            self.inspect(
                np.ones(44100),
                threshold_db=5
            )

    def test_invalid_preroll(self):
        with self.assertRaises(ValueError):
            self.inspect(
                np.ones(44100),
                preroll_ms=-10
            )


if __name__ == "__main__":
    unittest.main()
