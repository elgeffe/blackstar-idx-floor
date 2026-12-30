import math
import pathlib
import random
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/blackstar-idx-floor-setup/scripts"))
import audio


def tone(hz, db, seconds=5):
    return [10 ** (db / 20) * math.sin(2 * math.pi * hz * i / audio.RATE) for i in range(int(seconds * audio.RATE))]


class AudioTest(unittest.TestCase):
    def test_reference_loudness(self):  # BS.1770: a 997 Hz stereo sine at -20 dBFS peak reads -20 LUFS
        s = tone(997, -20)
        r = audio.analyze([s, s])
        self.assertAlmostEqual(r["loudness_lufs"], -20, delta=0.1)
        self.assertAlmostEqual(r["peak_dbfs"], -20, delta=0.1)
        self.assertNotIn("loudness_over_dry_db", r)
        mid = tone(700, -20)
        self.assertGreater(audio.analyze([mid, mid])["tone_db"]["mid_500_1k"], -0.2)

    def test_compares_with_dry_guitar(self):
        random.seed(1)
        steps = [10 ** (random.uniform(-30, -10) / 20) for _ in range(12)]  # a new playing strength every half second
        dry = [v * steps[i // 24000] for i, v in enumerate(tone(300, 0, 6))]
        clean = [2 * v for v in dry]
        squashed = [math.tanh(200 * v) / 4 for v in dry]
        a, b = audio.analyze([clean, clean, dry, dry]), audio.analyze([squashed, squashed, dry, dry])
        self.assertAlmostEqual(a["loudness_over_dry_db"], 9.0, delta=0.2)  # twice the level, on two speakers instead of one
        self.assertAlmostEqual(a["dynamics_kept"], 1, delta=0.02)
        self.assertLess(b["dynamics_kept"], 0.4)
        self.assertNotIn("note", a)
        weak = [v / 100 for v in dry]
        self.assertIn("record again", audio.analyze([clean, clean, weak, weak])["note"])
        self.assertGreater(b["tone_change_db"]["upper_mid_1k_2k"], 20)

    def test_files_and_bad_input(self):
        s = tone(440, -12, 3)
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "x.wav"
            audio.write_wav(path, [s, s, s, s])
            self.assertEqual(audio.analyze(audio.read_wav(path))["loudness_lufs"], audio.analyze([s, s, s, s])["loudness_lufs"])
        for bad in ([[0.0] * 200000] * 2, [s[:1000]] * 2):
            with self.assertRaises(ValueError):
                audio.analyze(bad)


if __name__ == "__main__":
    unittest.main()
