"""Prereg 5b/5c Gate 1 sample: 10 songs (numpy default_rng(20261209).choice, no replacement) from
sorted English cohort ids that keep >= 3 words (5c rule) and have voice-track MIDI notes; then 3 kept
words per song, then 3 dropped words per song (same generator, drawn after all kept words).
Dropped words are drawn among those with an MMS_FA onset (only those can be placed on the grid).
Stores onset (s) and continuous beat position on the auto grid. No lyric text."""
import bisect, csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase3_pipeline.pipeline.beats import select_grid  # noqa: E402

HERE = Path(__file__).resolve().parent


def beat_pos(bt, t):
    i = bisect.bisect_right(bt, t) - 1
    if i < 0 or i + 1 >= len(bt):
        return None
    return i + (t - bt[i]) / (bt[i + 1] - bt[i])


def main():
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    root = Path(repo_path('voice_data')).parents[1]
    ag = {f.stem: json.loads(f.read_text()) for f in repo_path('voice_data', 'l1/agreed').glob('*.json')}
    elig = sorted(t for t, d in ag.items()
                  if sum(w['status'] == 'kept' for w in d['words']) >= 3 and int(inv[t]['n_voice_midi_notes'] or 0) > 0)
    rng = np.random.default_rng(20261209)
    songs = [str(x) for x in rng.choice(elig, size=10, replace=False)]
    grids = {}
    for t in songs:
        bd = json.loads((root / inv[t]['path_folder'] / 'beats.json').read_text())['data']
        grids[t] = select_grid(bd, 'auto', bd.get('beats_per_bar', 4))['beat_times']
    sample = []
    for kind in ('kept', 'dropped'):
        for t in songs:
            ws = ag[t]['words']
            pool = [i for i, w in enumerate(ws) if (w['status'] == 'kept') == (kind == 'kept')
                    and (kind == 'kept' or w.get('mms_start') is not None)]
            pick = sorted(int(i) for i in rng.choice(pool, size=min(3, len(pool)), replace=False))
            for i in pick:
                w = ws[i]
                onset = w['start'] if kind == 'kept' else w['mms_start']
                sample.append({'kind': kind, 'track_id': t, 'word_index': i, 'section_id': w['section_id'],
                               'line': w['line'], 'word': w['word'], 'status': w['status'], 'onset_s': onset,
                               'beat_pos': beat_pos(grids[t], onset),
                               'midi': inv[t]['path_midi'], 'beats': inv[t]['path_beats']})
    out = {'prereg': 'phase5_voice/prereg.md 5b Gate 1 + 5c', 'eligible_songs': len(elig), 'songs': songs,
           'n_kept': sum(s['kind'] == 'kept' for s in sample),
           'n_dropped': sum(s['kind'] == 'dropped' for s in sample), 'sample': sample}
    (HERE / 'gate1_sample.json').write_text(json.dumps(out, indent=1))
    print(out['eligible_songs'], out['songs'], out['n_kept'], out['n_dropped'])


if __name__ == '__main__':
    main()
