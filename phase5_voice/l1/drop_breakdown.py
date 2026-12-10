"""Prereg 5c step 1: break the 5b MMS_FA drop down by cause (diagnostic; no labels/outcomes; CPU).
Reads <voice_data>/l1/align/*.json, outputs whisperx.json, inventory per_song.csv.
Writes phase5_voice/l1/drop_breakdown.json and drop_breakdown_songs.csv (no lyric text)."""
import csv, json, re, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
import cmudict, pyphen  # noqa: E402

HERE = Path(__file__).resolve().parent
CMU = cmudict.dict(); PY = pyphen.Pyphen(lang='en_US')
REPEAT = re.compile(r'(\bx\s?[2-9]\b|\b[2-9]\s?x\b|\(\s*[2-9]\s?x\s*\)|repeat|\[|\])', re.I)
RAP_SPS = 4.0; RECALL_MIN = 0.50


def tok(s):
    t = re.sub(r"[^a-z']", '', s.lower().replace('’', "'"))
    return t if any(c.isalpha() for c in t) else ''


def syl(t):
    t = t.strip("'")
    if t in CMU:
        return sum(ch[-1].isdigit() for ch in CMU[t][0])
    return max(1, len(PY.inserted(t).split('-'))) if t else 0


def main():
    inv = {r['track_id']: r for r in csv.DictReader(open(repo_path('voice_data').parent / 'inventory' / 'per_song.csv'))}
    rows = []; songs = []
    for f in sorted(repo_path('voice_data', 'l1/align').glob('*.json')):
        d = json.loads(f.read_text()); tid = d['track_id']
        folder = repo_path('voice_data').parents[1] / inv[tid]['path_folder']
        wx = folder / 'whisperx.json'
        has_asr = wx.is_file()
        asr = [a for a in ((json.loads(wx.read_text()).get('lines') or []) if has_asr else [])
               if a.get('start_s') is not None and a.get('end_s') is not None]  # untimed ASR lines skipped
        secs = {s['section_id']: s for s in d['sections'] if s.get('status') == 'ok'}
        byline = defaultdict(list)
        for w in d['words']:
            byline[(w['section_id'], w['line'])].append(w)
        bysec = defaultdict(list)
        for w in d['words']:
            bysec[w['section_id']].append(w)
        # missing text: ASR-active time outside every aligned section
        covered = [(s['start_s'], s['end_s']) for s in secs.values()]
        act = out = 0.0
        for a in asr:
            s0, e0 = float(a['start_s']), float(a['end_s'])
            if e0 <= s0: continue
            act += e0 - s0
            inside = sum(max(0.0, min(e0, b) - max(s0, a_)) for a_, b in covered)
            out += max(0.0, (e0 - s0) - inside)
        for sid, ws in bysec.items():
            s = secs.get(sid)
            if s is None: continue
            asr_toks = Counter()
            for a in asr:
                if float(a['end_s']) > s['start_s'] and float(a['start_s']) < s['end_s']:
                    asr_toks.update(t for t in (tok(x) for x in str(a['text']).split()) if t)
            lyr = Counter(w['token'] for w in ws if w.get('token'))
            n_l = sum(lyr.values())
            recall = sum(min(c, asr_toks[t]) for t, c in lyr.items()) / n_l if n_l else None
            n_a = sum(asr_toks.values())
            adlib = sum(max(0, c - lyr[t]) for t, c in asr_toks.items()) / n_a if n_a else None
            timed = [w for w in ws if w.get('start') is not None]
            span = (max(w['end'] for w in timed) - min(w['start'] for w in timed)) if timed else 0
            sylls = sum(syl(w['token']) for w in ws if w.get('token'))
            sps = sylls / span if span > 0 else None
            nlines = len({w['line'] for w in ws})
            rep = sum(1 for (sid2, ln), lw in byline.items() if sid2 == sid
                      and REPEAT.search(' '.join(str(x.get('raw', '')) for x in lw)))
            whisper_text = s['text_source'] != 'lrclib_synced'
            cat = ('whisperx_text' if whisper_text else 'no_asr_reference' if not has_asr else
                   'text_mismatch' if recall is not None and recall < RECALL_MIN else 'text_match')
            style = 'unknown' if sps is None else 'rap' if sps >= RAP_SPS else 'sung'
            for w in ws:
                rows.append({'tid': tid, 'artist': inv.get(tid, {}).get('artist', ''), 'sid': sid,
                             'cat': cat, 'style': style, 'status': w['status'],
                             'dropped': w['status'] != 'kept', 'repeat_lines': rep, 'nlines': nlines})
            songs.append(None)
        sw = [r for r in rows if r['tid'] == tid]
        songs[-1:] = []
        songs.append({'track_id': tid, 'artist': inv.get(tid, {}).get('artist', ''), 'words': len(sw),
                      'dropped': sum(r['dropped'] for r in sw),
                      'drop_rate': (sum(r['dropped'] for r in sw) / len(sw)) if sw else None,
                      'text_mismatch_words': sum(r['cat'] == 'text_mismatch' for r in sw),
                      'rap_words': sum(r['style'] == 'rap' for r in sw),
                      'asr_active_s': round(act, 1), 'asr_active_outside_sections_s': round(out, 1),
                      'missing_text_share': round(out / act, 3) if act else None, 'has_asr': has_asr})
    songs = [s for s in songs if s]
    N = len(rows); D = sum(r['dropped'] for r in rows)

    def agg(key):
        g = defaultdict(lambda: [0, 0])
        for r in rows:
            g[r[key]][0] += 1; g[r[key]][1] += r['dropped']
        return {k: {'words': n, 'dropped': d, 'drop_rate': d / n, 'share_of_all_dropped': d / D}
                for k, (n, d) in sorted(g.items())}

    sec_rep = {(r['tid'], r['sid']): r['repeat_lines'] for r in rows}
    sec_lines = {(r['tid'], r['sid']): r['nlines'] for r in rows}
    by_artist = agg('artist')
    out = {
        'prereg': 'phase5_voice/prereg.md section 5c step 1',
        'words': N, 'dropped': D, 'drop_rate': D / N,
        'by_text_category': agg('cat'), 'by_style': agg('style'),
        'cross_text_x_style': {f'{c}|{s}': v for c in ('text_match', 'text_mismatch', 'whisperx_text', 'no_asr_reference')
                               for s in ('sung', 'rap', 'unknown')
                               for v in [{'words': sum(1 for r in rows if r['cat'] == c and r['style'] == s),
                                          'dropped': sum(1 for r in rows if r['cat'] == c and r['style'] == s and r['dropped'])}]
                               if v['words']},
        'by_status': dict(Counter(r['status'] for r in rows)),
        'repeat_or_tag_lines': {'lines': sum(sec_rep.values()), 'of_lines': sum(sec_lines.values())},
        'missing_text': {'songs': len(songs),
                         'median_share': statistics.median([s['missing_text_share'] for s in songs if s['missing_text_share'] is not None]),
                         'songs_share_ge_0.25': sum(1 for s in songs if (s['missing_text_share'] or 0) >= 0.25)},
        'per_song_drop_rate_quantiles': statistics.quantiles([s['drop_rate'] for s in songs if s['drop_rate'] is not None], n=4),
        'artists': len(by_artist),
        'artists_top10_by_dropped': dict(sorted(by_artist.items(), key=lambda kv: -kv[1]['dropped'])[:10]),
        'rule': {'recall_min': RECALL_MIN, 'rap_syllables_per_s': RAP_SPS},
    }
    tm = out['by_text_category'].get('text_mismatch', {'dropped': 0})['dropped']
    out['decision'] = {'text_mismatch_share_of_dropped': tm / D,
                       'text_fix_first': tm / D > 0.5}
    (HERE / 'drop_breakdown.json').write_text(json.dumps(out, indent=1))
    with open(HERE / 'drop_breakdown_songs.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(songs[0])); w.writeheader(); w.writerows(songs)
    print(json.dumps({k: out[k] for k in ('words', 'dropped', 'drop_rate', 'by_text_category', 'by_style',
                                          'cross_text_x_style', 'repeat_or_tag_lines', 'missing_text',
                                          'per_song_drop_rate_quantiles', 'decision')}, indent=1))


if __name__ == '__main__':
    main()
