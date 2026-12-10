"""Prereg 5f: LibriTTS-trained phrase-break model (Gate 2 fallback). Junctures of 5,000 train-clean-100
utterances (gate2_libritts.py align_train); target = pause (1b silence >= 150 ms). Same features and
HGB params as break_model.py; speaker-grouped 5-fold; threshold = max OOF F1.
  /home/usr/venvs/voice-feat/bin/python -B phase5_voice/l2/libritts_break_model.py"""
import json, pickle, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase1_recommendation.paths import repo_path  # noqa: E402
import spacy  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from sklearn.metrics import f1_score, roc_auc_score  # noqa: E402
from textfeat import word_info, juncture_vec  # noqa: E402
from break_model import PARAMS  # noqa: E402
from gate2_libritts import MIN_PAUSE_MS  # noqa: E402

HERE = Path(__file__).resolve().parent


def main():
    nlp = spacy.load('en_core_web_sm')
    out_dir = repo_path('voice_data', 'l2')
    d = json.loads((out_dir / 'libritts_train_align.json').read_text())
    X, y, g = [], [], []
    for u in d['utts']:
        info = word_info(u['words'], nlp); since = 0
        for i in range(len(u['words']) - 1):
            since += info[i]['n_syl']; br = u['pause_ms'][i] >= MIN_PAUSE_MS
            X.append(juncture_vec(info, i, since)); y.append(int(br)); g.append(u['spk'])
            if br:
                since = 0
    X = np.array(X); y = np.array(y); g = np.array(g)
    oof = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        oof[te] = HistGradientBoostingClassifier(**PARAMS).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    grid = np.round(np.arange(0.05, 0.96, 0.01), 2)
    f1s = [f1_score(y, oof >= t) for t in grid]; thr = float(grid[int(np.argmax(f1s))])
    punct = X[:, 1] + X[:, 2] + X[:, 3] > 0
    final = HistGradientBoostingClassifier(**PARAMS).fit(X, y)
    (out_dir / 'libritts_break_model.pkl').write_bytes(pickle.dumps({'model': final, 'threshold': thr}))
    res = {'prereg': 'phase5_voice/prereg.md 5f', 'split': d['split'], 'utterances_eligible': d['eligible'],
           'utterances': len(d['utts']), 'speakers': int(len(set(g))), 'junctures': int(len(y)), 'pauses': int(y.sum()),
           'params': PARAMS, 'threshold_max_f1_oof': thr, 'oof_f1_at_threshold': float(max(f1s)),
           'oof_auroc': float(roc_auc_score(y, oof)), 'train_punctuation_only_f1': float(f1_score(y, punct)),
           'note': 'threshold fixed here, before test-clean is scored with this model'}
    (HERE / 'libritts_break_model.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
