"""F3 product stages. Each runs in its own venv and adds fields to a job file:
  {"dir": <audio dir>, "items": [{"id", "text", "valence", "arousal", "focus"?, "style"?, "seed"?}]}
  stage.py phrases (voice-feat) | qwen (voice-qwen) | delta (voice-eval) | render (voice-kokoro)  <job.json>
synth.py runs them in order. Every failure raises; nothing is substituted."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE)]


NEUTRAL = {'log_rate': 0.0, 'f0_st': 0.0, 'log_range': 0.0, 'level_db': 0.0, 'eq_db': [0.0] * 19}


def style_for(v, a):
    """Nearest cell of style_table.json; None in the neutral cell (then no emotion is transferred)."""
    t = json.loads((HERE / 'style_table.json').read_text())
    near = lambda g, x: min(range(len(g)), key=lambda k: (abs(g[k] - x), abs(g[k])))
    return t['style'][near(t['arousal'], a)][near(t['valence'], v)]


def qwen(J):
    from phase5_voice.phase0.gate0 import set_cache_env
    set_cache_env()
    import torch, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    todo = [it for it in J['items'] if it['style']]
    if not todo:
        return
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', device_map='cuda:0', dtype=torch.bfloat16)
    for it in todo:
        for k, ins, sd in (('prompted', it['style'], 0), ('plain', None, 1000)):
            torch.manual_seed(it['seed'] + sd)
            w, sr = m.generate_custom_voice(text=it['text'], speaker='ryan', language='English', instruct=ins)
            sf.write(str(Path(J['dir']) / f"{it['id']}.qwen_{k}.wav"), w[0], sr)


def phrases(J):
    import json as js, pickle
    import numpy as np, spacy
    sys.path[:0] = [str(ROOT / 'phase5_voice/l2'), str(ROOT / 'phase5_voice/l3')]
    from phase1_recommendation.paths import repo_path
    from textfeat import word_info, decode
    from emphasis_model import last_content, word_vecs
    nlp = spacy.load('en_core_web_sm'); cfg = settings()
    bm = pickle.loads(repo_path('voice_data', 'l2', 'libritts_break_model.pkl').read_bytes())
    for it in J['items']:
        w = it['text'].split(' '); info = word_info(w, nlp); n = len(w)
        if it.get('style'):
            it.setdefault('style_source', 'given')
        else:
            it['style'], it['style_source'] = style_for(it['valence'], it['arousal']), 'style_table'
        if it.get('focus') is None:
            if cfg['focus_planner'] == 'last_content':
                it['focus'] = int(last_content(info))
            elif cfg['focus_planner'] == '4c':
                it['focus'] = int(np.argmax(pickle.loads(repo_path('voice_data', 'l3', 'emphasis_model.pkl').read_bytes()).predict(word_vecs(w, nlp)[0])))
            else:
                raise ValueError('no focus and no text-feature planner configured')
            it['focus_source'] = cfg['focus_planner']
        it.setdefault('focus_source', 'given')
        d = decode(info, lambda v: bm['model'].predict_proba(np.array([v]))[0, 1], bm['threshold'])
        b = [0] + [k + 1 for k in range(n - 1) if d[k][1]] + [n]
        it['phrases'] = [{'start': a, 'end': e, 'pause_target_ms': 0.0 if e == n else 400.0 if info[e - 1]['punct'] == 3 else 150.0} for a, e in zip(b, b[1:])]


def align_all(items, path_of):
    import torch, torchaudio, soundfile as sf
    sys.path.insert(0, str(ROOT / 'phase5_voice/l2'))
    from phase5_voice.phase0.gate0 import _fa
    from textfeat import tok
    fa = _fa()
    for it in items:
        x, sr = sf.read(path_of(it), dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
        x16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000)
        with torch.inference_mode():
            em, _ = fa['model'](x16.to('cuda'))
            sp = fa['aligner'](em[0], fa['tok']([tok(w).replace("'", '') or 'a' for w in it['text'].split(' ')]))
        q = x16.shape[1] / em.shape[1] / 16000
        yield it, x, sr, (sp[0][0].start * q, sp[-1][-1].end * q)


def delta(J):
    from phase5_voice.phase0.gate0 import set_cache_env
    set_cache_env()
    import transfer as T
    todo = [it for it in J['items'] if it['style']]
    d = {k: {it['id']: T.describe(x, sr, s) for it, x, sr, s in align_all(todo, lambda it: str(Path(J['dir']) / f"{it['id']}.qwen_{k}.wav"))}
         for k in ('prompted', 'plain')}
    for it in J['items']:
        it['delta'] = T.delta(d['prompted'][it['id']], d['plain'][it['id']]) if it['style'] else NEUTRAL


def render(J):
    import product as P
    import torch, soundfile as sf
    S, cal, E = P.C.settings('ra'), P.C.load_calib('ra'), settings()['emotion_scales']
    for it in J['items']:
        torch.manual_seed(it['seed'])
        x, info = P.render(it, it['delta'], E, S, cal)
        it['wav'] = str(Path(J['dir']) / f"{it['id']}.wav"); it['render'] = info; sf.write(it['wav'], x, P.SR)


def settings():
    return json.loads((HERE / 'settings.json').read_text())


if __name__ == '__main__':
    p = Path(sys.argv[2]); J = json.loads(p.read_text())
    {'qwen': qwen, 'phrases': phrases, 'delta': delta, 'render': render}[sys.argv[1]](J)
    t = p.with_suffix('.tmp'); t.write_text(json.dumps(J, indent=1)); t.rename(p)
