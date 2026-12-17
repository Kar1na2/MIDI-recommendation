"""Timing validity of the MMS_FA word alignment, split by confidence (kept vs dropped).

Not an outcome analysis: it checks word timing only, against two independent references.
- LRCLIB word starts (prereg 5: cross-check only): aligned words are paired with LRCLIB words
  by token sequence (difflib, per song); reports |aligned start - LRCLIB start|.
- Voice-track MIDI note onsets: distance from each aligned word onset to the nearest onset,
  vs a null where every word onset of the song is shifted by +0.37 s.

    /home/usr/venvs/midi/bin/python -B -m phase5_voice.l1.align_diagnostics
Writes phase5_voice/l1/align_diagnostics.json (no lyric text).
"""
import bisect
import csv
import difflib
import json
import sys
from pathlib import Path

import numpy as np
import pretty_midi
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase5_voice.l1.align import english_cohort, token_of  # noqa: E402

ALIGN = repo_path('voice_data', 'l1/align')
OUT = ROOT / 'phase5_voice' / 'l1' / 'align_diagnostics.json'
NULL_SHIFT = 0.37


def lrclib_words(folder):
    p = folder / 'lrclib.json'
    if not p.exists():
        return []
    d = json.loads(p.read_text(encoding='utf-8'))
    if not d.get('hasWordSync') or not d.get('lyricsfile'):
        return []
    y = yaml.safe_load(d['lyricsfile'])
    out = []
    for line in y.get('lines') or []:
        for w in line.get('words') or []:
            if isinstance(w.get('start_ms'), (int, float)):
                for part in str(w.get('text', '')).split():
                    t = token_of(part)
                    if t:
                        out.append((t, w['start_ms'] / 1000))
    return out


def voice_onsets(folder):
    p = folder / 'transcription.mid'
    if not p.exists():
        return []
    m = pretty_midi.PrettyMIDI(str(p))
    return sorted(n.start for i in m.instruments if i.name == 'voice' for n in i.notes)


def nearest(sorted_list, t):
    i = bisect.bisect_left(sorted_list, t)
    c = [abs(sorted_list[j] - t) for j in (i - 1, i) if 0 <= j < len(sorted_list)]
    return min(c) if c else None


def q(a):
    a = np.asarray(a, float)
    if not len(a):
        return None
    return {'n': int(len(a)), 'median': float(np.median(a)), 'p25': float(np.percentile(a, 25)),
            'p75': float(np.percentile(a, 75)), 'share_le_0.10s': float(np.mean(a <= 0.10)),
            'share_le_0.25s': float(np.mean(a <= 0.25))}


def main():
    lrc_d = {'kept': [], 'dropped_conf': []}
    midi_d = {'kept': [], 'dropped_conf': []}
    midi_null = {'kept': [], 'dropped_conf': []}
    conf_all, songs_lrc, songs_midi = [], 0, 0
    conf_bins = {}
    for row in english_cohort():
        folder = ROOT / row['path_folder']
        a = json.loads((ALIGN / f"{row['track_id']}.json").read_text(encoding='utf-8'))
        words = [w for w in a['words'] if w['status'] in ('kept', 'dropped_conf')]
        conf_all += [w['conf'] for w in words]
        lw = lrclib_words(folder)
        if lw and words:
            songs_lrc += 1
            sm = difflib.SequenceMatcher(None, [w['token'] for w in words], [t for t, _ in lw],
                                         autojunk=False)
            for blk in sm.get_matching_blocks():
                for k in range(blk.size):
                    w = words[blk.a + k]
                    lrc_d[w['status']].append(abs(w['start'] - lw[blk.b + k][1]))
        on = voice_onsets(folder)
        if on and words:
            songs_midi += 1
            for w in words:
                midi_d[w['status']].append(nearest(on, w['start']))
                midi_null[w['status']].append(nearest(on, w['start'] + NULL_SHIFT))
                b = min(int(w['conf'] * 10), 9) / 10
                conf_bins.setdefault(b, []).append(nearest(on, w['start']))
    res = {
        'confidence_quantiles': {str(p): float(np.percentile(conf_all, p)) for p in (10, 25, 50, 75, 90)},
        'lrclib_start_abs_diff_s': {'songs': songs_lrc, **{k: q(v) for k, v in lrc_d.items()}},
        'midi_onset_nearest_s': {'songs': songs_midi, **{k: q(v) for k, v in midi_d.items()}},
        'midi_onset_nearest_s_null_shift_0.37': {k: q(v) for k, v in midi_null.items()},
        'midi_share_le_0.10s_by_conf_decile': {f'{k:.1f}': {'n': len(v), 'share': float(np.mean(np.asarray(v) <= .10))}
                                               for k, v in sorted(conf_bins.items())},
    }
    OUT.write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
