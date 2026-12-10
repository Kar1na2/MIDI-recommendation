"""Prereg 3b: global EMOTION layer from EARS corpus deltas (reported, not gating).

  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l2/ears_layer.py measure   # per-file measures
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l2/ears_layer.py model     # deltas, OLS on v/a, bootstrap
Writes phase5_voice/l2/ears_measures.json (numbers only) and ears_layer.json.
Implementation choices fixed here (not in 3b's text): a silent pause is a juncture whose 1b
longest silent run (between word midpoints) is >= 150 ms, its length = that run; voiced frames =
Praat pitch > 0 at the 1b frame centre (nearest pitch frame); alpha ratio from the summed power
spectrum (Hann, 20 ms frames) of voiced frames; F0 values in semitones re 100 Hz.
"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase1_recommendation.paths import repo_path  # noqa: E402
from textfeat import tok, syl  # noqa: E402
from gate2_libritts import silence_pauses, MIN_PAUSE_MS, WIN, HOP  # noqa: E402

HERE = Path(__file__).resolve().parent
EARS = repo_path('voice_data', 'corpora/ears')
NRC = repo_path('voice_data', 'corpora/nrc_vad/NRC-VAD-Lexicon/NRC-VAD-Lexicon.txt')
EMOS = ['adoration', 'amazement', 'amusement', 'anger', 'confusion', 'contentment', 'desire', 'disappointment',
        'disgust', 'distress', 'embarassment', 'extasy', 'fear', 'guilt', 'interest', 'pain', 'pride',
        'realization', 'relief', 'sadness', 'serenity']          # 22 minus cuteness (3b amendment)
SPELL = {'embarassment': 'embarrassment', 'extasy': 'ecstasy'}
SPEAKERS = [f'p{i:03d}' for i in range(1, 31)]
MEASURES = ['rate', 'pause_rate', 'pause_ms', 'f0_med', 'f0_range', 'energy', 'tilt']


def measure_file(wav, text, bundle, model, tk, aligner, dev):
    import torch, torchaudio, soundfile as sf, parselmouth
    x, sr = sf.read(wav, dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
    words = [w for w in text.split() if tok(w)]
    toks = [tok(w).replace("'", '') or 'a' for w in words]
    w16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, bundle.sample_rate)
    with torch.inference_mode():
        em, _ = model(w16.to(dev)); spans = aligner(em[0], tk(toks))
    ratio = w16.shape[1] / em.shape[1] / bundle.sample_rate
    al = [(sp[0].start * ratio, sp[-1].end * ratio) for sp in spans]
    n_syl = sum(syl(tok(w))[1] for w in words)
    runs = silence_pauses(al, x, sr)
    pauses = [r for r in runs if r >= MIN_PAUSE_MS]
    phon = (al[-1][1] - al[0][0]) - sum(pauses) / 1000
    snd = parselmouth.Sound(x.astype(np.float64), sampling_frequency=sr)
    pitch = snd.to_pitch_ac(pitch_floor=75, pitch_ceiling=600)
    f0 = pitch.selected_array['frequency']; pt = pitch.xs()
    w, h = int(round(WIN * sr)), int(round(HOP * sr))
    n = 1 + max(0, (len(x) - w) // h)
    fr = np.lib.stride_tricks.sliding_window_view(x, w)[::h][:n].astype(np.float64)
    c = (np.arange(n) * h + w / 2) / sr
    near = np.clip(np.searchsorted(pt, c), 0, len(pt) - 1)
    voiced = f0[near] > 0
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12)
    spec = (np.abs(np.fft.rfft(fr[voiced] * np.hanning(w), axis=1)) ** 2).sum(0); fq = np.fft.rfftfreq(w, 1 / sr)
    st = 12 * np.log2(f0[f0 > 0] / 100.0)
    return {'n_words': len(words), 'n_syl': n_syl, 'dur_s': len(x) / sr, 'phonation_s': phon,
            'n_pauses': len(pauses), 'voiced_frames': int(voiced.sum()),
            'rate': n_syl / phon, 'pause_rate': 10 * len(pauses) / n_syl,
            'pause_ms': float(np.mean(pauses)) if pauses else None,
            'f0_med': float(np.median(st)), 'f0_range': float(np.percentile(st, 95) - np.percentile(st, 5)),
            'energy': float(np.median(db[voiced])),
            'tilt': float(10 * np.log10(spec[(fq >= 1000) & (fq < 5000)].sum() / spec[fq < 1000].sum()))}


def measure():
    import torch, torchaudio
    tr = json.loads((EARS / 'transcripts.json').read_text(encoding='utf8'))
    bundle = torchaudio.pipelines.MMS_FA; dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = bundle.get_model(with_star=False).to(dev).eval(); tk = bundle.get_tokenizer(); aligner = bundle.get_aligner()
    out = {}
    for spk in SPEAKERS:
        if not (EARS / spk / 'emo_neutral_sentences.wav').exists():
            continue
        out[spk] = {e: measure_file(str(EARS / spk / f'emo_{e}_sentences.wav'), tr[f'emo_{e}_sentences'],
                                    bundle, model, tk, aligner, dev) for e in EMOS + ['neutral']}
    (HERE / 'ears_measures.json').write_text(json.dumps(out, indent=0))
    print('speakers measured', len(out))


def deltas(m):
    d = {}
    for spk, em in m.items():
        nu = em['neutral']; d[spk] = {}
        for e in EMOS:
            v = em[e]; row = {}
            for k in MEASURES:
                a, b = v[k], nu[k]
                row[k] = None if a is None or b is None else (float(np.log(a / b)) if k == 'rate' else a - b)
            d[spk][e] = row
    return d


def medians(d, spks):
    return np.array([[np.nanmedian([np.nan if d[s][e][k] is None else d[s][e][k] for s in spks]) for k in MEASURES]
                     for e in EMOS])


def model():
    lex = {}
    for line in NRC.read_text(encoding='utf8').splitlines():
        p = line.split('\t')
        if len(p) == 4:
            lex[p[0]] = (float(p[1]), float(p[2]))
    va = np.array([[2 * x - 1 for x in lex[SPELL.get(e, e)]] for e in EMOS])
    m = json.loads((HERE / 'ears_measures.json').read_text()); d = deltas(m); spks = sorted(d)
    X = np.column_stack([np.ones(len(EMOS)), va])
    def ols(Y):
        out = []
        for j in range(Y.shape[1]):
            ok = np.isfinite(Y[:, j]); out.append(np.linalg.lstsq(X[ok], Y[ok, j], rcond=None)[0])
        return np.array(out)   # measures x [b0, b_valence, b_arousal]
    import warnings; warnings.simplefilter('ignore', RuntimeWarning)
    Y = medians(d, spks); B = ols(Y)
    rng = np.random.default_rng(20261214); boots = []
    for _ in range(2000):
        boots.append(ols(medians(d, list(rng.choice(spks, size=len(spks), replace=True)))))
    boots = np.array(boots)
    res = {'prereg': 'phase5_voice/prereg.md 3b', 'speakers': spks, 'emotions': EMOS,
           'valence_arousal': {e: va[i].tolist() for i, e in enumerate(EMOS)},
           'units': {'rate': 'log ratio vs neutral', 'pause_rate': 'pauses per 10 syll, diff', 'pause_ms': 'ms diff',
                     'f0_med': 'semitones', 'f0_range': 'semitones', 'energy': 'dB', 'tilt': 'dB (alpha ratio)'},
           'per_emotion_median_delta': {e: dict(zip(MEASURES, map(float, Y[i]))) for i, e in enumerate(EMOS)},
           'clamp_5_95': {k: [float(np.nanpercentile(Y[:, j], 5)), float(np.nanpercentile(Y[:, j], 95))] for j, k in enumerate(MEASURES)},
           'ols': {}}
    for j, k in enumerate(MEASURES):
        ok = np.isfinite(Y[:, j]); pred = X[ok] @ B[j]; r2 = 1 - ((Y[ok, j] - pred) ** 2).sum() / ((Y[ok, j] - Y[ok, j].mean()) ** 2).sum()
        res['ols'][k] = {name: {'coef': float(B[j, i]), 'ci95': [float(np.nanpercentile(boots[:, j, i], 2.5)), float(np.nanpercentile(boots[:, j, i], 97.5))]}
                         for i, name in enumerate(['intercept', 'valence', 'arousal'])}
        res['ols'][k]['r2'] = float(r2); res['ols'][k]['n_emotions'] = int(ok.sum())
    (HERE / 'ears_layer.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res['ols'], indent=1))


if __name__ == '__main__':
    {'measure': measure, 'model': model}[sys.argv[1]]()
