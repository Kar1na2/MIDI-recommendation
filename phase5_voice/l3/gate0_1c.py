"""Gate 0 re-run on the section 1c renderer (backbone label 'kokoro1c'), section 1 + 1b protocol.

Steps (repo root):
  K=/home/usr/venvs/voice-kokoro/bin/python; E=/home/usr/venvs/voice-eval/bin/python
  $K -B phase5_voice/l3/gate0_1c.py setup      # default renders + targets copied from 'kokoro' (same default)
  $K -B phase5_voice/l3/gate0_1c.py render1    # chunks at the scheduled pauses, Kokoro duration control
  $E -B -m phase5_voice.phase0.gate0 align --backbone kokoro1c --kind pass1
  $K -B phase5_voice/l3/gate0_1c.py stretch    # WORLD stretch where a word is still > 20% off, cap [0.8, 1.4]
  $E -B -m phase5_voice.phase0.gate0 align --backbone kokoro1c --kind controlled
  $E -B -m phase5_voice.phase0.gate0 score --backbone kokoro1c --kind controlled
  $E -B phase5_voice/phase0/gate0_silence.py kokoro1c
"""
import json, shutil, sys
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase5_voice.phase0.gate0 import SENTENCES, PAUSES_MS, DATA_DIR, AUDIO_DIR, wav_path, factor  # noqa: E402

B = 'kokoro1c'
THR = 0.20


def setup():
    (DATA_DIR / B).mkdir(parents=True, exist_ok=True)
    for f in ('align_default.json', 'targets.json'):
        shutil.copyfile(DATA_DIR / 'kokoro' / f, DATA_DIR / B / f)
    (AUDIO_DIR / B / 'default').mkdir(parents=True, exist_ok=True)
    for i in range(len(SENTENCES)):
        shutil.copyfile(wav_path('kokoro', 'default', i), wav_path(B, 'default', i))


def plan_for(i):
    words = SENTENCES[i].split()
    cuts = sorted(PAUSES_MS)                     # pause after word k (1-indexed)
    bounds = [0] + cuts + [len(words)]
    chunks = [{'start': bounds[j], 'end': bounds[j + 1], 'speed': 1.0,
               'pause_ms': PAUSES_MS.get(bounds[j + 1], 0.0) if j + 1 < len(bounds) - 1 else 0.0}
              for j in range(len(bounds) - 1)]
    return {'text': SENTENCES[i], 'chunks': chunks,
            'word_ratio': {k: factor(k + 1) for k in range(len(words))}}


def render1():
    from renderer import render
    (AUDIO_DIR / B / 'pass1').mkdir(parents=True, exist_ok=True)
    meta = []
    for i in range(len(SENTENCES)):
        x, spans, peak = render(plan_for(i))
        sf.write(wav_path(B, 'pass1', i), x, 24000)
        meta.append({'sentence': i + 1, 'model_spans': spans, 'peak': peak})
    (DATA_DIR / B / 'render_pass1.json').write_text(json.dumps(meta, indent=1))


def segments(x):
    """Speech segments separated by exact-zero runs >= 10 ms (the inserted silences)."""
    z = x == 0
    segs, i, n = [], 0, len(x)
    while i < n:
        if z[i]:
            j = i
            while j < n and z[j]:
                j += 1
            if j - i >= 240:
                segs.append(('sil', i, j)); i = j; continue
            i = j
        else:
            i += 1
    out, pos = [], 0
    for _, a, b in segs:
        if a > pos:
            out.append(('sp', pos, a))
        out.append(('sil', a, b)); pos = b
    if pos < n:
        out.append(('sp', pos, n))
    return out


def stretch():
    from renderer import stretch_words, STRETCH_CAP
    targets = json.loads((DATA_DIR / B / 'targets.json').read_text())
    al = json.loads((DATA_DIR / B / 'align_pass1.json').read_text())['alignments']
    (AUDIO_DIR / B / 'controlled').mkdir(parents=True, exist_ok=True)
    log = []
    for i in range(len(SENTENCES)):
        x, sr = sf.read(wav_path(B, 'pass1', i), dtype='float32')
        need = {}
        for k, (w, t) in enumerate(zip(al[i], targets[i]['words'])):
            obs = (w['end'] - w['start']) * 1000
            if abs(obs - t['target_ms']) / t['target_ms'] > THR:
                need[k] = t['target_ms'] / obs
        out = []
        for kind, a, b in segments(x):
            seg = x[a:b]
            if kind == 'sil':
                out.append(seg); continue
            loc = {k: f for k, f in need.items() if a / sr <= al[i][k]['start'] and al[i][k]['end'] <= b / sr}
            if loc:
                sp = [(int(round(w['start'] * sr)) - a, int(round(w['end'] * sr)) - a) for w in al[i]]
                y = stretch_words(seg, sp, loc)
                f = min(240, len(y) // 2); y[:f] *= np.linspace(0, 1, f); y[len(y) - f:] *= np.linspace(1, 0, f)
                out.append(y)
            else:
                out.append(seg)
        sf.write(wav_path(B, 'controlled', i), np.concatenate(out), sr)
        log.append({'sentence': i + 1, 'stretched': {str(k): float(np.clip(f, *STRETCH_CAP)) for k, f in need.items()},
                    'requested': {str(k): f for k, f in need.items()}})
    (DATA_DIR / B / 'stretch_log.json').write_text(json.dumps(log, indent=1))
    print(sum(len(l['stretched']) for l in log), 'words stretched')


if __name__ == '__main__':
    {'setup': setup, 'render1': render1, 'stretch': stretch}[sys.argv[1]]()
