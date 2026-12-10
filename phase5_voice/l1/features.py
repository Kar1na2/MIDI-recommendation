"""L1 rhythm features at Lite resolution (prereg 5b + 5c "Lite feature resolution") and the 5c bias report.
Per kept word (5c agreement): beat position on the auto grid, metrical strength class at 8th-note
resolution, duration and rest-after in 8th notes, syllables; per line: syllables per beat; meter-only
expectation (5b) and deviations, reported at 8th-note resolution (0.5 beat). No sub-16th microtiming.
Writes <voice_data>/l1/features/<id>.json (no lyric text), phase5_voice/l1/features_summary.json,
phase5_voice/l1/bias_report.json."""
import bisect, csv, json, statistics, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase3_pipeline.pipeline.beats import select_grid  # noqa: E402
import cmudict, pyphen  # noqa: E402

HERE = Path(__file__).resolve().parent
CMU = cmudict.dict(); PY = pyphen.Pyphen(lang='en_US')
EIGHTH = 0.5  # beats


def q8(x):
    return None if x is None else round(x / EIGHTH) * EIGHTH


def syllables(tok):
    t = tok.strip("'")
    if t in CMU:
        ph = CMU[t][0]
        return [int(p[-1]) for p in ph if p[-1].isdigit()], 'cmudict'
    n = max(1, len(PY.inserted(t).split('-')))
    return [1] + [0] * (n - 1), 'pyphen'


class Grid:
    def __init__(self, g):
        self.bt = g['beat_times']; self.bar = g['beat_bar_indices']
        self.bpm = g.get('estimated_bpm')
        self.first = {}; self.size = defaultdict(int)
        for i, b in enumerate(self.bar):
            if b >= 0:
                self.first.setdefault(b, i); self.size[b] += 1

    def pos(self, t):
        i = bisect.bisect_right(self.bt, t) - 1
        if i < 0 or i + 1 >= len(self.bt):
            return None
        return i + (t - self.bt[i]) / (self.bt[i + 1] - self.bt[i])

    def strength8(self, p):
        """Strength class at 8th resolution: 1.0 beat 1, 0.75 beat 3 of 4-beat bars, 0.5 other beats
        (pickup beats included), 0.25 8th offbeats."""
        s = q8(p); k = int(np.floor(s + 1e-9))
        if abs(s - k) > 1e-9:
            return 0.25
        k = min(max(k, 0), len(self.bar) - 1)
        b = self.bar[k]
        if b < 0:
            return 0.5
        inbar = k - self.first[b]
        if inbar == 0:
            return 1.0
        if inbar == 2 and self.size[b] == 4:
            return 0.75
        return 0.5

    def strong_beats(self):
        return [i for i in range(len(self.bt))]  # every beat has strength >= 0.5


def expectation(words, grid):
    """5b meter-only expectation for one line. words: dicts with onset/end (beats) and syl (stress list)."""
    if len(words) < 1:
        return
    a, b = words[0]['on_b'], words[-1]['end_b']
    n = sum(len(w['syl']) for w in words)
    if n == 0 or b <= a:
        return
    slot = (b - a) / n; k = 0
    for w in words:
        e_on = a + k * slot
        if w['syl'] and w['syl'][0] == 1:
            e_on = float(round(e_on))  # nearest beat (all beats have strength >= 0.5)
        w['exp_on_b'] = e_on; w['exp_end_b'] = e_on + len(w['syl']) * slot
        k += len(w['syl'])
    for j, w in enumerate(words):
        w['exp_rest_b'] = (words[j + 1]['exp_on_b'] - w['exp_end_b']) if j + 1 < len(words) else 0.0
        w['dev_on'] = w['on_b'] - w['exp_on_b']
        w['dev_dur'] = (w['end_b'] - w['on_b']) - (w['exp_end_b'] - w['exp_on_b'])
        w['dev_rest'] = w['rest_b'] - w['exp_rest_b']
        w['dev_strength'] = grid.strength8(w['on_b']) - grid.strength8(w['exp_on_b'])


def build(words, grid, key_on, key_end):
    lines = defaultdict(list)
    for w in words:
        lines[(w['section_id'], w['line'])].append(w)
    out = []
    for (sid, ln), ws in lines.items():
        ws.sort(key=lambda w: w['word'])
        rows = []
        for w in ws:
            on, en = grid.pos(w[key_on]), grid.pos(w[key_end])
            if on is None or en is None:
                continue
            rows.append({'section_id': sid, 'line': ln, 'word': w['word'], 'on_b': on, 'end_b': max(en, on),
                         'syl': w['syl'], 'syl_src': w['syl_src']})
        for j, r in enumerate(rows):
            r['rest_b'] = max(0.0, rows[j + 1]['on_b'] - r['end_b']) if j + 1 < len(rows) else 0.0
        expectation(rows, grid)
        span = (rows[-1]['end_b'] - rows[0]['on_b']) if rows else 0
        spb = sum(len(r['syl']) for r in rows) / span if span > 0 else None
        for r in rows:
            r['line_syll_per_beat'] = spb
        out.extend(rows)
    return out


def lite(r, grid):
    """Lite-resolution feature vector (8th notes; no sub-16th timing)."""
    return {'section_id': r['section_id'], 'line': r['line'], 'word': r['word'],
            'pos_8th': q8(r['on_b']), 'strength_8th': grid.strength8(r['on_b']),
            'dur_8ths': q8(r['end_b'] - r['on_b']) / EIGHTH, 'rest_after_8ths': q8(r['rest_b']) / EIGHTH,
            'n_syll': len(r['syl']), 'stressed_first': bool(r['syl'] and r['syl'][0] == 1),
            'syl_src': r['syl_src'], 'line_syll_per_beat': r['line_syll_per_beat'],
            **{k: (q8(r[k]) if r.get(k) is not None else None) for k in ('dev_on', 'dev_dur', 'dev_rest')},
            'dev_strength': r.get('dev_strength')}


def spread(x):
    x = [v for v in x if v is not None]
    if len(x) < 2:
        return None
    q = np.percentile(x, [25, 75])
    return {'n': len(x), 'sd': float(np.std(x, ddof=1)), 'iqr': float(q[1] - q[0])}


def main():
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    root = Path(repo_path('voice_data')).parents[1]
    out_dir = repo_path('voice_data', 'l1/features'); out_dir.mkdir(parents=True, exist_ok=True)
    brk = {}
    style_of = {}
    # rap/sung per section from the 5c step-1 rule (syllables per second of aligned span >= 4.0)
    allk, allm = [], []
    bias_rows = []
    syl_src = defaultdict(int)
    for f in sorted(repo_path('voice_data', 'l1/align').glob('*.json')):
        d = json.loads(f.read_text()); tid = d['track_id']
        ag = json.loads(repo_path('voice_data', 'l1/agreed', f.name).read_text())['words']
        bd = json.loads((root / inv[tid]['path_folder'] / 'beats.json').read_text())['data']
        grid = Grid(select_grid(bd, 'auto', bd.get('beats_per_bar', 4)))
        bysec = defaultdict(list)
        for w in d['words']:
            bysec[w['section_id']].append(w)
        for sid, ws in bysec.items():
            timed = [w for w in ws if w.get('start') is not None]
            span = (max(w['end'] for w in timed) - min(w['start'] for w in timed)) if timed else 0
            n = sum(len(syllables(w['token'])[0]) for w in ws if w.get('token'))
            style_of[(tid, sid)] = 'unknown' if span <= 0 else 'rap' if n / span >= 4.0 else 'sung'
        kept, mms = [], []
        for w, a in zip(d['words'], ag, strict=True):
            if not w.get('token'):
                continue
            s, src = syllables(w['token'])
            base = {'section_id': w['section_id'], 'line': w['line'], 'word': w['word'], 'syl': s, 'syl_src': src}
            if a['status'] == 'kept':
                kept.append({**base, 'on': a['start'], 'end': a['end']}); syl_src[src] += 1
            if w.get('start') is not None:
                mms.append({**base, 'on': w['start'], 'end': w['end']})
            if w.get('start') is not None:
                p = grid.pos(w['start'])
                bias_rows.append({'tid': tid, 'artist': inv[tid]['artist'], 'style': style_of[(tid, w['section_id'])],
                                  'bpm': grid.bpm, 'strength': grid.strength8(p) if p is not None else None,
                                  'kept': a['status'] == 'kept'})
        fk = build(kept, grid, 'on', 'end'); fm = build(mms, grid, 'on', 'end')
        allk += fk; allm += fm
        (out_dir / f.name).write_text(json.dumps({'track_id': tid, 'resolution': '8th note',
                                                  'words': [lite(r, grid) for r in fk]}) + '\n')
    # bias report
    def rate(key, rows=bias_rows):
        g = defaultdict(lambda: [0, 0])
        for r in rows:
            g[r[key]][0] += 1; g[r[key]][1] += r['kept']
        return {str(k): {'words': n, 'kept_rate': k_ / n} for k, (n, k_) in sorted(g.items(), key=lambda kv: str(kv[0]))}
    bpms = sorted({r['bpm'] for r in bias_rows if r['bpm']})
    t1, t2 = np.percentile([r['bpm'] for r in bias_rows if r['bpm']], [100 / 3, 200 / 3])
    for r in bias_rows:
        r['tempo'] = 'low' if r['bpm'] < t1 else 'mid' if r['bpm'] < t2 else 'high'
    song = rate('tid'); art = rate('artist')
    sr = [v['kept_rate'] for v in song.values()]
    bias = {'prereg': 'phase5_voice/prereg.md 5c bias report', 'words_with_mms_onset': len(bias_rows),
            'by_style': rate('style'), 'by_tempo_tertile': rate('tempo'),
            'tempo_tertile_cuts_bpm': [float(t1), float(t2)], 'by_metrical_strength_8th': rate('strength'),
            'by_song_kept_rate_quantiles': [float(x) for x in np.percentile(sr, [0, 10, 25, 50, 75, 90, 100])],
            'songs_kept_rate_below_0.5': sum(1 for x in sr if x < 0.5), 'songs': len(sr),
            'artists': len(art),
            'artists_kept_rate_quantiles': [float(x) for x in np.percentile([v['kept_rate'] for v in art.values()], [0, 25, 50, 75, 100])],
            'deviation_spread_beats_unrounded': {k: {'kept': spread([r.get(k) for r in allk]),
                                                     'all_mms_onset_words': spread([r.get(k) for r in allm])}
                                                 for k in ('dev_on', 'dev_dur', 'dev_rest', 'dev_strength')},
            'by_song': song, 'by_artist': art}
    (HERE / 'bias_report.json').write_text(json.dumps(bias, indent=1))
    summ = {'kept_words_with_features': len(allk), 'songs': len(list(out_dir.glob('*.json'))),
            'syllable_source': dict(syl_src), 'resolution': '8th note (0.5 beat)',
            'lite_features': ['pos_8th', 'strength_8th', 'dur_8ths', 'rest_after_8ths', 'n_syll',
                              'stressed_first', 'line_syll_per_beat', 'dev_on', 'dev_dur', 'dev_rest', 'dev_strength']}
    (HERE / 'features_summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))
    print(json.dumps({k: bias[k] for k in ('by_style', 'by_tempo_tertile', 'by_metrical_strength_8th',
                                            'by_song_kept_rate_quantiles', 'songs_kept_rate_below_0.5',
                                            'artists', 'artists_kept_rate_quantiles', 'deviation_spread_beats_unrounded')}, indent=1))


if __name__ == '__main__':
    main()
