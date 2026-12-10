"""Prereg 1d item 4: Gate 0 re-run on 20 fresh sentences with the bias-compensated renderer.
  K=/home/usr/venvs/voice-kokoro/bin/python; E=/home/usr/venvs/voice-eval/bin/python
  $K -B phase5_voice/l3/gate0_fresh.py default; $E -B phase5_voice/l3/gate0_fresh.py align default
  $E -B phase5_voice/l3/gate0_fresh.py targets; $K -B phase5_voice/l3/gate0_fresh.py pass1
  $E -B phase5_voice/l3/gate0_fresh.py align pass1; $K -B phase5_voice/l3/gate0_fresh.py stretch
  $E -B phase5_voice/l3/gate0_fresh.py align controlled; $E -B phase5_voice/l3/gate0_fresh.py score
-> phase5_voice/l3/gate0_fresh.json"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'l2'))
from phase1_recommendation.paths import repo_path  # noqa: E402

SENTS = json.loads((HERE / 'gate0_fresh_sentences.json').read_text())['gate0']
PAUSES = {3: 150.0, 7: 400.0}
AUD = repo_path('voice_audio', 'l3/g0fresh'); DAT = repo_path('voice_data', 'l3/g0fresh')
CYCLE = [1.0, 1.4, 0.8, 1.2, 1.6]
wav = lambda kind, i: AUD / kind / f's{i + 1}.wav'


def default():
    import soundfile as sf
    from phase5_voice.phase0.backbones import kokoro_render as kr
    (AUD / 'default').mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(SENTS):
        ids, ws, gs, ps = kr.tokenize(t); a, *_ = kr.synth(ids, len(ps)); sf.write(wav('default', i), a, kr.SR)


def align(kind):
    from phase5_voice.phase0.gate0 import align_words
    DAT.mkdir(parents=True, exist_ok=True)
    (DAT / f'align_{kind}.json').write_text(json.dumps([align_words(wav(kind, i), t) for i, t in enumerate(SENTS)]))


def targets():
    from phase5_voice.phase0.gate0 import build_targets
    al = json.loads((DAT / 'align_default.json').read_text())
    (DAT / 'targets.json').write_text(json.dumps(build_targets(al, SENTS)))


def plan(i):
    from renderer import inserted_for
    n = len(SENTS[i].split()); b = [0, 3, 7, n]
    return {'text': SENTS[i], 'word_ratio': {k: CYCLE[k % 5] for k in range(n)},
            'chunks': [{'start': b[j], 'end': b[j + 1], 'speed': 1.0,
                        'pause_ms': inserted_for(PAUSES[b[j + 1]]) if j < 2 else 0.0} for j in range(3)]}


def pass1():
    import soundfile as sf
    from renderer import render, SR
    (AUD / 'pass1').mkdir(parents=True, exist_ok=True)
    for i in range(len(SENTS)):
        x, _, _ = render(plan(i)); sf.write(wav('pass1', i), x, SR)


def stretch():
    import soundfile as sf
    from renderer import stretch_words
    from gate0_1c import segments
    tg = json.loads((DAT / 'targets.json').read_text()); al = json.loads((DAT / 'align_pass1.json').read_text())
    (AUD / 'controlled').mkdir(parents=True, exist_ok=True); n_st = 0
    for i in range(len(SENTS)):
        x, sr = sf.read(wav('pass1', i), dtype='float32')
        need = {k: t['target_ms'] / ((w['end'] - w['start']) * 1000) for k, (w, t) in enumerate(zip(al[i], tg[i]['words']))
                if abs((w['end'] - w['start']) * 1000 - t['target_ms']) / t['target_ms'] > 0.20}
        out = []
        for kind, a, b in segments(x):
            seg = x[a:b]
            loc = {k: f for k, f in need.items() if a / sr <= al[i][k]['start'] and al[i][k]['end'] <= b / sr} if kind == 'sp' else {}
            if loc:
                sp = [(int(round(w['start'] * sr)) - a, int(round(w['end'] * sr)) - a) for w in al[i]]
                seg = stretch_words(seg, sp, loc); f = min(240, len(seg) // 2)
                seg[:f] *= np.linspace(0, 1, f); seg[len(seg) - f:] *= np.linspace(1, 0, f); n_st += len(loc)
            out.append(seg)
        sf.write(wav('controlled', i), np.concatenate(out), sr)
    print('stretched', n_st)


def score():
    import soundfile as sf
    from gate2_libritts import silence_pauses
    from renderer import inserted_for
    tg = json.loads((DAT / 'targets.json').read_text())
    res = {'prereg': 'phase5_voice/prereg.md 1d item 4', 'n_sentences': len(SENTS)}
    per = {}
    for kind in ('controlled', 'default'):
        al = json.loads((DAT / f'align_{kind}.json').read_text())
        ed, bias, sil_err, old_ep, old_es, rows = [], [], [], [], [], []
        for i in range(len(SENTS)):
            a = al[i]; x, sr = sf.read(wav(kind, i), dtype='float32')
            for w, t in zip(a, tg[i]['words']):
                ed.append(abs((w['end'] - w['start']) * 1000 - t['target_ms']) / t['target_ms'])
            sil = silence_pauses([(w['start'], w['end']) for w in a], x, sr)
            for k, T in PAUSES.items():
                gap = (a[k]['start'] - a[k - 1]['end']) * 1000; ins = inserted_for(T)
                bias.append(gap - T); sil_err.append(abs(sil[k - 1] - ins) / ins)
                old_ep.append(abs(gap - T) / T); old_es.append(abs(sil[k - 1] - T) / T)
                rows.append({'s': i + 1, 'after_k': k, 'target_ms': T, 'inserted_ms': ins, 'aligner_gap_ms': gap, 'silence_ms': sil[k - 1]})
        per[kind] = {'E_dur': float(np.median(ed)), 'bias': np.array(bias), 'sil_err': float(np.median(sil_err)),
                     'old_E_pause': float(np.median(old_ep)), 'old_E_pause_sil': float(np.median(old_es)), 'rows': rows}
    c = per['controlled']; rng = np.random.default_rng(20261220)
    b = c['bias'].reshape(len(SENTS), 2)
    bs = [b[rng.integers(0, len(b), len(b))].mean() for _ in range(2000)]
    ci = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    res.update({'E_dur': c['E_dur'], 'E_dur_null': per['default']['E_dur'],
                'silence_error_vs_inserted': c['sil_err'], 'aligner_bias_mean_ms': float(c['bias'].mean()),
                'aligner_bias_ci95': ci, 'aligner_bias_by_target': {str(int(T)): float(c['bias'][j::2].mean()) for j, T in enumerate(PAUSES.values())},
                'old_1c': {'E_pause': c['old_E_pause'], 'E_pause_sil': c['old_E_pause_sil'],
                           'null_E_pause': per['default']['old_E_pause'], 'null_E_pause_sil': per['default']['old_E_pause_sil']},
                'pass_i_silence': c['sil_err'] <= 0.20, 'pass_ii_aligner': bool(-25 <= ci[0] and ci[1] <= 25),
                'pass_iii_dur': bool(c['E_dur'] <= 0.20 and c['E_dur'] < per['default']['E_dur']), 'rows': c['rows']})
    res['pass'] = bool(res['pass_i_silence'] and res['pass_ii_aligner'] and res['pass_iii_dur'])
    (HERE / 'gate0_fresh.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    a = sys.argv[1]
    {'default': default, 'targets': targets, 'pass1': pass1, 'stretch': stretch, 'score': score,
     'align': lambda: align(sys.argv[2])}[a]()
