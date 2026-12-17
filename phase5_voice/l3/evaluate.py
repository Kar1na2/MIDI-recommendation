"""L3 automatic metrics (prereg section 4 Lite + 4b). voice-eval venv, repo root:
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l3/evaluate.py measure A B D D0
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l3/evaluate.py stats
measure -> <voice_data>/l3/measures_<sys>.json (per sentence: word spans, prominence parts, SER, MOS, ASR)
stats   -> phase5_voice/l3/results.json (no text)

Fixed here (section 4 leaves open): phone count = CMUdict first pronunciation phones, else letters;
F0 = librosa pYIN 65-500 Hz, 10 ms hop, max over voiced frames inside the aligned word span (st re
100 Hz); energy = mean frame RMS dB inside the span; prominence = mean of the available
within-utterance z-scores; ties -> lowest index. SER on 16 kHz mono; valence/arousal outputs
(0..1) compared as differences vs the A render of the same sentence. MOS = UTMOS22 strong
(SpeechMOS v1.2.0) on 16 kHz. WER = faster-whisper large-v3 fp16, Phase 0 normaliser.
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l2'))
from phase1_recommendation.paths import repo_path  # noqa: E402

HERE = Path(__file__).resolve().parent
SENTS = json.loads((HERE / 'test_sentences.json').read_text())
AUD = repo_path('voice_audio', 'l3')
OUT = repo_path('voice_data', 'l3')
SER_ID = 'audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim'


def set_cache():
    from phase5_voice.phase0.gate0 import set_cache_env
    set_cache_env()


def phones(w):
    import cmudict
    from textfeat import tok
    t = tok(w).strip("'")
    d = phones.cmu = getattr(phones, 'cmu', None) or cmudict.dict()
    return len(d[t][0]) if t in d else max(1, len(t.replace("'", '')))


def ser_model():
    import torch, torch.nn as nn
    from transformers import Wav2Vec2Processor
    from transformers.models.wav2vec2.modeling_wav2vec2 import Wav2Vec2Model, Wav2Vec2PreTrainedModel

    class RegressionHead(nn.Module):
        def __init__(self, config):
            super().__init__()
            self.dense = nn.Linear(config.hidden_size, config.hidden_size)
            self.dropout = nn.Dropout(config.final_dropout)
            self.out_proj = nn.Linear(config.hidden_size, config.num_labels)

        def forward(self, x):
            return self.out_proj(self.dropout(torch.tanh(self.dense(self.dropout(x)))))

    class EmotionModel(Wav2Vec2PreTrainedModel):
        def __init__(self, config):
            super().__init__(config)
            self.config = config
            self.wav2vec2 = Wav2Vec2Model(config)
            self.classifier = RegressionHead(config)
            self.init_weights()

        def forward(self, input_values):
            h = self.wav2vec2(input_values)[0].mean(dim=1)
            return h, self.classifier(h)

    proc = Wav2Vec2Processor.from_pretrained(SER_ID)
    return proc, EmotionModel.from_pretrained(SER_ID).to('cuda').eval()


def measure(systems):
    set_cache()
    import torch, torchaudio, librosa, soundfile as sf
    from faster_whisper import WhisperModel
    from phase5_voice.phase0.gate0 import _fa, normalize_text
    from textfeat import tok
    import jiwer
    fa = _fa(); proc, ser = ser_model()
    mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True).to('cuda').eval()
    asr = WhisperModel('large-v3', device='cuda', compute_type='float16')
    labels = ser.config.id2label
    OUT.mkdir(parents=True, exist_ok=True)
    for sysname in systems:
        rows = []
        for s in SENTS:
            x, sr = sf.read(str(AUD / sysname / f"{s['id']}.wav"), dtype='float32')
            x = x if x.ndim == 1 else x.mean(1)
            x16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000)
            words = s['text'].split()
            with torch.inference_mode():
                em, _ = fa['model'](x16.to('cuda'))
                sp = fa['aligner'](em[0], fa['tok']([tok(w).replace("'", '') or 'a' for w in words]))
            ratio = x16.shape[1] / em.shape[1] / 16000
            spans = [(a[0].start * ratio, a[-1].end * ratio) for a in sp]
            f0, vflag, _ = librosa.pyin(x.astype(np.float64), fmin=65, fmax=500, sr=sr, hop_length=int(0.01 * sr))
            ft = librosa.times_like(f0, sr=sr, hop_length=int(0.01 * sr))
            w = int(0.02 * sr); h = int(0.01 * sr)
            n = 1 + max(0, (len(x) - w) // h)
            fr = np.lib.stride_tricks.sliding_window_view(x, w)[::h][:n].astype(np.float64)
            db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12); c = (np.arange(n) * h + w / 2) / sr
            parts = []
            for (a, b), wd in zip(spans, words):
                m = (ft >= a) & (ft <= b) & vflag & np.isfinite(f0)
                e = (c >= a) & (c <= b)
                parts.append({'dur_per_phone': (b - a) / phones(wd),
                              'f0_max_st': float(12 * np.log2(f0[m].max() / 100)) if m.any() else None,
                              'rms_db': float(db[e].mean()) if e.any() else None})
            with torch.inference_mode():
                iv = proc(x16[0].numpy(), sampling_rate=16000, return_tensors='pt')['input_values'].to('cuda')
                out = ser(iv)[1][0].cpu().numpy()
                mscore = float(mos(x16.to('cuda'), 16000)[0])
            segs, _ = asr.transcribe(x16[0].numpy(), language='en', beam_size=5)
            hyp = ' '.join(g.text for g in segs)
            rows.append({'id': s['id'], 'spans': spans, 'parts': parts,
                         'ser': {labels[i]: float(out[i]) for i in range(len(out))}, 'mos': mscore,
                         'wer': jiwer.wer(normalize_text(s['text']), normalize_text(hyp)) if normalize_text(hyp) else 1.0,
                         'hyp': hyp, 'dur_s': len(x) / sr})
        (OUT / f'measures_{sysname}.json').write_text(json.dumps(rows, indent=0))
        print('measured', sysname, len(rows))


def prominence(parts):
    keys = ['dur_per_phone', 'f0_max_st', 'rms_db']
    z = []
    for k in keys:
        v = np.array([np.nan if p[k] is None else p[k] for p in parts], float)
        ok = np.isfinite(v)
        if ok.sum() >= 2 and np.nanstd(v) > 0:
            z.append((v - np.nanmean(v)) / np.nanstd(v))
    Z = np.vstack(z)
    return np.nanmean(Z, axis=0)


if __name__ == '__main__':
    if sys.argv[1] == 'measure':
        measure(sys.argv[2:])


def mcnemar_exact(b, c, one_sided=True):
    """b = pairs where first right & second wrong, c = the reverse. One-sided: P(X >= b | n=b+c, 0.5)."""
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(comb(n, k) for k in range(b, n + 1)) / 2 ** n
    if one_sided:
        return tail
    lo = sum(comb(n, k) for k in range(0, b + 1)) / 2 ** n
    return min(1.0, 2 * min(tail, lo))


def gate4(name):
    """Gate 4 under prereg 1d: (i) median |1b silent run - inserted| / inserted <= 0.20;
    (ii) mean aligner bias (MMS_FA gap - planned target) with sentence-bootstrap 95% CI
    (2,000, default_rng(20261220)) inside +/-25 ms; (iii) E_dur <= 0.20 (word target = its
    model-frame span in the render). Old 1c numbers (E_pause, E_pause_sil vs target) reported."""
    import soundfile as sf
    from gate2_libritts import silence_pauses
    sys.path.insert(0, str(HERE))
    from renderer import inserted_for
    plans = json.loads((HERE / 'plans.json').read_text())[name]
    rend = json.loads(repo_path('voice_data', f'l3/render_{name}.json').read_text())
    meas = {r['id']: r for r in json.loads((OUT / f'measures_{name}.json').read_text())}
    ed, sil_err, old_ep, old_es, bias_by_sent = [], [], [], [], []
    for sid, p in plans.items():
        sp = meas[sid]['spans']; ms = rend[sid]['model_spans']
        for (a, b), (ma, mb) in zip(sp, ms):
            t = (mb - ma) / 24000
            if t > 0:
                ed.append(abs((b - a) - t) / t)
        x, sr = sf.read(str(AUD / name / f'{sid}.wav'), dtype='float32')
        sil = silence_pauses(sp, x, sr); bs = []
        for c in p['chunks'][:-1]:
            k = c['end'] - 1; T = c['pause_ms']; ins = inserted_for(T)
            gap = (sp[k + 1][0] - sp[k][1]) * 1000
            sil_err.append(abs(sil[k] - ins) / ins); bs.append(gap - T)
            old_ep.append(abs(gap - T) / T); old_es.append(abs(sil[k] - T) / T)
        if bs:
            bias_by_sent.append(bs)
    rng = np.random.default_rng(20261220)
    flat = np.concatenate(bias_by_sent)
    boots = []
    for _ in range(2000):
        pick = rng.integers(0, len(bias_by_sent), len(bias_by_sent))
        boots.append(np.concatenate([bias_by_sent[i] for i in pick]).mean())
    ci = [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]
    r = {'E_dur': float(np.median(ed)), 'silence_error_vs_inserted': float(np.median(sil_err)),
         'aligner_bias_mean_ms': float(flat.mean()), 'aligner_bias_ci95': ci,
         'old_1c': {'E_pause': float(np.median(old_ep)), 'E_pause_sil': float(np.median(old_es))},
         'n_words': len(ed), 'n_pauses': len(sil_err), 'n_sentences_with_pauses': len(bias_by_sent)}
    r['pass'] = bool(r['E_dur'] <= 0.20 and r['silence_error_vs_inserted'] <= 0.20 and -25 <= ci[0] and ci[1] <= 25)
    return r


def stats():
    S = {k: {r['id']: r for r in json.loads((OUT / f'measures_{k}.json').read_text())} for k in ('A', 'B', 'D', 'D0')}
    res = {'prereg': 'phase5_voice/prereg.md section 4 Lite, 4b, 4c', 'systems': {}}
    correct = {}
    for k, M in S.items():
        correct[k] = {s['id']: int(np.argmax(prominence(M[s['id']]['parts']))) == s['focus_index'] for s in SENTS}
    U = [s['id'] for s in SENTS if s['set'] == 'U']; Mset = [s['id'] for s in SENTS if s['set'] == 'M']
    chance = {g: float(np.mean([1 / len(s['text'].split()) for s in SENTS if s['set'] == g])) for g in 'UM'}
    emo = {}
    for k in ('B', 'D', 'D0'):
        hits = {}
        for s in SENTS:
            for dim, key in (('valence', 'valence'), ('arousal', 'arousal')):
                if abs(s[dim]) >= 0.25:
                    dlt = S[k][s['id']]['ser'][key] - S['A'][s['id']]['ser'][key]
                    hits[(s['id'], dim)] = bool(np.sign(dlt) == np.sign(s[dim]))
        emo[k] = hits
    rng = np.random.default_rng(20261216)
    def boot_diff(a, b, key):
        ids = [s['id'] for s in SENTS]; d = np.array([S[a][i][key] - S[b][i][key] for i in ids])
        bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
        return {'mean_diff': float(d.mean()), 'ci95': [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
    for k in S:
        res['systems'][k] = {'focus_U': sum(correct[k][i] for i in U), 'focus_M': sum(correct[k][i] for i in Mset),
                             'n_U': len(U), 'n_M': len(Mset),
                             'mean_mos': float(np.mean([S[k][i]['mos'] for i in S[k]])),
                             'mean_wer': float(np.mean([S[k][i]['wer'] for i in S[k]]))}
        if k in emo:
            h = emo[k]
            res['systems'][k]['emotion_direction'] = {d: [sum(v for (i, dd), v in h.items() if dd == d), sum(1 for (i, dd) in h if dd == d)] for d in ('valence', 'arousal')}
    res['chance_focus'] = chance
    def mc(a, b, ids, one):
        bb = sum(correct[a][i] and not correct[b][i] for i in ids); cc = sum(correct[b][i] and not correct[a][i] for i in ids)
        return {'a_only': bb, 'b_only': cc, 'p': mcnemar_exact(bb, cc, one)}
    pa, pb = mc('D', 'A', U, True), mc('D', 'B', U, True)
    ps = sorted([('D>A', pa['p']), ('D>B', pb['p'])], key=lambda t: t[1])
    holm = {ps[0][0]: min(1, ps[0][1] * 2), ps[1][0]: min(1, max(ps[0][1] * 2, ps[1][1]))}
    res['primary_set_U'] = {'D_vs_A': {**pa, 'p_holm': holm['D>A']}, 'D_vs_B': {**pb, 'p_holm': holm['D>B']},
                            'claim_D_beats_A_and_B': bool(holm['D>A'] < .05 and holm['D>B'] < .05)}
    allid = [s['id'] for s in SENTS]
    ed = emo['D']; e0 = emo['D0']; keys = sorted(ed)
    res['songs_test_D_vs_D0'] = {
        'focus_all30': mc('D', 'D0', allid, False),
        'emotion_direction': {'D_only': sum(ed[k] and not e0[k] for k in keys), 'D0_only': sum(e0[k] and not ed[k] for k in keys),
                              'p': mcnemar_exact(sum(ed[k] and not e0[k] for k in keys), sum(e0[k] and not ed[k] for k in keys), False)},
        'mos': boot_diff('D', 'D0', 'mos'), 'wer': boot_diff('D', 'D0', 'wer')}
    res['guardrails_D_vs_A'] = {'wer_diff_points': 100 * (res['systems']['D']['mean_wer'] - res['systems']['A']['mean_wer']),
                                'mos_diff': res['systems']['D']['mean_mos'] - res['systems']['A']['mean_mos']}
    res['gate0'] = {'result': 'FAIL', 'source': 'phase5_voice/l3/gate0_fresh.json (1d); runs 1-3 in phase5_voice/l3/'}
    res['gate4'] = {k: gate4(k) for k in ('D', 'D0')}
    (HERE / 'results.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__' and sys.argv[1] == 'stats':
    stats()
