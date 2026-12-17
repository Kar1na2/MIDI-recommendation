"""Prereg 1d item 5: predicted-MOS cost of chunking (UTMOS22 strong) and pre-pause F0 fall.
  /home/usr/venvs/voice-kokoro/bin/python -B phase5_voice/l3/chunk_cost.py render
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l3/chunk_cost.py score  -> chunk_cost.json"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
from phase1_recommendation.paths import repo_path  # noqa: E402
from gate0_fresh import SENTS, PAUSES, AUD, DAT, wav  # noqa: E402


def render():
    import soundfile as sf
    from renderer import render as rr, inserted_for, SR
    (AUD / 'chunked').mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(SENTS):
        n = len(t.split()); b = [0, 3, 7, n]
        x, _, _ = rr({'text': t, 'chunks': [{'start': b[j], 'end': b[j + 1], 'speed': 1.0,
                     'pause_ms': inserted_for(PAUSES[b[j + 1]]) if j < 2 else 0.0} for j in range(3)]})
        sf.write(wav('chunked', i), x, SR)


def score():
    import torch, torchaudio, soundfile as sf, librosa
    from phase5_voice.phase0.gate0 import set_cache_env, align_words, wav_path, SENTENCES
    set_cache_env()
    mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True).to('cuda').eval()
    def m(p):
        x, sr = sf.read(str(p), dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
        x16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000)
        with torch.inference_mode():
            return float(mos(x16.to('cuda'), 16000)[0])
    rng = np.random.default_rng(20261221)
    def paired(a, b):
        d = np.array(a) - np.array(b); bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
        return {'mean_a': float(np.mean(a)), 'mean_b': float(np.mean(b)), 'mean_diff': float(d.mean()),
                'ci95': [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], 'n': len(d)}
    res = {'prereg': 'phase5_voice/prereg.md 1d item 5 (1c: edited vs unedited)'}
    s1_def = [m(wav_path('kokoro', 'default', i)) for i in range(5)]
    s1_run3 = [m(wav_path('kokoro1c', 'controlled', i)) for i in range(5)]
    res['a_section1_run3_controlled_minus_default'] = paired(s1_run3, s1_def)
    fd = [m(wav('default', i)) for i in range(len(SENTS))]
    fc = [m(wav('controlled', i)) for i in range(len(SENTS))]
    fk = [m(wav('chunked', i)) for i in range(len(SENTS))]
    res['a_fresh_gate0_controlled_minus_default'] = paired(fc, fd)
    res['b_fresh_chunked_minus_default'] = paired(fk, fd)
    # pre-pause word F0 fall: last 100 ms of words 3 and 7, end minus start of that window, semitones
    def fall(path, al, k):
        x, sr = sf.read(str(path), dtype='float64'); w = al[k - 1]
        a = max(w['start'], w['end'] - 0.1); seg = x[int(a * sr):int(w['end'] * sr)]
        f0, v, _ = librosa.pyin(seg, fmin=65, fmax=500, sr=sr, frame_length=1024, hop_length=int(0.01 * sr))
        f = f0[np.isfinite(f0)]
        return float(12 * np.log2(f[-1] / f[0])) if len(f) >= 2 else None
    dal = json.loads((DAT / 'align_default.json').read_text())
    kal = [align_words(wav('chunked', i), t) for i, t in enumerate(SENTS)]
    rows = []
    for i in range(len(SENTS)):
        for k in PAUSES:
            rows.append({'s': i + 1, 'k': k, 'default': fall(wav('default', i), dal[i], k), 'chunked': fall(wav('chunked', i), kal[i], k)})
    ok = [r for r in rows if r['default'] is not None and r['chunked'] is not None]
    res['prepause_f0_fall_st'] = {'n': len(ok), 'median_default': float(np.median([r['default'] for r in ok])),
                                  'median_chunked': float(np.median([r['chunked'] for r in ok])),
                                  'median_diff_chunked_minus_default': float(np.median([r['chunked'] - r['default'] for r in ok])),
                                  'rows': rows}
    (HERE / 'chunk_cost.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'prepause_f0_fall_st'}, indent=1))
    print({k: v for k, v in res['prepause_f0_fall_st'].items() if k != 'rows'})


if __name__ == '__main__':
    {'render': render, 'score': score}[sys.argv[1]]()
