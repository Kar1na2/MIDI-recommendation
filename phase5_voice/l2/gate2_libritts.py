"""Prereg 5e Gate 2 (break level) on LibriTTS test-clean: song-trained break model vs punctuation
alone, F1 of the pause class over all word junctures; speaker-cluster bootstrap CI of the difference.

Two stages (torch and spaCy live in different venvs), from the repo root:
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l2/gate2_libritts.py align
  /home/usr/venvs/voice-feat/bin/python -B phase5_voice/l2/gate2_libritts.py score
align: draws the 500 utterances, MMS_FA-aligns them, marks pauses (1b silence >= 150 ms) ->
       <voice_data>/l2/gate2_align.json (local; holds words).
score: song break model (threshold fixed in break_model.json) vs punctuation -> gate2.json (no text).
"""
import json, sys, tarfile
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase1_recommendation.paths import repo_path  # noqa: E402

HERE = Path(__file__).resolve().parent
CORP = repo_path('voice_data', 'corpora/libritts')
OUT = repo_path('voice_data', 'l2')
MIN_PAUSE_MS, DROP_DB, WIN, HOP = 150, 20.0, 0.020, 0.010
SEED_DRAW, SEED_BOOT, N_UTT, N_BOOT = 20261212, 20261213, 500, 2000


def utterances(split, min_words=8):
    """Reads the archive as a stream (no extraction to the slow NTFS mount); sorted by utterance id."""
    from textfeat import tok
    items = []
    with tarfile.open(CORP / f'{split}.tar.gz', 'r|gz') as t:
        for m in t:
            if not m.isfile() or not m.name.endswith('.normalized.txt'):
                continue
            uid = m.name.rsplit('/', 1)[1][:-len('.normalized.txt')]
            words = []
            for r in t.extractfile(m).read().decode('utf8').strip().split():
                if tok(r):
                    words.append(r)
                elif words:      # punctuation-only token (e.g. a dash) attaches to the previous word
                    words[-1] += r
            if len(words) >= min_words:
                items.append({'uid': uid, 'spk': uid.split('_')[0], 'wav': m.name[:-len('.normalized.txt')] + '.wav',
                              'words': words})
    return sorted(items, key=lambda d: d['uid'])


def read_wavs(split, names):
    """Second streaming pass: bytes of the selected wav members only."""
    out = {}
    with tarfile.open(CORP / f'{split}.tar.gz', 'r|gz') as t:
        for m in t:
            if m.isfile() and m.name in names:
                out[m.name] = t.extractfile(m).read()
    return out


def silence_pauses(spans, x, sr):
    """1b silence rule: per juncture, longest silent run between word midpoints >= 150 ms."""
    w, h = int(round(WIN * sr)), int(round(HOP * sr))
    n = 1 + max(0, (len(x) - w) // h)
    fr = np.lib.stride_tricks.sliding_window_view(x, w)[::h][:n]
    db = 20 * np.log10(np.sqrt((fr.astype(np.float64) ** 2).mean(1)) + 1e-12)
    c = (np.arange(n) * h + w / 2) / sr
    inw = np.zeros(n, bool)
    for s, e in spans:
        inw |= (c >= s) & (c <= e)
    sil = db <= np.median(db[inw]) - DROP_DB
    out = []
    for k in range(len(spans) - 1):
        lo = sum(spans[k]) / 2; hi = sum(spans[k + 1]) / 2
        best = run = 0
        for j in np.where((c >= lo) & (c <= hi))[0]:
            run = run + 1 if sil[j] else 0; best = max(best, run)
        out.append(best * HOP * 1000)
    return out


def align_stage(split='test-clean', n=N_UTT, seed=SEED_DRAW, out_name='gate2_align.json'):
    import torch, torchaudio, soundfile as sf
    from textfeat import tok
    items = utterances(split)
    rng = np.random.default_rng(seed)
    pick = sorted(int(i) for i in rng.choice(len(items), size=n, replace=False)) if n else range(len(items))
    bundle = torchaudio.pipelines.MMS_FA; dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = bundle.get_model(with_star=False).to(dev).eval(); tk = bundle.get_tokenizer(); aligner = bundle.get_aligner()
    import io
    wavs = read_wavs(split, {items[i]['wav'] for i in pick})
    res = []
    for i in pick:
        it = items[i]
        x, sr = sf.read(io.BytesIO(wavs[it['wav']]), dtype='float32')
        x = x if x.ndim == 1 else x.mean(1)
        w16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, bundle.sample_rate)
        with torch.inference_mode():
            em, _ = model(w16.to(dev))
            spans = aligner(em[0], tk([tok(w).replace("'", '') or 'a' for w in it['words']]))
        ratio = w16.shape[1] / em.shape[1] / bundle.sample_rate
        al = [(sp[0].start * ratio, sp[-1].end * ratio) for sp in spans]
        res.append({**{k: it[k] for k in ('uid', 'spk', 'words')}, 'spans': al, 'pause_ms': silence_pauses(al, x, sr)})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / out_name).write_text(json.dumps({'split': split, 'eligible': len(items), 'utts': res}))
    print(split, 'eligible', len(items), 'aligned', len(res))


def f1(rows, key):
    tp = sum(r['pause'] and r[key] for r in rows); fp = sum((not r['pause']) and r[key] for r in rows)
    fn = sum(r['pause'] and not r[key] for r in rows)
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def score_stage(pkl='break_model.pkl', ref='break_model.json', ref_key='threshold_max_f1_oof', out='gate2.json', label='phase5_voice/prereg.md 5e Gate 2'):
    import pickle, spacy
    from textfeat import word_info, decode
    nlp = spacy.load('en_core_web_sm')
    d = json.loads((OUT / 'gate2_align.json').read_text())
    bm = pickle.loads((OUT / pkl).read_bytes()); clf, thr = bm['model'], bm['threshold']
    assert abs(thr - json.loads((HERE / ref).read_text())[ref_key]) < 1e-12
    rows = []
    for u in d['utts']:
        info = word_info(u['words'], nlp)
        dec = decode(info, lambda v: clf.predict_proba(np.array([v]))[0, 1], thr)
        for k in range(len(u['words']) - 1):
            rows.append({'spk': u['spk'], 'pause': u['pause_ms'][k] >= MIN_PAUSE_MS,
                         'song': bool(dec[k][1]), 'punct': info[k]['punct'] > 0})
    by = defaultdict(list)
    for r in rows:
        by[r['spk']].append(r)
    spks = sorted(by); b = np.random.default_rng(SEED_BOOT); D, A, C = [], [], []
    for _ in range(N_BOOT):
        rs = [r for s in b.choice(spks, size=len(spks), replace=True) for r in by[s]]
        a, c = f1(rs, 'song'), f1(rs, 'punct'); D.append(a - c); A.append(a); C.append(c)
    ci = lambda x: [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
    def prf(key):
        tp = sum(r['pause'] and r[key] for r in rows); p = sum(r[key] for r in rows); t = sum(r['pause'] for r in rows)
        return {'precision': tp / p if p else None, 'recall': tp / t if t else None, 'predicted': p}
    fs, fp = f1(rows, 'song'), f1(rows, 'punct')
    res = {'prereg': label, 'split': d['split'], 'utterances_eligible': d['eligible'],
           'utterances': len(d['utts']), 'speakers': len(spks), 'junctures': len(rows),
           'pauses': sum(r['pause'] for r in rows), 'threshold': thr,
           'song': {'f1': fs, 'f1_ci95': ci(A), **prf('song')}, 'punct': {'f1': fp, 'f1_ci95': ci(C), **prf('punct')},
           'diff': fs - fp, 'diff_ci95': ci(D), 'margin': 0.10,
           'pass': bool(fs - fp >= 0.10 and ci(D)[0] > 0)}
    (HERE / out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    {'align': align_stage, 'score': score_stage,
     # 5f: train-clean-100 sample for the LibriTTS break model, and its test-clean score (reported, not gating)
     'align_train': lambda: align_stage('train-clean-100', 5000, 20261215, 'libritts_train_align.json'),
     'score_libritts': lambda: score_stage('libritts_break_model.pkl', 'libritts_break_model.json', 'threshold_max_f1_oof',
                                           'gate2_libritts_model.json', 'phase5_voice/prereg.md 5f (reported, not gating)'),
     }[sys.argv[1]]()
