"""F3 dev: transfer deltas from the F2 B / B-unmarked audio -> <voice_data>/f3/dev_deltas.json. voice-eval venv."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
from phase1_recommendation.paths import repo_path  # noqa: E402
import transfer as T  # noqa: E402


def one(a):
    import soundfile as sf
    sysname, i, span = a
    x, sr = sf.read(str(repo_path('voice_audio', 'f2', sysname, f'{i}.wav')))
    return sysname, i, T.describe(x if x.ndim == 1 else x.mean(1), sr, span)


if __name__ == '__main__':
    jobs = [(k, r['id'], (r['spans'][0][0], r['spans'][-1][1])) for k in ('B', 'Bu')
            for r in json.loads(repo_path('voice_data', 'f2', f'measures_{k}.json').read_text())]
    D = {'B': {}, 'Bu': {}}
    with ProcessPoolExecutor(8) as ex:
        for k, i, d in ex.map(one, jobs):
            D[k][i] = d
    out = {i: T.delta(D['B'][i], D['Bu'][i]) for i in D['B']}
    repo_path('voice_data', 'f3', 'dev_deltas.json').write_text(json.dumps(out))
    import numpy as np
    S = {s['id']: s for s in json.loads((HERE.parent / 'f2/test_sentences.json').read_text())}
    ar = np.array([S[i]['arousal'] for i in out])
    for k in ('log_rate', 'f0_st', 'log_range', 'level_db'):
        v = np.array([out[i][k] for i in out]); print(k, 'mean', v.mean().round(2), 'sd', v.std().round(2), 'r(arousal)', np.corrcoef(v, ar)[0, 1].round(2))
    e = np.array([out[i]['eq_db'] for i in out])
    print('eq hi arousal', e[ar > .25].mean(0).round(1).tolist()); print('eq lo arousal', e[ar < -.25].mean(0).round(1).tolist())
