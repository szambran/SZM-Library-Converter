import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

class MappingDestinationTests(unittest.TestCase):
    def test_cli_rejects_dangling_symlink(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "analysis.json"
            source.write_text("{}")
            target = root / "missing.json"
            link = root / "mapping.json"
            link.symlink_to(target)
            result = subprocess.run(
                [sys.executable, "-m", "szm_converter.mapping", str(source), "--output", str(link)],
                capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("FileExistsError", result.stderr)
            self.assertTrue(link.is_symlink())
            self.assertFalse(target.exists())
            self.assertEqual(source.read_text(), "{}")
