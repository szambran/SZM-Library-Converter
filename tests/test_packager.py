import tempfile
import unittest
import zipfile

from pathlib import Path

from szm_converter.packager import package_library


class TestPackager(unittest.TestCase):

    def setUp(self):

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        self.root = Path(tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()

        samples = self.source / "Samples"
        samples.mkdir()

        self.audio = samples / "tone.wav"
        self.audio.write_bytes(b"synthetic fixture")

        self.output = self.root / "Test.dslibrary"

        self.preset = self.source / "Natural.dspreset"

        self.preset.write_text(
            '<DecentSampler><groups><group>'
            '<sample path="Samples/tone.wav" '
            'rootNote="69" loNote="69" hiNote="69"/>'
            '</group></groups></DecentSampler>',
            encoding="utf-8"
        )

    def package(self):

        return package_library(
            self.source,
            self.output
        )

    def test_package(self):

        result = self.package()

        self.assertEqual(result["presets"], 1)
        self.assertEqual(result["zones"], 1)
        self.assertTrue(result["integrity_verified"])

    def test_archive_contents(self):

        self.package()

        with zipfile.ZipFile(self.output) as archive:

            self.assertEqual(
                set(archive.namelist()),
                {"Natural.dspreset", "Samples/tone.wav"}
            )

            self.assertIsNone(archive.testzip())

    def test_shared_samples(self):

        (self.source / "Fast.dspreset").write_bytes(
            self.preset.read_bytes()
        )

        result = self.package()

        self.assertEqual(result["presets"], 2)
        self.assertEqual(result["zones"], 2)
        self.assertEqual(result["unique_audio_files"], 1)
        self.assertEqual(result["archive_entries"], 3)

    def test_existing_output(self):

        self.output.write_bytes(b"existing")

        with self.assertRaises(FileExistsError):
            self.package()

        self.assertEqual(
            self.output.read_bytes(), b"existing"
        )

    def test_missing_sample(self):

        self.audio.unlink()

        with self.assertRaises(FileNotFoundError):
            self.package()

        self.assertFalse(self.output.exists())

    def test_no_presets(self):

        self.preset.unlink()

        with self.assertRaises(ValueError):
            self.package()

    def test_invalid_xml(self):

        self.preset.write_text("<broken")

        with self.assertRaises(Exception):
            self.package()

        self.assertFalse(self.output.exists())

    def test_unsafe_path(self):

        self.preset.write_text(
            self.preset.read_text().replace(
                "Samples/tone.wav",
                "../outside.wav"
            )
        )

        with self.assertRaises(ValueError):
            self.package()

    def test_originals_unchanged(self):

        audio = self.audio.read_bytes()
        preset = self.preset.read_bytes()

        self.package()

        self.assertEqual(self.audio.read_bytes(), audio)
        self.assertEqual(self.preset.read_bytes(), preset)

    def test_exclude_unreferenced(self):

        (self.source / "analysis.json").write_text("{}")
        (self.source / "original.nki").write_bytes(b"test")

        self.package()

        with zipfile.ZipFile(self.output) as archive:

            self.assertNotIn(
                "analysis.json", archive.namelist()
            )

            self.assertNotIn(
                "original.nki", archive.namelist()
            )

    def test_output_inside_source(self):

        with self.assertRaises(ValueError):

            package_library(
                self.source,
                self.source / "Test.dslibrary"
            )

    def test_graphics(self):

        image = self.source / "background.png"
        image.write_bytes(b"graphic fixture")

        self.preset.write_text(
            self.preset.read_text().replace(
                "<DecentSampler>",
                '<DecentSampler><ui bgImage="background.png"/>'
            )
        )

        self.package()

        with zipfile.ZipFile(self.output) as archive:

            self.assertIn(
                "background.png", archive.namelist()
            )


if __name__ == "__main__":
    unittest.main()
