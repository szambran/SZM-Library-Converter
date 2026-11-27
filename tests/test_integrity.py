import tempfile
import unittest

from pathlib import Path

from szm_converter.integrity import (
    build_manifest,
    verify_manifest,
    sha256_file,
    safe_file
)


class TestIntegrity(unittest.TestCase):

    def setUp(self):

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.root = Path(self.tmp.name)
        self.file = self.root / "sample.wav"
        self.file.write_bytes(b"synthetic sample")

    def manifest(self):

        return build_manifest(
            self.root, ["sample.wav"]
        )

    def test_hash_length(self):

        self.assertEqual(
            len(sha256_file(self.file)), 64
        )

    def test_valid_manifest(self):

        result = verify_manifest(
            self.root, self.manifest()
        )

        self.assertTrue(result["valid"])

    def test_modified_file(self):

        manifest = self.manifest()

        self.file.write_bytes(b"modified sample!")

        self.assertFalse(
            verify_manifest(
                self.root, manifest
            )["valid"]
        )

    def test_missing_file(self):

        manifest = self.manifest()

        self.file.unlink()

        self.assertFalse(
            verify_manifest(
                self.root, manifest
            )["valid"]
        )

    def test_unsafe_path(self):

        with self.assertRaises(ValueError):

            safe_file(self.root, "../outside.wav")

    def test_absolute_path(self):

        with self.assertRaises(ValueError):

            safe_file(self.root, str(self.file))

    def test_duplicate_filename(self):

        with self.assertRaises(ValueError):

            build_manifest(
                self.root,
                ["sample.wav", "sample.wav"]
            )

    def test_original_unchanged(self):

        before = self.file.read_bytes()

        manifest = self.manifest()

        verify_manifest(self.root, manifest)

        self.assertEqual(
            self.file.read_bytes(), before
        )


if __name__ == "__main__":
    unittest.main()
