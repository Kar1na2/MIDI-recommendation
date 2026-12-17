"""D3: count the items hit by `bpos(...) or 0` in l1/line_features.py (final lengthening), the
songs with beats_per_bar null, and the L1 bias numbers the log quotes. Read-only; replicates the
line loop without changing it. Run from the repo root:
  /home/usr/venvs/voice-feat/bin/python -B phase5_voice/d3/count_l1_defaults.py
-> phase5_voice/d3/l1_default_counts.json (ids and counts only, no lyric text)"""
import csv, json, sys
from collections import defaultdict
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R), str(R / 'phase5_voice/l1')]
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase3_pipeline.pipeline.beats import select_grid  # noqa: E402
from line_features import bpos  # noqa: E402

inv = {r['track_id']: r for r in csv.DictReader(open(R / 'phase5_voice/inventory/per_song.csv'))}
root = Path(repo_path('voice_data')).parents[1]
hits, null_bpb, n_songs = [], 0, 0
for f in sorted(repo_path('voice_data', 'l1/align').glob('*.json')):
    al = json.loads(f.read_text()); tid = al['track_id']; n_songs += 1
    ag = json.loads(repo_path('voice_data', 'l1/agreed', f.name).read_text())['words']
    bd = json.loads((root / inv[tid]['path_beats']).read_text())['data']
    null_bpb += bd.get('beats_per_bar') is None
    bt = select_grid(bd, 'auto', bd.get('beats_per_bar', 4))['beat_times']
    stored = {(r['section_id'], r['line']): r for r in json.loads(repo_path('voice_data', 'l1/lines', f.name).read_text())['lines']}
    L = defaultdict(list)
    for w, a in zip(al['words'], ag, strict=True):
        L[(w['section_id'], w['line'])].append((w, a))
    for key, ws in L.items():
        ws.sort(key=lambda p: p[0]['word'])
        kept = [a for _, a in ws if a['status'] == 'kept']
        if len(kept) >= 3 and ws[-1][1]['status'] == 'kept':       # the only path that uses `or 0`
            for j, a in enumerate(kept):
                for edge in ('start', 'end'):
                    if bpos(bt, a[edge]) is None:
                        hits.append({'track_id': tid, 'section_id': key[0], 'line': key[1], 'kept_word_rank': j,
                                     'is_last_kept_word': j == len(kept) - 1, 'edge': edge,
                                     'final_lengthening_stored': stored[key]['final_lengthening']})
b = json.loads((R / 'phase5_voice/l1/bias_report.json').read_text())
fs = json.loads((R / 'phase5_voice/l1/features_summary.json').read_text())
out = {'d3': 'phase5_voice.md "D3 audit fixes"',
       'line_features_or0': {'edge_events': len(hits), 'kept_words': len({(h['track_id'], h['section_id'], h['line'], h['kept_word_rank']) for h in hits}),
                             'lines': len({(h['track_id'], h['section_id'], h['line']) for h in hits}),
                             'songs': len({h['track_id'] for h in hits}), 'rows': hits},
       'beats_per_bar_null_songs': null_bpb, 'songs': n_songs,
       'bias_report': {'songs_with_words': b['songs'], 'songs_kept_rate_below_0.5': b['songs_kept_rate_below_0.5'],
                       'by_style': b['by_style'], 'deviation_sd_n_kept': b['deviation_spread_beats_unrounded']['dev_on']['kept']['n']},
       'features_summary_kept_words_with_features': fs['kept_words_with_features']}
(R / 'phase5_voice/d3/l1_default_counts.json').write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps({k: v for k, v in out.items() if k != 'line_features_or0'}, indent=1), out['line_features_or0']['kept_words'])
