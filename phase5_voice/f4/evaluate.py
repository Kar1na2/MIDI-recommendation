"""F4 metrics and tests (prereg 8h). voice-eval venv:
  evaluate.py measure A|B|Bu|C|D   -> <voice_data>/f4/measures_<sys>.json   (systems can run as separate processes)
  evaluate.py stats                -> phase5_voice/f4/results.json (no text)
Metric definitions: l3/evaluate.py (phones, prominence, SER, exact McNemar), f2/evaluate.py (Holm), f3/dev_score.py (parts)."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; R = HERE.parents[1]
sys.path[:0] = [str(R), str(R / 'phase5_voice/l2'), str(R / 'phase5_voice/l3'), str(R / 'phase5_voice/f1'), str(R / 'phase5_voice/f3')]
from phase1_recommendation.paths import repo_path  # noqa: E402
import importlib.util  # noqa: E402


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


L3 = _load('evaluate', R / 'phase5_voice/l3/evaluate.py')     # registered metric code; also what dev_score imports as `evaluate`
from dev_score import parts_of  # noqa: E402
S = json.loads((HERE / 'test_sentences.json').read_text()); BY = {s['id']: s for s in S}
OUT, AUD = repo_path('voice_data', 'f4'), repo_path('voice_audio', 'f4')
SYS = ('A', 'B', 'Bu', 'C', 'D'); REF = {'B': 'Bu', 'C': 'A', 'D': 'A'}


def wav(k, i):
    return str({'B': AUD / 'D' / f'{i}.qwen_prompted.wav', 'Bu': AUD / 'D' / f'{i}.qwen_plain.wav'}.get(k, AUD / k / f'{i}.wav'))


def measure(k):
    L3.set_cache()
    import torch, torchaudio, soundfile as sf, jiwer
    from faster_whisper import WhisperModel
    from phase5_voice.phase0.gate0 import _fa, normalize_text
    from textfeat import tok
    from gate2_libritts import silence_pauses
    fa = _fa(); proc, ser = L3.ser_model(); lab = ser.config.id2label
    mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True).to('cuda').eval()
    asr = WhisperModel('large-v3', device='cuda', compute_type='float16')
    rows, jobs = [], []
    for s in S:
        x, sr = sf.read(wav(k, s['id']), dtype='float32'); x = x if x.ndim == 1 else x.mean(1); words = s['text'].split(' ')
        x16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000)
        with torch.inference_mode():
            em, _ = fa['model'](x16.to('cuda')); sp = fa['aligner'](em[0], fa['tok']([tok(w).replace("'", '') or 'a' for w in words]))
            iv = proc(x16[0].numpy(), sampling_rate=16000, return_tensors='pt')['input_values'].to('cuda')
            o = ser(iv)[1][0].cpu().numpy(); ms = float(mos(x16.to('cuda'), 16000)[0])
        q = x16.shape[1] / em.shape[1] / 16000; spans = [(a[0].start * q, a[-1].end * q) for a in sp]
        hyp = ' '.join(g.text for g in asr.transcribe(x16[0].numpy(), language='en', beam_size=5)[0]); h = normalize_text(hyp)
        rows.append({'id': s['id'], 'spans': spans, 'ser': {lab[i]: float(o[i]) for i in range(len(o))}, 'mos': ms, 'hyp': hyp,
                     'silence_ms': [float(z) for z in silence_pauses(spans, x, sr)], 'wer': jiwer.wer(normalize_text(s['text']), h) if h else 1.0})
        jobs.append((wav(k, s['id']), words, spans))
    with ProcessPoolExecutor(6) as ex:
        for r, p in zip(rows, ex.map(parts_of, jobs), strict=True):
            r['parts'] = p
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f'measures_{k}.json').write_text(json.dumps(rows)); print('measured', k, len(rows))


def stats():
    M = {k: {r['id']: r for r in json.loads((OUT / f'measures_{k}.json').read_text())} for k in SYS}
    ids = [s['id'] for s in S]; U = [i for i in ids if BY[i]['set'] == 'U']; Ms = [i for i in ids if BY[i]['set'] == 'M']
    hit = {k: {i: int(np.argmax(L3.prominence(M[k][i]['parts']))) == BY[i]['focus_index'] for i in ids} for k in SYS}
    di = {k: {d: {i: bool(np.sign(M[k][i]['ser'][d] - M[r][i]['ser'][d]) == np.sign(BY[i][d])) for i in ids if abs(BY[i][d]) >= .25}
              for d in ('arousal', 'valence')} for k, r in REF.items()}
    rng = np.random.default_rng(20261232)
    def ci(v):
        v = np.array(v, float); b = v[rng.integers(0, len(v), (2000, len(v)))].mean(1)
        return [float(v.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
    def mc(keys):
        b = sum(hit['D'][i] and not hit['B'][i] for i in keys); c = sum(hit['B'][i] and not hit['D'][i] for i in keys)
        dd, bb = sum(hit['D'][i] for i in keys), sum(hit['B'][i] for i in keys)
        return {'n': len(keys), 'D': dd, 'B': bb, 'diff_pp': 100 * (dd - bb) / len(keys), 'D_only': b, 'B_only': c, 'p_one_sided': L3.mcnemar_exact(b, c, True)}
    T = {'P1_focus_U_D_vs_B': mc(U), 'P2_focus_M_D_vs_B': mc(Ms)}
    lo, hi = sorted(T, key=lambda k: T[k]['p_one_sided']); T[lo]['p_holm'] = min(1.0, 2 * T[lo]['p_one_sided'])
    T[hi]['p_holm'] = max(T[lo]['p_holm'], T[hi]['p_one_sided'])
    for v in T.values():
        v['supported'] = bool(v['p_holm'] < .05 and v['diff_pp'] >= 10)
    sysr = {k: {'focus_U': [sum(hit[k][i] for i in U), len(U)], 'focus_M': [sum(hit[k][i] for i in Ms), len(Ms)],
                'mos_ci': ci([M[k][i]['mos'] for i in ids]), 'wer_ci': ci([M[k][i]['wer'] for i in ids]),
                **({f'{d}_direction': [sum(v.values()), len(v)] for d, v in di[k].items()} if k in di else {}),
                **({f'{d}_ci': ci(list(v.values())) for d, v in di[k].items()} if k in di else {})} for k in SYS}
    ar = list(di['D']['arousal'])
    plans = {p['id']: p for p in json.loads((HERE / 'plans_D.json').read_text())}
    ed, en, se, bias = [], [], [], []
    for i in ids:
        a, d, p = M['A'][i], M['D'][i], plans[i]
        for j, f in enumerate(p['render']['factors']):
            ua = a['spans'][j][1] - a['spans'][j][0]; t = ua * f
            if t > 0:
                ed.append(abs(d['spans'][j][1] - d['spans'][j][0] - t) / t); en.append(abs(ua - t) / t)
        b = []
        for j, ph in enumerate(p['phrases'][:-1]):
            e, ins = ph['end'] - 1, p['render']['inserted_ms'][j]
            se.append(abs(d['silence_ms'][e] - ins) / ins); b.append((d['spans'][e + 1][0] - d['spans'][e][1]) * 1000 - ph['pause_target_ms'])
        if b:
            bias.append(b)
    r2 = np.random.default_rng(20261225); fl = np.concatenate(bias)
    bt = [np.concatenate([bias[q] for q in r2.integers(0, len(bias), len(bias))]).mean() for _ in range(2000)]
    g4 = {'E_dur': float(np.median(ed)), 'E_dur_null': float(np.median(en)), 'silence_error': float(np.median(se)), 'n_pauses': len(se),
          'aligner_bias_ms': float(fl.mean()), 'aligner_bias_ci95': [float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))]}
    g4['pass'] = bool(g4['E_dur'] <= .2 and g4['E_dur'] < g4['E_dur_null'] and g4['silence_error'] <= .2 and g4['aligner_bias_ci95'][0] >= -25 and g4['aligner_bias_ci95'][1] <= 25)
    md, wd = sysr['D']['mos_ci'][0] - sysr['A']['mos_ci'][0], 100 * (sysr['D']['wer_ci'][0] - sysr['A']['wer_ci'][0])
    res = {'prereg': 'phase5_voice/prereg.md 8h', 'n': len(ids), 'chance_focus': {'U': float(np.mean([1 / len(BY[i]['text'].split(' ')) for i in U])), 'M': float(np.mean([1 / len(BY[i]['text'].split(' ')) for i in Ms]))},
           'tests': T, 'systems': sysr, 'arousal_D_minus_B_ci': ci([int(di['D']['arousal'][i]) - int(di['B']['arousal'][i]) for i in ar]),
           'planned_word_is_writers_U': sum(plans[i]['focus'] == BY[i]['focus_index'] for i in U),
           'rendered_planned_word_U': sum(int(np.argmax(L3.prominence(M['D'][i]['parts']))) == plans[i]['focus'] for i in U),
           'guardrails': {'mos_D_minus_A': md, 'mos_pass': md >= -.30, 'wer_points_D_minus_A': wd, 'wer_pass': wd <= 2}, 'gate4': g4,
           'render_counts_D': {'st_clipped_frames': sum(p['render']['st_clipped_frames'] for p in plans.values()), 'frames': sum(p['render']['frames'] for p in plans.values()),
                               'factor_clipped_words': sum(len(p['render']['factor_clipped_words']) for p in plans.values()), 'peak_limited': sum(p['render']['peak_limited'] for p in plans.values())}}
    (HERE / 'results.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))


if __name__ == '__main__':
    measure(sys.argv[2]) if sys.argv[1] == 'measure' else stats()
