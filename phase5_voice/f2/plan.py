"""F2 planner v2 (prereg 8g): the 4b planner on R-a, plus R+spb (= R+song, 8g) and R+shuffled.
  /home/usr/venvs/voice-feat/bin/python -B phase5_voice/f2/plan.py -> phase5_voice/f2/plans.json
Plans hold word indices and numbers only (no audio). Text is the committed test-set text.
"""
import json, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l2'))
sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l3'))
from phase1_recommendation.paths import repo_path  # noqa: E402

L2 = ROOT / 'phase5_voice' / 'l2'
L3 = ROOT / 'phase5_voice' / 'l3'
NONFINAL_MS, END_MS = 150.0, 400.0           # 4b / 8d, aligner units
PACE_CLAMP = (0.85, 1.15)                     # 4b
SHUFFLE_SEED = 20261222                       # 8c


def sentences():
    return json.loads((HERE / 'test_sentences.json').read_text())


def pause_for(info, end):
    """Pause after a phrase ending at word end-1 (4b): 400 ms after . ! ?, else 150 ms."""
    return END_MS if info[end - 1]['punct'] == 3 else NONFINAL_MS


def phrases_from(cuts, n, rates, info):
    bounds = [0] + list(cuts) + [n]
    out = []
    for j in range(len(bounds) - 1):
        a, b = bounds[j], bounds[j + 1]
        out.append({'start': a, 'end': b, 'rate': float(rates[j]),
                    'pause_target_ms': 0.0 if j == len(bounds) - 2 else pause_for(info, b)})
    return out


def main():
    import spacy
    from textfeat import word_info, decode
    from pacing_model import line_vec
    from emphasis_model import word_vecs, last_content
    nlp = spacy.load('en_core_web_sm')
    bm = pickle.loads(repo_path('voice_data', 'l2', 'libritts_break_model.pkl').read_bytes())
    pace = pickle.loads(repo_path('voice_data', 'l2', 'pacing_model.pkl').read_bytes())['syll_per_beat']
    song_median = json.loads((L2 / 'pacing_model.json').read_text())['targets']['syll_per_beat']['target_median']
    ears = json.loads((L2 / 'ears_layer.json').read_text())
    emph = json.loads((L3 / 'emphasis_model.json').read_text())
    if not emph['use_model_for_set_U']:
        raise RuntimeError('8g registers the 4c model for set U; emphasis_model.json says otherwise')
    em_model = pickle.loads(repo_path('voice_data', 'l3', 'emphasis_model.pkl').read_bytes())

    def emo(k, v, a):
        o = ears['ols'][k]
        d = o['intercept']['coef'] + o['valence']['coef'] * v + o['arousal']['coef'] * a
        lo, hi = ears['clamp_5_95'][k]
        return float(np.clip(d, lo, hi))

    rng = np.random.default_rng(SHUFFLE_SEED)
    plans = {'song': {}, 'spb': {}, 'shuffled': {}}
    for s in sentences():
        words = s['text'].split(' '); n = len(words)
        info = word_info(words, nlp)
        dec = decode(info, lambda v: bm['model'].predict_proba(np.array([v]))[0, 1], bm['threshold'])
        cuts = [k + 1 for k in range(n - 1) if dec[k][1]]
        bounds = [0] + cuts + [n]
        emo_rate = float(np.exp(emo('rate', s['valence'], s['arousal'])))
        f0 = emo('f0_med', s['valence'], s['arousal']); gain = emo('energy', s['valence'], s['arousal'])
        spbs, songf = [], []
        for j in range(len(bounds) - 1):
            a, b = bounds[j], bounds[j + 1]
            spb = float(pace.predict(np.array([line_vec(info[a:b], words[a:b], j, len(bounds) - 1)]))[0])
            spbs.append(spb); songf.append(float(np.clip(spb / song_median, *PACE_CLAMP)))
        rates = [emo_rate * f for f in songf]
        if s['set'] == 'M':
            focus, fsrc = s['focus_index'], 'given'
        else:
            Xw, inf = word_vecs(words, nlp)
            focus, fsrc = int(np.argmax(em_model.predict(Xw))), 'emphasis_model_4c'
        common = {'text': s['text'], 'f0_shift_st': f0, 'gain_db': gain, 'emotion_rate': emo_rate}
        song = {**common, 'phrases': phrases_from(cuts, n, rates, info), 'focus': focus, 'focus_source': fsrc,
                'pred_syll_per_beat': spbs, 'song_factor': songf}
        plans['song'][s['id']] = song
        plans['spb'][s['id']] = json.loads(json.dumps(song))   # 8g: identical plan by 8c's definition
        # R+shuffled (8c, 8g): focus, then breaks, then phrase rates, in this order
        content = [i for i, w in enumerate(info) if w['content'] and i != focus]
        pool = content if content else [i for i in range(n) if i != focus]
        sf_focus = int(rng.choice(pool))
        k = len(cuts)
        sh_cuts = sorted(int(x) + 1 for x in rng.choice(n - 1, k, replace=False)) if k >= 1 else []
        sh_rates = [float(x) for x in rng.permutation(rates)] if len(rates) >= 2 else list(rates)
        plans['shuffled'][s['id']] = {**common, 'phrases': phrases_from(sh_cuts, n, sh_rates, info),
                                      'focus': sf_focus, 'focus_source': 'shuffled', 'content_pool': pool}
    out = {'prereg': 'phase5_voice/prereg.md 8c, 8f, 8g', 'song_median_spb': song_median,
           'shuffle_seed': SHUFFLE_SEED, 'plans': plans}
    (HERE / 'plans.json').write_text(json.dumps(out, indent=1))
    ph = [len(p['phrases']) for p in plans['song'].values()]
    sf = [f for p in plans['song'].values() for f in p['song_factor']]
    print('sentences', len(ph), 'phrases per sentence', np.bincount(ph).tolist(),
          'song factor min/median/max', min(sf), float(np.median(sf)), max(sf),
          'at clamp', sum(x in PACE_CLAMP for x in sf))


if __name__ == '__main__':
    main()
