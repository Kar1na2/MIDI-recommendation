"""Prereg 5c step 2: two-aligner agreement rule (MMS_FA 5b alignment vs WhisperX).
Keep a word when both onsets exist and |onset_MMS - onset_WX| <= 0.25 x local beat interval
(auto grid) at the MMS onset; onset/end = mean of the two. Writes <voice_data>/l1/agreed/<id>.json
(indices + times, no lyric text) and phase5_voice/l1/agree_summary.json."""
import bisect, csv, json, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase3_pipeline.pipeline.beats import select_grid  # noqa: E402

HERE = Path(__file__).resolve().parent
TOL_BEATS = 0.25
STOP = 0.40


def main():
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    out_dir = repo_path('voice_data', 'l1/agreed'); out_dir.mkdir(parents=True, exist_ok=True)
    root = Path(repo_path('voice_data')).parents[1]
    tot = Counter(); per_song = {}
    for f in sorted(repo_path('voice_data', 'l1/align').glob('*.json')):
        d = json.loads(f.read_text()); tid = d['track_id']
        wx = json.loads(repo_path('voice_data', 'l1/align_wx', f.name).read_text())['words']
        bd = json.loads((root / inv[tid]['path_folder'] / 'beats.json').read_text())['data']
        grid = select_grid(bd, 'auto', bd.get('beats_per_bar', 4))
        bt = grid['beat_times']
        res = []
        for w, x in zip(d['words'], wx, strict=True):
            r = {'section_id': w['section_id'], 'line': w['line'], 'word': w['word']}
            if w.get('start') is None:
                r['status'] = 'mms_' + w['status']
            elif x['wx_status'] != 'timed':
                r['status'] = x['wx_status']
            else:
                i = bisect.bisect_right(bt, w['start']) - 1
                if i < 0 or i + 1 >= len(bt):
                    r['status'] = 'off_grid'
                else:
                    tol = TOL_BEATS * (bt[i + 1] - bt[i])
                    diff = abs(w['start'] - x['start'])
                    r.update(mms_start=w['start'], wx_start=x['start'], diff_s=diff, tol_s=tol,
                             mms_conf=w['conf'])
                    if diff <= tol:
                        r.update(status='kept', start=(w['start'] + x['start']) / 2,
                                 end=(w['end'] + x['end']) / 2)
                    else:
                        r['status'] = 'disagree'
            res.append(r)
        (out_dir / f.name).write_text(json.dumps({'track_id': tid, 'grid': grid['chosen_grid'],
                                                  'tol_beats': TOL_BEATS, 'words': res}) + '\n')
        c = Counter(r['status'] for r in res); per_song[tid] = dict(c); tot.update(c)
    n = sum(tot.values()); kept = tot['kept']
    summ = {'prereg': 'phase5_voice/prereg.md section 5c step 2', 'words': n, 'status': dict(tot),
            'kept': kept, 'dropped': n - kept, 'drop_rate': (n - kept) / n,
            'stop_rule_40pct': (n - kept) / n > STOP,
            'per_song_kept_share': {t: (c.get('kept', 0) / sum(c.values()) if c else None) for t, c in per_song.items()},
            'songs_with_no_words': sum(1 for c in per_song.values() if not c),
            'per_song': per_song}
    (HERE / 'agree_summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: summ[k] for k in ('words', 'status', 'kept', 'drop_rate', 'stop_rule_40pct')}, indent=1))


if __name__ == '__main__':
    main()
