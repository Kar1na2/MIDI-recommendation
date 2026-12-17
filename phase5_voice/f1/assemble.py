"""F1 R-b assembly (prereg 8d): trim each raw Qwen3 chunk on its MMS_FA word spans (same rule as
R-a: 10 ms frames <= in-span speech median - trim_db; fade_ms fades) and join with exact silence.
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/f1/assemble.py calib|dev|gate
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
from phase1_recommendation.paths import repo_path  # noqa: E402
import common as C  # noqa: E402


def spans_samples(path, text):
    from phase5_voice.phase0.gate0 import align_words
    import soundfile as sf
    x, sr = sf.read(str(path), dtype='float32')
    x = x if x.ndim == 1 else x.mean(1)
    al = align_words(path, text)
    return x, sr, [(int(a['start'] * sr), int(a['end'] * sr)) for a in al]


def trimmed(path, text, S):
    """Qwen3 adds up to seconds of low-level noise/breath before and after a short chunk (dev_log.md
    R-b iteration 0), so audio outside [first word start - m, last word end + m] (MMS_FA spans) is
    cut first (m = align_margin_ms, prereg 8e); then the R-a energy trim."""
    x, sr, sp = spans_samples(path, text)
    m = int(S['align_margin_ms'] / 1000 * sr)
    a = max(0, sp[0][0] - m); b = min(len(x), sp[-1][1] + m)
    x = x[a:b]; sp = [(s - a, e - a) for s, e in sp]
    return C.trim_edges(x, sp, sr, S['trim_db'], S['fade_ms'])[0], sr


def main(name):
    import soundfile as sf
    S = C.settings('rb')
    base = repo_path('voice_audio', 'f1', 'rb', name); raw = base / 'raw'
    rmeta = json.loads((raw / 'meta.json').read_text())
    if rmeta['settings']['pace'] != S['pace'] or rmeta['settings']['emphasis'] != S['emphasis']:
        raise RuntimeError('raw renders were made with other cue settings')
    if name == 'calib':
        (base).mkdir(parents=True, exist_ok=True)
        for i, t in enumerate(C.calib_set()):
            w = t.split()
            parts = []
            for j, part in enumerate((w[:C.CAL_SPLIT], w[C.CAL_SPLIT:])):
                y, sr = trimmed(raw / f'c{i:02d}_p{j}.wav', ' '.join(part), S); parts.append(y)
            for L in C.CAL_LENGTHS:
                sf.write(base / f'c{i:02d}_{L}.wav', C.join(parts, [L, 0], sr), sr)
        print('calib assembled'); return
    calib = C.load_calib('rb')
    items = {'dev': C.dev_set, 'gate': C.gate_set}[name]()
    for k in ('unmarked', 'marked'):
        (base / k).mkdir(parents=True, exist_ok=True)
    meta = {'renderer': 'rb', 'set': name, 'settings': S, 'commit': rmeta['commit'], 'items': {}}
    for it in items:
        x, sr = sf.read(str(raw / f"{it['id']}_unmarked.wav"), dtype='float32')
        sf.write(base / 'unmarked' / f"{it['id']}.wav", x, sr)
        parts, ins = [], []
        for j, p in enumerate(it['phrases']):
            y, sr = trimmed(raw / f"{it['id']}_p{j}.wav", ' '.join(it['words'][p['start']:p['end']]), S)
            parts.append(y); ins.append(C.inserted_for(p['pause_target_ms'], calib))
        y = C.join(parts, ins, sr)
        if np.abs(y).max() > 0.999:
            raise RuntimeError(f"{it['id']}: clipping")
        sf.write(base / 'marked' / f"{it['id']}.wav", y, sr)
        meta['items'][it['id']] = {'inserted_ms': ins, 'cues': rmeta['items'][it['id']]['cues']}
    d = repo_path('voice_data', 'f1'); d.mkdir(parents=True, exist_ok=True)
    (d / f'rb_{name}.json').write_text(json.dumps(meta, indent=1))
    print('assembled', name, len(items))


if __name__ == '__main__':
    main(sys.argv[1])
