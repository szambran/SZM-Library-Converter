import tempfile
import unittest

from pathlib import Path

from szm_converter.sfz import (
    midi_note,
    parse_sfz,
    import_sfz
)


class TestSFZ(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "Test.sfz"
        (self.root / "tone.wav").write_bytes(b"fixture")

    def inspect(self, text):
        self.path.write_text(text, encoding="utf-8")
        return import_sfz(self.path)

    def test_numeric_note(self):
        self.assertEqual(midi_note("69"), 69)

    def test_named_note(self):
        self.assertEqual(midi_note("A4"), 69)

    def test_accidentals(self):
        self.assertEqual(midi_note("C#4"), 61)
        self.assertEqual(midi_note("Db4"), 61)

    def test_invalid_note(self):
        with self.assertRaises(ValueError):
            midi_note("C20")

    def test_key(self):
        result = self.inspect(
            "<region> sample=tone.wav key=A4"
        )
        zone = result["zones"][0]
        self.assertEqual(zone["root_note"], 69)
        self.assertEqual(zone["lo_note"], 69)
        self.assertEqual(zone["hi_note"], 69)

    def test_inheritance(self):
        result = self.inspect(
            "<global> lovel=1 hivel=42\n"
            "<group> pitch_keycenter=60\n"
            "<region> sample=tone.wav lokey=58 hikey=62"
        )
        zone = result["zones"][0]
        self.assertEqual(zone["root_note"], 60)
        self.assertEqual(zone["lo_note"], 58)
        self.assertEqual(zone["hi_vel"], 42)

    def test_multiple_regions(self):
        result = self.inspect(
            "<region> sample=tone.wav key=60\n"
            "<region> sample=tone.wav key=61"
        )
        self.assertEqual(result["summary"]["regions"], 2)
        self.assertEqual(
            result["summary"]["unique_samples"], 1
        )

    def test_offset_tune(self):
        result = self.inspect(
            "<region> sample=tone.wav key=69 "
            "offset=100 tune=-20"
        )
        zone = result["zones"][0]
        self.assertEqual(zone["start"], 100)
        self.assertEqual(zone["tune_cents"], -20)

    def test_comments(self):
        result = self.inspect(
            "// Comment\n"
            "<region> sample=tone.wav key=69"
        )
        self.assertEqual(len(result["zones"]), 1)

    def test_default_path(self):
        folder = self.root / "Samples"
        folder.mkdir()
        (folder / "tone.wav").write_bytes(b"fixture")

        result = self.inspect(
            "<control> default_path=Samples/\n"
            "<region> sample=tone.wav key=69"
        )
        self.assertEqual(
            result["zones"][0]["file"],
            "Samples/tone.wav"
        )

    def test_spaces_in_filename(self):
        (self.root / "my tone.wav").write_bytes(b"test")

        result = self.inspect(
            "<region> sample=my tone.wav key=69"
        )
        self.assertEqual(
            result["zones"][0]["file"],
            "my tone.wav"
        )

    def test_missing_sample(self):
        with self.assertRaises(FileNotFoundError):
            self.inspect(
                "<region> sample=missing.wav key=69"
            )

    def test_unsafe_path(self):
        with self.assertRaises(ValueError):
            self.inspect(
                "<region> sample=../tone.wav key=69"
            )

    def test_unsupported_opcode(self):
        with self.assertRaises(ValueError):
            self.inspect(
                "<region> sample=tone.wav seq_length=2"
            )

    def test_unsupported_directive(self):
        with self.assertRaises(ValueError):
            parse_sfz('#include "other.sfz"')

    def test_invalid_velocity(self):
        with self.assertRaises(ValueError):
            self.inspect(
                "<region> sample=tone.wav "
                "lovel=90 hivel=20"
            )


if __name__ == "__main__":
    unittest.main()
