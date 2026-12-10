"""Prereg 5c step 2: second aligner. WhisperX forced alignment (default English wav2vec2 model)
on the same stems/vocals.wav, text and windows as the 5b MMS_FA alignment.
Reads <voice_data>/l1/align/<id>.json; writes <voice_data>/l1/align_wx/<id>.json (word indices and
times only, no lyric text) and phase5_voice/l1/align_wx_summary.json."""
import csv, json, os, sys, time
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402

HERE = Path(__file__).resolve().parent
IN_DIR = repo_path('voice_data', 'l1/align')
OUT_DIR = repo_path('voice_data', 'l1/align_wx')


def main():
    import torch, whisperx
    if not torch.cuda.is_available():
        raise RuntimeError('5c step 2 runs on the GPU; CUDA not available')
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    model, meta = whisperx.load_align_model(language_code='en', device='cuda')
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summ = {'aligner': f"whisperx {whisperx.__version__ if hasattr(whisperx, '__version__') else ''} load_align_model('en')",
            'align_model': type(model).__name__, 'songs': {}, 'group_count_mismatch': 0}
    t0 = time.time()
    files = sorted(IN_DIR.glob('*.json'))
    for n, f in enumerate(files, 1):
        d = json.loads(f.read_text()); tid = d['track_id']
        audio = whisperx.load_audio(str(Path(repo_path('voice_data')).parents[1] / inv[tid]['path_folder'] / 'stems' / 'vocals.wav'))
        secs = {s['section_id']: s for s in d['sections'] if s.get('status') == 'ok'}
        groups = defaultdict(list)
        for i, w in enumerate(d['words']):
            s = secs[w['section_id']]
            key = (w['section_id'], 0 if s['mode'] == 'section' else w['line'])
            groups[key].append(i)
        out = [None] * len(d['words'])
        mism = 0
        for (sid, li), idx in groups.items():
            win = secs[sid]['windows'][li]
            text = ' '.join(d['words'][i]['raw'] for i in idx)
            try:
                res = whisperx.align([{'start': float(win[0]), 'end': float(win[1]), 'text': text}],
                                     model, meta, audio, 'cuda', return_char_alignments=False,
                                     interpolate_method='ignore')
                ws = [w for seg in res['segments'] for w in seg.get('words', [])]
            except Exception as e:  # recorded per group, never patched
                for i in idx:
                    out[i] = {'wx_status': 'wx_failed', 'error': str(e)[:120]}
                continue
            if len(ws) != len(idx):
                mism += 1
                for i in idx:
                    out[i] = {'wx_status': 'wx_count_mismatch'}
                continue
            for i, w in zip(idx, ws):
                if 'start' in w and 'end' in w:
                    out[i] = {'wx_status': 'timed', 'start': float(w['start']), 'end': float(w['end']),
                              'score': float(w.get('score', 'nan'))}
                else:
                    out[i] = {'wx_status': 'no_time'}
        (OUT_DIR / f'{tid}.json').write_text(json.dumps({'track_id': tid, 'words': out}) + '\n')
        c = defaultdict(int)
        for o in out:
            c[o['wx_status']] += 1
        summ['songs'][tid] = dict(c); summ['group_count_mismatch'] += mism
        print(f'{n}/{len(files)} {tid} {dict(c)} mism={mism} {time.time() - t0:.0f}s', flush=True)
    tot = defaultdict(int)
    for c in summ['songs'].values():
        for k, v in c.items():
            tot[k] += v
    summ['totals'] = dict(tot); summ['seconds'] = round(time.time() - t0)
    summ['peak_vram_mb'] = round(torch.cuda.max_memory_allocated() / 2**20)
    (HERE / 'align_wx_summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ['totals']), summ['seconds'], flush=True)


if __name__ == '__main__':
    main()
