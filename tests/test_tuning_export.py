import tempfile
import unittest
import xml.etree.ElementTree as ET

from pathlib import Path

from szm_converter.integrity import build_manifest
from szm_converter.tuning_export import export_tuned


class TestTuningExport(unittest.TestCase):

    def setUp(self):

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.root = Path(self.tmp.name)

        self.audio = self.root / "sample.wav"
        self.audio.write_bytes(b"synthetic fixture")

        self.preset = self.root / "Natural.dspreset"
        self.destination = self.root / "Tuned.dspreset"

        self.preset.write_text(
            '<DecentSampler><groups><group>'
            '<sample path="sample.wav" rootNote="69" '
            'loNote="69" hiNote="69"/>'
            '</group></groups></DecentSampler>',
            encoding="utf-8"
        )

        self.manifest = build_manifest(
            self.root, ["sample.wav"]
        )

        self.decision = {
            "file": "sample.wav",
            "reference_midi": 69,
            "action": "propose",
            "suggested_correction_cents": 20
        }

    def export(self, approved=True):

        return export_tuned(
            self.preset,
            self.destination,
            self.manifest,
            [self.decision],
            approved=approved
        )

    def tuning(self):

        return ET.parse(
            self.destination
        ).find(".//sample").get("tuning")

    def test_positive_correction(self):

        self.export()

        self.assertAlmostEqual(
            float(self.tuning()), 0.2
        )

    def test_negative_correction(self):

        self.decision[
            "suggested_correction_cents"
        ] = -20

        self.export()

        self.assertAlmostEqual(
            float(self.tuning()), -0.2
        )

    def test_preserve(self):

        self.decision["action"] = "preserve"

        result = self.export()

        self.assertEqual(result["corrections"], 0)
        self.assertIsNone(self.tuning())

    def test_review(self):

        self.decision["action"] = "review"

        result = self.export()

        self.assertEqual(result["corrections"], 0)

    def test_mandatory_review(self):

        self.decision["action"] = "mandatory_review"

        with self.assertRaises(ValueError):
            self.export()

    def test_approval_required(self):

        with self.assertRaises(ValueError):
            self.export(approved=False)

    def test_modified_audio(self):

        self.audio.write_bytes(b"modified")

        with self.assertRaises(ValueError):
            self.export()

    def test_invalid_correction(self):

        self.decision[
            "suggested_correction_cents"
        ] = 100

        with self.assertRaises(ValueError):
            self.export()

    def test_nan_correction(self):

        self.decision[
            "suggested_correction_cents"
        ] = float("nan")

        with self.assertRaises(ValueError):
            self.export()

    def test_midi_mismatch(self):

        self.decision["reference_midi"] = 70

        with self.assertRaises(ValueError):
            self.export()

    def test_existing_destination(self):

        self.destination.write_bytes(b"existing")

        with self.assertRaises(FileExistsError):
            self.export()

        self.assertEqual(
            self.destination.read_bytes(),
            b"existing"
        )

    def test_originals_unchanged(self):

        audio = self.audio.read_bytes()
        preset = self.preset.read_bytes()

        self.export()

        self.assertEqual(
            self.audio.read_bytes(), audio
        )

        self.assertEqual(
            self.preset.read_bytes(), preset
        )

    def test_existing_tuning(self):

        text = self.preset.read_text()

        self.preset.write_text(
            text.replace(
                'rootNote="69"',
                'rootNote="69" tuning="0.2"'
            )
        )

        with self.assertRaises(ValueError):
            self.export()


if __name__ == "__main__":
    unittest.main()
