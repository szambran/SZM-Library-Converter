"""Tests for persistent GUI preferences."""

import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QSettings, QByteArray

from szm_converter.gui.settings import AppSettings


class TestAppSettings(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.filename = self.root / "settings.ini"

        self.settings = self.open_settings()

    def open_settings(self):

        storage = QSettings(
            str(self.filename),
            QSettings.Format.IniFormat
        )

        return AppSettings(storage)

    def test_default_preferences(self):

        self.assertTrue(self.settings.package_enabled())
        self.assertTrue(self.settings.preference(
            "preferences/remember_geometry"
        ))

    def test_package_persistence(self):

        self.settings.remember_package(False)
        self.assertTrue(self.settings.sync())

        restored = self.open_settings()
        self.assertFalse(restored.package_enabled())

    def test_package_memory_disabled(self):

        self.settings.set_preference(
            "export/remember_package", False
        )

        self.settings.remember_package(False)
        self.assertTrue(self.settings.package_enabled())

    def test_source_directory_persistence(self):

        self.settings.remember_directory(
            "source", self.root
        )

        self.settings.sync()

        self.assertEqual(
            self.open_settings().directory("source"),
            self.root.resolve()
        )

    def test_separate_source_and_sfz_directories(self):

        source = self.root / "samples"
        sfz = self.root / "sfz"

        source.mkdir()
        sfz.mkdir()

        self.settings.remember_directory("source", source)
        self.settings.remember_directory("sfz", sfz)

        self.assertEqual(
            self.settings.directory("source"), source.resolve()
        )

        self.assertEqual(
            self.settings.directory("sfz"), sfz.resolve()
        )

    def test_destination_persistence(self):

        self.settings.remember_directory(
            "destination", self.root
        )

        self.settings.sync()

        self.assertEqual(
            self.open_settings().directory("destination"),
            self.root.resolve()
        )

    def test_missing_directory_fallback(self):

        folder = self.root / "removed"
        folder.mkdir()

        self.settings.remember_directory("source", folder)
        folder.rmdir()

        self.assertEqual(
            self.settings.directory("source"), Path.home()
        )

    def test_directory_memory_disabled(self):

        self.settings.remember_directory("source", self.root)

        self.settings.set_preference(
            "preferences/remember_source", False
        )

        self.assertEqual(
            self.settings.directory("source"), Path.home()
        )

    def test_geometry_persistence(self):

        geometry = QByteArray(b"test-geometry")

        self.settings.remember_geometry(geometry)
        self.settings.sync()

        self.assertEqual(
            self.open_settings().geometry(), geometry
        )

    def test_geometry_memory_disabled(self):

        self.settings.remember_geometry(
            QByteArray(b"test-geometry")
        )

        self.settings.set_preference(
            "preferences/remember_geometry", False
        )

        self.assertTrue(self.settings.geometry().isEmpty())

    def test_restore_defaults(self):

        self.settings.remember_package(False)
        self.settings.remember_directory("source", self.root)
        self.settings.remember_geometry(QByteArray(b"test"))

        self.settings.restore_defaults()

        self.assertTrue(self.settings.package_enabled())
        self.assertTrue(self.settings.geometry().isEmpty())

        self.assertEqual(
            self.settings.directory("source"), Path.home()
        )

    def test_unknown_preference_rejected(self):

        with self.assertRaises(KeyError):

            self.settings.set_preference(
                "export/approved_tuning", True
            )

    def test_invalid_directory_kind(self):

        with self.assertRaises(ValueError):

            self.settings.directory("unknown")

    def test_invalid_preference_type(self):

        with self.assertRaises(TypeError):

            self.settings.set_preference(
                "export/package", "false"
            )


if __name__ == "__main__":
    unittest.main()
