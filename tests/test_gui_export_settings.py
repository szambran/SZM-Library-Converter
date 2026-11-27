"""GUI export preferences integration tests."""

import os
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QCheckBox

from szm_converter.gui.settings import AppSettings
from szm_converter.gui.export_page import ExportPage


class TestExportSettings(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.filename = self.root / "settings.ini"

        self.settings = self.open_settings()

    def open_settings(self):

        return AppSettings(
            QSettings(
                str(self.filename),
                QSettings.Format.IniFormat
            )
        )

    def page(self, settings=None):

        page = ExportPage(
            settings=settings
            if settings is not None
            else self.settings
        )

        self.addCleanup(page.close)

        return page

    def test_package_default_enabled(self):

        page = self.page()

        self.assertTrue(page.package.isChecked())

    def test_package_unchecked_persists(self):

        page = self.page()
        page.package.setChecked(False)

        restored = self.page(self.open_settings())

        self.assertFalse(restored.package.isChecked())

    def test_package_checked_persists(self):

        page = self.page()
        page.package.setChecked(False)
        page.package.setChecked(True)

        restored = self.page(self.open_settings())

        self.assertTrue(restored.package.isChecked())

    def test_package_memory_disabled(self):

        self.settings.set_preference(
            "export/remember_package", False
        )

        page = self.page()
        page.package.setChecked(False)

        restored = self.page(self.open_settings())

        self.assertTrue(restored.package.isChecked())

    def test_destination_not_preselected(self):

        self.settings.remember_directory(
            "destination", self.root
        )

        page = self.page()

        self.assertEqual(page.destination.text(), "")
        self.assertFalse(page.convert.isEnabled())

    def test_destination_dialog_uses_saved_folder(self):

        self.settings.remember_directory(
            "destination", self.root
        )

        page = self.page()

        with patch(
            "szm_converter.gui.export_page."
            "QFileDialog.getExistingDirectory",
            return_value=""
        ) as dialog:

            page.browse_folder()

        self.assertEqual(
            dialog.call_args.args[2],
            str(self.root.resolve())
        )

    def test_destination_selection_is_saved(self):

        page = self.page()

        with patch(
            "szm_converter.gui.export_page."
            "QFileDialog.getExistingDirectory",
            return_value=str(self.root)
        ):

            page.browse_folder()

        self.assertEqual(
            self.open_settings().directory("destination"),
            self.root.resolve()
        )

    def test_destination_memory_disabled(self):

        self.settings.remember_directory(
            "destination", self.root
        )

        self.settings.set_preference(
            "preferences/remember_destination", False
        )

        page = self.page()

        with patch(
            "szm_converter.gui.export_page."
            "QFileDialog.getExistingDirectory",
            return_value=""
        ) as dialog:

            page.browse_folder()

        self.assertEqual(
            dialog.call_args.args[2],
            str(Path.home())
        )

    def test_sustain_and_tuned_never_persist(self):

        page = self.page()

        page.set_source(self.root, acoustic=True)
        page.set_sustain_available(True)
        page.set_tuned_available(12)

        page.sustain.setChecked(True)
        page.tuned.setChecked(True)

        restored = self.page(self.open_settings())

        self.assertFalse(restored.sustain.isChecked())
        self.assertFalse(restored.tuned.isChecked())

        self.assertFalse(restored.sustain.isEnabled())
        self.assertFalse(restored.tuned.isEnabled())

        self.assertEqual(restored.approved_count, 0)

    def test_conversion_report_remains_mandatory(self):

        page = self.page()

        reports = [
            checkbox
            for checkbox in page.findChildren(QCheckBox)
            if checkbox.text() == "Conversion report"
        ]

        self.assertEqual(len(reports), 1)
        self.assertTrue(reports[0].isChecked())
        self.assertFalse(reports[0].isEnabled())

    def test_restore_defaults_updates_package(self):

        page = self.page()
        page.package.setChecked(False)

        self.settings.restore_defaults()
        page.reload_preferences()

        self.assertTrue(page.package.isChecked())

    def test_cancel_destination_does_not_save(self):

        page = self.page()

        with patch(
            "szm_converter.gui.export_page."
            "QFileDialog.getExistingDirectory",
            return_value=""
        ):

            page.browse_folder()

        self.assertEqual(page.destination.text(), "")

        self.assertFalse(
            self.settings.storage.contains(
                "paths/destination"
            )
        )


if __name__ == "__main__":
    unittest.main()
