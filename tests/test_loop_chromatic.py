import tempfile
import unittest
from pathlib import Path
import numpy as np
import soundfile as sf
from szm_converter.loops import analyze_loop

class TestChromaticLoops(unittest.TestCase):
    def test_two_second_chromatic_tones(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"tone.wav"
            sr = 44100
            t = np.arange(sr*2)/sr
            for cents in (-20, 0, 20):
                for midi in range(60,72):
                    with self.subTest(cents=cents,midi=midi):
                        hz = 440*2**((midi-69+cents/100)/12)
                        env = np.minimum(1,np.minimum(t/.04,(2-t)/.08))
                        sf.write(path,.45*env*(.8*np.sin(2*np.pi*hz*t)+.2*np.sin(4*np.pi*hz*t)),sr,subtype="PCM_16")
                        result = analyze_loop(path)
                        self.assertEqual(result["loop_status"],"candidate",result)
                        self.assertGreaterEqual(result["loop_end"]-result["loop_start"],39690)
                        self.assertGreaterEqual(result["correlation"],.65)
