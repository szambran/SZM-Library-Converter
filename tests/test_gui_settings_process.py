"""Cross-process settings persistence tests."""

import os
import sys
import tempfile
import subprocess
import unittest

from pathlib import Path


class TestSettingsProcess(unittest.TestCase):

    def test_preferences_survive_process_restart(self):

        with tempfile.TemporaryDirectory() as temp:

            env = os.environ.copy()
            env["XDG_CONFIG_HOME"] = temp

            writer = """
from szm_converter.gui.settings import AppSettings

settings = AppSettings()

for key in (
    "preferences/remember_geometry",
    "preferences/remember_source",
    "preferences/remember_destination",
    "export/remember_package"
):
    settings.set_preference(key, False)

assert settings.sync()
"""

            reader = """
from szm_converter.gui.settings import AppSettings

settings = AppSettings()

for key in (
    "preferences/remember_geometry",
    "preferences/remember_source",
    "preferences/remember_destination",
    "export/remember_package"
):
    assert settings.preference(key) is False, key

assert settings.sync()
"""

            for code in (writer, reader):

                result = subprocess.run(
                    [sys.executable, "-c", code],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                self.assertEqual(
                    result.returncode,
                    0,
                    result.stdout + result.stderr
                )


if __name__ == "__main__":
    unittest.main()
