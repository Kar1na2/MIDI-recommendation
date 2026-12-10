"""L3 planner for D and D0 (prereg 4b). voice-feat venv, repo root:
  /home/usr/venvs/voice-feat/bin/python -B phase5_voice/l3/plan_d.py -> phase5_voice/l3/plans.json"""
import json, pickle, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l2'))
from phase1_recommendation.paths import repo_path  # noqa: E402
import spacy  # noqa: E402
from textfeat import word_info, decode  # noqa: E402
from pacing_model import line_vec  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from emphasis_model import word_vecs, last_content  # noqa: E402

HERE = Path(__file__).resolve().parent
L2 = ROOT / 'phase5_voice' / 'l2'
SONG_MEDIAN_SPB = json.loads((L2 / 'pacing_model.json').read_text())['targets']['syll_per_beat']['target_median']
PACE_CLAMP = (0.85, 1.15)
NONFINAL_MS, END_MS = 150.0, 400.0


def main():
    nlp = spacy.load('en_core_web_sm')
    bm = pickle.loads(repo_path('voice_data', 'l2', 'libritts_break_model.pkl').read_bytes())
    pace = pickle.loads(repo_path('voice_data', 'l2', 'pacing_model.pkl').read_bytes())['syll_per_beat']
    ears = json.loads((L2 / 'ears_layer.json').read_text())
    def emo(k, v, a):
        o = ears['ols'][k]
        d = o['intercept']['coef'] + o['valence']['coef'] * v + o['arousal']['coef'] * a
        lo, hi = ears['clamp_5_95'][k]
        return float(np.clip(d, lo, hi))
    emph = json.loads((HERE / 'emphasis_model.json').read_text())
    em_model = pickle.loads(repo_path('voice_data', 'l3', 'emphasis_model.pkl').read_bytes())
    plans = {'D': {}, 'D0': {}}
    for s in json.loads((HERE / 'test_sentences.json').read_text()):
        words = s['text'].split(); info = word_info(words, nlp)
        dec = decode(info, lambda v: bm['model'].predict_proba(np.array([v]))[0, 1], bm['threshold'])
        cuts = [k + 1 for k in range(len(words) - 1) if dec[k][1]]
        bounds = [0] + cuts + [len(words)]
        n = len(bounds) - 1
        rate = float(np.exp(emo('rate', s['valence'], s['arousal'])))
        f0 = emo('f0_med', s['valence'], s['arousal']); gain = emo('energy', s['valence'], s['arousal'])
        if s['set'] == 'M':
            focus = {'index': s['focus_index'], 'st': 2.0, 'db': 3.0, 'source': 'given'}
        else:   # prereg 4c: model top word if it beat the last-content-word rule out of fold
            Xw, inf = word_vecs(words, nlp)
            k = int(np.argmax(em_model.predict(Xw))) if emph['use_model_for_set_U'] else last_content(inf)
            focus = {'index': k, 'st': 2.0, 'db': 3.0, 'source': 'emphasis_model' if emph['use_model_for_set_U'] else 'last_content_word'}
        for name in ('D', 'D0'):
            chunks = []
            for j in range(n):
                a, b = bounds[j], bounds[j + 1]
                spb = float(pace.predict(np.array([line_vec(info[a:b], words[a:b], j, n)]))[0])
                song = float(np.clip(spb / SONG_MEDIAN_SPB, *PACE_CLAMP)) if name == 'D' else 1.0
                pause = 0.0 if j == n - 1 else (END_MS if info[b - 1]['punct'] == 3 else NONFINAL_MS)
                chunks.append({'start': a, 'end': b, 'speed': rate * song, 'song_factor': song,
                               'pred_syll_per_beat': spb, 'pause_ms': pause})
            plans[name][s['id']] = {'text': s['text'], 'chunks': chunks, 'f0_shift_st': f0, 'gain_db': gain,
                                    'emotion_rate': rate, 'focus': focus}
    (HERE / 'plans.json').write_text(json.dumps(plans, indent=1))
    sf = [c['song_factor'] for p in plans['D'].values() for c in p['chunks']]
    print('phrases', len(sf), 'song factor min/median/max', min(sf), float(np.median(sf)), max(sf),
          'at clamp', sum(x in PACE_CLAMP for x in sf))


if __name__ == '__main__':
    main()
