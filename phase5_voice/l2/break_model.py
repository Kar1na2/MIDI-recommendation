"""Prereg 5e (1): song-trained phrase-break model. Consecutive lyric lines of a section are joined;
target at each word juncture = artist's line break. Text-only features (textfeat.py). Grouped 5-fold by
artist; threshold = max F1 on out-of-fold probabilities (teacher-forced syllables-since-break).
Writes <voice_data>/l2/break_model.pkl (ignored) and phase5_voice/l2/break_model.json."""
import csv, json, pickle, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase1_recommendation.paths import repo_path  # noqa: E402
import spacy  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from sklearn.metrics import f1_score, roc_auc_score  # noqa: E402
from textfeat import word_info, juncture_vec, decode  # noqa: E402

HERE = Path(__file__).resolve().parent
PARAMS = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, random_state=20261212)


def main():
    nlp = spacy.load('en_core_web_sm')
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    X, y, g, streams = [], [], [], []
    for f in sorted(repo_path('voice_data', 'l1/align').glob('*.json')):
        al = json.loads(f.read_text()); tid = al['track_id']; art = inv[tid]['artist']
        bysec = defaultdict(lambda: defaultdict(list))
        for w in al['words']:
            bysec[w['section_id']][w['line']].append(w)
        for sid, lines in bysec.items():
            raw, brk = [], []
            for ln in sorted(lines):
                ws = sorted(lines[ln], key=lambda w: w['word'])
                for k, w in enumerate(ws):
                    raw.append(w['raw']); brk.append(k == len(ws) - 1)
            if len(raw) < 2:
                continue
            info = word_info(raw, nlp)
            since = 0; ys = []
            for i in range(len(raw) - 1):
                since += info[i]['n_syl']
                X.append(juncture_vec(info, i, since)); y.append(int(brk[i])); g.append(art); ys.append(int(brk[i]))
                if brk[i]:
                    since = 0
            streams.append((art, info, ys))
    X = np.array(X); y = np.array(y); g = np.array(g)
    oof = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        m = HistGradientBoostingClassifier(**PARAMS).fit(X[tr], y[tr]); oof[te] = m.predict_proba(X[te])[:, 1]
    grid = np.round(np.arange(0.05, 0.96, 0.01), 2)
    f1s = [f1_score(y, oof >= t) for t in grid]
    thr = float(grid[int(np.argmax(f1s))])
    # punctuation-only reference on songs (break iff punctuation class > 0)
    punct = X[:, 1] + X[:, 2] + X[:, 3] > 0
    final = HistGradientBoostingClassifier(**PARAMS).fit(X, y)
    out_dir = repo_path('voice_data', 'l2'); out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'break_model.pkl').write_bytes(pickle.dumps({'model': final, 'threshold': thr}))
    res = {'prereg': 'phase5_voice/prereg.md 5e (1)', 'junctures': int(len(y)), 'breaks': int(y.sum()),
           'artists': int(len(set(g))), 'params': PARAMS, 'threshold_max_f1_oof': thr,
           'oof_f1_at_threshold': float(max(f1s)), 'oof_auroc': float(roc_auc_score(y, oof)),
           'songs_punctuation_only_f1': float(f1_score(y, punct)),
           'note': 'threshold fixed here, before any LibriTTS data is scored'}
    (HERE / 'break_model.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
