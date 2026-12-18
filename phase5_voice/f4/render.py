"""F4 renders (prereg 8h).  render.py D   (any Python: runs the frozen product on the 60 sentences with B's style prompts)
  voice-feat: render.py planC  |  voice-kokoro: render.py AC
D, B and B-unmarked come from one run: B / B-unmarked ARE the prompted / plain Qwen3 renders the product measures (seed
20261300 + i, plain +1000), so D's emotion source is exactly B's audio. A and C use torch seed 20261300 + i like D."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / 'phase5_voice/f3')]
from phase1_recommendation.paths import repo_path  # noqa: E402
S = json.loads((HERE / 'test_sentences.json').read_text()); SEED0 = 20261300
OUT = repo_path('voice_audio', 'f4')


def D():
    import synth
    pr = {p['id']: p['instruct'] for p in json.loads((HERE / 'b_style_prompts.json').read_text())}
    if set(pr) != {s['id'] for s in S}:
        raise RuntimeError('style prompts do not cover the test set exactly')
    items = [{'id': s['id'], 'text': s['text'], 'valence': s['valence'], 'arousal': s['arousal'], 'style': pr[s['id']],
              'seed': SEED0 + i, **({'focus': s['focus_index']} if s['set'] == 'M' else {})} for i, s in enumerate(S)]
    r = synth.run(items, OUT / 'D')
    (HERE / 'plans_D.json').write_text(json.dumps([{k: v for k, v in it.items() if k not in ('wav', 'style')} for it in r], indent=1))


def planC():
    import spacy
    sys.path[:0] = [str(ROOT / 'phase5_voice/l2'), str(ROOT / 'phase5_voice/l3')]
    from textfeat import word_info
    from emphasis_model import last_content
    nlp = spacy.load('en_core_web_sm'); P = []
    for s in S:
        w = s['text'].split(' '); info = word_info(w, nlp); n = len(w)
        b = [0] + [k + 1 for k in range(n - 1) if info[k]['punct'] > 0] + [n]
        P.append({'id': s['id'], 'text': s['text'], 'focus': s['focus_index'] if s['set'] == 'M' else int(last_content(info)),
                  'phrases': [{'start': a, 'end': e, 'pause_target_ms': 0.0 if e == n else 400.0 if info[e - 1]['punct'] == 3 else 150.0} for a, e in zip(b, b[1:])]})
    (HERE / 'plans_C.json').write_text(json.dumps(P, indent=1))


def AC():
    import torch, soundfile as sf
    import product as P
    st, cal = P.C.settings('ra'), P.C.load_calib('ra'); plans = {p['id']: p for p in json.loads((HERE / 'plans_C.json').read_text())}
    zero = dict.fromkeys(('rate', 'f0', 'range', 'level', 'eq'), 0.0); d0 = {'log_rate': 0.0, 'f0_st': 0.0, 'log_range': 0.0, 'level_db': 0.0}
    for k in 'AC':
        (OUT / k).mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(S):
        torch.manual_seed(SEED0 + i); sf.write(OUT / 'A' / f"{s['id']}.wav", P.ra.unmarked(s['text']), P.SR)
        torch.manual_seed(SEED0 + i); sf.write(OUT / 'C' / f"{s['id']}.wav", P.render(plans[s['id']], d0, zero, st, cal)[0], P.SR)


if __name__ == '__main__':
    {'D': D, 'planC': planC, 'AC': AC}[sys.argv[1]]()
