"""Writes data.js for the local voice demo (text, plan and scores of all 60 F4 sentences; no audio is copied).
  /home/usr/venvs/voice-eval/bin/python -B frontend/voice-demo/build.py
The page plays the wavs in place from audio/voice/f4/, which is never tracked. Local only: not part of export_site.mjs."""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; R = HERE.parents[1]
sys.path.insert(0, str(R))
from phase1_recommendation.paths import repo_path  # noqa: E402
sp = importlib.util.spec_from_file_location('f4_evaluate', R / 'phase5_voice/f4/evaluate.py')   # the registered F4 scoring code
E = importlib.util.module_from_spec(sp); sp.loader.exec_module(E)

plans = {p['id']: p for p in json.loads((R / 'phase5_voice/f4/plans_D.json').read_text())}
res = json.loads((R / 'phase5_voice/f4/results.json').read_text()); M = {}
for k in 'ABD':
    M[k] = {r['id']: r for r in json.loads((E.OUT / f'measures_{k}.json').read_text())}
rows, hits = [], {}
for s in E.S:
    i, p, w = s['id'], plans[s['id']], s['text'].split(' '); top = {k: int(np.argmax(E.L3.prominence(M[k][i]['parts']))) for k in M}
    for k in top:
        hits[k, s['set']] = hits.get((k, s['set']), 0) + (top[k] == s['focus_index'])
        assert Path(E.wav(k, i)).is_file(), E.wav(k, i)
    rows.append({'id': i, 'set': s['set'], 'words': w, 'target': s['focus_index'], 'planned': p['focus'], 'top': top, 'valence': s['valence'], 'arousal': s['arousal'],
                 'rate': round(p['render']['rate'], 2), 'pauses': [[ph['end'] - 1, ph['pause_target_ms']] for ph in p['phrases'][:-1]],
                 'wav': {k: Path(os.path.relpath(E.wav(k, i), HERE)).as_posix() for k in M}})
for k in M:                                                        # the page must agree with the verified results
    for st in 'UM':
        assert hits[k, st] == res['systems'][k][f'focus_{st}'][0], (k, st, hits[k, st])
(HERE / 'data.js').write_text('window.DEMO=' + json.dumps({'rows': rows}, separators=(',', ':')) + ';\n'); print('sentences', len(rows), hits)
