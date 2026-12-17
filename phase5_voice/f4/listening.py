"""F4 owner listening page (prereg 8h): 20 blinded, randomised pairs (10 D vs B, 10 D vs A; 5 set U + 5 set M each).
  voice-eval venv: listening.py build -> <voice_audio>/f4/listening/{index.html,*.wav,key.json} (ignored)
                   listening.py score <choices.json> -> phase5_voice/f4/listening_results.json
Each pair is set to equal loudness (RMS of the speech), so level does not give a system away."""
import html, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1]))
from phase1_recommendation.paths import repo_path  # noqa: E402
OUT = repo_path('voice_audio', 'f4', 'listening'); AUD = repo_path('voice_audio', 'f4')


def feeling(v, a):
    m = 'very negative' if v <= -.6 else 'negative' if v < -.2 else 'neutral' if v <= .2 else 'positive' if v < .6 else 'very positive'
    e = 'very calm or low' if a <= -.6 else 'calm' if a < -.2 else 'normal' if a <= .2 else 'energetic' if a < .6 else 'very energetic'
    return f'{m} mood, {e} energy'


def build():
    import soundfile as sf
    S = json.loads((HERE / 'test_sentences.json').read_text()); rng = np.random.default_rng(20261234); pairs = []
    U = [s for s in S if s['set'] == 'U']; M = [s for s in S if s['set'] == 'M']
    u, m = rng.permutation(len(U))[:10], rng.permutation(len(M))[:10]
    for j, other in enumerate(('B', 'A')):
        pairs += [(U[k], other) for k in u[5 * j:5 * j + 5]] + [(M[k], other) for k in m[5 * j:5 * j + 5]]
    OUT.mkdir(parents=True, exist_ok=True); key, cards = [], []
    for n, q in enumerate(rng.permutation(len(pairs)), 1):
        s, other = pairs[q]; order = ['D', other] if rng.random() < .5 else [other, 'D']
        for side, k in zip('12', order):
            p = AUD / 'D' / f"{s['id']}.qwen_prompted.wav" if k == 'B' else AUD / k / f"{s['id']}.wav"
            x, sr = sf.read(str(p)); x = x if x.ndim == 1 else x.mean(1)
            x = x * 0.05 / np.sqrt((x ** 2).mean()); x = x / max(1.0, np.abs(x).max() / 0.98)
            sf.write(str(OUT / f'p{n:02d}_{side}.wav'), x, sr)
        key.append({'pair': n, 'id': s['id'], 'set': s['set'], '1': order[0], '2': order[1]})
        w = s['text'].split(' '); t = ' '.join(f'<b>{html.escape(x)}</b>' if i == s['focus_index'] else html.escape(x) for i, x in enumerate(w))
        cards.append(f'''<section data-p="{n}"><h2>{n} of 20</h2><p class="t">{t}</p><p>Should sound like: {feeling(s['valence'], s['arousal'])}, with the stress on <b>{html.escape(s['focus_word'])}</b>.</p>
<div class="r"><span>Version 1</span><audio controls preload="none" src="p{n:02d}_1.wav"></audio></div><div class="r"><span>Version 2</span><audio controls preload="none" src="p{n:02d}_2.wav"></audio></div>
<div class="c">''' + ''.join(f'<label><input type="radio" name="p{n}" value="{v}"> {l}</label>' for v, l in (('1', 'Version 1'), ('2', 'Version 2'), ('tie', 'No difference'))) + '</div></section>')
    (OUT / 'key.json').write_text(json.dumps(key, indent=1))
    (OUT / 'index.html').write_text('''<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Voice listening test</title>
<style>:root{color-scheme:light dark}body{font:16px/1.5 system-ui,sans-serif;max-width:680px;margin:0 auto;padding:24px 16px 96px}section{border-top:1px solid #8886;padding:16px 0}h1{font-size:24px}h2{font-size:14px;font-weight:600;opacity:.7;margin:0}.t{font-size:20px;margin:8px 0}.r{display:flex;gap:12px;align-items:center;margin:8px 0}.r span{width:80px}audio{flex:1;min-width:0}.c{display:flex;gap:20px;flex-wrap:wrap}label{padding:8px 0}footer{position:fixed;inset:auto 0 0 0;padding:12px 16px;background:Canvas;border-top:1px solid #8886;display:flex;gap:16px;justify-content:center;align-items:center}button{font:inherit;padding:8px 16px}</style>
<h1>Which version says it better?</h1><p>Play both versions, then pick the one that fits the feeling and the stressed word better. The order is random. Your choices are kept in this browser until you save them.</p>
''' + '\n'.join(cards) + '''<footer><span id="n"></span><button id="s">Save choices</button></footer><script>
const K='voice-f4-choices',c=JSON.parse(localStorage.getItem(K)||'{}'),n=document.getElementById('n'),show=()=>n.textContent=Object.keys(c).length+' of 20 answered';
for(const i of document.querySelectorAll('input')){const p=i.name.slice(1);i.checked=c[p]===i.value;i.onchange=()=>{c[p]=i.value;localStorage.setItem(K,JSON.stringify(c));show()}}show();
document.getElementById('s').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(c,null,1)],{type:'application/json'}));a.download='choices.json';a.click()}
</script></html>''')
    print('pairs', len(key))


def score(path):
    from math import comb
    c = json.loads(Path(path).read_text()); key = json.loads((OUT / 'key.json').read_text()); r = {}
    for o in 'BA':
        ks = [k for k in key if o in (k['1'], k['2'])]; a = [k.get(c[str(k['pair'])], 'tie') for k in ks if str(k['pair']) in c]
        d, n = a.count('D'), len(a) - a.count('tie')
        r[f'D_vs_{o}'] = {'answered': len(a), 'D': d, o: a.count(o), 'ties': a.count('tie'),
                          'p_two_sided_vs_half': min(1.0, 2 * sum(comb(n, i) for i in range(max(d, n - d), n + 1)) / 2 ** n) if n else None}
    (HERE / 'listening_results.json').write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))


if __name__ == '__main__':
    build() if sys.argv[1] == 'build' else score(sys.argv[2])
