"""Prereg 5c registered fallback: line-level layer (used because Gate 1 failed under 5c and 5d).
Per lyric line: pause before/after (beats, 8th resolution), line-final lengthening (last word duration /
median word duration of the line; lines with < 3 agreed words missing), syllables per beat.
Line onset/end: first/last word of the line if kept under 5c; else the WhisperX line window for
line-mode sections (flagged 'wx_window'); else missing. Writes <voice_data>/l1/lines/<id>.json and
phase5_voice/l1/line_features_summary.json (no lyric text)."""
import bisect, csv, json, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase3_pipeline.pipeline.beats import select_grid  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import syllables  # noqa: E402  (5b syllable rule)

HERE = Path(__file__).resolve().parent


def bpos(bt, t):
    if t is None:
        return None
    i = bisect.bisect_right(bt, t) - 1
    if i < 0 or i + 1 >= len(bt):
        return None
    return i + (t - bt[i]) / (bt[i + 1] - bt[i])


def q8(x):
    return None if x is None else round(x * 2) / 2


def main():
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    root = Path(repo_path('voice_data')).parents[1]
    out_dir = repo_path('voice_data', 'l1/lines'); out_dir.mkdir(parents=True, exist_ok=True)
    c = Counter(); feats = defaultdict(list)
    for f in sorted(repo_path('voice_data', 'l1/align').glob('*.json')):
        al = json.loads(f.read_text()); tid = al['track_id']
        ag = json.loads(repo_path('voice_data', 'l1/agreed', f.name).read_text())['words']
        bd = json.loads((root / inv[tid]['path_beats']).read_text())['data']
        bt = select_grid(bd, 'auto', bd.get('beats_per_bar', 4))['beat_times']
        secs = {s['section_id']: s for s in al['sections'] if s.get('status') == 'ok'}
        lines = defaultdict(list)
        for w, a in zip(al['words'], ag, strict=True):
            lines[(w['section_id'], w['line'])].append((w, a))
        out = []
        for (sid, ln), ws in sorted(lines.items(), key=lambda kv: (secs[kv[0][0]]['start_s'], kv[0][1])):
            ws.sort(key=lambda p: p[0]['word'])
            s = secs[sid]
            first, last = ws[0][1], ws[-1][1]
            if first['status'] == 'kept' and last['status'] == 'kept':
                on, en, src = first['start'], last['end'], 'kept_edges'
            elif s['mode'] == 'line':
                on, en, src = s['windows'][ln][0], s['windows'][ln][1], 'wx_window'
            else:
                on = en = None; src = 'missing'
            kept = [a for _, a in ws if a['status'] == 'kept']
            syl = sum(len(syllables(w['token'])[0]) for w, _ in ws if w.get('token'))
            b_on, b_en = bpos(bt, on), bpos(bt, en)
            span = (b_en - b_on) if b_on is not None and b_en is not None and b_en > b_on else None
            leng = None
            if len(kept) >= 3 and last['status'] == 'kept':
                durs = [(bpos(bt, a['end']) or 0) - (bpos(bt, a['start']) or 0) for a in kept]
                med = statistics.median(durs)
                if med > 0:
                    leng = durs[-1] / med
            out.append({'section_id': sid, 'line': ln, 'edge_source': src, 'on_b': b_on, 'end_b': b_en,
                        'n_words': len(ws), 'n_kept': len(kept), 'n_syll': syl,
                        'syll_per_beat': syl / span if span else None, 'final_lengthening': leng})
            c[src] += 1
        bysec = defaultdict(list)
        for r in out:
            bysec[r['section_id']].append(r)
        for rs in bysec.values():
            for j, r in enumerate(rs):
                prev = rs[j - 1] if j > 0 else None; nxt = rs[j + 1] if j + 1 < len(rs) else None
                r['pause_before_b'] = q8(r['on_b'] - prev['end_b']) if prev and r['on_b'] is not None and prev['end_b'] is not None else None
                r['pause_after_b'] = q8(nxt['on_b'] - r['end_b']) if nxt and r['end_b'] is not None and nxt['on_b'] is not None else None
        for r in out:
            for k in ('pause_before_b', 'pause_after_b', 'syll_per_beat', 'final_lengthening'):
                if r[k] is not None:
                    feats[k].append(r[k])
        (out_dir / f.name).write_text(json.dumps({'track_id': tid, 'lines': out}) + '\n')
    n = sum(c.values())
    summ = {'prereg': 'phase5_voice/prereg.md 5c registered fallback (line-level layer)', 'lines': n,
            'edge_source': dict(c),
            'coverage': {k: len(v) / n for k, v in feats.items()},
            'medians': {k: statistics.median(v) for k, v in feats.items()},
            'note': 'pause_before/after exist only between two lines with edges in the same section'}
    (HERE / 'line_features_summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
