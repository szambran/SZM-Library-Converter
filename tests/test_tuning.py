import unittest

from szm_converter.tuning import (
    assess_tuning,
    build_tuning_report
)


class TestTuning(unittest.TestCase):

    def inspect(self, cents=0, **kwargs):

        sample = {
            "file": "synthetic.wav",
            "acoustic_midi": 69,
            "pitch_status": "stable_candidate",
            "tuning_cents": cents,
            "pitch_spread_cents": 10.0,
            "voiced_probability": 0.95,
            "voiced_ratio": 0.95,
            "pitch_class_agreement": True
        }

        sample.update(kwargs)

        return assess_tuning(sample)

    def test_perfect_tuning(self):

        self.assertEqual(
            self.inspect()["action"],
            "preserve"
        )

    def test_natural_tolerance(self):

        for cents in [-10, -5, 5, 10]:

            with self.subTest(cents=cents):

                self.assertEqual(
                    self.inspect(cents)["action"],
                    "preserve"
                )

    def test_flat_sample(self):

        result = self.inspect(-20)

        self.assertEqual(result["action"], "propose")

        self.assertEqual(
            result["suggested_correction_cents"],
            20.0
        )

    def test_sharp_sample(self):

        result = self.inspect(20)

        self.assertEqual(result["action"], "propose")

        self.assertEqual(
            result["suggested_correction_cents"],
            -20.0
        )

    def test_significant_deviation(self):

        self.assertEqual(
            self.inspect(35)["action"],
            "review"
        )

    def test_mandatory_review(self):

        self.assertEqual(
            self.inspect(48)["action"],
            "mandatory_review"
        )

    def test_possible_vibrato(self):

        result = self.inspect(
            20, pitch_spread_cents=60
        )

        self.assertEqual(result["action"], "review")

    def test_low_probability(self):

        result = self.inspect(
            20, voiced_probability=0.4
        )

        self.assertEqual(
            result["action"], "unreliable"
        )

    def test_low_voiced_ratio(self):

        result = self.inspect(
            20, voiced_ratio=0.3
        )

        self.assertEqual(
            result["action"], "unreliable"
        )

    def test_unstable_pitch(self):

        result = self.inspect(
            20, pitch_status="unstable"
        )

        self.assertEqual(
            result["action"], "unreliable"
        )

    def test_missing_measurement(self):

        self.assertEqual(
            self.inspect(None)["action"],
            "unreliable"
        )

    def test_invalid_measurement(self):

        for value in [float("nan"), float("inf")]:

            self.assertEqual(
                self.inspect(value)["action"],
                "unreliable"
            )

    def test_note_disagreement(self):

        result = self.inspect(
            0, pitch_class_agreement=False
        )

        self.assertEqual(
            result["action"], "mandatory_review"
        )

    def test_no_automatic_correction(self):

        result = self.inspect(-20)

        self.assertEqual(
            result["applied_correction_cents"],
            0.0
        )

    def test_empty_report(self):

        result = build_tuning_report({
            "samples": []
        })

        self.assertEqual(
            result["summary"]["samples"], 0
        )

        self.assertEqual(
            result["summary"]["corrections_applied"],
            0
        )


if __name__ == "__main__":
    unittest.main()
