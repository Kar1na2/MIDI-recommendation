"""F1 caps (prereg 8d): /home/usr/venvs/voice-eval/bin/python -B -m unittest discover -s phase5_voice/f1 -p test_f1.py -v"""
import json, sys
from pathlib import Path
import numpy as np
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from contextlib import contextmanager


def approx(v):
    class A:
        def __eq__(self, o): return abs(o - v) < 1e-9
    return A()


@contextmanager
def raises(E):
    try:
        yield
    except E:
        return
    raise AssertionError(f'{E.__name__} not raised')


def test_pitch_cap_sums_then_clips():
    focus = C.ramp_curve(20, 5, 15, 3.0)
    assert focus.max() == approx(3.0)
    tot = C.st_total(focus, global_st=2.5)          # Lite bug: up to +5.5 st; must clip to 3
    assert tot.max() <= 3.0 + 1e-12 and tot.min() >= -3.0
    assert C.st_total(np.full(4, -9.0)).min() == -3.0


def test_focus_with_deaccent_stays_in_cap():
    T = 30
    stc = C.st_total(C.ramp_curve(T, 10, 20, 3.0 - (-2.0)), global_st=-2.0)
    assert stc.max() == approx(3.0) and stc.min() == approx(-2.0)
    nc = C.n_curve(T, 10, 20, 2.0) + C.other_n_curve(T, 10, 20, -1.0)
    assert nc[15] == approx(2.0) and nc[0] == approx(-1.0)
    with raises(ValueError):
        C.other_n_curve(T, 10, 20, -2.5)
    with raises(ValueError):
        C.check_settings({'trim_db': 30, 'fade_ms': 10, 'other_st': -3.5})


def test_settings_reject_out_of_cap():
    with raises(ValueError):
        C.check_settings({'trim_db': 30, 'fade_ms': 10, 'focus_st': 3.5})
    with raises(ValueError):
        C.check_settings({'trim_db': 30, 'fade_ms': 10, 'focus_n': 2.5})
    with raises(ValueError):
        C.check_settings({'trim_db': 50, 'fade_ms': 10})
    for r in ('ra', 'rb'):
        C.settings(r)


def test_pause_targets_are_150_and_400():
    for it in C.gate_set():
        assert [p['pause_target_ms'] for p in it['phrases']] == [150.0, 400.0, 0.0]
        assert sorted(p['rate'] for p in it['phrases']) == [0.8, 1.0, 1.25]


def test_inserted_mapping_floor_and_interp():
    cal = {'lengths': {'100': {'aligner_bias_ms': 60.0}, '400': {'aligner_bias_ms': 120.0}}}
    assert C.inserted_for(150.0, cal) == approx(150 - 70.0)
    assert C.inserted_for(100.0, {'lengths': {'100': {'aligner_bias_ms': 90.0}}}) == 50.0
    assert C.inserted_for(700.0, cal) == approx(580.0)


def test_word_factor_cap():
    it = C.gate_set()[0]
    f = C.word_factors(it, 1.2)
    assert len(f) == len(it['words']) and all(0.6 <= v <= 1.6 for v in f)
    with raises(ValueError):
        C.word_factors(it, 1.5)


def test_gate_set_matches_file():
    g = json.loads((C.HERE / 'gate_sentences.json').read_text())['sentences']
    items = C.gate_set()
    assert len(items) == 20
    for s, it in zip(g, items):
        assert it['words'][it['focus']].strip(',.?').lower() == s['focus_word'].lower()


def test_join_exact_zeros():
    x = C.join([np.ones(10, np.float32), np.ones(5, np.float32)], [100.0, 0.0], 1000)
    assert len(x) == 115 and (x[10:110] == 0).all()


class T(unittest.TestCase):
    def test_focus_with_deaccent_stays_in_cap(self): test_focus_with_deaccent_stays_in_cap()
    def test_pitch_cap_sums_then_clips(self): test_pitch_cap_sums_then_clips()
    def test_settings_reject_out_of_cap(self): test_settings_reject_out_of_cap()
    def test_pause_targets_are_150_and_400(self): test_pause_targets_are_150_and_400()
    def test_inserted_mapping_floor_and_interp(self): test_inserted_mapping_floor_and_interp()
    def test_word_factor_cap(self): test_word_factor_cap()
    def test_gate_set_matches_file(self): test_gate_set_matches_file()
    def test_join_exact_zeros(self): test_join_exact_zeros()
