"""F2 renders on R-a (prereg 8g): A (unmarked), R+song, R+spb, R+shuffled from phase5_voice/f2/plans.json.
  /home/usr/venvs/voice-kokoro/bin/python -B phase5_voice/f2/render_ra.py
Audio -> <voice_audio>/f2/<system>/<id>.wav (ignored); meta -> <voice_data>/f2/render_ra.json (ignored).
Frozen F1 R-a code (f1/ra.py, f1/common.py), settings and calibration; the only additions are the
8g emotion layer (utterance F0 offset summed into the per-frame curve before the +/-3 st clip, and a
whole-utterance gain), any number of phrases, and the 8g [0.6, 1.6] factor clip.
"""
import hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'f1'))
from phase1_recommendation.paths import repo_path  # noqa: E402
import common as C  # noqa: E402
import ra  # noqa: E402

SEED0 = 20261231
SR = ra.C_SR
PEAK = 0.999


def chunk(words, rate, target_frames, focus_local, S, emo_st):
    """ra.chunk with the 8g utterance-level F0 offset summed in before the 8d clip."""
    import torch
    k = ra.kr()
    ids, ws, gs, ps = k.tokenize(' '.join(words))
    _, pred, _, _ = k.synth(ids, len(ps))
    p = pred.numpy().astype(float)
    dur = np.maximum(np.round(p / rate), 1).astype(int)
    dur[0], dur[-1] = max(1, int(round(p[0]))), max(1, int(round(p[-1])))
    for (a, b), t in zip(ws, target_frames):
        if isinstance(t, tuple):
            dur[a:b] = k.frames_alloc(p[a:b], p[a:b].sum() * t[1])
        else:
            dur[a:b] = k.frames_alloc(p[a:b], t)
    T = int(dur.sum())
    cum = np.concatenate([[0], np.cumsum(dur)])
    fa, fb = (int(cum[ws[focus_local][0]]), int(cum[ws[focus_local][1]])) if focus_local is not None else (0, 0)
    raw = C.ramp_curve(T, fa, fb, S['focus_st'] - S['other_st']) + S['other_st'] + emo_st
    stc = C.st_total(raw)   # 8d: summed, then clipped to +/-3 st
    nc = C.n_curve(T, fa, fb, S['focus_n'] if focus_local is not None else 0.0) + C.other_n_curve(T, fa, fb, S['other_n'])
    audio, _, used, _ = k.synth(ids, len(ps), dur_override=torch.LongTensor(dur), f0_scale=2 ** (stc / 12), n_offset=nc)
    c = np.concatenate([[0], np.cumsum(used.numpy())]) * ra.HOP
    clipped_frames = int((np.abs(raw) > C.ST_CAP).sum())
    return audio.astype(np.float32), [(int(c[a]), int(c[b])) for a, b in ws], clipped_frames, T


def marked(plan, S, calib):
    words = plan['text'].split(' ')
    wf = ra.word_frames(plan['text'])
    focus, fd = plan['focus'], S['focus_dur']
    pieces, pauses, info = [], [], {'inserted_ms': [], 'factor_clipped_words': [], 'st_clipped_frames': 0,
                                    'frames': 0, 'factors': [], 'word_frames_unmarked': wf}
    for p in plan['phrases']:
        tf = []
        for k in range(p['start'], p['end']):
            f = (1.0 / p['rate']) * (fd if k == focus else 1.0)
            fc = float(np.clip(f, *C.DUR_CAP))
            if fc != f:
                info['factor_clipped_words'].append(k)
            info['factors'].append(fc)
            edge = (k == p['end'] - 1 and p['pause_target_ms'] > 0) or (k == p['start'] and p['start'] > 0)
            if edge:   # 8e (2): chunk's own prediction at rate 1 (x focus factor, within the cap)
                tf.append(('own', float(np.clip(fd if k == focus else 1.0, *C.DUR_CAP))))
            else:
                tf.append(wf[k] * fc)
        fl = focus - p['start'] if p['start'] <= focus < p['end'] else None
        cw = words[p['start']:p['end']]
        if p['pause_target_ms'] > 0:   # 8e (4)
            cw = cw[:-1] + [cw[-1].rstrip(',;:')]
        a, spans, nclip, T = chunk(cw, p['rate'], tf, fl, S, plan['f0_shift_st'])
        a, _ = C.trim_edges(a, spans, SR, S['trim_db'], S['fade_ms'])
        info['st_clipped_frames'] += nclip; info['frames'] += T
        ins = C.inserted_for(p['pause_target_ms'], calib)
        pieces.append(a); pauses.append(ins); info['inserted_ms'].append(ins)
    return C.join(pieces, pauses, SR), info


def apply_gain(x, gain_db):
    """8g: whole-utterance gain; lowered to reach peak 0.999 if it would exceed it (counted)."""
    g = 10 ** (gain_db / 20)
    peak = float(np.abs(x).max()) * g
    limited = peak > PEAK
    if limited:
        g = PEAK / float(np.abs(x).max())
    return (x * g).astype(np.float32), {'gain_db_planned': gain_db, 'gain_db_applied': float(20 * np.log10(g)),
                                       'peak_limited': bool(limited)}


def main():
    import torch, soundfile as sf
    S = C.settings('ra'); calib = C.load_calib('ra')
    P = json.loads((HERE / 'plans.json').read_text())['plans']
    sents = json.loads((HERE / 'test_sentences.json').read_text())
    systems = {'A': None, 'song': 'song', 'spb': 'spb', 'shuffled': 'shuffled'}
    for name in systems:
        repo_path('voice_audio', 'f2', name).mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=HERE, capture_output=True, text=True).stdout.strip()
    meta = {'commit': commit, 'settings': S, 'seed0': SEED0, 'items': {}}
    for i, s in enumerate(sents):
        meta['items'][s['id']] = {}
        for name, key in systems.items():
            torch.manual_seed(SEED0 + i)
            if key is None:
                x = ra.unmarked(s['text']); info = {}
            else:
                x, info = marked(P[key][s['id']], S, calib)
                x, ginfo = apply_gain(x, P[key][s['id']]['gain_db']); info.update(ginfo)
            if float(np.abs(x).max()) > 1.0:
                raise RuntimeError(f"{s['id']} {name}: clipping")
            path = repo_path('voice_audio', 'f2', name, f"{s['id']}.wav")
            sf.write(path, x, SR)
            info['sha256_pcm'] = hashlib.sha256(x.tobytes()).hexdigest()
            meta['items'][s['id']][name] = info
        print(s['id'], flush=True)
    d = repo_path('voice_data', 'f2'); d.mkdir(parents=True, exist_ok=True)
    (d / 'render_ra.json').write_text(json.dumps(meta, indent=1))
    same = sum(v['song']['sha256_pcm'] == v['spb']['sha256_pcm'] for v in meta['items'].values())
    print('R+spb identical to R+song:', same, 'of', len(sents))


if __name__ == '__main__':
    main()
