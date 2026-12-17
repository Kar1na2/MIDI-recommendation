"""F3 renderer (D11): frozen F1 R-a emphasis + utterance-level emotion transferred from Qwen3's style prompt.
Same chunking, pauses, edge words and caps as f2/render_ra.py; total F0 change per frame is clipped to +/-3 st (8d).
Scales (settings): how much of each Qwen3 delta is applied. All zero = F1/F2 emphasis with no emotion."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent / 'f1'), str(HERE)]
import common as C  # noqa: E402
import ra  # noqa: E402
import transfer as T  # noqa: E402

SR = ra.C_SR
PEAK = 0.999


def chunk(words, rate, target_frames, focus_local, S, emo_st, range_mult):
    import torch
    k = ra.kr()
    ids, ws, _, ps = k.tokenize(' '.join(words))
    _, pred, _, _ = k.synth(ids, len(ps))
    p = pred.numpy().astype(float)
    dur = np.maximum(np.round(p / rate), 1).astype(int)
    dur[0], dur[-1] = max(1, int(round(p[0]))), max(1, int(round(p[-1])))
    for (a, b), t in zip(ws, target_frames, strict=True):
        dur[a:b] = k.frames_alloc(p[a:b], p[a:b].sum() * t[1] if isinstance(t, tuple) else t)
    n = int(dur.sum()); cum = np.concatenate([[0], np.cumsum(dur)])
    fa, fb = (int(cum[ws[focus_local][0]]), int(cum[ws[focus_local][1]])) if focus_local is not None else (0, 0)
    raw = C.ramp_curve(n, fa, fb, S['focus_st'] - S['other_st']) + S['other_st'] + emo_st
    if range_mult != 1.0:
        f0 = k.synth(ids, len(ps), dur_override=torch.LongTensor(dur))[3].reshape(n, 2).mean(1)
        st = 12 * np.log2(np.maximum(f0, 1.0)); v = f0 > 60
        if v.any():
            raw = raw + np.where(v, (range_mult - 1.0) * (st - np.median(st[v])), 0.0)
    stc = C.st_total(raw)
    nc = C.n_curve(n, fa, fb, S['focus_n'] if focus_local is not None else 0.0) + C.other_n_curve(n, fa, fb, S['other_n'])
    audio, _, used, _ = k.synth(ids, len(ps), dur_override=torch.LongTensor(dur), f0_scale=2 ** (stc / 12), n_offset=nc)
    c = np.concatenate([[0], np.cumsum(used.numpy())]) * ra.HOP
    return audio.astype(np.float32), [(int(c[a]), int(c[b])) for a, b in ws], int((np.abs(raw) > C.ST_CAP).sum()), n


def render(plan, d, E, S, calib):
    """plan: {text, focus, phrases:[{start,end,pause_target_ms}]}; d: transfer.delta(...); E: scales."""
    words = plan['text'].split(' '); wf = ra.word_frames(plan['text']); focus, fd = plan['focus'], S['focus_dur']
    rate = float(np.exp(np.clip(E['rate'] * d['log_rate'], np.log(0.75), np.log(1.35))))
    emo_st = float(E['f0'] * d['f0_st']); rm = float(np.exp(np.clip(E['range'] * d['log_range'], -0.5, 0.5)))
    pieces, pauses, info = [], [], {'rate': rate, 'emo_st': emo_st, 'range_mult': rm, 'factors': [], 'inserted_ms': [],
                                    'factor_clipped_words': [], 'st_clipped_frames': 0, 'frames': 0}
    for p in plan['phrases']:
        tf = []
        for j in range(p['start'], p['end']):
            f = (fd if j == focus else 1.0) / rate; fc = float(np.clip(f, *C.DUR_CAP))
            if fc != f:
                info['factor_clipped_words'].append(j)
            info['factors'].append(fc)
            edge = (j == p['end'] - 1 and p['pause_target_ms'] > 0) or (j == p['start'] and p['start'] > 0)
            tf.append(('own', fd if j == focus else 1.0) if edge else wf[j] * fc)
        fl = focus - p['start'] if p['start'] <= focus < p['end'] else None
        cw = words[p['start']:p['end']]
        if p['pause_target_ms'] > 0:
            cw = cw[:-1] + [cw[-1].rstrip(',;:')]
        a, spans, nclip, n = chunk(cw, rate, tf, fl, S, emo_st, rm)
        a, _ = C.trim_edges(a, spans, SR, S['trim_db'], S['fade_ms'])
        info['st_clipped_frames'] += nclip; info['frames'] += n
        if E['eq']:
            a = T.eq(a, SR, d['eq_db'], E['eq'])
        ins = C.inserted_for(p['pause_target_ms'], calib)
        pieces.append(a); pauses.append(ins); info['inserted_ms'].append(ins)
    x = C.join(pieces, pauses, SR) * 10 ** (E['level'] * d['level_db'] / 20)
    pk = float(np.abs(x).max()); info['peak_limited'] = pk > PEAK
    if pk > PEAK:
        x = x * PEAK / pk
    return x.astype(np.float32), info
