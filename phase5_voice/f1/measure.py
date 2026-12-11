"""F1 measurement and gate 8b scoring (prereg 8b, 8d). voice-eval venv, repo root:
  E=/home/usr/venvs/voice-eval/bin/python
  $E -B phase5_voice/f1/measure.py calib ra|rb        -> phase5_voice/f1/calibration_<r>[_dev].json
  $E -B phase5_voice/f1/measure.py set ra|rb dev|gate -> <voice_data>/f1/measures_<r>_<set>.json
  $E -B phase5_voice/f1/measure.py score ra|rb dev|gate -> phase5_voice/f1/gate8b_<r>_<set>.json
Prominence, F0, energy, MOS and WER exactly as phase5_voice/l3/evaluate.py.
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l2'))
sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l3'))
from phase1_recommendation.paths import repo_path  # noqa: E402
import common as C  # noqa: E402


def calib(r, out_name=None):
    import soundfile as sf
    from phase5_voice.phase0.gate0 import align_words
    from gate2_libritts import silence_pauses
    aud = repo_path('voice_audio', 'f1', r, 'calib')  # rb: assembled joins
    rows = []
    for i, t in enumerate(C.calib_set()):
        for L in C.CAL_LENGTHS:
            p = aud / f'c{i:02d}_{L}.wav'
            al = align_words(p, t)
            x, sr = sf.read(str(p), dtype='float32')
            sil = silence_pauses([(a['start'], a['end']) for a in al], x, sr)[C.CAL_SPLIT - 1]
            gap = (al[C.CAL_SPLIT]['start'] - al[C.CAL_SPLIT - 1]['end']) * 1000
            rows.append({'s': i, 'L': L, 'aligner_gap_ms': gap, 'silence_ms': sil})
    rng = np.random.default_rng(20261226)
    out = {'prereg': 'phase5_voice/prereg.md 8d (1d item 2 protocol)', 'renderer': r,
           'settings': C.settings(r), 'n_sentences': len(C.calib_set()), 'lengths': {}}
    for L in C.CAL_LENGTHS:
        rr = [x for x in rows if x['L'] == L]
        ab = np.array([x['aligner_gap_ms'] - L for x in rr]); sb = np.array([x['silence_ms'] - L for x in rr])
        bs = [ab[rng.integers(0, len(ab), len(ab))].mean() for _ in range(2000)]
        out['lengths'][str(L)] = {'aligner_bias_ms': float(ab.mean()), 'aligner_sd_ms': float(ab.std(ddof=1)),
                                  'aligner_bias_ci95': [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                                  'silence_bias_ms': float(sb.mean()), 'silence_sd_ms': float(sb.std(ddof=1)),
                                  'silence_rel_err_median': float(np.median(np.abs(sb) / L))}
    out['rows'] = rows
    (HERE / (out_name or f'calibration_{r}.json')).write_text(json.dumps(out, indent=1))
    for L, v in out['lengths'].items():
        print(L, round(v['aligner_bias_ms'], 1), round(v['silence_bias_ms'], 1), round(v['silence_rel_err_median'], 3))


def items_for(name):
    return {'dev': C.dev_set, 'gate': C.gate_set}[name]()


def measure_set(r, name):
    from phase5_voice.phase0.gate0 import set_cache_env
    set_cache_env()
    import torch, torchaudio, librosa, soundfile as sf, jiwer
    from faster_whisper import WhisperModel
    from phase5_voice.phase0.gate0 import _fa, normalize_text
    from textfeat import tok
    from gate2_libritts import silence_pauses
    from evaluate import phones
    fa = _fa()
    mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True).to('cuda').eval()
    asr = WhisperModel('large-v3', device='cuda', compute_type='float16')
    base = repo_path('voice_audio', 'f1', r, name)
    res = {}
    for it in items_for(name):
        res[it['id']] = {}
        for kind in ('unmarked', 'marked'):
            x, sr = sf.read(str(base / kind / f"{it['id']}.wav"), dtype='float32')
            x = x if x.ndim == 1 else x.mean(1)
            x16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000)
            words = it['words']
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
                mscore = float(mos(x16.to('cuda'), 16000)[0])
            segs, _ = asr.transcribe(x16[0].numpy(), language='en', beam_size=5)
            hyp = ' '.join(g.text for g in segs)
            res[it['id']][kind] = {'spans': spans, 'parts': parts, 'mos': mscore,
                                   'silence_ms': silence_pauses(spans, x, sr),
                                   'wer': jiwer.wer(normalize_text(it['text']), normalize_text(hyp)) if normalize_text(hyp) else 1.0,
                                   'hyp': hyp, 'dur_s': len(x) / sr}
        print(it['id'], flush=True)
    d = repo_path('voice_data', 'f1'); d.mkdir(parents=True, exist_ok=True)
    (d / f'measures_{r}_{name}.json').write_text(json.dumps(res))


def wilson_lb(k, n, z=1.96):
    p = k / n
    return float((p + z * z / (2 * n) - z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n))


def nsyl(w):
    from textfeat import tok, syl
    return syl(tok(w))[1]


def score(r, name):
    from evaluate import prominence
    items = items_for(name)
    M = json.loads(repo_path('voice_data', 'f1', f'measures_{r}_{name}.json').read_text())
    meta = json.loads(repo_path('voice_data', 'f1', f'{r}_{name}.json').read_text())
    S = meta['settings']
    ed, ed_null, sil_err, bias_by_sent, rate_err, hits, hits_un, rows = [], [], [], [], [], 0, 0, []
    mos_m, mos_u, wer_m, wer_u, f0rise = [], [], [], [], []
    for it in items:
        u, m = M[it['id']]['unmarked'], M[it['id']]['marked']
        fac = C.word_factors(it, S['focus_dur'])
        for k in range(len(it['words'])):
            du = u['spans'][k][1] - u['spans'][k][0]; dm = m['spans'][k][1] - m['spans'][k][0]
            t = du * fac[k]
            ed.append(abs(dm - t) / t); ed_null.append(abs(du - t) / t)
        ins = meta['items'][it['id']]['inserted_ms']
        bs = []
        for j, p in enumerate(it['phrases'][:2]):
            k = p['end'] - 1
            gap = (m['spans'][k + 1][0] - m['spans'][k][1]) * 1000
            sil_err.append(abs(m['silence_ms'][k] - ins[j]) / ins[j]); bs.append(gap - p['pause_target_ms'])
            rows.append({'id': it['id'], 'after_word': k + 1, 'target_ms': p['pause_target_ms'], 'inserted_ms': ins[j],
                         'aligner_gap_ms': gap, 'silence_ms': m['silence_ms'][k]})
        bias_by_sent.append(bs)
        for p in it['phrases']:
            sy = sum(nsyl(w) for w in it['words'][p['start']:p['end']])
            ru = sy / (u['spans'][p['end'] - 1][1] - u['spans'][p['start']][0])
            rm = sy / (m['spans'][p['end'] - 1][1] - m['spans'][p['start']][0])
            rate_err.append(abs((rm / ru) / p['rate'] - 1))
        pm = prominence(m['parts']); pu = prominence(u['parts'])
        hits += int(np.argmax(pm)) == it['focus']; hits_un += int(np.argmax(pu)) == it['focus']
        a, b = u['parts'][it['focus']]['f0_max_st'], m['parts'][it['focus']]['f0_max_st']
        if a is not None and b is not None:
            f0rise.append(b - a)
        mos_m.append(m['mos']); mos_u.append(u['mos']); wer_m.append(m['wer']); wer_u.append(u['wer'])
    rng = np.random.default_rng(20261225)
    B = np.array(bias_by_sent)
    boots = [B[rng.integers(0, len(B), len(B))].mean() for _ in range(2000)]
    ci = [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]
    n = len(items)
    res = {'prereg': 'phase5_voice/prereg.md 8b, 8d', 'renderer': r, 'set': name, 'n': n,
           'render_commit': meta['commit'], 'settings': S,
           'pauses': {'silence_error_vs_inserted': float(np.median(sil_err)), 'aligner_bias_mean_ms': float(B.mean()),
                      'aligner_bias_ci95': ci,
                      'aligner_bias_by_target': {'150': float(B[:, 0].mean()), '400': float(B[:, 1].mean())},
                      'n_pauses': len(sil_err)},
           'durations': {'E_dur': float(np.median(ed)), 'E_dur_null': float(np.median(ed_null)), 'n_words': len(ed),
                         'phrase_rate_error_median': float(np.median(rate_err)), 'n_phrases': len(rate_err)},
           'emphasis': {'hits': hits, 'rate': hits / n, 'wilson_lb95': wilson_lb(hits, n),
                        'unmarked_hits': hits_un, 'focus_f0_rise_st_median': float(np.median(f0rise)) if f0rise else None},
           'quality': {'mos_marked': float(np.mean(mos_m)), 'mos_unmarked': float(np.mean(mos_u)),
                       'mos_drop': float(np.mean(mos_m) - np.mean(mos_u)),
                       'wer_marked': float(np.mean(wer_m)), 'wer_unmarked': float(np.mean(wer_u))},
           'pause_rows': rows}
    p = res['pauses']; d = res['durations']; e = res['emphasis']; q = res['quality']
    res['criteria'] = {
        'pauses': bool(p['silence_error_vs_inserted'] <= 0.20 and -25 <= ci[0] and ci[1] <= 25),
        'durations': bool(d['E_dur'] <= 0.20 and d['E_dur'] < d['E_dur_null']) if r == 'ra'
        else bool(d['phrase_rate_error_median'] <= 0.20),
        'emphasis': bool(e['rate'] >= 0.5 and e['wilson_lb95'] > 0.25),
        'quality': bool(q['mos_drop'] >= -0.30)}
    res['pass'] = all(res['criteria'].values())
    (HERE / f'gate8b_{r}_{name}.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'pause_rows'}, indent=1))


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'calib':
        calib(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif a == 'set':
        measure_set(sys.argv[2], sys.argv[3])
    elif a == 'score':
        score(sys.argv[2], sys.argv[3])
