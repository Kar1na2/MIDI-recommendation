"""F3 unit tests (no models). voice-eval venv: python -B -m unittest phase5_voice/f3/test_f3.py"""
import sys, unittest
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parents[1]), str(HERE), str(HERE.parent / 'f1')]
import common as C, synth, transfer as T  # noqa: E401,E402


class TestF3(unittest.TestCase):
    def test_delta_of_identical_audio_is_zero(self):
        sr = 24000; t = np.arange(2 * sr) / sr; x = 0.1 * sum(np.sin(2 * np.pi * 120 * h * t) / h for h in range(1, 20))
        d = T.delta(T.describe(x, sr, (0.1, 1.9)), T.describe(x, sr, (0.1, 1.9)))
        self.assertTrue(all(abs(d[k]) < 1e-9 for k in ('log_rate', 'f0_st', 'log_range', 'level_db')) and np.allclose(d['eq_db'], 0))

    def test_eq_shape_and_level(self):
        x = np.random.default_rng(0).normal(0, 0.1, 48000); g = [6.0 if b > 1000 else -6.0 for b in T.BANDS]
        y = T.eq(x, 24000, g); P = lambda v: np.abs(np.fft.rfft(v)) ** 2; q = np.fft.rfftfreq(48000, 1 / 24000)
        r = 10 * np.log10(P(y)[(q > 2000) & (q < 4000)].mean() / P(y)[(q > 200) & (q < 500)].mean())
        self.assertAlmostEqual(r, 12, delta=0.7); self.assertAlmostEqual((y ** 2).mean() / (x ** 2).mean(), 1, places=4)

    def test_pitch_cap_covers_emotion_and_focus(self):
        c = C.st_total(C.ramp_curve(20, 5, 12, 5.0) - 2.0 + 9.0); self.assertLessEqual(np.abs(c).max(), 3.0)

    def test_focus_word_lookup(self):
        self.assertEqual(synth.focus_index('I never said SHE took it.', 'she'), 3)
        for t in ('no match here', 'she said she left'):
            with self.assertRaises(ValueError):
                synth.focus_index(t, 'she')

    def test_bad_input_raises(self):
        for it in ({'id': 'x', 'text': ' ', 'valence': 0, 'arousal': 0}, {'id': 'x', 'text': 'Hi there.', 'valence': 2, 'arousal': 0},
                   {'id': 'x', 'text': 'Hi there.', 'valence': 0, 'arousal': 0, 'focus': 5}):
            with self.assertRaises(ValueError):
                synth.run([it], '/dev/shm/f3test')


if __name__ == '__main__':
    unittest.main()
