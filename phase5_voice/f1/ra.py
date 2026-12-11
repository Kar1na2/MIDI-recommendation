"""F1 renderer R-a (prereg 8a, 8d): Kokoro-82M af_heart, in-model controls only (no WORLD).
  /home/usr/venvs/voice-kokoro/bin/python -B phase5_voice/f1/ra.py calib|dev|gate
Audio -> <voice_audio>/f1/ra/<set>/{unmarked,marked}/<id>.wav (ignored);
meta  -> <voice_data>/f1/ra_<set>.json (ignored).
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
from phase1_recommendation.paths import repo_path  # noqa: E402
import common as C  # noqa: E402

R = 'ra'
HOP = 600


def kr():
    from phase5_voice.phase0.backbones import kokoro_render as k
    k.load()
    return k


def word_frames(text):
    k = kr()
    ids, ws, gs, ps = k.tokenize(text)
    _, pred, _, _ = k.synth(ids, len(ps))
    p = pred.numpy()
    return [int(p[a:b].sum()) for a, b in ws]


def chunk(words, rate=1.0, target_frames=None, focus_local=None, st=0.0, n_off=0.0, other_st=0.0, other_n=0.0):
    """One phrase. target_frames: per-word frame totals (else chunk prediction / rate)."""
    import torch
    k = kr()
    text = ' '.join(words)
    ids, ws, gs, ps = k.tokenize(text)
    _, pred, _, _ = k.synth(ids, len(ps))
    p = pred.numpy().astype(float)
    dur = np.maximum(np.round(p / rate), 1).astype(int)
    # edge pad tokens keep the chunk's own prediction: a rate-scaled leading pad adds quiet onset
    # that moves the aligner's word start (dev_log.md iteration 5)
    dur[0], dur[-1] = max(1, int(round(p[0]))), max(1, int(round(p[-1])))
    if target_frames is not None:
        for (a, b), t in zip(ws, target_frames):
            if isinstance(t, tuple):   # ('own', m): the chunk's own prediction x m (rate not applied)
                dur[a:b] = k.frames_alloc(p[a:b], p[a:b].sum() * t[1])
            else:
                dur[a:b] = k.frames_alloc(p[a:b], t)
    T = int(dur.sum())
    cum = np.concatenate([[0], np.cumsum(dur)])
    kw, req = {}, None
    if focus_local is not None or other_st or other_n:
        fa, fb = (int(cum[ws[focus_local][0]]), int(cum[ws[focus_local][1]])) if focus_local is not None else (0, 0)
        # non-focus words get other_st / other_n everywhere; the focus span gets st / n_off instead
        stc = C.st_total(C.ramp_curve(T, fa, fb, st - other_st), global_st=other_st)
        nc = C.n_curve(T, fa, fb, n_off) + C.other_n_curve(T, fa, fb, other_n)
        kw = {'f0_scale': 2 ** (stc / 12), 'n_offset': nc}
        req = {'frames': [fa, fb], 'st_max': float(stc.max()), 'st_min': float(stc.min()),
               'n_max': float(nc.max()), 'n_min': float(nc.min())} if focus_local is not None else None
    audio, _, used, _ = k.synth(ids, len(ps), dur_override=torch.LongTensor(dur), **kw)
    c = np.concatenate([[0], np.cumsum(used.numpy())]) * HOP
    return audio.astype(np.float32), [(int(c[a]), int(c[b])) for a, b in ws], req


def unmarked(text):
    k = kr()
    ids, ws, gs, ps = k.tokenize(text)
    audio, pred, _, _ = k.synth(ids, len(ps))
    return audio.astype(np.float32)


def marked(item, S, calib):
    words = item['words']
    wf = word_frames(item['text'])
    fac = C.word_factors(item, S['focus_dur'])
    pieces, pauses, info = [], [], {'inserted_ms': [], 'focus': None}
    for p in item['phrases']:
        idx = list(range(p['start'], p['end']))
        # Words next to a pause (pre-pause final, post-pause initial) keep the chunk's own
        # prediction at rate 1 (x focus factor if focus): the calibration condition
        # (dev_log.md iterations 2, 3, 6). Other words: unmarked frames x factor.
        tf = []
        for k in idx:
            edge = (k == p['end'] - 1 and p['pause_target_ms'] > 0) or (k == p['start'] and p['start'] > 0)
            tf.append(('own', S['focus_dur'] if k == item['focus'] else 1.0) if edge else wf[k] * fac[k])
        fl = item['focus'] - p['start'] if p['start'] <= item['focus'] < p['end'] else None
        cw = words[p['start']:p['end']]
        if p['pause_target_ms'] > 0:
            # the pause is rendered as silence; a trailing comma would add Kokoro's own pause tail
            # (dev_log.md iteration 7)
            cw = cw[:-1] + [cw[-1].rstrip(',;:')]
        a, spans, req = chunk(cw, p['rate'], tf, fl, S['focus_st'], S['focus_n'],
                             S.get('other_st', 0.0), S.get('other_n', 0.0))
        a, _ = C.trim_edges(a, spans, C_SR, S['trim_db'], S['fade_ms'])
        if req:
            info['focus'] = req
        ins = C.inserted_for(p['pause_target_ms'], calib)
        pieces.append(a); pauses.append(ins); info['inserted_ms'].append(ins)
    info['word_frames_unmarked'] = wf; info['factors'] = fac
    return C.join(pieces, pauses, C_SR), info


C_SR = 24000


def commit_hash():
    return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=HERE, capture_output=True, text=True).stdout.strip()


def run_calib():
    import soundfile as sf
    S = C.settings(R)
    out = repo_path('voice_audio', 'f1', R, 'calib'); out.mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(C.calib_set()):
        w = t.split()
        parts = []
        for ws_ in (w[:C.CAL_SPLIT], w[C.CAL_SPLIT:]):
            a, spans, _ = chunk(ws_)
            parts.append(C.trim_edges(a, spans, C_SR, S['trim_db'], S['fade_ms'])[0])
        for L in C.CAL_LENGTHS:
            sf.write(out / f'c{i:02d}_{L}.wav', C.join(parts, [L, 0], C_SR), C_SR)
    print('calib rendered')


def run_set(name):
    import soundfile as sf
    S = C.settings(R); calib = C.load_calib(R)
    items = {'dev': C.dev_set, 'gate': C.gate_set}[name]()
    base = repo_path('voice_audio', 'f1', R, name)
    for k in ('unmarked', 'marked'):
        (base / k).mkdir(parents=True, exist_ok=True)
    meta = {'renderer': R, 'set': name, 'settings': S, 'commit': commit_hash(), 'items': {}}
    for it in items:
        sf.write(base / 'unmarked' / f"{it['id']}.wav", unmarked(it['text']), C_SR)
        x, info = marked(it, S, calib)
        peak = float(np.abs(x).max())
        if peak > 0.999:
            raise RuntimeError(f"{it['id']}: clipping, peak {peak}")
        sf.write(base / 'marked' / f"{it['id']}.wav", x, C_SR)
        meta['items'][it['id']] = info
        print(it['id'], flush=True)
    d = repo_path('voice_data', 'f1'); d.mkdir(parents=True, exist_ok=True)
    (d / f'{R}_{name}.json').write_text(json.dumps(meta, indent=1))


if __name__ == '__main__':
    a = sys.argv[1]
    run_calib() if a == 'calib' else run_set(a)
