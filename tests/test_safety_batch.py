import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from szm_converter.safety import output_identity, cleanup_owned, exclusive_output
from szm_converter.gui.export_backend import export_library


class BatchSafetyTests(unittest.TestCase):
    def fixture(self, module, name):
        cls = getattr(__import__(module), name)
        obj = cls()
        self.addCleanup(obj.doCleanups)
        obj.setUp()
        return obj

    def test_replacement_retained(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "output"
            p.write_text("old")
            identity = output_identity(p)
            p.rename(Path(tmp) / "old")
            p.write_text("new")
            with self.assertWarns(RuntimeWarning):
                self.assertFalse(cleanup_owned(p, identity))
            self.assertEqual(p.read_text(), "new")

    def test_exclusive_existing_preserved(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "output"
            p.write_text("original")
            with self.assertRaises(FileExistsError):
                with exclusive_output(p):
                    pass
            self.assertEqual(p.read_text(), "original")

    def test_converter_interrupt(self):
        f = self.fixture("test_converter", "TestConverter")
        with patch("szm_converter.converter.convert_audio", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                f.convert()
        self.assertFalse(f.output.exists())

    def test_sustain_interrupt(self):
        f = self.fixture("test_sustain", "TestSustain")
        before = f.fast.read_bytes(), f.audio.read_bytes()
        with patch("xml.etree.ElementTree.ElementTree.write", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                f.generate()
        self.assertFalse(f.output.exists())
        self.assertEqual(before, (f.fast.read_bytes(), f.audio.read_bytes()))

    def test_tuned_interrupt(self):
        f = self.fixture("test_tuning_export", "TestTuningExport")
        with patch("xml.etree.ElementTree.ElementTree.write", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                f.export()
        self.assertFalse(f.destination.exists())

    def test_tuned_broken_link(self):
        f = self.fixture("test_tuning_export", "TestTuningExport")
        target = f.root / "missing.dspreset"
        f.destination.symlink_to(target)
        with self.assertRaises(FileExistsError):
            f.export()
        self.assertTrue(f.destination.is_symlink())
        self.assertFalse(target.exists())

    def test_sfz_package_failure(self):
        f = self.fixture("test_sfz_export", "TestSFZExport")
        parent = f.root / "exports"
        parent.mkdir()
        before = f.audio.read_bytes(), f.sfz.read_bytes()
        with patch("szm_converter.gui.export_backend.package_library", side_effect=OSError("test")):
            with self.assertRaises(OSError):
                export_library(f.sfz, parent)
        self.assertEqual(list(parent.iterdir()), [])
        self.assertEqual(before, (f.audio.read_bytes(), f.sfz.read_bytes()))
