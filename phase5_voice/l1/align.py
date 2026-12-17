"""L1 step 1: re-align lyric words on the vocal stem with torchaudio MMS_FA (prereg 5, 5b).

Run with the voice-eval venv from the repo root:
    /home/usr/venvs/voice-eval/bin/python -B -m phase5_voice.l1.align [--songs ID ...]

Reads (read-only): phase5_voice/inventory/per_song.csv, each song's lyrics.json,
whisperx.json / lrclib.json and stems/vocals.wav, and phase4 round-2 sections.json.
Writes per-song word alignments (contain lyric words: ignored dir) to
<voice_data>/l1/align/<track_id>.json and a summary without lyric text to
phase5_voice/l1/align_summary.json.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase3_pipeline.pipeline.lrclib import parse_lrc  # noqa: E402

INVENTORY = ROOT / 'phase5_voice' / 'inventory' / 'per_song.csv'
OUT_DIR = repo_path('voice_data', 'l1/align')
SUMMARY = ROOT / 'phase5_voice' / 'l1' / 'align_summary.json'
CACHE = repo_path('voice_model_cache')

CONF_THRESHOLD = 0.50      # prereg 5: drop words below this
PAD_S = 0.25               # prereg 5b: WhisperX window padding
ALLOWED = set("abcdefghijklmnopqrstuvwxyz'")


def english_cohort():
    with INVENTORY.open(encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if r['language'] == 'en' and r['vocal'] == 'True']
    return sorted(rows, key=lambda r: r['track_id'])


def load(path):
    with open(path, encoding='utf-8-sig') as f:
        return json.load(f)


def timed_rows(rows, start, end):
    """Round-1 rule (phase4_emotion/emotion/prepare_inputs.py:timed_text), keeping the row."""
    return [r for r in rows if r.get('text') and r.get('start_s') is not None
            and start <= float(r['start_s']) < end and str(r['text']).strip()]


def token_of(raw):
    s = raw.replace('’', "'").replace('‘', "'")
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    tok = ''.join(c for c in s if c in ALLOWED)
    return tok if any(c.isalpha() for c in tok) else ''


def section_plan(folder, r2_sections, lyrics_sections):
    """Yield per section: dict(section_id, mode, lines=[{text, window}], status)."""
    plans = []
    for i, sec in enumerate(lyrics_sections):
        sid = f'lyric-{i:04d}'
        r2 = r2_sections.get(sid)
        if r2 is None:
            plans.append({'section_id': sid, 'status': 'not_in_round2'}); continue
        if not r2.get('has_text'):
            plans.append({'section_id': sid, 'status': 'no_text'}); continue
        a, b = r2.get('start_s'), r2.get('end_s')
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float)) and b > a):
            plans.append({'section_id': sid, 'status': 'no_window'}); continue
        src = r2.get('text_source')
        if src == 'lrclib_synced':
            rows = timed_rows(parse_lrc(load(folder / 'lrclib.json').get('syncedLyrics') or ''), a, b)
            mode = 'section'
        elif src in ('whisperx.json', 'pilot_whisperx.json'):
            rows = timed_rows(load(folder / src).get('lines') or [], a, b)
            mode = 'line'
        else:
            plans.append({'section_id': sid, 'status': f'text_source_{src}'}); continue
        texts = [str(r['text']).strip() for r in rows]
        digest = hashlib.sha256('\n'.join(texts).encode('utf-8')).hexdigest() if texts else None
        if digest != r2.get('text_sha256'):
            plans.append({'section_id': sid, 'status': 'hash_mismatch'}); continue
        lines = []
        for j, r in enumerate(rows):
            if mode == 'section':
                win = (a, b)
            else:
                s0, e0 = float(r['start_s']), float(r['end_s'])
                lo, hi = max(a, s0 - PAD_S), min(b, e0 + PAD_S)
                if j > 0:
                    lo = max(lo, min((float(rows[j - 1]['end_s']) + s0) / 2, s0))
                if j + 1 < len(rows):
                    hi = min(hi, max((e0 + float(rows[j + 1]['start_s'])) / 2, e0))
                win = (lo, hi)
            lines.append({'text': texts[j], 'window': win})
        plans.append({'section_id': sid, 'status': 'ok', 'mode': mode, 'start_s': a, 'end_s': b,
                      'text_source': src, 'lines': lines})
    return plans


class Aligner:
    def __init__(self):
        os.environ['TORCH_HOME'] = str(CACHE / 'torch')
        os.environ['HF_HOME'] = str(CACHE / 'hf')
        import torch
        import torchaudio
        self.torch, self.ta = torch, torchaudio
        self.bundle = torchaudio.pipelines.MMS_FA
        self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        if self.dev != 'cuda':
            raise RuntimeError('prereg 5: alignment runs on the GPU; CUDA not available')
        self.model = self.bundle.get_model(with_star=False).to(self.dev).eval()
        self.tok = self.bundle.get_tokenizer()
        self.align = self.bundle.get_aligner()
        self.sr = self.bundle.sample_rate

    def load(self, path):
        wav, sr = self.ta.load(str(path))
        wav = wav.mean(0, keepdim=True)
        if sr != self.sr:
            wav = self.ta.functional.resample(wav, sr, self.sr)
        return wav

    def words(self, wav, window, tokens):
        """Align tokens (non-empty strings) inside window; returns list of (start, end, conf)."""
        torch = self.torch
        a = max(0, int(window[0] * self.sr)); b = min(wav.shape[1], int(math.ceil(window[1] * self.sr)))
        seg = wav[:, a:b]
        with torch.inference_mode():
            emission, _ = self.model(seg.to(self.dev))
            spans = self.align(emission[0], self.tok(tokens))
        ratio = seg.shape[1] / emission.shape[1] / self.sr
        out = []
        for sp in spans:
            n = sum(len(s) for s in sp)
            out.append((a / self.sr + sp[0].start * ratio, a / self.sr + sp[-1].end * ratio,
                        float(sum(s.score * len(s) for s in sp) / n)))
        return out


def align_song(al, row):
    folder = ROOT / row['path_folder']
    lyrics = load(folder / 'lyrics.json')['data']
    r2 = {s['section_id']: s for s in load(ROOT / row['path_sections'])['sections']}
    plans = section_plan(folder, r2, lyrics.get('sections') or [])
    wav = al.load(folder / 'stems' / 'vocals.wav')
    words = []
    for p in plans:
        if p['status'] != 'ok':
            continue
        groups = ([list(range(len(p['lines'])))] if p['mode'] == 'section'
                  else [[j] for j in range(len(p['lines']))])
        for g in groups:
            items = []
            for j in g:
                for k, raw in enumerate(p['lines'][j]['text'].split()):
                    items.append({'section_id': p['section_id'], 'line': j, 'word': k,
                                  'raw': raw, 'token': token_of(raw)})
            alignable = [it for it in items if it['token']]
            status_fail = None
            if alignable:
                try:
                    res = al.words(wav, p['lines'][g[0]]['window'], [it['token'] for it in alignable])
                except RuntimeError as e:  # CTC needs enough frames; recorded, never patched
                    status_fail = f'align_failed: {str(e)[:120]}'
                else:
                    for it, (s, e, c) in zip(alignable, res):
                        it.update(start=s, end=e, conf=c,
                                  status='kept' if c >= CONF_THRESHOLD else 'dropped_conf')
            for it in items:
                if not it['token']:
                    it['status'] = 'unalignable'
                elif status_fail:
                    it['status'] = 'align_failed'; it['error'] = status_fail
            words.extend(items)
    sec_status = {}
    for p in plans:
        sec_status[p['status']] = sec_status.get(p['status'], 0) + 1
    sections = [{k: v for k, v in p.items() if k != 'lines'} |
                ({'n_lines': len(p['lines']), 'windows': [l['window'] for l in p['lines']]}
                 if p['status'] == 'ok' else {}) for p in plans]
    return {'track_id': row['track_id'], 'aligner': 'torchaudio.pipelines.MMS_FA (with_star=False)',
            'conf_threshold': CONF_THRESHOLD, 'sections': sections, 'section_status': sec_status,
            'words': words}


def counts(words):
    c = {}
    for w in words:
        c[w['status']] = c.get(w['status'], 0) + 1
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--songs', nargs='*')
    ap.add_argument('--no-summary', action='store_true')
    args = ap.parse_args()
    rows = english_cohort()
    if args.songs:
        rows = [r for r in rows if r['track_id'] in set(args.songs)]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    al = Aligner()
    t0 = time.time()
    per_song = {}
    for n, row in enumerate(rows, 1):
        t = time.time()
        res = align_song(al, row)
        (OUT_DIR / f"{row['track_id']}.json").write_text(json.dumps(res, ensure_ascii=False) + '\n',
                                                         encoding='utf-8')
        c = counts(res['words'])
        per_song[row['track_id']] = {'words': c, 'sections': res['section_status']}
        total = sum(c.values()) or 1
        print(f"[{n}/{len(rows)}] {row['track_id']} words={sum(c.values())} kept={c.get('kept', 0)} "
              f"({c.get('kept', 0) / total:.0%}) {time.time() - t:.1f}s elapsed={time.time() - t0:.0f}s",
              flush=True)
    if args.no_summary or args.songs:
        return
    tot, secs = {}, {}
    for v in per_song.values():
        for k, x in v['words'].items():
            tot[k] = tot.get(k, 0) + x
        for k, x in v['sections'].items():
            secs[k] = secs.get(k, 0) + x
    n_all = sum(tot.values())
    dropped = n_all - tot.get('kept', 0)
    summary = {'songs': len(rows), 'words_total': n_all, 'word_status': tot, 'section_status': secs,
               'dropped_fraction': dropped / n_all if n_all else None,
               'stop_rule_40pct': (dropped / n_all > 0.40) if n_all else None,
               'songs_with_kept_words': sum(1 for v in per_song.values() if v['words'].get('kept')),
               'per_song': per_song, 'wall_s': time.time() - t0}
    SUMMARY.write_text(json.dumps(summary, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'per_song'}, indent=1))


if __name__ == '__main__':
    main()
