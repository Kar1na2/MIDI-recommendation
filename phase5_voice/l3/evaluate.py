"""L3 automatic metrics (prereg section 4 Lite + 4b). voice-eval venv, repo root:
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l3/evaluate.py measure A B D D0
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/l3/evaluate.py stats
measure -> <voice_data>/l3/measures_<sys>.json (per sentence: word spans, prominence parts, SER, MOS, ASR)
stats   -> phase5_voice/l3/results.json (no text)

Fixed here (section 4 leaves open): phone count = CMUdict first pronunciation phones, else letters;
F0 = librosa pYIN 65-500 Hz, 10 ms hop, max over voiced frames inside the aligned word span (st re
100 Hz); energy = mean frame RMS dB inside the span; prominence = mean of the available
within-utterance z-scores; ties -> lowest index. SER on 16 kHz mono; valence/arousal outputs
(0..1) compared as differences vs the A render of the same sentence. MOS = UTMOS22 strong
(SpeechMOS v1.2.0) on 16 kHz. WER = faster-whisper large-v3 fp16, Phase 0 normaliser.
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'phase5_voice' / 'l2'))
from phase1_recommendation.paths import repo_path  # noqa: E402

HERE = Path(__file__).resolve().parent
SENTS = json.loads((HERE / 'test_sentences.json').read_text())
AUD = repo_path('voice_audio', 'l3')
OUT = repo_path('voice_data', 'l3')
SER_ID = 'audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim'


def set_cache():
    from phase5_voice.phase0.gate0 import set_cache_env
    set_cache_env()


def phones(w):
    import cmudict
    from textfeat import tok
    t = tok(w).strip("'")
    d = phones.cmu = getattr(phones, 'cmu', None) or cmudict.dict()
    return len(d[t][0]) if t in d else max(1, len(t.replace("'", '')))


def ser_model():
    import torch, torch.nn as nn
    from transformers import Wav2Vec2Processor
    from transformers.models.wav2vec2.modeling_wav2vec2 import Wav2Vec2Model, Wav2Vec2PreTrainedModel

    class RegressionHead(nn.Module):
        def __init__(self, config):
            super().__init__()
            self.dense = nn.Linear(config.hidden_size, config.hidden_size)
            self.dropout = nn.Dropout(config.final_dropout)
            self.out_proj = nn.Linear(config.hidden_size, config.num_labels)

        def forward(self, x):
            return self.out_proj(self.dropout(torch.tanh(self.dense(self.dropout(x)))))

    class EmotionModel(Wav2Vec2PreTrainedModel):
        def __init__(self, config):
            super().__init__(config)
            self.config = config
            self.wav2vec2 = Wav2Vec2Model(config)
            self.classifier = RegressionHead(config)
            self.init_weights()

        def forward(self, input_values):
            h = self.wav2vec2(input_values)[0].mean(dim=1)
            return h, self.classifier(h)

    proc = Wav2Vec2Processor.from_pretrained(SER_ID)
    return proc, EmotionModel.from_pretrained(SER_ID).to('cuda').eval()


def measure(systems):
    set_cache()
    import torch, torchaudio, librosa, soundfile as sf
    from faster_whisper import WhisperModel
    from phase5_voice.phase0.gate0 import _fa, normalize_text
    from textfeat import tok
    import jiwer
    fa = _fa(); proc, ser = ser_model()
    mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True).to('cuda').eval()
    asr = WhisperModel('large-v3', device='cuda', compute_type='float16')
    labels = ser.config.id2label
    OUT.mkdir(parents=True, exist_ok=True)
    for sysname in systems:
        rows = []
        for s in SENTS:
            x, sr = sf.read(str(AUD / sysname / f"{s['id']}.wav"), dtype='float32')
            x = x if x.ndim == 1 else x.mean(1)
            x16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000)
            words = s['text'].split()
            with torch.inference_mode():
                em, _ = fa['model'](x16.to('cuda'))
                sp = fa['aligner'](em[0], fa['tok']([tok(w).replace("'", '') or 'a' for w in words]))
            ratio = x16.shape[1] / em.shape[1] / 16000
            spans = [(a[0].start * ratio, a[-1].end * ratio) for a in sp]
            f0, vflag, _ = librosa.pyin(x.astype(np.float64), fmin=65, fmax=500, sr=sr, hop_length=int(0.01 * sr))
            ft = librosa.times_like(f0, sr=sr, hop_length=int(0.01 * sr))
            w = int(0.02 * sr); h = int(0.01 * sr)
            n = 1 + max(0, (len(x) - w) // h)
            fr = np.lib.stride_tricks.sliding_window_view(x, w)[::h][:n].astype(np.float64)
            db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12); c = (np.arange(n) * h + w / 2) / sr
            parts = []
            for (a, b), wd in zip(spans, words):
                m = (ft >= a) & (ft <= b) & vflag & np.isfinite(f0)
                e = (c >= a) & (c <= b)
                parts.append({'dur_per_phone': (b - a) / phones(wd),
                              'f0_max_st': float(12 * np.log2(f0[m].max() / 100)) if m.any() else None,
                              'rms_db': float(db[e].mean()) if e.any() else None})
            with torch.inference_mode():
                iv = proc(x16[0].numpy(), sampling_rate=16000, return_tensors='pt')['input_values'].to('cuda')
                out = ser(iv)[1][0].cpu().numpy()
                mscore = float(mos(x16.to('cuda'), 16000)[0])
            segs, _ = asr.transcribe(x16[0].numpy(), language='en', beam_size=5)
            hyp = ' '.join(g.text for g in segs)
            rows.append({'id': s['id'], 'spans': spans, 'parts': parts,
                         'ser': {labels[i]: float(out[i]) for i in range(len(out))}, 'mos': mscore,
                         'wer': jiwer.wer(normalize_text(s['text']), normalize_text(hyp)) if normalize_text(hyp) else 1.0,
                         'hyp': hyp, 'dur_s': len(x) / sr})
        (OUT / f'measures_{sysname}.json').write_text(json.dumps(rows, indent=0))
        print('measured', sysname, len(rows))


def prominence(parts):
    keys = ['dur_per_phone', 'f0_max_st', 'rms_db']
    z = []
    for k in keys:
        v = np.array([np.nan if p[k] is None else p[k] for p in parts], float)
        ok = np.isfinite(v)
        if ok.sum() >= 2 and np.nanstd(v) > 0:
            z.append((v - np.nanmean(v)) / np.nanstd(v))
    Z = np.vstack(z)
    return np.nanmean(Z, axis=0)


if __name__ == '__main__':
    if sys.argv[1] == 'measure':
        measure(sys.argv[2:])
