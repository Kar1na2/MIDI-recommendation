"""Prereg 5g: match the syllables of 5c-kept words to vocal-stem onsets, then re-run Gate 1 (5d scoring).
  /home/usr/venvs/voice-feat/bin/python -B phase5_voice/l1/onset_words.py build   (CMUdict/pyphen syllables)
  /home/usr/venvs/midi/bin/python -B phase5_voice/l1/onset_words.py gate          (LRCLIB scoring)
build -> <voice_data>/l1/agreed_5g/ (vocal onsets) and agreed_5g_old/ (same kept words, 5c onsets), indices and
times only, and phase5_voice/l1/onset_words_summary.json. gate -> gate1_5g.json, gate1_5g_old_onsets.json."""
import bisect, csv, json, sys
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'phase5_voice/l2')]
from phase1_recommendation.paths import repo_path  # noqa: E402
TOL, MERGE_S, STOP = 0.25, 0.050, 0.40


def bpos(bt, t):      # same as gate1_lrclib.bpos (that module needs PyYAML, which voice-feat lacks)
    i = bisect.bisect_right(bt, t) - 1
    return None if i < 0 or i + 1 >= len(bt) else i + (t - bt[i]) / (bt[i + 1] - bt[i])


def merge(on):
    out = []
    for t in sorted(on):
        if not out or t - out[-1] >= MERGE_S:
            out.append(t)
    return out


def match(syl, ons):
    """Order-preserving assignment; returns the onset index (or None) per syllable. Positions in beats."""
    n, m = len(syl), len(ons)
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = float(i)
        for j in range(1, m + 1):
            c = abs(ons[j - 1] - syl[i - 1]) / TOL
            D[i][j] = min(D[i][j - 1], D[i - 1][j] + 1.0, D[i - 1][j - 1] + c if c < 1 else float('inf'))
    res, i, j = [None] * n, n, m
    while i > 0:
        if j > 0 and D[i][j] == D[i][j - 1]:      # an equally good solution without the later onset: earlier onset wins
            j -= 1; continue
        c = abs(ons[j - 1] - syl[i - 1]) / TOL if j > 0 else float('inf')
        if c < 1 and D[i][j] == D[i - 1][j - 1] + c:
            res[i - 1] = j - 1; i -= 1; j -= 1
        else:
            i -= 1
    return res


def build():
    from textfeat import syl, tok
    from phase3_pipeline.pipeline.beats import select_grid
    inv = {r['track_id']: r for r in csv.DictReader(open(ROOT / 'phase5_voice/inventory/per_song.csv'))}
    dirs = [repo_path('voice_data', 'l1', d) for d in ('agreed_5g', 'agreed_5g_old')]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    tot = Counter(); per = {}
    files = sorted(repo_path('voice_data', 'l1/align').glob('*.json'))
    for f in files:
        t = f.stem; al = json.loads(f.read_text())['words']
        ag = json.loads(repo_path('voice_data', 'l1/agreed', f.name).read_text())
        on = merge(json.loads(repo_path('voice_data', 'l1/vocal_onsets', f.name).read_text())['onsets_s'])
        bd = json.loads((ROOT / inv[t]['path_beats']).read_text())['data']
        bt = select_grid(bd, 'auto', bd.get('beats_per_bar', 4))['beat_times']
        ob = [(bpos(bt, x), x) for x in on]; ob = [p for p in ob if p[0] is not None]; pos = [p[0] for p in ob]
        lines = defaultdict(list)
        for i, (w, a) in enumerate(zip(al, ag['words'], strict=True)):
            if a['status'] == 'kept':
                lines[(a['section_id'], a['line'])].append(i)
        new = {}
        for idx in lines.values():
            S, first = [], {}
            for i in idx:
                a = ag['words'][i]; n = syl(tok(al[i]['raw']))[1]
                b0, b1 = bpos(bt, a['start']), bpos(bt, a['end'])
                if n == 0 or b0 is None or b1 is None:
                    tot['kept_5c_no_syllable_or_off_grid'] += 1; continue
                first[i] = len(S); S += [b0 + (b1 - b0) * k / n for k in range(n)]
            if not S:
                continue
            lo, hi = bisect.bisect_left(pos, min(S) - TOL), bisect.bisect_right(pos, max(S) + TOL)
            r = match(S, pos[lo:hi])
            for i, k in first.items():
                if r[k] is not None:
                    new[i] = ob[lo + r[k]][1]
        for d, old in zip(dirs, (False, True)):
            ws = []
            for i, a in enumerate(ag['words']):
                a = dict(a)
                if a['status'] == 'kept':
                    if i in new:
                        a['start'] = a['start'] if old else new[i]
                    else:
                        a['status'] = 'no_vocal_onset'
                ws.append(a)
            (d / f.name).write_text(json.dumps({'track_id': t, 'words': ws}) + '\n')
        tot['words'] += len(al); tot['kept_5c'] += sum(map(len, lines.values())); tot['kept_5g'] += len(new)
        tot['onsets_merged'] += len(on); per[t] = {'words': len(al), 'kept_5g': len(new), 'onsets': len(on)}
    dr = 1 - tot['kept_5g'] / tot['words']
    s = {'prereg': 'phase5_voice/prereg.md section 5g', 'songs': len(files), **tot, 'drop_rate': dr, 'stop_rule_40pct_fired': dr > STOP, 'per_song': per}
    (HERE / 'onset_words_summary.json').write_text(json.dumps(s, indent=1)); s.pop('per_song'); print(json.dumps(s, indent=1))


def gate():
    import gate1_lrclib as G
    G.main('l1/agreed_5g', 'gate1_5g.json', 'phase5_voice/prereg.md section 5g')
    G.main('l1/agreed_5g_old', 'gate1_5g_old_onsets.json', 'phase5_voice/prereg.md section 5g (not gating: 5g-kept words, 5c onsets)')


def selftest():
    import itertools, random
    rng = random.Random(0)
    for _ in range(300):
        s = sorted(rng.uniform(0, 2) for _ in range(rng.randint(1, 4))); o = sorted(rng.uniform(0, 2) for _ in range(rng.randint(0, 5)))
        def cost(r): return sum(1 if k is None else abs(o[k] - x) / TOL for k, x in zip(r, s))
        best = min(cost(r) for r in itertools.product([None, *range(len(o))], repeat=len(s))
                   if (q := [k for k in r if k is not None]) == sorted(set(q)) and all(k is None or abs(o[k] - x) / TOL < 1 for k, x in zip(r, s)))
        r = match(s, o); q = [k for k in r if k is not None]
        assert q == sorted(set(q)) and abs(cost(r) - best) < 1e-9
    print('matching equals brute force on 300 random cases')


if __name__ == '__main__':
    {'build': build, 'gate': gate, 'selftest': selftest}[sys.argv[1]]()
