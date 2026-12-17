"""Prereg 5e (2): per-line pacing model from text-only line features; each target trained only on lines
where it is present (n_syll = 0 -> syllables/beat missing). Grouped 5-fold by artist; OOF R2 vs the
training-fold mean. Writes <voice_data>/l2/pacing_model.pkl and phase5_voice/l2/pacing_model.json."""
import csv, json, pickle, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase1_recommendation.paths import repo_path  # noqa: E402
import spacy  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from sklearn.metrics import r2_score  # noqa: E402
from textfeat import word_info, POS  # noqa: E402

HERE = Path(__file__).resolve().parent
TARGETS = ('syll_per_beat', 'final_lengthening', 'pause_after_b')
PARAMS = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, random_state=20261212)
NEG = {'not', "n't", 'no', 'never', 'nothing', 'nobody', 'none', 'neither', 'nor', 'nowhere', 'without'}


def line_vec(info, raws, idx_in_sec, n_lines):
    n = len(info); syl = sum(i['n_syl'] for i in info)
    v = [n, syl, syl / n if n else 0, sum(i['content'] for i in info) / n if n else 0,
         info[-1]['punct'] if info else 0, info[-1]['n_syl'] if info else 0, info[-1]['stress1'] if info else 0,
         sum(1 for r in raws if r.lower().strip(".,!?;:'\"") in NEG), idx_in_sec, n_lines,
         float(idx_in_sec == n_lines - 1)]
    v += [sum(i['pos'] == p for i in info) / n if n else 0 for p in POS]
    return [float(x) for x in v]


def main():
    nlp = spacy.load('en_core_web_sm')
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    rows = []
    for f in sorted(repo_path('voice_data', 'l1/align').glob('*.json')):
        al = json.loads(f.read_text()); tid = al['track_id']
        lines = {(l['section_id'], l['line']): l for l in json.loads(repo_path('voice_data', 'l1/lines', f.name).read_text())['lines']}
        bysec = defaultdict(lambda: defaultdict(list))
        for w in al['words']:
            bysec[w['section_id']][w['line']].append(w)
        for sid, ls in bysec.items():
            order = sorted(ls)
            for k, ln in enumerate(order):
                ws = sorted(ls[ln], key=lambda w: w['word']); raws = [w['raw'] for w in ws]
                info = word_info(raws, nlp)
                t = lines.get((sid, ln), {})
                tg = {x: t.get(x) for x in TARGETS}
                if t.get('n_syll', 0) == 0:
                    tg['syll_per_beat'] = None
                rows.append({'artist': inv[tid]['artist'], 'x': line_vec(info, raws, k, len(order)), **tg})
    res = {'prereg': 'phase5_voice/prereg.md 5e (2)', 'lines': len(rows), 'params': PARAMS, 'targets': {}}
    models = {}
    for tgt in TARGETS:
        R = [r for r in rows if r[tgt] is not None]
        X = np.array([r['x'] for r in R]); y = np.array([r[tgt] for r in R]); g = np.array([r['artist'] for r in R])
        oof = np.zeros(len(y)); base = np.zeros(len(y))
        for tr, te in GroupKFold(n_splits=5).split(X, y, g):
            oof[te] = HistGradientBoostingRegressor(**PARAMS).fit(X[tr], y[tr]).predict(X[te]); base[te] = y[tr].mean()
        models[tgt] = HistGradientBoostingRegressor(**PARAMS).fit(X, y)
        res['targets'][tgt] = {'n': int(len(y)), 'artists': int(len(set(g))), 'oof_r2': float(r2_score(y, oof)),
                               'mean_baseline_r2': float(r2_score(y, base)),
                               'target_median': float(np.median(y))}
    out_dir = repo_path('voice_data', 'l2'); out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'pacing_model.pkl').write_bytes(pickle.dumps(models))
    (HERE / 'pacing_model.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
