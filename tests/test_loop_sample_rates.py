import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from szm_converter.loops import analyze_loop


class TestLoopSampleRates(unittest.TestCase):

    def test_sample_rates_and_frequencies(self):

        with tempfile.TemporaryDirectory() as tmp:

            path = Path(tmp) / "tone.wav"

            for sr in [22050, 44100, 48000]:

                for frequency in [110, 220, 440, 880]:

                    with self.subTest(
                        sample_rate=sr,
                        frequency=frequency
                    ):

                        t = np.arange(sr * 5) / sr

                        audio = 0.5 * np.sin(
                            2 * np.pi * frequency * t
                        )

                        sf.write(
                            path,
                            audio,
                            sr,
                            subtype="FLOAT"
                        )

                        result = analyze_loop(path)

                        self.assertEqual(
                            result["loop_status"],
                            "candidate",
                            str(result)
                        )

                        self.assertGreaterEqual(
                            result["correlation"],
                            0.95
                        )


if __name__ == "__main__":
    unittest.main()
