import tempfile
import unittest
import xml.etree.ElementTree as ET

from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.converter import (
    convert_library,
    validate_mapping,
    safe_source
)


class TestConverter(unittest.TestCase):

    def setUp(self):

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.base = Path(self.tmp.name)
        self.source = self.base / "original"
        self.output = self.base / "converted"

        self.source.mkdir()

        audio = 0.5 * np.sin(
            2 * np.pi * 440
            * np.arange(44100) / 44100
        )

        sf.write(
            self.source / "A4.wav",
            audio, 44100,
            subtype="FLOAT"
        )

        self.mapping = {
            "status": "ready_for_preview",
            "complete_scan": True,
            "review": [],
            "zones": [{
                "file": "A4.wav",
                "root_note": 69,
                "lo_note": 69,
                "hi_note": 69,
                "lo_vel": 1,
                "hi_vel": 127,
                "layer": "medium"
            }]
        }

        self.onsets = [{
            "file": "A4.wav",
            "onset_status": "detected",
            "sample_rate": 44100,
            "frames": 44100,
            "suggested_start": 100
        }]

    def convert(self):
        return convert_library(
            self.source,
            self.mapping,
            self.onsets,
            self.output,
            "Synthetic"
        )

    def test_export(self):

        result = self.convert()

        self.assertEqual(result["zones"], 1)

        self.assertEqual(
            result["unique_audio_files"], 1
        )

        self.assertTrue(
            (self.output /
             "Synthetic Natural.dspreset").is_file()
        )

        self.assertTrue(
            (self.output /
             "Synthetic Fast.dspreset").is_file()
        )

    def test_pcm24(self):

        self.convert()

        sample = next(
            (self.output / "Samples").glob("*.wav")
        )

        info = sf.info(sample)

        self.assertEqual(info.subtype, "PCM_24")
        self.assertEqual(info.frames, 44100)
        self.assertEqual(info.samplerate, 44100)

    def test_fast_start(self):

        self.convert()

        root = ET.parse(
            self.output / "Synthetic Fast.dspreset"
        ).getroot()

        sample = root.find(".//sample")

        self.assertEqual(sample.get("start"), "100")
        self.assertEqual(sample.get("rootNote"), "69")

    def test_natural_start(self):

        self.convert()

        root = ET.parse(
            self.output / "Synthetic Natural.dspreset"
        ).getroot()

        self.assertIsNone(
            root.find(".//sample").get("start")
        )

    def test_source_unchanged(self):

        path = self.source / "A4.wav"
        original = path.read_bytes()

        self.convert()

        self.assertEqual(
            path.read_bytes(), original
        )

    def test_existing_output(self):

        self.output.mkdir()

        with self.assertRaises(FileExistsError):
            self.convert()

    def test_unresolved_mapping(self):

        self.mapping["status"] = "review_required"

        with self.assertRaises(ValueError):
            self.convert()

    def test_overlapping_zones(self):

        self.mapping["zones"].append(
            dict(self.mapping["zones"][0])
        )

        with self.assertRaises(ValueError):
            validate_mapping(self.mapping)

    def test_unsafe_path(self):

        with self.assertRaises(ValueError):
            safe_source(
                self.source,
                "../external.wav"
            )

    def test_invalid_start(self):

        self.onsets[0]["suggested_start"] = 999999

        with self.assertRaises(ValueError):
            self.convert()

        self.assertFalse(self.output.exists())

    def test_stale_onset(self):

        self.onsets[0]["frames"] = 100

        with self.assertRaises(ValueError):
            self.convert()

        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
