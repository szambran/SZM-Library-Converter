"""Integration tests for graphical Sustain export."""

import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

from pathlib import Path
from copy import deepcopy

import numpy as np
import soundfile as sf

from szm_converter.gui.export_backend import export_acoustic
from szm_converter.integrity import build_manifest


class TestGuiSustainExport(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.source = self.root / "Reference"
        self.parent = self.root / "Export"

        self.source.mkdir()
        self.parent.mkdir()

        self.filename = "A4.wav"
        self.rate = 22050
        self.frames = self.rate * 4

        time = np.arange(self.frames) / self.rate

        audio = 0.4 * np.sin(
            2 * np.pi * 440 * time
        )

        sf.write(
            self.source / self.filename,
            audio,
            self.rate,
            subtype="PCM_24"
        )

        self.mapping = {
            "mapping_version": "0.1.3",
            "library": "Reference",
            "status": "ready_for_preview",
            "complete_scan": True,
            "selection_policy": "strict",
            "summary": {
                "ready_for_preview": True,
                "review_items": 0
            },
            "zones": [{
                "file": self.filename,
                "root_note": 69,
                "lo_note": 69,
                "hi_note": 69,
                "lo_vel": 1,
                "hi_vel": 127,
                "layer": "medium",
                "start": 0,
                "tune": 0.0,
                "frequency_hz": 440.0,
                "estimated_tuning_cents": 0.0,
                "loop_enabled": False,
                "selection_reason": "unique_candidate"
            }],
            "review": []
        }

        self.audio = {
            "source": str(self.source),
            "mapping": deepcopy(self.mapping),
            "manifest": build_manifest(
                self.source, [self.filename]
            ),
            "summary": {
                "ready_for_sustain": True
            },
            "samples": [{
                "file": self.filename,
                "frames": self.frames,
                "sample_rate": self.rate,
                "suggested_start": 100,
                "loop_status": "candidate",
                "loop_start": 22050,
                "loop_end": 66150,
                "loop_crossfade": 3307,
                "correlation": 0.99,
                "onset": {
                    "onset_status": "detected",
                    "frames": self.frames,
                    "sample_rate": self.rate,
                    "suggested_start": 100
                }
            }]
        }

    def export(self, audio=None, package=True):

        return export_acoustic(
            self.source,
            self.mapping,
            self.parent,
            create_package=package,
            audio_result=audio
        )

    def assert_no_output(self):

        self.assertEqual(
            list(self.parent.iterdir()), []
        )

    def test_sustain_package(self):

        result = self.export(self.audio)

        self.assertTrue(
            result["source_integrity"]["valid"]
        )

        self.assertEqual(
            result["sustain"]["loops_applied"], 1
        )

        with zipfile.ZipFile(result["package"]) as archive:

            self.assertIsNone(archive.testzip())

            names = archive.namelist()

            self.assertEqual(
                sum(n.endswith(".dspreset") for n in names),
                3
            )

            self.assertEqual(
                sum(n.endswith(".wav") for n in names),
                1
            )

            preset = next(
                n for n in names
                if n.endswith(" Sustain.dspreset")
            )

            root = ET.fromstring(archive.read(preset))
            sample = root.find(".//sample")

            self.assertEqual(
                sample.get("loopEnabled"), "true"
            )

            self.assertEqual(
                sample.get("loopStart"), "22050"
            )

            self.assertEqual(
                sample.get("loopEnd"), "66150"
            )

            self.assertEqual(
                sample.get("loopCrossfade"), "3307"
            )

            self.assertEqual(
                sample.get("start"), "100"
            )

    def test_optional_sustain(self):

        result = self.export(package=False)

        self.assertIsNone(result["sustain"])
        self.assertIsNone(result["package"])

        presets = list(
            Path(result["destination"]).glob("*.dspreset")
        )

        self.assertEqual(len(presets), 2)

    def test_changed_source_rejected(self):

        path = self.source / self.filename

        with path.open("ab") as file:
            file.write(b"changed")

        with self.assertRaisesRegex(ValueError, "Source files changed since analysis"):
            self.export(self.audio)

        self.assert_no_output()

    def test_mapping_mismatch_rejected(self):

        self.audio["mapping"]["selection_policy"] = (
            "prefer-ndx"
        )

        with self.assertRaisesRegex(ValueError, "Audio mapping mismatch"):
            self.export(self.audio)

        self.assert_no_output()

    def test_source_mismatch_rejected(self):

        self.audio["source"] = str(self.root)

        with self.assertRaisesRegex(ValueError, "Audio source mismatch"):
            self.export(self.audio)

        self.assert_no_output()

    def test_review_required_rejected(self):

        self.audio["summary"]["ready_for_sustain"] = False

        with self.assertRaisesRegex(ValueError, "Sustain analysis requires review"):
            self.export(self.audio)

        self.assert_no_output()

    def test_invalid_loop_rejected(self):

        self.audio["samples"][0]["loop_end"] = (
            self.frames + 100
        )

        with self.assertRaisesRegex(ValueError, "Invalid loop boundaries"):
            self.export(self.audio)

        self.assert_no_output()

    def test_missing_analysis_rejected(self):

        self.audio["samples"] = []

        with self.assertRaisesRegex(ValueError, "Incomplete audio analysis"):
            self.export(self.audio)

        self.assert_no_output()

    def test_existing_destination_protected(self):

        destination = self.parent / "Reference Converted"
        destination.mkdir()

        marker = destination / "keep.txt"
        marker.write_text("protected")

        with self.assertRaises(FileExistsError):
            self.export(self.audio)

        self.assertEqual(
            marker.read_text(), "protected"
        )

    def test_existing_package_protected(self):

        package = self.parent / "Reference.dslibrary"
        package.write_bytes(b"protected")

        with self.assertRaises(FileExistsError):
            self.export(self.audio)

        self.assertEqual(
            package.read_bytes(), b"protected"
        )


if __name__ == "__main__":
    unittest.main()
