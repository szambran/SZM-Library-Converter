import unittest

from szm_converter.consensus import (
    assess_consensus,
    build_consensus_report
)


class TestConsensus(unittest.TestCase):

    def setUp(self):

        self.pyin = {
            "file": "tone.wav",
            "acoustic_midi": 69,
            "pitch_status": "stable_candidate",
            "pitch_class_agreement": True,
            "tuning_cents": 0.0,
            "voiced_probability": 0.95,
            "voiced_ratio": 1.0
        }

        self.fine = {
            "file": "tone.wav",
            "reference_midi": 69,
            "fine_pitch_status": "candidate",
            "fine_tuning_cents": 0.0
        }

        self.temporal = {
            "file": "tone.wav",
            "reference_midi": 69,
            "temporal_status": "stable",
            "median_cents": 0.0,
            "valid_ratio": 1.0
        }

    def inspect(self):

        return assess_consensus(
            self.pyin,
            self.fine,
            self.temporal
        )

    def offset(self, cents):

        self.pyin["tuning_cents"] = cents

        self.fine["fine_tuning_cents"] = cents

        self.temporal["median_cents"] = cents

        self.temporal["temporal_status"] = (
            "stable_offset"
        )

    def test_preserve(self):

        self.assertEqual(
            self.inspect()["action"],
            "preserve"
        )

    def test_natural_tolerance(self):

        self.fine["fine_tuning_cents"] = -3

        self.temporal["median_cents"] = -4

        self.assertEqual(
            self.inspect()["action"],
            "preserve"
        )

    def test_variable_expression(self):

        self.temporal["temporal_status"] = (
            "variable_pitch"
        )

        self.assertEqual(
            self.inspect()["action"],
            "preserve_expression"
        )

    def test_vibrato_expression(self):

        self.temporal["temporal_status"] = (
            "vibrato_candidate"
        )

        self.assertEqual(
            self.inspect()["action"],
            "preserve_expression"
        )

    def test_flat_correction(self):

        self.offset(-20)

        result = self.inspect()

        self.assertEqual(result["action"], "propose")

        self.assertEqual(
            result["suggested_correction_cents"],
            20
        )

    def test_sharp_correction(self):

        self.offset(20)

        result = self.inspect()

        self.assertEqual(result["action"], "propose")

        self.assertEqual(
            result["suggested_correction_cents"],
            -20
        )

    def test_no_automatic_correction(self):

        self.offset(20)

        self.assertEqual(
            self.inspect()["applied_correction_cents"],
            0
        )

    def test_low_confidence_correction(self):

        self.offset(20)

        self.pyin["voiced_probability"] = 0.60

        self.assertEqual(
            self.inspect()["action"],
            "review"
        )

    def test_low_confidence_preservation(self):

        self.pyin["voiced_probability"] = 0.60

        self.assertEqual(
            self.inspect()["action"],
            "preserve"
        )

    def test_spectral_disagreement(self):

        self.fine["fine_tuning_cents"] = 15

        self.assertEqual(
            self.inspect()["action"],
            "review"
        )

    def test_spectral_review(self):

        self.fine["fine_pitch_status"] = (
            "review_required"
        )

        self.assertEqual(
            self.inspect()["action"],
            "review"
        )

    def test_temporal_review(self):

        self.temporal["temporal_status"] = (
            "review_required"
        )

        self.assertEqual(
            self.inspect()["action"],
            "review"
        )

    def test_expressive_offset(self):

        self.offset(20)

        self.temporal["temporal_status"] = (
            "vibrato_candidate"
        )

        self.assertEqual(
            self.inspect()["action"],
            "review"
        )

    def test_large_offset(self):

        self.offset(35)

        self.assertEqual(
            self.inspect()["action"],
            "review"
        )

    def test_root_ambiguity(self):

        self.offset(48)

        self.assertEqual(
            self.inspect()["action"],
            "mandatory_review"
        )

    def test_midi_mismatch(self):

        self.fine["reference_midi"] = 70

        self.assertEqual(
            self.inspect()["action"],
            "mandatory_review"
        )

    def test_filename_mismatch(self):

        self.temporal["file"] = "other.wav"

        self.assertEqual(
            self.inspect()["action"],
            "mandatory_review"
        )

    def test_pitch_class_mismatch(self):

        self.pyin["pitch_class_agreement"] = False

        self.assertEqual(
            self.inspect()["action"],
            "mandatory_review"
        )

    def test_invalid_measurement(self):

        self.fine["fine_tuning_cents"] = float("nan")

        self.assertEqual(
            self.inspect()["action"],
            "review"
        )

    def test_incomplete_coverage(self):

        self.temporal["valid_ratio"] = 0.9

        self.assertEqual(
            self.inspect()["action"],
            "review"
        )

    def test_report(self):

        result = build_consensus_report(
            {"samples": [self.pyin]},
            [self.fine],
            [self.temporal]
        )

        self.assertEqual(
            result["summary"]["samples"], 1
        )

        self.assertEqual(
            result["summary"]["corrections_applied"],
            0
        )

    def test_missing_sample(self):

        with self.assertRaises(ValueError):

            build_consensus_report(
                {"samples": [self.pyin]},
                [],
                [self.temporal]
            )

    def test_duplicate_sample(self):

        with self.assertRaises(ValueError):

            build_consensus_report(
                {"samples": [self.pyin]},
                [self.fine, self.fine],
                [self.temporal]
            )


if __name__ == "__main__":
    unittest.main()
