"""Gate 0 scoring (prereg.md section 1): forced alignment + duration/pause-following metrics.

Reusable for Phase 4 Gate 4: `align_words(wav_path, text)` gives per-word (start, end) in
seconds from torchaudio MMS_FA; `score(...)` computes E_dur / E_pause style medians.

Heavy imports (torch, torchaudio, faster_whisper) are lazy so the constants and target
helpers can be imported from any backbone venv.

CLI (run from the repo root in /home/usr/venvs/voice-eval):
  python -B -m phase5_voice.phase0.gate0 align   --backbone kokoro --kind default
  python -B -m phase5_voice.phase0.gate0 targets --backbone kokoro
  python -B -m phase5_voice.phase0.gate0 align   --backbone kokoro --kind controlled
  python -B -m phase5_voice.phase0.gate0 score   --backbone kokoro
  python -B -m phase5_voice.phase0.gate0 wer     --backbone kokoro --kind default|controlled
"""
import argparse
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from phase1_recommendation.paths import repo_path  # noqa: E402

# ---- registered protocol (prereg.md section 1; do not change) ----
SENTENCES = [
    "I never said she took the money, but I know someone did.",
    "When the rain stopped, we walked home slowly through the empty streets.",
    "Please call me back tomorrow morning, before the meeting starts.",
    "It was not the answer we wanted, yet it was the honest one.",
    "The old clock in the hallway kept ticking long after everyone had left.",
]
FACTOR_CYCLE = [1.0, 1.4, 0.8, 1.2, 1.6]
PAUSES_MS = {3: 150.0, 7: 400.0}  # pause after word k (1-indexed) -> target ms
THRESHOLD = 0.20

# Interface-development sentences (NOT the registered ones): used only to build and debug a
# backbone's duration/pause interface before the registered sentences are rendered.
DEV_SENTENCES = [
    "The quick brown fox, near the river, jumped over the lazy dog.",
    "My sister bought three green apples at the market on Sunday.",
]


def sentences_for(kind):
    return DEV_SENTENCES if kind.startswith('dev') else SENTENCES

AUDIO_DIR = repo_path('voice_audio', 'phase0')
DATA_DIR = repo_path('voice_data', 'phase0')
CODE_DIR = ROOT / 'phase5_voice' / 'phase0'
CACHE = repo_path('voice_model_cache')


def words_of(sentence):
    return re.findall(r"[A-Za-z']+", sentence)


def factor(k):
    """Duration factor for word k (1-indexed)."""
    return FACTOR_CYCLE[(k - 1) % len(FACTOR_CYCLE)]


def set_cache_env():
    """Point every model cache at phase5_voice/model_cache; never use a stored HF token."""
    os.environ['HF_HOME'] = str(CACHE / 'hf')
    os.environ['TORCH_HOME'] = str(CACHE / 'torch')
    os.environ['XDG_CACHE_HOME'] = str(CACHE / 'xdg')
    os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
    os.environ.pop('HF_TOKEN', None)
    os.environ.pop('HUGGING_FACE_HUB_TOKEN', None)


def wav_path(backbone, kind, i):
    return AUDIO_DIR / backbone / kind / f's{i + 1}.wav'


# ---- aligner ----
_FA = {}


def _fa():
    if not _FA:
        set_cache_env()
        import torch
        import torchaudio
        bundle = torchaudio.pipelines.MMS_FA
        dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        _FA.update(torch=torch, ta=torchaudio, bundle=bundle, dev=dev,
                   model=bundle.get_model(with_star=False).to(dev).eval(),
                   tok=bundle.get_tokenizer(), aligner=bundle.get_aligner())
    return _FA


def align_words(path, text):
    """MMS_FA forced alignment. Returns list of dicts {word, start, end} in seconds."""
    fa = _fa()
    torch, ta, bundle = fa['torch'], fa['ta'], fa['bundle']
    wav, sr = ta.load(str(path))
    wav = wav.mean(0, keepdim=True)
    if sr != bundle.sample_rate:
        wav = ta.functional.resample(wav, sr, bundle.sample_rate)
    words = words_of(text)
    norm = [w.lower() for w in words]
    with torch.inference_mode():
        emission, _ = fa['model'](wav.to(fa['dev']))
        spans = fa['aligner'](emission[0], fa['tok'](norm))
    ratio = wav.shape[1] / emission.shape[1] / bundle.sample_rate  # seconds per frame
    out = []
    for w, sp in zip(words, spans):
        out.append({'word': w, 'start': sp[0].start * ratio, 'end': sp[-1].end * ratio,
                    'score': float(sum(s.score * len(s) for s in sp) / sum(len(s) for s in sp))})
    return out


def word_durs_and_gaps(al):
    durs = [(a['end'] - a['start']) * 1000 for a in al]
    gaps = [(al[k + 1]['start'] - al[k]['end']) * 1000 for k in range(len(al) - 1)]
    return durs, gaps


def _rel(obs, tgt):
    return abs(obs - tgt) / tgt


def build_targets(default_al, sentences=SENTENCES):
    """Targets per prereg step 2 from the default render's alignment of each sentence."""
    out = []
    for i, al in enumerate(default_al):
        durs, gaps = word_durs_and_gaps(al)
        words = [{'k': k + 1, 'word': al[k]['word'], 'default_ms': durs[k],
                  'factor': factor(k + 1), 'target_ms': durs[k] * factor(k + 1)}
                 for k in range(len(durs))]
        pauses = [{'after_k': k + 1, 'default_ms': gaps[k],
                   'target_ms': PAUSES_MS.get(k + 1, gaps[k]), 'scheduled': (k + 1) in PAUSES_MS}
                  for k in range(len(gaps))]
        out.append({'sentence': i + 1, 'text': sentences[i], 'words': words, 'pauses': pauses})
    return out


def score(targets, observed_al, label):
    """Per-word rows + E_dur / E_pause for one set of observed alignments."""
    rows = []
    for t, al in zip(targets, observed_al):
        durs, gaps = word_durs_and_gaps(al)
        assert len(durs) == len(t['words'])
        for w, d in zip(t['words'], durs):
            rows.append({'kind': 'word', 'sentence': t['sentence'], 'word_index': w['k'],
                         'word': w['word'], 'target_ms': w['target_ms'], 'observed_ms': d,
                         'rel_err': _rel(d, w['target_ms'])})
        for p in t['pauses']:
            if p['scheduled']:
                g = gaps[p['after_k'] - 1]
                rows.append({'kind': 'pause', 'sentence': t['sentence'],
                             'word_index': p['after_k'], 'word': t['words'][p['after_k'] - 1]['word'],
                             'target_ms': p['target_ms'], 'observed_ms': g,
                             'rel_err': _rel(g, p['target_ms'])})
    e_dur = statistics.median(r['rel_err'] for r in rows if r['kind'] == 'word')
    e_pause = statistics.median(r['rel_err'] for r in rows if r['kind'] == 'pause')
    for r in rows:
        r['observed_from'] = label
    return rows, {'E_dur': e_dur, 'E_pause': e_pause,
                  'n_words': sum(r['kind'] == 'word' for r in rows),
                  'n_pauses': sum(r['kind'] == 'pause' for r in rows)}


def measure(path, start, end):
    """Median F0 (Hz, Praat autocorrelation, voiced frames only) and RMS level (dB) in [start, end] s."""
    import numpy as np
    import parselmouth
    snd = parselmouth.Sound(str(path))
    pitch = snd.to_pitch(time_step=0.005, pitch_floor=75, pitch_ceiling=600)
    t = pitch.xs()
    f = pitch.selected_array['frequency']
    sel = (t >= start) & (t <= end) & (f > 0)
    x = snd.values[0][int(start * snd.sampling_frequency):int(end * snd.sampling_frequency)]
    return {'f0_median_hz': float(np.median(f[sel])) if sel.any() else None,
            'voiced_frames': int(sel.sum()),
            'rms_db': float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12))}


def demo_measure(backbone):
    """Measure the control demo: align ref/f0/energy renders, compare the target word and the rest."""
    import math
    d = DATA_DIR / backbone
    demo = json.loads((d / 'demo.json').read_text())
    i, k = demo['sentence'] - 1, demo['word_index']
    res = {}
    for name in ('ref', 'f0', 'energy'):
        p = AUDIO_DIR / backbone / 'demo' / f's{i + 1}_{name}.wav'
        al = align_words(p, SENTENCES[i])
        w = al[k - 1]
        others = [measure(p, a['start'], a['end']) for j, a in enumerate(al) if j != k - 1]
        res[name] = {'word': measure(p, w['start'], w['end']), 'span': [w['start'], w['end']],
                     'others_f0_median_of_medians': statistics.median(
                         o['f0_median_hz'] for o in others if o['f0_median_hz']),
                     'others_rms_db_mean': statistics.mean(o['rms_db'] for o in others)}
    r, f, e = res['ref'], res['f0'], res['energy']
    demo['measured'] = res
    demo['word_f0_change_semitones'] = 12 * math.log2(f['word']['f0_median_hz'] / r['word']['f0_median_hz'])
    demo['requested_f0_change_semitones'] = 12 * math.log2(demo['f0_scale'])
    demo['others_f0_change_semitones'] = 12 * math.log2(
        f['others_f0_median_of_medians'] / r['others_f0_median_of_medians'])
    demo['word_rms_change_db'] = e['word']['rms_db'] - r['word']['rms_db']
    demo['others_rms_change_db'] = e['others_rms_db_mean'] - r['others_rms_db_mean']
    demo['f0_tracker'] = 'Praat autocorrelation pitch via parselmouth, 5 ms step, 75-600 Hz'
    (d / 'demo.json').write_text(json.dumps(demo, indent=1))
    summ_p = CODE_DIR / 'gate0_summary.json'
    summ = json.loads(summ_p.read_text())
    summ.setdefault(backbone, {})['control_demo'] = {k2: demo[k2] for k2 in (
        'sentence', 'word', 'f0_scale', 'requested_f0_change_semitones', 'word_f0_change_semitones',
        'others_f0_change_semitones', 'n_offset', 'word_rms_change_db', 'others_rms_change_db',
        'f0_tracker')}
    summ_p.write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ[backbone]['control_demo'], indent=1))


def gap_levels(backbone, kind='controlled'):
    """RMS level (dB) inside each scheduled pause vs the sentence's speech, to check that an
    aligned gap is silence rather than unaligned sound."""
    d = DATA_DIR / backbone
    al = json.loads((d / f'align_{kind}.json').read_text())['alignments']
    out = []
    for i, a in enumerate(al):
        p = wav_path(backbone, kind, i)
        speech = measure(p, a[0]['start'], a[-1]['end'])['rms_db']
        for k in PAUSES_MS:
            g0, g1 = a[k - 1]['end'], a[k]['start']
            out.append({'sentence': i + 1, 'after_k': k, 'gap_ms': (g1 - g0) * 1000,
                        'gap_rms_db': measure(p, g0, g1)['rms_db'] if g1 - g0 > 0.01 else None,
                        'sentence_rms_db': speech})
    (d / f'gap_levels_{kind}.json').write_text(json.dumps(out, indent=1))
    for o in out:
        print(o)


# ---- Whisper ----
WHISPER_MODEL = 'large-v3'


def normalize_text(s):
    s = s.lower().replace('’', "'")
    s = re.sub(r"[^a-z0-9' ]+", ' ', s)
    return ' '.join(s.split())


def whisper_wer(paths, refs, model_name=WHISPER_MODEL):
    set_cache_env()
    import ctypes
    import glob
    import site
    # CTranslate2 needs cuBLAS/cuDNN 12/9; use the copies the venv's torch wheels ship.
    for sp in site.getsitepackages():
        for pat in ('nvidia/cublas/lib/libcublasLt.so.12', 'nvidia/cublas/lib/libcublas.so.12',
                    'nvidia/cudnn/lib/libcudnn*.so.9'):
            for lib in sorted(glob.glob(os.path.join(sp, pat))):
                ctypes.CDLL(lib, mode=ctypes.RTLD_GLOBAL)
    import jiwer
    from faster_whisper import WhisperModel
    m = WhisperModel(model_name, device='cuda', compute_type='float16',
                     download_root=str(CACHE / 'faster-whisper'))
    hyps = []
    for p in paths:
        segs, _ = m.transcribe(str(p), language='en', beam_size=5)
        hyps.append(' '.join(s.text.strip() for s in segs))
    nr = [normalize_text(r) for r in refs]
    nh = [normalize_text(h) for h in hyps]
    return jiwer.wer(nr, nh), hyps


def _peak_mb():
    import torch
    return torch.cuda.max_memory_allocated() / 2**20 if torch.cuda.is_available() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['align', 'targets', 'score', 'wer', 'demo', 'gaps'])
    ap.add_argument('--backbone', required=True)
    ap.add_argument('--kind', default='default')
    a = ap.parse_args()
    d = DATA_DIR / a.backbone
    d.mkdir(parents=True, exist_ok=True)
    if a.cmd == 'align':
        t0 = time.time()
        al = [align_words(wav_path(a.backbone, a.kind, i), s) for i, s in enumerate(sentences_for(a.kind))]
        (d / f'align_{a.kind}.json').write_text(json.dumps(
            {'aligner': 'torchaudio.pipelines.MMS_FA', 'alignments': al,
             'peak_vram_mb_torch_allocated': _peak_mb(), 'wall_s': time.time() - t0}, indent=1))
        print('aligned', a.kind, 'peak MB', _peak_mb())
    elif a.cmd == 'targets':
        pre = 'dev_' if a.kind.startswith('dev') else ''
        al = json.loads((d / f'align_{pre}default.json').read_text())['alignments']
        (d / f'{pre}targets.json').write_text(json.dumps(build_targets(al, sentences_for(a.kind)), indent=1))
        print('targets written')
    elif a.cmd == 'score':
        pre = 'dev_' if a.kind.startswith('dev') else ''
        targets = json.loads((d / f'{pre}targets.json').read_text())
        ctl = json.loads((d / f'align_{pre}controlled.json').read_text())['alignments']
        dfl = json.loads((d / f'align_{pre}default.json').read_text())['alignments']
        rows_c, s_c = score(targets, ctl, 'controlled')
        _, s_n = score(targets, dfl, 'default (null)')
        if pre:
            for r in rows_c:
                print(r['kind'], r['sentence'], r['word_index'], r['word'], round(r['target_ms']),
                      round(r['observed_ms']), round(r['rel_err'], 3))
            print('DEV', s_c, 'null', s_n)
            return
        passed = (s_c['E_dur'] <= THRESHOLD and s_c['E_pause'] <= THRESHOLD
                  and s_c['E_dur'] < s_n['E_dur'] and s_c['E_pause'] < s_n['E_pause'])
        csv = CODE_DIR / 'gate0_words.csv'
        header = 'backbone,sentence,word_index,word,target_ms,observed_ms,rel_err,kind\n'
        old = []
        if csv.exists():
            old = [ln for ln in csv.read_text().splitlines()[1:] if not ln.startswith(a.backbone + ',')]
        new = [f"{a.backbone},{r['sentence']},{r['word_index']},{r['word']},{r['target_ms']:.1f},"
               f"{r['observed_ms']:.1f},{r['rel_err']:.4f},{r['kind']}" for r in rows_c]
        csv.write_text(header + '\n'.join(old + new) + '\n')
        summ_p = CODE_DIR / 'gate0_summary.json'
        summ = json.loads(summ_p.read_text()) if summ_p.exists() else {}
        entry = summ.get(a.backbone, {})
        entry.update({'controlled': s_c, 'null_reference': s_n, 'threshold': THRESHOLD,
                      'pass': passed, 'aligner': 'torchaudio.pipelines.MMS_FA'})
        summ[a.backbone] = entry
        summ_p.write_text(json.dumps(summ, indent=1))
        print(json.dumps(entry, indent=1))
    elif a.cmd == 'demo':
        demo_measure(a.backbone)
    elif a.cmd == 'gaps':
        gap_levels(a.backbone, a.kind)
    elif a.cmd == 'wer':
        paths = [wav_path(a.backbone, a.kind, i) for i in range(len(SENTENCES))]  # registered set only
        w, hyps = whisper_wer(paths, SENTENCES)
        peak = _peak_mb()
        (d / f'wer_{a.kind}.json').write_text(json.dumps(
            {'whisper': f'faster-whisper {WHISPER_MODEL} fp16', 'wer': w, 'hyps': hyps}, indent=1))
        summ_p = CODE_DIR / 'gate0_summary.json'
        summ = json.loads(summ_p.read_text()) if summ_p.exists() else {}
        summ.setdefault(a.backbone, {})[f'wer_{a.kind}'] = w
        summ[a.backbone]['whisper'] = f'faster-whisper {WHISPER_MODEL} fp16 (CTranslate2)'
        summ_p.write_text(json.dumps(summ, indent=1))
        print('WER', a.kind, w, 'torch peak MB (n/a for CTranslate2):', peak)
        for h in hyps:
            print(' ', h)


if __name__ == '__main__':
    main()
