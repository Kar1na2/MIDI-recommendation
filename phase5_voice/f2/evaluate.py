"""F2 metrics and tests (prereg 8c, 8f, 8g). voice-eval venv, repo root:
  E=/home/usr/venvs/voice-eval/bin/python
  $E -B phase5_voice/f2/evaluate.py measure A song spb shuffled B Bu -> <voice_data>/f2/measures_<sys>.json
  $E -B phase5_voice/f2/evaluate.py stats                            -> phase5_voice/f2/results.json (no text)
Measurement is phase5_voice/l3/evaluate.py's (section 4) with the F2 sentences; prominence, phones,
SER model and the exact McNemar are imported from it unchanged.
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l2'))
sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l3')); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'f1'))
from phase1_recommendation.paths import repo_path  # noqa: E402
import evaluate as L3  # noqa: E402

SENTS = json.loads((HERE / 'test_sentences.json').read_text())
OUT = repo_path('voice_data', 'f2')
SYSTEMS = ('A', 'song', 'spb', 'shuffled', 'B', 'Bu')
REF = {'song': 'A', 'spb': 'A', 'shuffled': 'A', 'B': 'Bu'}   # 8c/8g: the renderer's unmarked render


def measure(systems):
    L3.set_cache()
    import torch, torchaudio, librosa, soundfile as sf, jiwer
    from faster_whisper import WhisperModel
    from phase5_voice.phase0.gate0 import _fa, normalize_text
    from textfeat import tok
    from gate2_libritts import silence_pauses
    fa = _fa(); proc, ser = L3.ser_model()
    mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True).to('cuda').eval()
    asr = WhisperModel('large-v3', device='cuda', compute_type='float16')
    labels = ser.config.id2label
    OUT.mkdir(parents=True, exist_ok=True)
    for name in systems:
        rows = []
        for s in SENTS:
            x, sr = sf.read(str(repo_path('voice_audio', 'f2', name, f"{s['id']}.wav")), dtype='float32')
            x = x if x.ndim == 1 else x.mean(1)
            x16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000)
            words = s['text'].split(' ')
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
                parts.append({'dur_per_phone': (b - a) / L3.phones(wd),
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
                         'silence_ms': silence_pauses(spans, x, sr),
                         'wer': jiwer.wer(normalize_text(s['text']), normalize_text(hyp)) if normalize_text(hyp) else 1.0,
                         'hyp': hyp, 'dur_s': len(x) / sr})
            print(name, s['id'], flush=True)
        (OUT / f'measures_{name}.json').write_text(json.dumps(rows))


def holm(ps):
    """ps: dict name -> p. Holm step-down adjusted p-values."""
    order = sorted(ps, key=lambda k: ps[k]); m = len(order); adj, run = {}, 0.0
    for r, k in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[k])); adj[k] = run
    return adj


def plan_following(M):
    """8g: R+song plan-following as 8d (reported, not gating)."""
    import common as C
    plans = json.loads((HERE / 'plans.json').read_text())['plans']['song']
    meta = json.loads((OUT / 'render_ra.json').read_text())['items']
    ed, ed_null, sil_err, bias_by_sent = [], [], [], []
    for s in SENTS:
        u, m, p = M['A'][s['id']], M['song'][s['id']], plans[s['id']]
        fac = meta[s['id']]['song']['factors']
        for k in range(len(fac)):
            du = u['spans'][k][1] - u['spans'][k][0]; dm = m['spans'][k][1] - m['spans'][k][0]
            t = du * fac[k]
            if t > 0:
                ed.append(abs(dm - t) / t); ed_null.append(abs(du - t) / t)
        ins = meta[s['id']]['song']['inserted_ms']; bs = []
        for j, ph in enumerate(p['phrases'][:-1]):
            k = ph['end'] - 1
            gap = (m['spans'][k + 1][0] - m['spans'][k][1]) * 1000
            sil_err.append(abs(m['silence_ms'][k] - ins[j]) / ins[j]); bs.append(gap - ph['pause_target_ms'])
        if bs:
            bias_by_sent.append(bs)
    rng = np.random.default_rng(20261225)
    flat = np.concatenate(bias_by_sent) if bias_by_sent else np.array([])
    boots = [np.concatenate([bias_by_sent[i] for i in rng.integers(0, len(bias_by_sent), len(bias_by_sent))]).mean()
             for _ in range(2000)] if bias_by_sent else []
    return {'E_dur': float(np.median(ed)), 'E_dur_null': float(np.median(ed_null)), 'n_words': len(ed),
            'silence_error_vs_inserted': float(np.median(sil_err)) if sil_err else None, 'n_pauses': len(sil_err),
            'aligner_bias_mean_ms': float(flat.mean()) if len(flat) else None,
            'aligner_bias_ci95': [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))] if boots else None}


def stats():
    M = {k: {r['id']: r for r in json.loads((OUT / f'measures_{k}.json').read_text())} for k in SYSTEMS}
    ids = [s['id'] for s in SENTS]; U = [s['id'] for s in SENTS if s['set'] == 'U']
    Mset = [s['id'] for s in SENTS if s['set'] == 'M']; byid = {s['id']: s for s in SENTS}
    correct = {k: {i: int(np.argmax(L3.prominence(M[k][i]['parts']))) == byid[i]['focus_index'] for i in ids} for k in SYSTEMS}
    direction = {}
    for k, ref in REF.items():
        direction[k] = {}
        for dim in ('arousal', 'valence'):
            direction[k][dim] = {i: bool(np.sign(M[k][i]['ser'][dim] - M[ref][i]['ser'][dim]) == np.sign(byid[i][dim]))
                                 for i in ids if abs(byid[i][dim]) >= 0.25}
    def mc(a, b, hits_a, hits_b, keys):
        bb = sum(hits_a[i] and not hits_b[i] for i in keys); cc = sum(hits_b[i] and not hits_a[i] for i in keys)
        n = len(keys)
        return {'n': n, 'a_correct': sum(hits_a[i] for i in keys), 'b_correct': sum(hits_b[i] for i in keys),
                'diff_pp': 100 * (sum(hits_a[i] for i in keys) - sum(hits_b[i] for i in keys)) / n,
                'a_only': bb, 'b_only': cc, 'p_one_sided': L3.mcnemar_exact(bb, cc, True)}
    ar = sorted(direction['song']['arousal'])
    tests = {
        'H1_focus_song_vs_B_setU': mc('song', 'B', correct['song'], correct['B'], U),
        'H1_arousal_song_vs_B': mc('song', 'B', direction['song']['arousal'], direction['B']['arousal'], ar),
        'H2_focus_song_vs_shuffled_all60': mc('song', 'shuffled', correct['song'], correct['shuffled'], ids),
        'Aspb_focus_song_vs_spb_all60': mc('song', 'spb', correct['song'], correct['spb'], ids)}
    adj = holm({k: v['p_one_sided'] for k, v in tests.items()})
    for k, v in tests.items():
        v['p_holm'] = adj[k]
        v['supported'] = bool(adj[k] < 0.05 and v['diff_pp'] >= 10.0)
    secondary = {
        'Aspb_arousal_song_vs_spb': mc('song', 'spb', direction['song']['arousal'], direction['spb']['arousal'], ar),
        'H2_arousal_song_vs_shuffled': mc('song', 'shuffled', direction['song']['arousal'], direction['shuffled']['arousal'], ar),
        'focus_setM_song_vs_B': mc('song', 'B', correct['song'], correct['B'], Mset)}
    systems = {}
    for k in SYSTEMS:
        systems[k] = {'focus_U': sum(correct[k][i] for i in U), 'focus_M': sum(correct[k][i] for i in Mset),
                      'focus_all': sum(correct[k][i] for i in ids),
                      'mean_mos': float(np.mean([M[k][i]['mos'] for i in ids])),
                      'mean_wer': float(np.mean([M[k][i]['wer'] for i in ids]))}
        if k in direction:
            systems[k]['direction'] = {d: [sum(v.values()), len(v)] for d, v in direction[k].items()}
    meta = json.loads((OUT / 'render_ra.json').read_text())
    ra_counts = {k: {'factor_clipped_words': sum(len(v[k]['factor_clipped_words']) for v in meta['items'].values()),
                     'st_clipped_frames': sum(v[k]['st_clipped_frames'] for v in meta['items'].values()),
                     'frames': sum(v[k]['frames'] for v in meta['items'].values()),
                     'peak_limited': sum(v[k]['peak_limited'] for v in meta['items'].values())}
                 for k in ('song', 'spb', 'shuffled')}
    ident = sum(v['song']['sha256_pcm'] == v['spb']['sha256_pcm'] for v in meta['items'].values())
    planned_focus_U = json.loads((HERE / 'plans.json').read_text())['plans']['song']
    res = {'prereg': 'phase5_voice/prereg.md 8c, 8f, 8g', 'render_commit': meta['commit'],
           'n': len(ids), 'n_U': len(U), 'n_M': len(Mset), 'n_arousal': len(ar),
           'chance_focus': {'U': float(np.mean([1 / len(byid[i]['text'].split(' ')) for i in U])),
                            'all': float(np.mean([1 / len(byid[i]['text'].split(' ')) for i in ids]))},
           'planned_focus_equals_intended_setU': sum(planned_focus_U[i]['focus'] == byid[i]['focus_index'] for i in U),
           'systems': systems, 'tests_holm_family': tests, 'secondary_no_claim': secondary,
           'guardrails_song_vs_A': {'wer_diff_points': 100 * (systems['song']['mean_wer'] - systems['A']['mean_wer']),
                                    'mos_diff': systems['song']['mean_mos'] - systems['A']['mean_mos']},
           'render_counts': ra_counts, 'spb_audio_identical_to_song': ident,
           'plan_following_song': plan_following(M)}
    g = res['guardrails_song_vs_A']
    g['wer_pass'] = bool(g['wer_diff_points'] <= 2.0); g['mos_pass'] = bool(g['mos_diff'] >= -0.30)
    res['stopping_rule_null'] = not tests['Aspb_focus_song_vs_spb_all60']['supported']
    (HERE / 'results.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    {'measure': lambda: measure(sys.argv[2:]), 'stats': stats}[sys.argv[1]]()
