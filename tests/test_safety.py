"""Filesystem safety regression tests."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from szm_converter.safety import validate_new_destination
from szm_converter.packager import package_library


class DestinationSafetyTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory(
            prefix="szm-safety-"
        )
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_new_destination(self):
        path = self.root / "new.dslibrary"

        self.assertEqual(
            validate_new_destination(path),
            path.resolve()
        )
        self.assertFalse(path.exists())

    def test_existing_file(self):
        path = self.root / "existing.txt"
        path.write_text("protected")

        with self.assertRaises(FileExistsError):
            validate_new_destination(path)

        self.assertEqual(
            path.read_text(), "protected"
        )

    def test_existing_directory(self):
        path = self.root / "existing"
        path.mkdir()

        with self.assertRaises(FileExistsError):
            validate_new_destination(path)

        self.assertTrue(path.is_dir())

    def test_symlink_to_file(self):
        target = self.root / "original.txt"
        target.write_text("protected")

        link = self.root / "link"
        link.symlink_to(target)

        with self.assertRaises(FileExistsError):
            validate_new_destination(link)

        self.assertTrue(link.is_symlink())
        self.assertEqual(
            target.read_text(), "protected"
        )

    def test_symlink_to_directory(self):
        target = self.root / "original"
        target.mkdir()

        link = self.root / "link"
        link.symlink_to(
            target, target_is_directory=True
        )

        with self.assertRaises(FileExistsError):
            validate_new_destination(link)

        self.assertTrue(link.is_symlink())
        self.assertTrue(target.is_dir())

    def test_broken_symlink(self):
        target = self.root / "missing"
        link = self.root / "link"
        link.symlink_to(target)

        with self.assertRaises(FileExistsError):
            validate_new_destination(link)

        self.assertFalse(target.exists())
        self.assertTrue(link.is_symlink())

    def test_relative_destination(self):
        import os

        path = self.root / "new.dslibrary"
        relative = os.path.relpath(path)

        self.assertEqual(
            validate_new_destination(relative),
            path.resolve()
        )

    def test_missing_parent_not_created(self):
        parent = self.root / "missing"
        path = parent / "new.dslibrary"

        self.assertEqual(
            validate_new_destination(path),
            path.resolve()
        )
        self.assertFalse(parent.exists())

    def test_expanduser_destination(self):
        from unittest.mock import patch

        with patch.dict(
            "os.environ",
            {"HOME": str(self.root)}
        ):
            result = validate_new_destination(
                "~/new.dslibrary"
            )

        self.assertEqual(
            result,
            self.root.resolve() / "new.dslibrary"
        )
        self.assertFalse(result.exists())

    def test_string_destination(self):
        path = self.root / "new.dslibrary"

        self.assertEqual(
            validate_new_destination(str(path)),
            path.resolve()
        )

    def test_packager_rejects_broken_symlink(self):
        import numpy as np
        import soundfile as sf

        source = self.root / "Library"
        samples = source / "Samples"
        samples.mkdir(parents=True)

        audio = samples / "test.wav"

        sf.write(
            audio, np.zeros(4410), 44100
        )

        original_audio = audio.read_bytes()

        preset = ET.Element("DecentSampler")
        groups = ET.SubElement(preset, "groups")
        group = ET.SubElement(groups, "group")

        ET.SubElement(
            group,
            "sample",
            {
                "path": "Samples/test.wav",
                "rootNote": "60",
                "loNote": "60",
                "hiNote": "60"
            }
        )

        ET.ElementTree(preset).write(
            source / "Test.dspreset",
            encoding="utf-8",
            xml_declaration=True
        )

        target = self.root / "Unexpected.dslibrary"
        link = self.root / "Requested.dslibrary"

        link.symlink_to(target)

        with self.assertRaises(FileExistsError):
            package_library(source, link)

        self.assertFalse(target.exists())
        self.assertTrue(link.is_symlink())
        self.assertEqual(
            audio.read_bytes(), original_audio
        )


class EngineDestinationTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory(
            prefix="szm-engine-safety-"
        )
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

        self.source = self.root / "Source"
        self.source.mkdir()

        self.original = self.source / "original.txt"
        self.original.write_bytes(b"Protected original")

        self.sfz = self.source / "Test.sfz"
        self.sfz.write_text("<region>")

        self.fast = self.source / "Fast.dspreset"
        self.fast.write_text("<DecentSampler/>")

    def check_destination(self, engine, kind):

        from szm_converter.converter import convert_library
        from szm_converter.sfz_export import export_sfz
        from szm_converter.sustain import create_sustain

        target = self.root / "Target"
        link = self.root / "Requested"

        if kind == "file":
            target = self.original

        elif kind == "directory":
            target = self.source

        link.symlink_to(
            target,
            target_is_directory=(kind == "directory")
        )

        before = {
            p.name: p.read_bytes()
            for p in self.source.iterdir()
            if p.is_file()
        }

        with self.assertRaises(FileExistsError):

            if engine == "converter":
                convert_library(
                    self.source, {}, [],
                    link, "Safety Test"
                )

            elif engine == "sfz":
                export_sfz(self.sfz, link)

            elif engine == "sustain":
                create_sustain(self.fast, {}, link)

            else:
                self.fail("Unknown engine")

        self.assertTrue(link.is_symlink())
        self.assertEqual(link.readlink(), target)

        if kind == "broken":
            self.assertFalse(target.exists())

        after = {
            p.name: p.read_bytes()
            for p in self.source.iterdir()
            if p.is_file()
        }

        self.assertEqual(before, after)

    def test_converter_broken_symlink(self):
        self.check_destination("converter", "broken")

    def test_converter_file_symlink(self):
        self.check_destination("converter", "file")

    def test_converter_directory_symlink(self):
        self.check_destination("converter", "directory")

    def test_sfz_broken_symlink(self):
        self.check_destination("sfz", "broken")

    def test_sfz_file_symlink(self):
        self.check_destination("sfz", "file")

    def test_sfz_directory_symlink(self):
        self.check_destination("sfz", "directory")

    def test_sustain_broken_symlink(self):
        self.check_destination("sustain", "broken")

    def test_sustain_file_symlink(self):
        self.check_destination("sustain", "file")

    def test_sustain_directory_symlink(self):
        self.check_destination("sustain", "directory")


if __name__ == "__main__":
    unittest.main()
