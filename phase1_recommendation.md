# Phase 1: recommendation (2026-07-23 → 2026-10-30)

Folder: [`phase1_recommendation/`](phase1_recommendation/).

## What and why
The first goal was a recommendation system. Given a personal collection, it would transcribe each
song into note and chord data, then find songs that share real melodic or harmonic material
("songs like this one, and here's specifically why"). Source: `PROJECT_OVERVIEW.md@91e3427` §1.

## Dates
| Date | Commit | Step |
|---|---|---|
| 2026-07-23 | `1b13ccf` | Initial commit |
| 2026-09-05 | `afc9384` | Spotify import, download and Basic Pitch prototype |
| 2026-09-13 | `77b4e49`, `ff3f03b` | Stage scripts + `lib/`; chord (3A) and note (3B) similarity |
| 2026-09-14 → 09-16 | `875026a` … `59d33b6` | bepop web UI and five revision passes |
| 2026-10-30 | `78c514b` | 1,128 liked songs imported, corpus report |

## What was built
- `archive/`: the Spotify importers `fetch_liked_songs.py` and `fetch_playlist_songs.py`,
  `download_songs.py`, the legacy stage runner `Makefile.legacy`, and retired experiments.
- `scripts/{separation,transcription,chords,correction,export,analysis,evaluation}/`: the
  pipeline stages and the cross-song analysis.
- `lib/`:
  - `sequence_alignment.py` (Smith-Waterman/Needleman-Wunsch)
  - `chord_similarity.py`, `note_similarity.py`
  - `chord_canonicalization.py`, `tag_chord_tones.py`
- `ground_truth/`, `ground_truth_anchor/`: hand annotations for transcription evaluation.
- Reports and notes:
  - `reports/LIKED_SONGS_ANALYSIS_REPORT_2026-10-30.md`
  - `history/LIKED_SONGS_IMPORT_NOTES.md`
  - `ROADMAP.md` (untracked)
- `paths.py` / `paths.cjs`: the one loader for `/paths.toml`, imported by every later phase. It
  also maps recorded pre-reorganisation paths to today's (see "Reorganisations").
- Ignored working data (paths.toml `[data]`):
  - `data/downloads/`: the liked-songs download manifest, failures and log
  - `data/{midi,merged,chords,corrected}/`: v1 per-song MIDI and Chordino output
  - `data/output/`: v1 CSVs, analysis tables, `liked_songs_analysis.sqlite`
  - `logs/`: v1 run logs
  - `tools/`: local ADTLib / Python 3.7 / Vamp builds (only `tools/vamp-build/README.md` is
    tracked)
- The MIDI folders are kept, not deleted, for two reasons:
  - The tracked corpus report and the phase-3 batch database (`data/output/liked_songs_analysis.sqlite`)
    were built from them.
  - Regenerating them would need the 161.5 GB of v1 stems plus this toolchain.
- The 2026-09 bepop similarity site (`bepop_site/`, built as `web/` then `docs/`) and its exporter
  `scripts/webexport/` were removed on 2026-12-09. Their last tracked versions are at `26f8de8`.
  `read_midi` moved into `scripts/analysis/search_classical_apex.py`, its only other user.

## How it works
Per song (`PIPELINE_MAP.md@91e3427`):
1. Demucs `htdemucs_ft` stems.
2. Basic Pitch on `other`/`bass`, and ADTLib on `drums`.
3. Merge.
4. Chordino chords, then chord-tone tagging.
5. Review ranking.
6. Stuck-pitch and octave-duplicate correction.
7. Output: `data/output/note_events_other.csv` and `data/output/chord_segments.csv`.

The analysis turns each song into a symbol sequence: root-aware chord qualities over 12
transpositions, and signed semitone intervals. It aligns every pair with one engine and ranks
pairs with a corpus-relative z-score (`corpus_z`).

```sh
make -f phase1_recommendation/archive/Makefile.legacy separate-stems   # likewise for the other stage targets
python -B -m phase1_recommendation.archive.fetch_liked_songs --help     # needs SPOTIPY_* in the environment
python -B -m phase1_recommendation.archive.download_songs --help        # defaults from paths.toml
```

## Results
- 75-song baseline (`RUN_REPORT_2026-09-12.md@91e3427`):
  - Every stage reached 75/75 with zero failures.
  - 113,938 `other`-stem notes.
  - 3,670 stuck-pitch corrections and 8,342 chord segments.
- Chord and note analysis (`PROJECT_OVERVIEW.md@91e3427` §3):
  - Chords: 2,775 song pairs; 28 cleared `corpus_z ≥ 2.5`, giving 1,975 motif rows.
  - Notes: 18,153 motif rows for the top 30 pairs. 24 of those 30 carry `low_complexity_flag`.
  - Best unflagged lead: KARMA × Riddle, `corpus_z` 4.74.
- Liked library, 2026-10-30 (`phase1_recommendation/reports/LIKED_SONGS_ANALYSIS_REPORT_2026-10-30.md`):
  - 1,128 Spotify records: 1,053 downloaded, 40 existing-corpus aliases, 17 exact duplicates,
    18 failed.
  - 117,112 chord segments in 9 canonical qualities; 1,270,046 note intervals.
  - 20,303 chord and 21,116 note alignment pairs retained.

## Unfinished
- Analysis limits (`PROJECT_OVERVIEW.md@91e3427` §3.3, §5):
  - The low-complexity artifact in note significance is only partly corrected.
  - About 19% of "consecutive" notes are simultaneous (polyphonic `other` stem).
  - Motif detail exists only for the top pairs. There is no API or database layer.
- Known pre-existing breakage, unchanged by either reorganisation:
  - `archive/revert_other_to_stock.py` imports a module that did not exist at `91e3427`.
  - `scripts/correction/compare_chord_tone_rates.py --help` fails on a literal `%` in its help
    text.
  - Scripts that need `music21`, `mir_eval`, `yt_dlp`, `stable_whisper` or `basic_pitch` run
    only in the root `.venv` (`uv run`), not in the midi venv.

## Reorganisations (records kept here)
`reorg/path_map.json` (paths.toml `path_map`) records old → new paths of both reorganisations.
`paths.remap()` applies them in order, so names recorded inside protected snapshots still resolve:
- `v1_snapshot.json` and `sample.json` → `remap()` and `current_path()`.
- Absolute `liked-audio/` paths in `tuning.json`, the download manifest, `upload_manifest.csv`
  and the instrumental catalog → `current_path()`.

`paths.cjs` has the same `remap()`/`currentPath()` for Node.

`reorg/hashes/` (ignored, local) holds the full per-file sha256 manifests of the protected outputs
for both passes.

- **2026-12-08, phase folders** (`meta/README.md@26f8de8`, `meta/REORG_PLAN.md@26f8de8`):
  - Code moved into `phase1_recommendation/` … `phase4_emotion/` on branch `reorg/phases`, from
    `91e3427`.
  - Protected check (`meta/protected_hashes.json@26f8de8`): 43,703 files, 43,654 unchanged,
    0 missing.
  - The 49 changed files were all `.py` path fixes in `emotion_r2`.
  - Task K was removed the same day: 30 tracked files via `git rm`, and its untracked state moved
    to `MIDI-recommendation-removed-2026-12-08/`.
- **2026-12-09, seven root directories** (`reorg/path_map.json` → `second_pass`): see
  "Reorganisation 2026-12-09" in [CLAUDE.md](CLAUDE.md) for the old → new table and the hash
  check.
