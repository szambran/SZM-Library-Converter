"""Integration tests for GUI tuning analysis."""

import tempfile
import unittest

from pathlib import Path
from copy import deepcopy
from unittest.mock import patch

import numpy as np
import soundfile as sf

from szm_converter.gui.tuning_backend import analyze_tuning


MODULE = "szm_converter.gui.tuning_backend"


class TestGuiTuningBackend(unittest.TestCase):

    def setUp(self):

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.source = Path(temp.name)
        self.filename = "Reference_A4.wav"
        self.path = self.source / self.filename

        sf.write(
            self.path,
            np.zeros(22050),
            22050,
            subtype="PCM_24"
        )

        self.original = self.path.read_bytes()

        self.mapping = {
            "status": "ready_for_preview",
            "complete_scan": True,
            "selection_policy": "strict",
            "review": [],
            "zones": [{
                "file": self.filename,
                "root_note": 69,
                "lo_note": 69,
                "hi_note": 69,
                "lo_vel": 1,
                "hi_vel": 127,
                "layer": "medium"
            }]
        }

        self.pyin = {
            "acoustic_midi": 69,
            "pitch_status": "stable_candidate",
            "tuning_cents": 20.0,
            "voiced_probability": 0.99,
            "voiced_ratio": 1.0
        }

        self.fine = {
            "reference_midi": 69,
            "fine_pitch_status": "candidate",
            "fine_tuning_cents": 20.0
        }

        self.temporal = {
            "reference_midi": 69,
            "temporal_status": "stable_offset",
            "median_cents": 20.0,
            "valid_ratio": 1.0
        }

        for name, result in (
            ("analyze_pitch", self.pyin),
            ("analyze_fine_pitch", self.fine),
            ("analyze_temporal_pitch", self.temporal)
        ):

            mock = patch(
                f"{MODULE}.{name}",
                return_value=result
            )

            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)

    def analyze(self, progress=None):

        return analyze_tuning(
            self.source,
            self.mapping,
            progress=progress
        )

    def test_proposed_correction(self):

        result = self.analyze()
        sample = result["samples"][0]

        self.assertEqual(sample["action"], "propose")
        self.assertEqual(
            sample["suggested_correction_cents"], -20.0
        )
        self.assertEqual(
            sample["applied_correction_cents"], 0.0
        )
        self.assertEqual(result["summary"]["propose"], 1)
        self.assertEqual(
            result["summary"]["corrections_applied"], 0
        )

    def test_preserve_tuning(self):

        self.pyin["tuning_cents"] = 0.0
        self.fine["fine_tuning_cents"] = 0.0
        self.temporal["median_cents"] = 0.0
        self.temporal["temporal_status"] = "stable"

        result = self.analyze()

        self.assertEqual(
            result["samples"][0]["action"], "preserve"
        )
        self.assertEqual(result["summary"]["preserve"], 1)

    def test_preserve_expression(self):

        self.pyin["tuning_cents"] = 3.0
        self.fine["fine_tuning_cents"] = 3.0
        self.temporal["median_cents"] = 3.0
        self.temporal["temporal_status"] = "vibrato_candidate"

        result = self.analyze()

        self.assertEqual(
            result["samples"][0]["action"],
            "preserve_expression"
        )
        self.assertEqual(result["summary"]["preserve"], 1)

    def test_detector_disagreement(self):

        self.fine["fine_tuning_cents"] = -20.0

        result = self.analyze()

        self.assertEqual(
            result["samples"][0]["action"], "review"
        )
        self.assertEqual(result["summary"]["review"], 1)
        self.assertEqual(
            result["samples"][0]["suggested_correction_cents"],
            0.0
        )

    def test_reference_note_mismatch(self):

        self.pyin["acoustic_midi"] = 70

        result = self.analyze()

        self.assertEqual(
            result["samples"][0]["action"],
            "mandatory_review"
        )
        self.assertEqual(result["summary"]["review"], 1)

    def test_original_integrity(self):

        mapping_before = deepcopy(self.mapping)
        result = self.analyze()

        self.assertTrue(result["integrity"]["valid"])
        self.assertEqual(result["integrity"]["checked"], 1)
        self.assertEqual(
            self.path.read_bytes(), self.original
        )
        self.assertEqual(self.mapping, mapping_before)
        self.assertEqual(
            list(self.source.iterdir()), [self.path]
        )

    def test_progress_callback(self):

        calls = []

        def progress(current, total, sample):
            calls.append(
                (current, total, sample["file"])
            )

        self.analyze(progress=progress)

        self.assertEqual(
            calls, [(1, 1, self.filename)]
        )

    def test_changed_source_rejected(self):

        def progress(current, total, sample):

            with self.path.open("ab") as file:
                file.write(b"changed")

        with self.assertRaisesRegex(
            ValueError,
            "Source files changed during tuning analysis"
        ):
            self.analyze(progress=progress)

    def test_invalid_mapping_rejected(self):

        self.mapping["status"] = "review_required"

        with self.assertRaisesRegex(
            ValueError,
            "Mapping requires review"
        ):
            self.analyze()

        self.analyze_pitch.assert_not_called()

    def test_conflicting_reference_notes(self):

        zone = deepcopy(self.mapping["zones"][0])

        zone.update({
            "root_note": 70,
            "lo_note": 70,
            "hi_note": 70
        })

        self.mapping["zones"].append(zone)

        with self.assertRaisesRegex(
            ValueError,
            "Conflicting reference notes"
        ):
            self.analyze()

        self.analyze_pitch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
