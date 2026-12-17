"""Prereg 1d item 2: pause measurement calibration on 20 new sentences.
  /home/usr/venvs/voice-kokoro/bin/python -B phase5_voice/l3/calibrate.py render
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l3/calibrate.py measure
-> phase5_voice/l3/calibration.json"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'l2'))
from phase1_recommendation.paths import repo_path  # noqa: E402

LENGTHS = [100, 150, 250, 400, 700]
SPLIT = 5
SENTS = json.loads((HERE / 'gate0_fresh_sentences.json').read_text())['calibration']
AUD = repo_path('voice_audio', 'l3/calib')


def render():
    import soundfile as sf
    from renderer import render as rr, SR
    AUD.mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(SENTS):
        n = len(t.split())
        for L in LENGTHS:
            x, _, _ = rr({'text': t, 'chunks': [{'start': 0, 'end': SPLIT, 'speed': 1.0, 'pause_ms': L},
                                                 {'start': SPLIT, 'end': n, 'speed': 1.0, 'pause_ms': 0}]})
            sf.write(AUD / f'c{i:02d}_{L}.wav', x, SR)


def measure():
    import soundfile as sf
    from phase5_voice.phase0.gate0 import align_words
    from gate2_libritts import silence_pauses
    rows = []
    for i, t in enumerate(SENTS):
        for L in LENGTHS:
            p = AUD / f'c{i:02d}_{L}.wav'
            al = align_words(p, t)
            x, sr = sf.read(str(p), dtype='float32')
            spans = [(a['start'], a['end']) for a in al]
            gap = (al[SPLIT]['start'] - al[SPLIT - 1]['end']) * 1000
            sil = silence_pauses(spans, x, sr)[SPLIT - 1]
            rows.append({'s': i, 'L': L, 'aligner_gap_ms': gap, 'silence_ms': sil})
    rng = np.random.default_rng(20261219)
    out = {'prereg': 'phase5_voice/prereg.md 1d item 2', 'n_sentences': len(SENTS), 'lengths': {}}
    for L in LENGTHS:
        r = [x for x in rows if x['L'] == L]
        ab = np.array([x['aligner_gap_ms'] - L for x in r]); sb = np.array([x['silence_ms'] - L for x in r])
        bs = [ab[rng.integers(0, len(ab), len(ab))].mean() for _ in range(2000)]
        out['lengths'][str(L)] = {'aligner_bias_ms': float(ab.mean()), 'aligner_sd_ms': float(ab.std(ddof=1)),
                                  'aligner_bias_ci95': [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                                  'aligner_rel_err_median': float(np.median(np.abs(ab) / L)),
                                  'silence_bias_ms': float(sb.mean()), 'silence_sd_ms': float(sb.std(ddof=1)),
                                  'silence_rel_err_median': float(np.median(np.abs(sb) / L))}
    out['rows'] = rows
    (HERE / 'calibration.json').write_text(json.dumps(out, indent=1))
    for L, v in out['lengths'].items():
        print(L, {k: (round(x, 1) if isinstance(x, float) else [round(y, 1) for y in x]) for k, x in v.items()})


if __name__ == '__main__':
    {'render': render, 'measure': measure}[sys.argv[1]]()
