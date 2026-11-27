import tempfile
import unittest

from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.fine_pitch import (
    analyze_fine_pitch,
    midi_frequency
)


class TestFinePitch(unittest.TestCase):

    def inspect(
        self,
        midi=69,
        cents=0,
        sr=44100,
        harmonics=False,
        noise=False
    ):

        frequency = midi_frequency(midi) * (
            2 ** (cents / 1200)
        )

        t = np.arange(sr * 3) / sr

        audio = 0.4 * np.sin(
            2 * np.pi * frequency * t
        )

        if harmonics:

            audio += 0.2 * np.sin(
                4 * np.pi * frequency * t
            )

            audio += 0.1 * np.sin(
                6 * np.pi * frequency * t
            )

        if noise:

            rng = np.random.default_rng(42)

            audio += rng.normal(
                0, 0.01, len(audio)
            )

        return self.inspect_audio(audio, sr, midi)

    def inspect_audio(self, audio, sr, midi):

        with tempfile.TemporaryDirectory() as tmp:

            path = Path(tmp) / "tone.wav"

            sf.write(
                path, audio, sr,
                subtype="FLOAT"
            )

            return analyze_fine_pitch(path, midi)

    def assert_precision(self, result, expected):

        self.assertEqual(
            result["fine_pitch_status"],
            "candidate",
            str(result)
        )

        self.assertLess(
            abs(
                result["fine_tuning_cents"] - expected
            ),
            1.0,
            str(result)
        )

    def test_reference_frequency(self):

        self.assertEqual(
            midi_frequency(69), 440.0
        )

    def test_perfect_tuning(self):

        self.assert_precision(self.inspect(), 0)

    def test_small_deviations(self):

        for cents in [-5, -3, -1, 1, 3, 5]:

            with self.subTest(cents=cents):

                self.assert_precision(
                    self.inspect(cents=cents),
                    cents
                )

    def test_larger_deviations(self):

        for cents in [-20, -15, 15, 20]:

            with self.subTest(cents=cents):

                self.assert_precision(
                    self.inspect(cents=cents),
                    cents
                )

    def test_low_notes(self):

        self.assert_precision(
            self.inspect(midi=43, cents=-15),
            -15
        )

    def test_high_notes(self):

        self.assert_precision(
            self.inspect(midi=84, cents=15),
            15
        )

    def test_sample_rates(self):

        for sr in [22050, 44100, 48000]:

            with self.subTest(sr=sr):

                self.assert_precision(
                    self.inspect(sr=sr, cents=3),
                    3
                )

    def test_harmonics(self):

        result = self.inspect(
            cents=15, harmonics=True
        )

        self.assert_precision(result, 15)

        self.assertGreaterEqual(
            result["harmonics_used"], 3
        )

    def test_noise(self):

        self.assert_precision(
            self.inspect(cents=-15, noise=True),
            -15
        )

    def test_silence(self):

        result = self.inspect_audio(
            np.zeros(44100 * 3), 44100, 69
        )

        self.assertEqual(
            result["fine_pitch_status"],
            "silent"
        )

    def test_short_sample(self):

        result = self.inspect_audio(
            np.zeros(1000), 44100, 69
        )

        self.assertEqual(
            result["fine_pitch_status"],
            "too_short"
        )

    def test_invalid_midi(self):

        result = self.inspect_audio(
            np.zeros(44100 * 3), 44100, 128
        )

        self.assertEqual(
            result["fine_pitch_status"],
            "error"
        )


if __name__ == "__main__":
    unittest.main()
