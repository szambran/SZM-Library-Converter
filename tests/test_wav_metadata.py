import struct
import tempfile
import unittest
from pathlib import Path

from szm_converter.wav_metadata import read_wav_metadata


def chunk(name, data):
    return (
        struct.pack("<4sI", name, len(data))
        + data
        + (b"\x00" if len(data) % 2 else b"")
    )


def wave(chunks):
    body = b"WAVE" + b"".join(chunks)

    return (
        b"RIFF"
        + struct.pack("<I", len(body))
        + body
    )


class TestWavMetadata(unittest.TestCase):

    def inspect(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.wav"
            path.write_bytes(data)
            return read_wav_metadata(path)

    def test_smpl_root(self):
        data = struct.pack(
            "<9I",
            0, 0, 22676, 60, 0,
            0, 0, 0, 0
        )

        result = self.inspect(
            wave([chunk(b"smpl", data)])
        )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(
            result["smpl"]["midi_unity_note"], 60
        )

    def test_smpl_loop(self):
        header = struct.pack(
            "<9I",
            0, 0, 22676, 60, 0,
            0, 0, 1, 0
        )

        loop = struct.pack(
            "<6I", 1, 0, 1000, 5000, 0, 0
        )

        result = self.inspect(
            wave([chunk(b"smpl", header + loop)])
        )

        detected = result["smpl"]["loops"][0]

        self.assertEqual(detected["start"], 1000)
        self.assertEqual(
            detected["end_inclusive"], 5000
        )

    def test_pitch_fraction(self):
        data = struct.pack(
            "<9I",
            0, 0, 22676, 60, 2**31,
            0, 0, 0, 0
        )

        result = self.inspect(
            wave([chunk(b"smpl", data)])
        )

        self.assertEqual(
            result["smpl"]["pitch_fraction_cents"],
            50.0
        )

    def test_inst(self):
        data = struct.pack(
            "<BbbBBBB",
            60, -5, -3, 48, 72, 1, 127
        )

        result = self.inspect(
            wave([chunk(b"inst", data)])
        )

        self.assertEqual(
            result["inst"]["root_note"], 60
        )
        self.assertEqual(
            result["inst"]["fine_tune_cents"], -5
        )

    def test_cue(self):
        data = struct.pack("<I", 1)

        data += struct.pack(
            "<II4sIII",
            1, 500, b"data", 0, 0, 500
        )

        result = self.inspect(
            wave([chunk(b"cue ", data)])
        )

        self.assertEqual(
            result["cue"][0]["sample_offset"], 500
        )

    def test_odd_chunk_padding(self):
        result = self.inspect(wave([
            chunk(b"JUNK", b"abc"),
            chunk(b"data", b"\x00\x00")
        ]))

        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(result["chunks"]), 2)

    def test_no_metadata(self):
        result = self.inspect(
            wave([chunk(b"data", b"\x00\x00")])
        )

        self.assertIsNone(result["smpl"])
        self.assertIsNone(result["inst"])
        self.assertEqual(result["cue"], [])

    def test_invalid_file(self):
        result = self.inspect(b"not a wav")

        self.assertEqual(
            result["status"], "unsupported"
        )

    def test_truncated_chunk(self):
        result = self.inspect(
            wave([struct.pack("<4sI", b"smpl", 100)])
        )

        self.assertEqual(result["status"], "error")

    def test_invalid_smpl(self):
        result = self.inspect(
            wave([chunk(b"smpl", b"bad")])
        )

        self.assertEqual(
            result["status"], "review_required"
        )


if __name__ == "__main__":
    unittest.main()
