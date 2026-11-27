import shutil
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.duplicates import (
    file_sha256,
    audio_sha256,
    fingerprint,
    duplicate_groups
)


class TestDuplicates(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.folder = Path(self.tmp.name)

        self.audio = np.sin(
            2 * np.pi * 440
            * np.arange(44100) / 44100
        ) * 0.5

        self.a = self.folder / "a.wav"
        self.b = self.folder / "b.wav"

        sf.write(
            self.a, self.audio,
            44100, subtype="FLOAT"
        )

    def test_identical_files(self):
        shutil.copyfile(self.a, self.b)

        self.assertEqual(
            file_sha256(self.a),
            file_sha256(self.b)
        )

    def test_identical_audio(self):
        shutil.copyfile(self.a, self.b)

        self.assertEqual(
            audio_sha256(self.a),
            audio_sha256(self.b)
        )

    def test_different_metadata(self):
        data = bytearray(self.a.read_bytes())

        data.extend(
            struct.pack("<4sI", b"JUNK", 4)
            + b"TEST"
        )

        struct.pack_into(
            "<I", data, 4, len(data) - 8
        )

        self.b.write_bytes(data)

        self.assertNotEqual(
            file_sha256(self.a),
            file_sha256(self.b)
        )

        self.assertEqual(
            audio_sha256(self.a),
            audio_sha256(self.b)
        )

    def test_different_audio(self):
        sf.write(
            self.b, self.audio * 0.5,
            44100, subtype="FLOAT"
        )

        self.assertNotEqual(
            audio_sha256(self.a),
            audio_sha256(self.b)
        )

    def test_different_sample_rate(self):
        sf.write(
            self.b, self.audio,
            22050, subtype="FLOAT"
        )

        self.assertNotEqual(
            audio_sha256(self.a),
            audio_sha256(self.b)
        )

    def test_different_channels(self):
        stereo = np.column_stack((
            self.audio, self.audio
        ))

        sf.write(
            self.b, stereo,
            44100, subtype="FLOAT"
        )

        self.assertNotEqual(
            audio_sha256(self.a),
            audio_sha256(self.b)
        )

    def test_missing_file(self):
        result = fingerprint(self.b)

        self.assertEqual(
            result["hash_status"], "error"
        )

    def test_duplicate_groups(self):
        samples = [
            {"file": "a.wav", "hash": "abc"},
            {"file": "b.wav", "hash": "abc"},
            {"file": "c.wav", "hash": "xyz"}
        ]

        groups = duplicate_groups(
            samples, "hash"
        )

        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["count"], 2)

        self.assertEqual(
            groups[0]["files"],
            ["a.wav", "b.wav"]
        )


if __name__ == "__main__":
    unittest.main()
