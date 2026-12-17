"""F3 dev scores on the 60 F2 sentences: arousal/valence direction vs A, focus, UTMOS (WER with --wer). voice-eval venv.
Metric code is l3/evaluate.py's (SER model, phones, prominence); F0 max by pYIN as there, in parallel processes."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; R = HERE.parents[1]
sys.path[:0] = [str(R), str(R / 'phase5_voice/l2'), str(R / 'phase5_voice/l3')]
from phase1_recommendation.paths import repo_path  # noqa: E402


def parts_of(a):
    import librosa, soundfile as sf, evaluate as L3
    path, words, spans = a
    x, sr = sf.read(path, dtype='float32'); hop = int(0.01 * sr)
    f0, vf, _ = librosa.pyin(x.astype(np.float64), fmin=65, fmax=500, sr=sr, hop_length=hop); ft = librosa.times_like(f0, sr=sr, hop_length=hop)
    w = int(0.02 * sr); n = 1 + max(0, (len(x) - w) // hop)
    fr = np.lib.stride_tricks.sliding_window_view(x, w)[::hop][:n].astype(np.float64)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12); c = (np.arange(n) * hop + w / 2) / sr
    out = []
    for (s, e), wd in zip(spans, words, strict=True):
        m = (ft >= s) & (ft <= e) & vf & np.isfinite(f0); q = (c >= s) & (c <= e)
        out.append({'dur_per_phone': (e - s) / L3.phones(wd), 'f0_max_st': float(12 * np.log2(f0[m].max() / 100)) if m.any() else None,
                    'rms_db': float(db[q].mean()) if q.any() else None})
    return out


def main(names, wer):
    import evaluate as L3
    L3.set_cache()
    import torch, torchaudio, soundfile as sf
    from phase5_voice.phase0.gate0 import _fa, normalize_text
    from textfeat import tok
    S = json.loads((R / 'phase5_voice/f2/test_sentences.json').read_text())
    A = {r['id']: r for r in json.loads(repo_path('voice_data', 'f2', 'measures_A.json').read_text())}
    fa = _fa(); proc, ser = L3.ser_model(); lab = ser.config.id2label
    mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True).to('cuda').eval()
    if wer:
        import jiwer
        from faster_whisper import WhisperModel
        asr = WhisperModel('large-v3', device='cuda', compute_type='float16')
    with ProcessPoolExecutor(10) as ex:
        for name in names:
            rows, jobs = [], []
            for s in S:
                path = str(repo_path('voice_audio', 'f3dev', name, f"{s['id']}.wav")); x, sr = sf.read(path, dtype='float32')
                x16 = torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000); words = s['text'].split(' ')
                with torch.inference_mode():
                    em, _ = fa['model'](x16.to('cuda'))
                    sp = fa['aligner'](em[0], fa['tok']([tok(w).replace("'", '') or 'a' for w in words]))
                    iv = proc(x16[0].numpy(), sampling_rate=16000, return_tensors='pt')['input_values'].to('cuda')
                    o = ser(iv)[1][0].cpu().numpy(); ms = float(mos(x16.to('cuda'), 16000)[0])
                q = x16.shape[1] / em.shape[1] / 16000
                r = {'id': s['id'], 'ser': {lab[i]: float(o[i]) for i in range(len(o))}, 'mos': ms}
                if wer:
                    h = normalize_text(' '.join(g.text for g in asr.transcribe(x16[0].numpy(), language='en', beam_size=5)[0]))
                    r['wer'] = jiwer.wer(normalize_text(s['text']), h) if h else 1.0
                rows.append(r); jobs.append((path, words, [(a[0].start * q, a[-1].end * q) for a in sp]))
            foc = [int(np.argmax(L3.prominence(p))) for p in ex.map(parts_of, jobs)]
            res = {'name': name, 'focus_U': sum(f == s['focus_index'] for f, s in zip(foc, S) if s['set'] == 'U'),
                   'focus_M': sum(f == s['focus_index'] for f, s in zip(foc, S) if s['set'] == 'M'),
                   'mos': round(float(np.mean([r['mos'] for r in rows])), 3)}
            for dim in ('arousal', 'valence'):
                k = [np.sign(r['ser'][dim] - A[s['id']]['ser'][dim]) == np.sign(s[dim]) for r, s in zip(rows, S) if abs(s[dim]) >= .25]
                res[dim] = f'{sum(k)}/{len(k)}'
            if wer:
                res['wer'] = round(float(np.mean([r['wer'] for r in rows])), 4)
            print(json.dumps(res), flush=True)
            with open(repo_path('voice_data', 'f3', 'dev_scores.jsonl'), 'a') as f:
                f.write(json.dumps({**res, 'rows': rows, 'focus': foc}) + '\n')


if __name__ == '__main__':
    main([a for a in sys.argv[1:] if a != '--wer'], '--wer' in sys.argv)
