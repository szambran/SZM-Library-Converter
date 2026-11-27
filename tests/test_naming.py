import unittest

from szm_converter.naming import parse_filename
from szm_converter.sidecars import match_ndx


class TestNaming(unittest.TestCase):

    def test_anglo(self):
        r = parse_filename("Piano_C4.wav")
        self.assertEqual(r["midi_candidate"], 60)

    def test_sharp(self):
        r = parse_filename("Bass_F#2.wav")
        self.assertEqual(r["midi_candidate"], 42)

    def test_flat(self):
        r = parse_filename("Strings_Bb3.wav")
        self.assertEqual(r["midi_candidate"], 58)

    def test_latin(self):
        r = parse_filename("Piano_Do4.wav")
        self.assertEqual(r["midi_candidate"], 60)

    def test_latin_without_octave(self):
        r = parse_filename("1Cho_Hi_Sol.wav")
        self.assertEqual(r["pitch_class"], 7)
        self.assertIsNone(r["midi_candidate"])

    def test_variant(self):
        r = parse_filename("12Cho_Lo_Fa#-[1].wav")
        self.assertEqual(r["sequence_index"], 12)
        self.assertEqual(r["variant_index"], 1)
        self.assertEqual(r["pitch_class"], 6)

    def test_latin_flat(self):
        r = parse_filename("16Cho_Lo_Sib2.wav")
        self.assertEqual(r["pitch_class"], 10)

    def test_negative_octave(self):
        r = parse_filename("Synth_C-1.wav")
        self.assertEqual(r["midi_candidate"], 0)

    def test_unknown(self):
        r = parse_filename("Kick_001.wav")
        self.assertIsNone(r["midi_candidate"])

    def test_ndx_matching(self):
        samples = [
            {"file": "Note.wav"},
            {"file": "Note-[1].wav"}
        ]

        instruments = [
            {
                "file": "__NI_SMPL_ADD__/Note-[1].ndx",
                "extension": ".ndx"
            }
        ]

        summary = match_ndx(samples, instruments)

        self.assertEqual(summary["matched"], 1)
        self.assertEqual(summary["unmatched"], 1)
        self.assertEqual(samples[1]["ndx_status"], "matched")


if __name__ == "__main__":
    unittest.main()
