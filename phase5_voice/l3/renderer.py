"""Section 1c Lite renderer on Kokoro-82M (af_heart). Run in /home/usr/venvs/voice-kokoro.

plan = {
  'text': str,                         # words = text.split() (punctuation attached)
  'chunks': [{'start': i, 'end': j,    # word index range [i, j)
              'speed': float,          # Kokoro duration control: predicted frames / speed
              'pause_ms': float}],     # exact digital silence after the chunk (0 for the last)
  'word_ratio': {k: r} optional,       # per-word duration ratio on Kokoro frames (Gate 0 only)
  'f0_shift_st': float,                # whole utterance, WORLD, capped +/-3 st
  'gain_db': float,                    # whole utterance
  'focus': {'index': k, 'st': 2.0, 'db': 3.0} or None,  # WORLD pitch + gain on the word span
}
Chunk edges: leading/trailing 10 ms frames with RMS <= chunk speech median - 30 dB are trimmed
(Kokoro's own edge silence), then 10 ms linear fades; chunks are joined with exact zeros.
WORLD (pyworld, 5 ms frames) is used only for pitch edits and capped stretches (stretch_words).
Returns audio (24 kHz float32) and the model-frame word spans in output samples.
"""
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SR = 24000
HOP = 600          # samples per Kokoro frame (25 ms)
FADE = int(0.010 * SR)
TRIM_DB = 30.0
ST_CAP = 3.0
STRETCH_CAP = (0.8, 1.4)


def _kr():
    from phase5_voice.phase0.backbones import kokoro_render as kr
    kr.load()
    return kr


def _frames_db(x, w=int(0.010 * SR)):
    n = max(1, len(x) // w)
    fr = x[:n * w].reshape(n, w).astype(np.float64)
    return 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12), w


def trim_edges(x, spans):
    db, w = _frames_db(x)
    c = (np.arange(len(db)) + 0.5) * w
    inw = np.zeros(len(db), bool)
    for s, e in spans:
        inw |= (c >= s) & (c < e)
    thr = np.median(db[inw] if inw.any() else db) - TRIM_DB   # speech median: frames inside word spans
    loud = np.where(db > thr)[0]
    a = int(loud[0] * w) if len(loud) else 0
    b = int((loud[-1] + 1) * w) if len(loud) else len(x)
    # Run 3 rule (owner option (a), 2026-12-10): energy only. Kokoro puts ~200-260 ms of
    # near-silence inside the last word's model span at a chunk end; it may be cut. Spans are
    # clipped to the kept audio.
    b = min(b, len(x))
    y = x[a:b].copy()
    f = min(FADE, len(y) // 2)
    y[:f] *= np.linspace(0, 1, f); y[len(y) - f:] *= np.linspace(1, 0, f)
    return y, [(max(0, s - a), min(len(y), e - a)) for s, e in spans]


def synth_chunk(words, speed=1.0, word_ratio=None):
    """Kokoro render of one chunk; returns audio and per-word sample spans (model frames)."""
    import torch
    kr = _kr()
    text = ' '.join(words)
    ids, ws, gs, ps = kr.tokenize(text)
    _, pred, _, _ = kr.synth(ids, len(ps))
    dur = pred.clone().numpy().astype(float)
    dur = np.maximum(np.round(dur / speed), 1).astype(int)
    if word_ratio:
        for k, r in word_ratio.items():
            a, b = ws[k]
            dur[a:b] = kr.frames_alloc(dur[a:b], dur[a:b].sum() * r)
    audio, _, used, _ = kr.synth(ids, len(ps), dur_override=torch.LongTensor(dur))
    cum = np.concatenate([[0], np.cumsum(used.numpy())]) * HOP
    spans = [(int(cum[a]), int(cum[b])) for a, b in ws]
    return audio.astype(np.float32), spans


def world_edit(x, edits=(), global_st=0.0):
    """edits: list of (start_sample, end_sample, semitones, gain_db). WORLD resynthesis of x with
    F0 scaled on each span (20 ms ramps) and the whole signal by global_st."""
    import pyworld as pw
    xd = x.astype(np.float64)
    f0, t = pw.harvest(xd, SR, f0_floor=65, f0_ceil=600, frame_period=5.0)
    sp = pw.cheaptrick(xd, f0, t, SR); ap = pw.d4c(xd, f0, t, SR)
    st = np.full(len(f0), float(np.clip(global_st, -ST_CAP, ST_CAP)))
    for a, b, s, _ in edits:
        ramp = np.clip(np.minimum(t - a / SR, b / SR - t) / 0.020, 0, 1)
        st += np.clip(s, -ST_CAP, ST_CAP) * ramp
    y = pw.synthesize(f0 * 2 ** (st / 12), sp, ap, SR, frame_period=5.0)[:len(x)]
    y = np.pad(y, (0, len(x) - len(y)))
    for a, b, _, g in edits:
        env = np.ones(len(y)); n = np.arange(len(y))
        ramp = np.clip(np.minimum(n - a, b - n) / (0.020 * SR), 0, 1)
        env += (10 ** (g / 20) - 1) * ramp
        y = y * env
    return y.astype(np.float32)


def stretch_words(x, spans, factors):
    """WORLD time-stretch of word spans; factors {k: f}, f clamped to STRETCH_CAP. Returns audio."""
    import pyworld as pw
    xd = x.astype(np.float64)
    f0, t = pw.harvest(xd, SR, f0_floor=65, f0_ceil=600, frame_period=5.0)
    sp = pw.cheaptrick(xd, f0, t, SR); ap = pw.d4c(xd, f0, t, SR)
    idx = []
    cuts = sorted((spans[k][0], spans[k][1], float(np.clip(f, *STRETCH_CAP))) for k, f in factors.items())
    pos = 0
    for a, b, f in cuts:
        fa, fb = int(a / SR / 0.005), int(b / SR / 0.005)
        idx += list(range(pos, fa))
        n = max(1, int(round((fb - fa) * f)))
        idx += list(np.clip(np.round(np.linspace(fa, fb - 1, n)).astype(int), 0, len(f0) - 1))
        pos = fb
    idx += list(range(pos, len(f0)))
    idx = np.array(idx)
    y = pw.synthesize(np.ascontiguousarray(f0[idx]), np.ascontiguousarray(sp[idx]),
                      np.ascontiguousarray(ap[idx]), SR, frame_period=5.0)
    return y.astype(np.float32)


def render(plan):
    words = plan['text'].split()
    pieces, spans_all, pos = [], [], 0
    wr = plan.get('word_ratio') or {}
    for c in plan['chunks']:
        cw = words[c['start']:c['end']]
        local = {k - c['start']: r for k, r in wr.items() if c['start'] <= k < c['end']}
        audio, spans = synth_chunk(cw, c.get('speed', 1.0), local)
        audio, spans = trim_edges(audio, spans)
        pieces.append(audio); spans_all += [(s + pos, e + pos) for s, e in spans]; pos += len(audio)
        n0 = int(round(c.get('pause_ms', 0) / 1000 * SR))
        if n0:
            pieces.append(np.zeros(n0, np.float32)); pos += n0
    x = np.concatenate(pieces)
    edits = []
    fo = plan.get('focus')
    if fo:
        a, b = spans_all[fo['index']]
        edits.append((a, b, fo.get('st', 2.0), fo.get('db', 3.0)))
    gst = plan.get('f0_shift_st', 0.0)
    if edits or abs(gst) > 1e-9:
        # WORLD only on speech: silence stays exact zeros
        y = world_edit(x, edits, gst)
        y[x == 0] = 0.0
        x = y
    g = plan.get('gain_db', 0.0)
    if g:
        x = x * 10 ** (g / 20)
    peak = np.abs(x).max()
    if peak > 0.99:
        x = x * (0.99 / peak)       # clipping guard; logged by the caller via the return
    return x.astype(np.float32), spans_all, float(peak)


def inserted_for(target_ms, units='aligner', calib=None):
    """Prereg 1d item 3: silence to insert for a pause target. Aligner-unit targets subtract the
    calibrated aligner bias at that length (linear interpolation, constant beyond the ends),
    floor 50 ms; silence-unit targets are inserted as is."""
    if units == 'silence' or target_ms <= 0:
        return float(target_ms)
    import json
    if calib is None:
        calib = json.loads((Path(__file__).with_name('calibration.json')).read_text())
    Ls = sorted(int(k) for k in calib['lengths'])
    bias = np.interp(target_ms, Ls, [calib['lengths'][str(L)]['aligner_bias_ms'] for L in Ls])
    return float(max(50.0, target_ms - bias))
