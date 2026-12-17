"""Voice MVP command line (D11 product). From the repo root, any Python 3.10+:
  python -B phase5_voice/f3/synth.py "I never said she took the money." --valence -0.4 --arousal 0.5 [--focus she] [--style "..."]
Output: wav and plan JSON under audio/voice/synth/ (ignored). Arousal and valence default to 0 (neutral): no validated
text-emotion model exists here, so they are not guessed from the text. Stock voices only; non-commercial research use."""
import argparse, json, subprocess, sys, time, uuid
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1]))
from phase1_recommendation.paths import repo_path  # noqa: E402
VENV = '/home/usr/venvs/voice-{}/bin/python'
STAGES = [('text', 'qwen'), ('phrases', 'feat'), ('qwen', 'qwen'), ('delta', 'eval'), ('render', 'kokoro')]


def run(items, out):
    """items: dicts with id, text, valence, arousal, and optionally focus (0-based word index), style, seed."""
    out = Path(out); out.mkdir(parents=True, exist_ok=True); job = out / 'job.json'
    for it in items:
        it['text'] = ' '.join(it['text'].split())
        if not it['text']:
            raise ValueError('empty text')
        for k in ('valence', 'arousal'):
            if not -1 <= it[k] <= 1:
                raise ValueError(f'{k} must be in [-1, 1]')
        if it.get('focus') is not None and not 0 <= it['focus'] < len(it['text'].split(' ')):
            raise ValueError('focus index outside the sentence')
        it.setdefault('seed', 20261233)
    job.write_text(json.dumps({'dir': str(out), 'items': items}))
    for s, v in STAGES:
        t = time.time(); r = subprocess.run([VENV.format(v), '-B', str(HERE / 'stage.py'), s, str(job)], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f'stage {s} failed:\n{r.stderr[-1500:]}')
        print(f'{s}: {time.time() - t:.0f} s', file=sys.stderr)
    return json.loads(job.read_text())['items']


def focus_index(text, word):
    hits = [i for i, w in enumerate(text.split()) if w.strip('.,;:!?"').lower() == word.lower()]
    if len(hits) != 1:
        raise ValueError(f'focus word {word!r} occurs {len(hits)} times; it must occur exactly once (or pass focus_index)')
    return hits[0]


def synthesize(text, valence=0.0, arousal=0.0, focus=None, style=None, focus_index_=None):
    if focus is not None and focus_index_ is not None:
        raise ValueError('give the focus word or its index, not both')
    it = {'id': 'out', 'text': text, 'valence': valence, 'arousal': arousal, 'style': style,
          'focus': focus_index(text, focus) if focus else focus_index_}
    r = run([it], repo_path('voice_audio', 'synth', time.strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:6]))[0]
    w = r['text'].split(' ')
    return {'wav': r['wav'], 'plan': {'emphasized_word': w[r['focus']], 'focus_index': r['focus'], 'focus_source': r['focus_source'],
            'pauses': [{'after_word': w[p['end'] - 1], 'ms': p['pause_target_ms']} for p in r['phrases'][:-1]],
            'style_prompt': r['style'], 'style_source': r['style_source'], 'speech_rate': r['render']['rate'],
            'pitch_shift_st': r['render']['emo_st'], 'qwen3_delta': r['delta']}}


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('text'); a.add_argument('--valence', type=float, default=0.0)
    a.add_argument('--arousal', type=float, default=0.0); a.add_argument('--focus'); a.add_argument('--style'); a = a.parse_args()
    print(json.dumps(synthesize(a.text, a.valence, a.arousal, a.focus, a.style), indent=1))
