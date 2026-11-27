import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from szm_converter.analyzer import save_reports

class ReportSafetyTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.report = {"samples": [{"name": "test"}]}
    def test_new_reports(self):
        self.assertEqual(save_reports(self.report, self.root), self.root / "analysis.json")
        self.assertTrue((self.root / "samples.csv").is_file())
    def test_existing_json(self):
        p = self.root / "analysis.json"
        p.write_text("original")
        with self.assertRaises(FileExistsError): save_reports(self.report, self.root)
        self.assertEqual(p.read_text(), "original")
    def test_existing_csv(self):
        p = self.root / "samples.csv"
        p.write_text("original")
        with self.assertRaises(FileExistsError): save_reports(self.report, self.root)
        self.assertEqual(p.read_text(), "original")
        self.assertFalse((self.root / "analysis.json").exists())
    def test_dangling_symlink(self):
        p = self.root / "analysis.json"
        target = self.root / "missing"
        p.symlink_to(target)
        with self.assertRaises(FileExistsError): save_reports(self.report, self.root)
        self.assertTrue(p.is_symlink())
        self.assertFalse(target.exists())
    def test_interrupt(self):
        with patch("szm_converter.analyzer.json.dump", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt): save_reports(self.report, self.root)
        self.assertFalse((self.root / "analysis.json").exists())
    def test_csv_failure(self):
        with patch("szm_converter.analyzer.csv.DictWriter", side_effect=OSError):
            with self.assertRaises(OSError): save_reports(self.report, self.root)
        self.assertFalse((self.root / "analysis.json").exists())
        self.assertFalse((self.root / "samples.csv").exists())
