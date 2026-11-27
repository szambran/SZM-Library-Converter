import tempfile
import unittest

from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.temporal_pitch import (
    classify_contour,
    analyze_temporal_pitch
)


class TestTemporalPitch(unittest.TestCase):

    def setUp(self):

        self.rate = 22050 / 128

        self.t = np.arange(
            int(self.rate * 3)
        ) / self.rate

    def classify(self, contour):

        return classify_contour(
            contour, self.rate
        )

    def inspect_audio(self, audio, sr=44100):

        with tempfile.TemporaryDirectory() as tmp:

            path = Path(tmp) / "tone.wav"

            sf.write(
                path, audio, sr,
                subtype="FLOAT"
            )

            return analyze_temporal_pitch(path, 69)

    def test_stable(self):

        result = self.classify(
            np.zeros(len(self.t))
        )

        self.assertEqual(
            result["temporal_status"], "stable"
        )

    def test_natural_variation(self):

        result = self.classify(
            2 * np.sin(2 * np.pi * self.t)
        )

        self.assertEqual(
            result["temporal_status"], "stable"
        )

    def test_flat_offset(self):

        result = self.classify(
            np.full(len(self.t), -20.0)
        )

        self.assertEqual(
            result["temporal_status"],
            "stable_offset"
        )

    def test_sharp_offset(self):

        result = self.classify(
            np.full(len(self.t), 20.0)
        )

        self.assertEqual(
            result["temporal_status"],
            "stable_offset"
        )

    def test_vibrato(self):

        result = self.classify(
            25 * np.sin(
                2 * np.pi * 5 * self.t
            )
        )

        self.assertEqual(
            result["temporal_status"],
            "vibrato_candidate"
        )

        self.assertLess(
            abs(result["vibrato_rate_hz"] - 5),
            0.5
        )

    def test_vibrato_rates(self):

        for rate in [4, 6, 8]:

            with self.subTest(rate=rate):

                result = self.classify(
                    30 * np.sin(
                        2 * np.pi * rate * self.t
                    )
                )

                self.assertEqual(
                    result["temporal_status"],
                    "vibrato_candidate"
                )

    def test_vibrato_with_offset(self):

        result = self.classify(
            20 + 25 * np.sin(
                2 * np.pi * 5 * self.t
            )
        )

        self.assertEqual(
            result["temporal_status"],
            "vibrato_candidate"
        )

    def test_pitch_drift(self):

        result = self.classify(
            np.linspace(-30, 30, len(self.t))
        )

        self.assertEqual(
            result["temporal_status"],
            "variable_pitch"
        )

    def test_random_variation(self):

        rng = np.random.default_rng(42)

        result = self.classify(
            rng.normal(0, 20, len(self.t))
        )

        self.assertEqual(
            result["temporal_status"],
            "variable_pitch"
        )

    def test_invalid_contour(self):

        with self.assertRaises(ValueError):

            self.classify(
                np.full(len(self.t), np.nan)
            )

    def test_audio_stable(self):

        sr = 44100
        t = np.arange(sr * 3) / sr

        audio = 0.5 * np.sin(
            2 * np.pi * 440 * t
        )

        result = self.inspect_audio(audio)

        self.assertEqual(
            result["temporal_status"],
            "stable",
            str(result)
        )

    def test_audio_vibrato(self):

        sr = 44100
        t = np.arange(sr * 3) / sr

        cents = 30 * np.sin(
            2 * np.pi * 5 * t
        )

        frequency = 440 * 2 ** (cents / 1200)

        phase = (
            2 * np.pi
            * np.cumsum(frequency) / sr
        )

        audio = 0.5 * np.sin(phase)

        result = self.inspect_audio(audio)

        self.assertEqual(
            result["temporal_status"],
            "vibrato_candidate",
            str(result)
        )

        self.assertLess(
            abs(result["vibrato_rate_hz"] - 5),
            0.5
        )

    def test_audio_silence(self):

        result = self.inspect_audio(
            np.zeros(44100 * 3)
        )

        self.assertEqual(
            result["temporal_status"],
            "silent"
        )

    def test_audio_short(self):

        result = self.inspect_audio(
            np.zeros(1000)
        )

        self.assertEqual(
            result["temporal_status"],
            "too_short"
        )


if __name__ == "__main__":
    unittest.main()
