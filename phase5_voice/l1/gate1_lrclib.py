"""Prereg 5d: Gate 1 on LRCLIB word starts (held-out offset, kept vs dropped, chance baseline, CIs).
Reads lrclib.json (lyricsfile word starts; text used only in memory for line matching), beats.json,
<voice_data>/l1/align and l1/agreed. Writes phase5_voice/l1/gate1_lrclib.json (no lyric text)."""
import bisect, csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase3_pipeline.pipeline.beats import select_grid  # noqa: E402

HERE = Path(__file__).resolve().parent
TOL, SHIFT, DUR_TOL = 0.25, 0.37, 2.0


def tok(s):
    t = re.sub(r"[^a-z']", '', str(s).lower().replace('’', "'"))
    return t if any(c.isalpha() for c in t) else ''


def bpos(bt, t):
    i = bisect.bisect_right(bt, t) - 1
    if i < 0 or i + 1 >= len(bt):
        return None
    return i + (t - bt[i]) / (bt[i + 1] - bt[i])


def main(agreed='l1/agreed', out_name='gate1_lrclib.json', prereg='phase5_voice/prereg.md section 5d'):
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    root = Path(repo_path('voice_data')).parents[1]
    ids = sorted(f.stem for f in repo_path('voice_data', 'l1/align').glob('*.json'))
    cand = [t for t in ids if int(inv[t]['n_words_timed'] or 0) > 0]
    cnt = Counter(); qual = []; per_song = {}; rows = []
    rng = np.random.default_rng(20261210)
    for t in cand:
        lr = json.loads((root / inv[t]['path_lrclib']).read_text())
        bd = json.loads((root / inv[t]['path_beats']).read_text())['data']
        dur_ok = lr.get('duration') is not None and abs(float(lr['duration']) - float(bd['duration_s'])) <= DUR_TOL
        if not dur_ok:
            cnt['songs_duration_mismatch'] += 1
            continue
        qual.append(t)
        bt = select_grid(bd, 'auto', bd.get('beats_per_bar', 4))['beat_times']
        y = yaml.safe_load(lr['lyricsfile']) or {}
        lflines = [{'start': (l.get('start_ms') or 0) / 1000,
                    'toks': [tok(p) for w in (l.get('words') or []) for p in str(w.get('text', '')).split()],
                    'starts': [w['start_ms'] / 1000 if isinstance(w.get('start_ms'), (int, float)) else None
                               for w in (l.get('words') or []) for _ in str(w.get('text', '')).split()]}
                   for l in (y.get('lines') or [])]
        al = json.loads(repo_path('voice_data', 'l1/align', f'{t}.json').read_text())
        ag = json.loads(repo_path('voice_data', agreed, f'{t}.json').read_text())['words']
        secs = {s['section_id']: s for s in al['sections'] if s.get('status') == 'ok'}
        lines = defaultdict(list)
        for i, w in enumerate(al['words']):
            if secs[w['section_id']]['text_source'] == 'lrclib_synced':
                lines[(w['section_id'], w['line'])].append(i)
        used = set(); matched = []
        for (sid, ln), idx in sorted(lines.items(), key=lambda kv: (secs[kv[0][0]]['start_s'], kv[0][1])):
            s = secs[sid]
            toks = [tok(al['words'][i]['raw']) for i in idx]
            hit = next((j for j, L in enumerate(lflines) if j not in used
                        and s['start_s'] - 0.5 <= L['start'] < s['end_s'] and L['toks'] == toks), None)
            if hit is None:
                cnt['lines_unmatched'] += 1; continue
            used.add(hit)
            L = lflines[hit]
            if len(L['starts']) != len(idx):
                cnt['lines_count_mismatch'] += 1; continue
            for i, ls in zip(idx, L['starts']):
                w, a = al['words'][i], ag[i]
                if w.get('start') is None or ls is None:
                    cnt['words_no_onset'] += 1; continue
                matched.append((i, ls, w['start'], a))
        cnt['lines_matched'] += len(used)
        perm = rng.permutation(len(matched)); half = len(matched) // 2
        est = [matched[k] for k in perm[:half]]; test = [matched[k] for k in perm[half:]]
        if not est:
            per_song[t] = {'matched': len(matched), 'test': 0}; continue
        off = float(np.median([ls - mms for _, ls, mms, _ in est]))
        n = Counter()
        for i, ls, mms, a in test:
            kept = a['status'] == 'kept'
            on = a['start'] if kept else mms
            ref = bpos(bt, ls - off); p = bpos(bt, on)
            if ref is None or p is None:
                cnt['test_words_off_grid'] += 1; continue
            r = {'track_id': t, 'word_index': i, 'kind': 'kept' if kept else 'dropped',
                 'err_beats': abs(ref - p), 'pass': abs(ref - p) <= TOL}
            if kept:
                ps = bpos(bt, on + SHIFT)
                r['shift_pass'] = ps is not None and abs(ref - ps) <= TOL
            rows.append(r); n[r['kind']] += 1
        per_song[t] = {'matched': len(matched), 'estimation': len(est), 'offset_s': off, **dict(n)}

    def rate(rs, key='pass'):
        return sum(r[key] for r in rs) / len(rs) if rs else None
    K = [r for r in rows if r['kind'] == 'kept']; D = [r for r in rows if r['kind'] == 'dropped']
    songs = sorted({r['track_id'] for r in rows})
    by = defaultdict(lambda: {'kept': [], 'dropped': []})
    for r in rows:
        by[r['track_id']][r['kind']].append(r)
    b = np.random.default_rng(20261211); bk, bd_, bdiff = [], [], []
    for _ in range(2000):
        pick = b.choice(songs, size=len(songs), replace=True)
        kk = [r for s in pick for r in by[s]['kept']]; dd = [r for s in pick for r in by[s]['dropped']]
        if kk and dd:
            bk.append(rate(kk)); bd_.append(rate(dd)); bdiff.append(rate(kk) - rate(dd))
    ci = lambda x: [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
    kr, dr = rate(K), rate(D)
    gate = {'kept_rate': kr, 'kept_ci95': ci(bk), 'dropped_rate': dr, 'dropped_ci95': ci(bd_),
            'diff': kr - dr, 'diff_ci95': ci(bdiff),
            'criterion_i_kept_ge_0.90': kr >= 0.90,
            'criterion_ii_diff_ge_0.10_and_ci_low_gt_0': (kr - dr) >= 0.10 and ci(bdiff)[0] > 0}
    gate['pass'] = gate['criterion_i_kept_ge_0.90'] and gate['criterion_ii_diff_ge_0.10_and_ci_low_gt_0']
    # secondary 30-word sample
    s2 = np.random.default_rng(20261209)
    sec_songs = [str(x) for x in s2.choice(songs, size=min(10, len(songs)), replace=False)]
    sec = []
    for t in sec_songs:
        pool = by[t]['kept']
        for k in sorted(s2.choice(len(pool), size=min(3, len(pool)), replace=False)):
            sec.append(pool[int(k)])
    out = {'prereg': prereg, 'english_songs_with_word_starts': len(cand),
           'songs_qualifying_duration_2s': len(qual), 'songs_scored': len(songs), 'counts': dict(cnt),
           'test_words': {'kept': len(K), 'dropped': len(D)},
           'chance_baseline_kept_shift_0.37s': rate(K, 'shift_pass'),
           'kept_err_beats_median': float(np.median([r['err_beats'] for r in K])) if K else None,
           'dropped_err_beats_median': float(np.median([r['err_beats'] for r in D])) if D else None,
           'gate1': gate,
           'secondary_30': {'songs': sec_songs, 'n': len(sec), 'passed': sum(r['pass'] for r in sec)},
           'per_song': per_song}
    (HERE / out_name).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'per_song'}, indent=1))


if __name__ == '__main__':
    main()
