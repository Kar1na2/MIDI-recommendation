"""Prereg section 1b: silence-based pause error (E_pause_sil) for Gate 0 renders.
Reads alignments from <voice_data>/phase0/<backbone>/align_{kind}.json and renders under
<voice_audio>/phase0/<backbone>/<kind>/; writes phase5_voice/phase0/gate0_silence.json."""
import json, statistics, sys
from pathlib import Path
import numpy as np
import soundfile as sf
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402

PAUSES_MS = {3: 150.0, 7: 400.0}
WIN, HOP, DROP_DB, THRESH = 0.020, 0.010, 20.0, 0.20
BACKBONE = sys.argv[1] if len(sys.argv) > 1 else 'kokoro'   # 'kokoro1c' = section 1c renderer (L3)


def frames_db(path):
    x, sr = sf.read(str(path), always_2d=True)
    x = x.mean(1)
    w, h = int(round(WIN * sr)), int(round(HOP * sr))
    n = 1 + max(0, (len(x) - w) // h)
    db = np.array([20 * np.log10(np.sqrt(np.mean(x[i*h:i*h+w] ** 2)) + 1e-12) for i in range(n)])
    centres = (np.arange(n) * h + w / 2) / sr
    return db, centres


def pauses(kind):
    al = json.loads((repo_path('voice_data', f'phase0/{BACKBONE}/align_{kind}.json')).read_text())['alignments']
    rows = []
    for i, a in enumerate(al):
        wav = repo_path('voice_audio', f'phase0/{BACKBONE}/{kind}') / f's{i + 1}.wav'
        db, c = frames_db(wav)
        in_word = np.zeros(len(c), bool)
        for w in a:
            in_word |= (c >= w['start']) & (c <= w['end'])
        L = float(np.median(db[in_word]))
        silent = db <= L - DROP_DB
        for k, tgt in PAUSES_MS.items():
            lo = (a[k-1]['start'] + a[k-1]['end']) / 2
            hi = (a[k]['start'] + a[k]['end']) / 2
            sel = np.where((c >= lo) & (c <= hi))[0]
            best = run = 0
            for j in sel:
                run = run + 1 if silent[j] else 0
                best = max(best, run)
            obs = best * HOP * 1000
            rows.append({'sentence': i + 1, 'after_k': k, 'target_ms': tgt, 'speech_db': L,
                         'aligned_gap_ms': (a[k]['start'] - a[k-1]['end']) * 1000,
                         'silent_ms': obs, 'rel_err': abs(obs - tgt) / tgt})
    return rows


def main():
    out = {'prereg': 'phase5_voice/prereg.md section 1b', 'backbone': BACKBONE}
    for kind in ('controlled', 'default'):
        r = pauses(kind)
        out[kind] = {'rows': r, 'E_pause_sil': statistics.median(x['rel_err'] for x in r),
                     'n_with_silence': sum(x['silent_ms'] > 0 for x in r)}
    e, n = out['controlled']['E_pause_sil'], out['default']['E_pause_sil']
    out['gate0_1b'] = {'E_pause_sil': e, 'null': n, 'threshold': THRESH,
                       'pass': bool(e <= THRESH and e < n)}
    Path(__file__).with_name('gate0_silence.json' if BACKBONE == 'kokoro' else f'gate0_silence_{BACKBONE}.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out['gate0_1b'], indent=1))
    for x in out['controlled']['rows']:
        print(x['sentence'], x['after_k'], round(x['aligned_gap_ms']), x['silent_ms'], round(x['rel_err'], 3))


if __name__ == '__main__':
    main()
