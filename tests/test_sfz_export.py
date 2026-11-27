import tempfile
import unittest
import xml.etree.ElementTree as ET

from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.sfz_export import export_sfz


class TestSFZExport(unittest.TestCase):

    def setUp(self):

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        self.root = Path(tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()

        self.output = self.root / "converted"
        self.audio = self.source / "tone.wav"
        self.sfz = self.source / "Test.sfz"

        sr = 44100
        time = np.arange(sr) / sr

        sf.write(
            self.audio,
            0.5 * np.sin(2 * np.pi * 440 * time),
            sr,
            subtype="FLOAT"
        )

        self.sfz.write_text(
            "<region> sample=tone.wav key=69 "
            "lovel=1 hivel=42 offset=100 tune=-20",
            encoding="utf-8"
        )

    def export(self):

        return export_sfz(self.sfz, self.output)

    def test_export(self):

        result = self.export()

        self.assertEqual(result["regions"], 1)
        self.assertEqual(result["unique_samples"], 1)
        self.assertTrue(result["integrity_verified"])

    def test_mapping(self):

        self.export()

        sample = ET.parse(
            self.output / "Imported.dspreset"
        ).find(".//sample")

        self.assertEqual(sample.get("rootNote"), "69")
        self.assertEqual(sample.get("loNote"), "69")
        self.assertEqual(sample.get("hiNote"), "69")
        self.assertEqual(sample.get("loVel"), "1")
        self.assertEqual(sample.get("hiVel"), "42")
        self.assertEqual(sample.get("start"), "100")

        self.assertAlmostEqual(
            float(sample.get("tuning")), -0.2
        )

    def test_audio_format(self):

        self.export()

        path = next(
            (self.output / "Samples").glob("*.wav")
        )

        info = sf.info(str(path))

        self.assertEqual(info.subtype, "PCM_24")
        self.assertEqual(info.frames, 44100)
        self.assertEqual(info.samplerate, 44100)

    def test_shared_samples(self):

        with self.sfz.open("a") as file:

            file.write(
                "\n<region> sample=tone.wav key=70"
            )

        result = self.export()

        self.assertEqual(result["regions"], 2)
        self.assertEqual(result["unique_samples"], 1)

    def test_originals_unchanged(self):

        audio = self.audio.read_bytes()
        source = self.sfz.read_bytes()

        self.export()

        self.assertEqual(self.audio.read_bytes(), audio)
        self.assertEqual(self.sfz.read_bytes(), source)

    def test_invalid_offset(self):

        self.sfz.write_text(
            "<region> sample=tone.wav key=69 offset=99999"
        )

        with self.assertRaises(ValueError):
            self.export()

        self.assertFalse(self.output.exists())

    def test_existing_output(self):

        self.output.mkdir()

        with self.assertRaises(FileExistsError):
            self.export()

    def test_missing_audio(self):

        self.audio.unlink()

        with self.assertRaises(FileNotFoundError):
            self.export()

    def test_unsupported_opcode(self):

        self.sfz.write_text(
            "<region> sample=tone.wav key=69 seq_length=2"
        )

        with self.assertRaises(ValueError):
            self.export()

    def test_output_inside_source(self):

        with self.assertRaises(ValueError):

            export_sfz(
                self.sfz,
                self.source / "converted"
            )


if __name__ == "__main__":
    unittest.main()
