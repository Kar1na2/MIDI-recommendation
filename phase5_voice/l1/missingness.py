"""Prereg 5e: missing vs real zero per line target, by rap/sung, artist and tempo tertile.
Writes phase5_voice/l1/missingness.json (no lyric text)."""
import csv, json, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase3_pipeline.pipeline.beats import select_grid  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import syllables  # noqa: E402

HERE = Path(__file__).resolve().parent
T = ('syll_per_beat', 'pause_before_b', 'pause_after_b', 'final_lengthening')


def main():
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    root = Path(repo_path('voice_data')).parents[1]
    cuts = json.loads((HERE / 'bias_report.json').read_text())['tempo_tertile_cuts_bpm']
    agg = {k: defaultdict(lambda: defaultdict(lambda: [0, 0, 0])) for k in ('style', 'artist', 'tempo', 'all')}
    for f in sorted(repo_path('voice_data', 'l1/lines').glob('*.json')):
        tid = f.stem
        al = json.loads(repo_path('voice_data', 'l1/align', f.name).read_text())
        bd = json.loads((root / inv[tid]['path_beats']).read_text())['data']
        bpm = select_grid(bd, 'auto', bd.get('beats_per_bar', 4)).get('estimated_bpm')
        tempo = 'low' if bpm < cuts[0] else 'mid' if bpm < cuts[1] else 'high'
        bysec = defaultdict(list)
        for w in al['words']:
            bysec[w['section_id']].append(w)
        style = {}
        for sid, ws in bysec.items():
            timed = [w for w in ws if w.get('start') is not None]
            span = (max(w['end'] for w in timed) - min(w['start'] for w in timed)) if timed else 0
            n = sum(len(syllables(w['token'])[0]) for w in ws if w.get('token'))
            style[sid] = 'unknown' if span <= 0 else 'rap' if n / span >= 4.0 else 'sung'
        for r in json.loads(f.read_text())['lines']:
            keys = {'style': style[r['section_id']], 'artist': inv[tid]['artist'], 'tempo': tempo, 'all': 'all'}
            for t in T:
                v = r.get(t)
                cell = 0 if v is None else 1 if v == 0 else 2   # missing / real zero / nonzero
                for k, g in keys.items():
                    agg[k][g][t][cell] += 1

    def fmt(d):
        return {g: {t: {'n': sum(c), 'missing': c[0] / sum(c), 'real_zero': c[1] / sum(c), 'nonzero': c[2] / sum(c)}
                    for t, c in ts.items()} for g, ts in d.items()}
    out = {'prereg': 'phase5_voice/prereg.md 5e', 'all': fmt(agg['all'])['all'], 'by_style': fmt(agg['style']),
           'by_tempo': fmt(agg['tempo'])}
    art = fmt(agg['artist'])
    out['by_artist_missing_quantiles'] = {
        t: [round(x, 3) for x in __import__('numpy').percentile([v[t]['missing'] for v in art.values()], [0, 25, 50, 75, 100])]
        for t in T}
    out['by_artist'] = art
    (HERE / 'missingness.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ('all', 'by_style', 'by_tempo', 'by_artist_missing_quantiles')}, indent=1))


if __name__ == '__main__':
    main()
