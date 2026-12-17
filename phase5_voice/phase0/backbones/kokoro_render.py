"""Kokoro-82M (StyleTTS2-family) renderer with per-phoneme duration, pause and F0/energy control.

Run in /home/usr/venvs/voice-kokoro from the repo root:
  python -B -m phase5_voice.phase0.backbones.kokoro_render default
  python -B -m phase5_voice.phase0.backbones.kokoro_render controlled
  python -B -m phase5_voice.phase0.backbones.kokoro_render dev "<sentence>"   (interface dev only)
  python -B -m phase5_voice.phase0.backbones.kokoro_render f0demo

Control interface (KModel internals, no retraining): the duration predictor's per-input-token
frame counts (1 frame = 600 samples = 25 ms at 24 kHz) are replaced before the alignment matrix
is built; the F0 and energy (N) curves from the prosody predictor can be scaled per frame
before the decoder. Weights: hexgrad/Kokoro-82M (Apache-2.0), voice af_heart (stock).
"""
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from phase5_voice.phase0.gate0 import (sentences_for, DATA_DIR, AUDIO_DIR, set_cache_env,  # noqa: E402
                                      words_of, wav_path)

set_cache_env()
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from kokoro import KModel, KPipeline  # noqa: E402

BACKBONE = 'kokoro'
VOICE = 'af_heart'
REPO = 'hexgrad/Kokoro-82M'
SR = 24000
FRAME_MS = 25.0
_M = {}


def load():
    if not _M:
        model = KModel(repo_id=REPO).to('cuda').eval()
        pipe = KPipeline(lang_code='a', repo_id=REPO, model=False)
        _M.update(model=model, pipe=pipe, pack=pipe.load_voice(VOICE).to('cuda'))
    return _M


def tokenize(text):
    """Phoneme string -> input ids, plus the id-index span of each text word and of the gap
    tokens (space/punctuation) after each word. Index 0 and -1 are the pad tokens."""
    m = load()
    _, tokens = m['pipe'].g2p(text)
    ids, word_spans, gap_spans = [0], [], []
    vocab = m['model'].vocab
    words = words_of(text)
    wi = 0
    for t in tokens:
        ps = t.phonemes or ''
        start = len(ids)
        for ch in ps:
            assert ch in vocab, (ch, ps)
            ids.append(vocab[ch])
        is_word = bool(re.match(r"[A-Za-z']", t.text or ''))
        if is_word:
            assert wi < len(words) and t.text.lower() == words[wi].lower(), (t.text, words[wi:])
            word_spans.append([start, len(ids)])
            gap_spans.append([len(ids), len(ids)])
            wi += 1
        elif word_spans:  # punctuation belongs to the gap after the previous word
            gap_spans[-1][1] = len(ids)
        if t.whitespace:
            ids.append(vocab[' '])
            if word_spans:
                gap_spans[-1][1] = len(ids)
    # final trailing space is dropped by Kokoro's own tokenizer (strip); mirror that
    if ids[-1] == vocab[' ']:
        ids.pop()
        gap_spans[-1][1] = min(gap_spans[-1][1], len(ids))
    ids.append(0)
    assert wi == len(words), (wi, words)
    ps_str = ''.join(t.phonemes + (' ' if t.whitespace else '') for t in tokens).strip()
    return ids, word_spans, gap_spans, ps_str


@torch.no_grad()
def synth(ids, ps_len, dur_override=None, f0_scale=None, n_offset=None):
    """Kokoro forward_with_tokens with optional overrides.
    dur_override: LongTensor of frames per input id. f0_scale / n_scale: per-frame
    multipliers / n_offset: per-frame additive offsets to the energy curve N (numpy arrays, length = total frames) applied to the predicted curves
    (F0/N run at 2x frame rate inside the predictor; we expand accordingly)."""
    m = load()
    model, ref_s = m['model'], m['pack'][ps_len - 1]
    input_ids = torch.LongTensor([ids]).to('cuda')
    L = input_ids.shape[1]
    input_lengths = torch.full((1,), L, device='cuda', dtype=torch.long)
    text_mask = torch.zeros((1, L), dtype=torch.bool, device='cuda')
    bert_dur = model.bert(input_ids, attention_mask=(~text_mask).int())
    d_en = model.bert_encoder(bert_dur).transpose(-1, -2)
    s = ref_s[:, 128:]
    d = model.predictor.text_encoder(d_en, s, input_lengths, text_mask)
    x, _ = model.predictor.lstm(d)
    duration = torch.sigmoid(model.predictor.duration_proj(x)).sum(axis=-1)
    pred_dur = torch.round(duration).clamp(min=1).long().squeeze()
    dur = pred_dur if dur_override is None else dur_override.to('cuda')
    idx = torch.repeat_interleave(torch.arange(L, device='cuda'), dur)
    aln = torch.zeros((L, idx.shape[0]), device='cuda')
    aln[idx, torch.arange(idx.shape[0])] = 1
    aln = aln.unsqueeze(0)
    en = d.transpose(-1, -2) @ aln
    F0, N = model.predictor.F0Ntrain(en, s)
    if f0_scale is not None:
        F0 = F0 * torch.tensor(np.repeat(f0_scale, 2), device='cuda', dtype=F0.dtype)[None]
    if n_offset is not None:
        N = N + torch.tensor(np.repeat(n_offset, 2), device='cuda', dtype=N.dtype)[None]
    t_en = model.text_encoder(input_ids, input_lengths, text_mask)
    audio = model.decoder(t_en @ aln, F0, N, ref_s[:, :128]).squeeze().cpu().numpy()
    return audio, pred_dur.cpu(), dur.cpu(), F0.squeeze().cpu().numpy()


def frames_alloc(base, total):
    """Split `total` integer frames over phonemes in proportion to `base` (largest remainder),
    min 1 frame each."""
    base = np.asarray(base, float)
    total = max(int(round(total)), len(base))
    raw = base / base.sum() * total
    out = np.maximum(np.floor(raw).astype(int), 1)
    while out.sum() < total:
        out[np.argmax(raw - out)] += 1
    while out.sum() > total:
        j = np.argmax(np.where(out > 1, out - raw, -1e9))
        out[j] -= 1
    return out


def controlled_durations(pred_dur, word_spans, gap_spans, tgt):
    """Word k frames = default predicted frames * (target_ms / default aligned ms), split over its
    phonemes in proportion to the default prediction. Scheduled pause after word k: the gap
    tokens' frames move by (target - default aligned gap) / 25 ms, the gap's tokens growing in
    proportion to their default frames (min 1 frame each)."""
    dur = pred_dur.clone().numpy()
    for w, (a, b) in zip(tgt['words'], word_spans):
        ratio = w['target_ms'] / w['default_ms']
        dur[a:b] = frames_alloc(pred_dur[a:b].numpy(), pred_dur[a:b].sum().item() * ratio)
    for p in tgt['pauses']:
        if not p['scheduled']:
            continue
        a, b = gap_spans[p['after_k'] - 1]
        if b <= a:
            raise RuntimeError(f"no gap token after word {p['after_k']}: cannot place a pause")
        delta = (p['target_ms'] - p['default_ms']) / FRAME_MS
        dur[a:b] = frames_alloc(pred_dur[a:b].numpy(), pred_dur[a:b].sum().item() + delta)
    return torch.LongTensor(dur)


def render_set(kind):
    load()
    out_dir = AUDIO_DIR / BACKBONE / kind
    out_dir.mkdir(parents=True, exist_ok=True)
    ddir = DATA_DIR / BACKBONE
    ddir.mkdir(parents=True, exist_ok=True)
    pre = 'dev_' if kind.startswith('dev') else ''
    targets = json.loads((ddir / f'{pre}targets.json').read_text()) if kind.endswith('controlled') else None
    # warm-up (not timed)
    ids, *_ , ps = tokenize('This is a warm up sentence for timing.')
    synth(ids, len(ps))
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    meta, wall, secs = [], 0.0, 0.0
    for i, s in enumerate(sentences_for(kind)):
        ids, ws, gs, ps = tokenize(s)
        torch.cuda.synchronize()
        t0 = time.time()
        if kind.endswith('default'):
            audio, pred, used, _ = synth(ids, len(ps))
        else:
            _, pred, _, _ = synth(ids, len(ps))
            dur = controlled_durations(pred, ws, gs, targets[i])
            audio, pred, used, _ = synth(ids, len(ps), dur_override=dur)
        torch.cuda.synchronize()
        wall += time.time() - t0
        secs += len(audio) / SR
        sf.write(wav_path(BACKBONE, kind, i), audio, SR)
        meta.append({'sentence': i + 1, 'phonemes': ps, 'ids': ids, 'word_spans': ws,
                     'gap_spans': gs, 'pred_dur': pred.tolist(), 'used_dur': used.tolist(),
                     'audio_s': len(audio) / SR})
    info = {'backbone': BACKBONE, 'weights': REPO, 'voice': VOICE, 'kind': kind,
            'rtf': wall / secs, 'wall_s': wall, 'audio_s': secs,
            'rtf_note': 'controlled includes the extra duration-prediction pass' if kind.endswith('controlled') else '',
            'peak_vram_mb_torch_allocated': torch.cuda.max_memory_allocated() / 2**20,
            'sentences': meta}
    (ddir / f'render_{kind}.json').write_text(json.dumps(info, indent=1))
    print(kind, 'RTF', round(info['rtf'], 4), 'peak MB', round(info['peak_vram_mb_torch_allocated']))


DEMO_SENTENCE = 0      # registered sentence 1
DEMO_WORD = 7          # "money"
DEMO_F0_SCALE = 1.25   # +25% F0 on the word's frames (about +3.9 semitones requested)
DEMO_N_OFFSET = 1.0    # additive offset on the predicted energy curve N over the word's frames


def f0_demo():
    """Pitch/energy control demo: same durations as the default render; F0 (or N) curve scaled
    over the frames of one word. Measured afterwards with gate0.measure (Praat F0, RMS)."""
    text = sentences_for('default')[DEMO_SENTENCE]
    ids, ws, gs, ps = tokenize(text)
    _, pred, _, _ = synth(ids, len(ps))
    cum = np.concatenate([[0], np.cumsum(pred.numpy())])
    a, b = ws[DEMO_WORD - 1]
    fa, fb = int(cum[a]), int(cum[b])
    T = int(cum[-1])
    f0s = np.ones(T); f0s[fa:fb] = DEMO_F0_SCALE
    nof = np.zeros(T); nof[fa:fb] = DEMO_N_OFFSET
    out = AUDIO_DIR / BACKBONE / 'demo'
    out.mkdir(parents=True, exist_ok=True)
    for name, kw in [('ref', {}), ('f0', {'f0_scale': f0s}), ('energy', {'n_offset': nof})]:
        audio, _, _, _ = synth(ids, len(ps), dur_override=pred, **kw)
        sf.write(out / f's{DEMO_SENTENCE + 1}_{name}.wav', audio, SR)
    (DATA_DIR / BACKBONE / 'demo.json').write_text(json.dumps(
        {'sentence': DEMO_SENTENCE + 1, 'word_index': DEMO_WORD, 'word': words_of(text)[DEMO_WORD - 1],
         'frames': [fa, fb], 'model_time_s': [fa * FRAME_MS / 1000, fb * FRAME_MS / 1000],
         'f0_scale': DEMO_F0_SCALE, 'n_offset': DEMO_N_OFFSET}, indent=1))
    print('demo written', fa, fb)


def main():
    cmd = sys.argv[1]
    if cmd in ('default', 'controlled', 'dev_default', 'dev_controlled'):
        render_set(cmd)
    elif cmd == 'dev':
        text = sys.argv[2]
        ids, ws, gs, ps = tokenize(text)
        audio, pred, _, _ = synth(ids, len(ps))
        print(ps)
        print('words', ws)
        print('gaps', gs)
        print('pred', pred.tolist())
        out = DATA_DIR / BACKBONE / 'dev'
        out.mkdir(parents=True, exist_ok=True)
        print('dev audio s', len(audio) / SR)
    elif cmd == 'f0demo':
        f0_demo()


if __name__ == '__main__':
    main()
