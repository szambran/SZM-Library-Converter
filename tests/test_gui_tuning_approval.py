"""Tests for explicit tuning correction approval."""

import unittest

from copy import deepcopy

from szm_converter.gui.tuning_approval import (
    prepare_approved_decisions
)


class TestTuningApproval(unittest.TestCase):

    def setUp(self):

        samples = []

        for name, action, cents in [
            ("low.wav", "propose", 20),
            ("medium.wav", "preserve", 0),
            ("high.wav", "propose", -20),
            ("review.wav", "review", 0),
            ("expression.wav", "preserve_expression", 0)
        ]:

            samples.append({
                "file": name,
                "mapped_midi": 69,
                "reference_midi": 69,
                "action": action,
                "suggested_correction_cents": cents,
                "applied_correction_cents": 0
            })

        self.result = {
            "mode": "advisory",
            "integrity": {"valid": True},
            "manifest": {
                "files": {
                    sample["file"]: {}
                    for sample in samples
                }
            },
            "samples": samples
        }

    def prepare(self, files):

        return prepare_approved_decisions(
            self.result, files
        )

    def test_individual_approval(self):

        result = self.prepare(["low.wav"])

        self.assertEqual(
            result["summary"]["approved_corrections"], 1
        )

        decisions = {
            sample["file"]: sample
            for sample in result["decisions"]
        }

        self.assertEqual(
            decisions["low.wav"]["action"], "propose"
        )

        self.assertEqual(
            decisions["high.wav"]["action"], "preserve"
        )

        self.assertEqual(
            decisions["high.wav"][
                "suggested_correction_cents"
            ], 0
        )

    def test_approve_all(self):

        result = self.prepare(["low.wav", "high.wav"])

        self.assertEqual(
            result["summary"]["approved_corrections"], 2
        )

        self.assertEqual(
            result["summary"]["unapproved_proposals"], 0
        )

    def test_no_approval(self):

        with self.assertRaisesRegex(
            ValueError, "No approved corrections"
        ):
            self.prepare([])

    def test_preserve_rejected(self):

        with self.assertRaisesRegex(
            ValueError, "Only proposed corrections"
        ):
            self.prepare(["medium.wav"])

    def test_expression_rejected(self):

        with self.assertRaisesRegex(
            ValueError, "Only proposed corrections"
        ):
            self.prepare(["expression.wav"])

    def test_review_rejected(self):

        with self.assertRaisesRegex(
            ValueError, "Only proposed corrections"
        ):
            self.prepare(["review.wav"])

    def test_unknown_sample(self):

        with self.assertRaisesRegex(
            ValueError, "Unknown approved sample"
        ):
            self.prepare(["missing.wav"])

    def test_duplicate_approval(self):

        with self.assertRaisesRegex(
            ValueError, "Duplicate approval"
        ):
            self.prepare(["low.wav", "low.wav"])

    def test_mandatory_review(self):

        self.result["samples"][3]["action"] = (
            "mandatory_review"
        )

        with self.assertRaisesRegex(
            ValueError, "Unresolved root note conflict"
        ):
            self.prepare(["low.wav"])

    def test_invalid_correction(self):

        for value in [0, 26, -26, float("nan"), True]:

            with self.subTest(value=value):

                self.result["samples"][0][
                    "suggested_correction_cents"
                ] = value

                with self.assertRaisesRegex(
                    ValueError, "Invalid correction"
                ):
                    self.prepare(["low.wav"])

    def test_invalid_integrity(self):

        self.result["integrity"]["valid"] = False

        with self.assertRaisesRegex(
            ValueError, "Invalid tuning analysis integrity"
        ):
            self.prepare(["low.wav"])

    def test_manifest_mismatch(self):

        del self.result["manifest"]["files"]["high.wav"]

        with self.assertRaisesRegex(
            ValueError, "Tuning manifest mismatch"
        ):
            self.prepare(["low.wav"])

    def test_reference_mismatch(self):

        self.result["samples"][0]["reference_midi"] = 70

        with self.assertRaisesRegex(
            ValueError, "Reference note mismatch"
        ):
            self.prepare(["low.wav"])

    def test_original_analysis_unchanged(self):

        original = deepcopy(self.result)

        result = self.prepare(["low.wav"])

        self.assertEqual(self.result, original)

        self.assertEqual(
            result["summary"]["corrections_applied"], 0
        )

        result["decisions"][0]["action"] = "review"

        self.assertEqual(self.result, original)

    def test_duplicate_decision(self):

        self.result["samples"].append(
            deepcopy(self.result["samples"][0])
        )

        with self.assertRaisesRegex(
            ValueError, "Duplicate tuning decision"
        ):
            self.prepare(["low.wav"])


if __name__ == "__main__":
    unittest.main()
