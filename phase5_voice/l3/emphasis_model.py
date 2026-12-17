"""Prereg 4c: text-only word emphasis model on the LibriTTS emphasis annotations.
  /home/usr/venvs/voice-feat/bin/python -B phase5_voice/l3/emphasis_model.py
Writes <voice_data>/l3/emphasis_model.pkl and phase5_voice/l3/emphasis_model.json (no text)."""
import json, pickle, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l2'))
from phase1_recommendation.paths import repo_path  # noqa: E402
import spacy  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from textfeat import word_info, tok, POS, CONTENT  # noqa: E402

HERE = Path(__file__).resolve().parent
PARAMS = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, random_state=20261218)
NEG = {'not', "n't", 'no', 'never', 'nothing', 'nobody', 'none', 'neither', 'nor', 'nowhere', 'without'}
DEPS = ['nsubj', 'dobj', 'pobj', 'ROOT', 'amod', 'advmod', 'neg', 'compound', 'attr', 'acomp', 'xcomp', 'conj']


def last_content(info):
    idx = [i for i, w in enumerate(info) if w['content']]
    return idx[-1] if idx else len(info) - 1


def word_vecs(words, nlp):
    """words: surface words (punctuation is stripped for the features)."""
    clean = [tok(w) or w for w in words]
    info = word_info(clean, nlp); n = len(info); lc = last_content(info)
    X = []
    for i, w in enumerate(info):
        v = [w['pos'] == p for p in POS] + [w['dep'] == d for d in DEPS]
        for j in (i - 1, i + 1):
            v += [(0 <= j < n) and info[j]['pos'] == p for p in POS]
        v += [w['content'], w['n_syl'], w['stress1'], w['len'], clean[i].lower() in NEG,
              i / max(1, n - 1), i == lc, i == 0, i == n - 1]
        X.append([float(x) for x in v])
    return np.array(X), info


def main():
    nlp = spacy.load('en_core_web_sm')
    d = json.loads(repo_path('voice_data', 'corpora/emphases/libritts-emphasis-annotations.json').read_text())
    recs = defaultdict(list)
    for v in d.values():
        for a in v['annotations']:
            recs[a['stem']].append(a)
    utts = []
    for stem in sorted(recs):
        rs = recs[stem]; words = [w[0] for w in rs[0]['words']]
        assert all([w[0] for w in r['words']] == words for r in rs)
        y = np.mean([r['score'] for r in rs], axis=0)
        X, info = word_vecs(words, nlp)
        utts.append({'stem': stem, 'spk': stem.split('_')[0], 'X': X, 'y': y, 'lc': last_content(info)})
    X = np.vstack([u['X'] for u in utts]); y = np.concatenate([u['y'] for u in utts])
    g = np.concatenate([[u['spk']] * len(u['y']) for u in utts])
    uid = np.concatenate([[k] * len(u['y']) for k, u in enumerate(utts)])
    oof = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        oof[te] = HistGradientBoostingRegressor(**PARAMS).fit(X[tr], y[tr]).predict(X[te])
    hit_m = hit_r = 0; chance = []
    for k, u in enumerate(utts):
        p = oof[uid == k]; top = set(np.where(u['y'] == u['y'].max())[0])
        hit_m += int(np.argmax(p)) in top; hit_r += u['lc'] in top; chance.append(len(top) / len(u['y']))
    final = HistGradientBoostingRegressor(**PARAMS).fit(X, y)
    out = repo_path('voice_data', 'l3'); out.mkdir(parents=True, exist_ok=True)
    (out / 'emphasis_model.pkl').write_bytes(pickle.dumps(final))
    n = len(utts)
    res = {'prereg': 'phase5_voice/prereg.md 4c', 'utterances': n, 'speakers': len(set(g)), 'words': int(len(y)),
           'params': PARAMS, 'oof_top1': hit_m / n, 'last_content_word_top1': hit_r / n,
           'chance_top1': float(np.mean(chance)), 'oof_r2': float(1 - ((y - oof) ** 2).sum() / ((y - y.mean()) ** 2).sum()),
           'use_model_for_set_U': bool(hit_m >= hit_r)}
    (HERE / 'emphasis_model.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
