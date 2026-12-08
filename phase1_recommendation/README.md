# Phase 1: recommendation (2026-07-23 → 2026-10-30)

## What and why
The first goal was a recommendation system: given a personal collection, transcribe each song
into note and chord data, then find songs that share real melodic or harmonic material ("songs
like this one, and here's specifically why"). Source: `PROJECT_OVERVIEW.md@91e3427` §1.

## Dates
| Date | Commit | Step |
|---|---|---|
| 2026-07-23 | `1b13ccf` | Initial commit |
| 2026-09-05 | `afc9384` | Spotify import, download and Basic Pitch prototype |
| 2026-09-13 | `77b4e49`, `ff3f03b` | Stage scripts + `lib/`; chord (3A) and note (3B) similarity |
| 2026-09-14 → 09-16 | `875026a` … `59d33b6` | bepop web UI and five revision passes |
| 2026-10-30 | `78c514b` | 1,128 liked songs imported, corpus report |

## What was built
- `archive/`: Spotify importer `fetch_liked_songs.py`, `fetch_playlist_songs.py`,
  `download_songs.py`, the legacy stage runner `Makefile.legacy`, and retired experiments.
- `scripts/{separation,transcription,chords,correction,export,analysis,evaluation,webexport}/`:
  the eight pipeline stages, the cross-song analysis and the web-data export.
- `lib/`: `sequence_alignment.py` (Smith-Waterman/Needleman-Wunsch), `chord_similarity.py`,
  `note_similarity.py`, `chord_canonicalization.py`, `tag_chord_tones.py`.
- `ground_truth/`, `ground_truth_anchor/`: hand annotations for transcription evaluation.
- `bepop_site/`: the static similarity site (built as `web/`, then `docs/`; see its README).
- `reports/LIKED_SONGS_ANALYSIS_REPORT_2026-10-30.md`, `history/LIKED_SONGS_IMPORT_NOTES.md`,
  `ROADMAP.md` (untracked).
- `paths.py` / `paths.cjs`: the one loader for `/paths.toml`, imported by every later phase.

## How it works
Per song (`PIPELINE_MAP.md@91e3427`): Demucs `htdemucs_ft` stems → Basic Pitch on `other`/`bass`
and ADTLib on `drums` → merge → Chordino chords → chord-tone tagging → review ranking →
stuck-pitch and octave-duplicate correction → `output/note_events_other.csv` and
`output/chord_segments.csv`. The analysis turns each song into a symbol sequence (root-aware
chord qualities over 12 transpositions; signed semitone intervals), aligns every pair with one
engine, and ranks pairs with a corpus-relative z-score (`corpus_z`).

```sh
make -f phase1_recommendation/archive/Makefile.legacy separate-stems   # likewise for the other stage targets
python -B -m phase1_recommendation.archive.fetch_liked_songs --help     # needs SPOTIPY_* in the environment
```

## Results
- 75-song baseline: every stage reached 75/75 with zero failures; 113,938 `other`-stem notes,
  3,670 stuck-pitch corrections and 8,342 chord segments (`RUN_REPORT_2026-09-12.md@91e3427`).
- Chord analysis: 2,775 song pairs; 28 cleared `corpus_z ≥ 2.5`, giving 1,975 motif rows. Note
  analysis: 18,153 motif rows for the top 30 pairs; 24 of those 30 carry `low_complexity_flag`.
  Best unflagged lead: KARMA × Riddle, `corpus_z` 4.74 (`PROJECT_OVERVIEW.md@91e3427` §3).
- Liked library (2026-10-30): 1,128 Spotify records; 1,053 downloaded, 40 existing-corpus
  aliases, 17 exact duplicates, 18 failed; 117,112 chord segments in 9 canonical qualities;
  1,270,046 note intervals; 20,303 chord and 21,116 note alignment pairs retained
  (`reports/LIKED_SONGS_ANALYSIS_REPORT_2026-10-30.md`).

## Unfinished
- The low-complexity artifact in note significance is only partly corrected, and about 19% of
  "consecutive" notes are simultaneous (polyphonic `other` stem). Motif detail exists only for
  the top pairs. There is no API or database layer (`PROJECT_OVERVIEW.md@91e3427` §3.3, §5).
- Known pre-existing breakage, unchanged by the reorganisation: `archive/revert_other_to_stock.py`
  imports a module that did not exist at `91e3427`; `scripts/correction/compare_chord_tone_rates.py
  --help` fails on a literal `%` in its help text. Scripts that need `music21`, `mir_eval`,
  `yt_dlp`, `stable_whisper` or `basic_pitch` run only in the root `.venv` (`uv run`), not in the
  midi venv.
