# Phase 2: onion (2026-11-02 → 2026-11-07)

## What and why
Phase 1 compared songs by chord and melody. Phase 2 moved toward how a song is *arranged*:
which instruments enter and leave, and where the rhythmic sections sit. A sequence of explorer
pages and transcription experiments led to the "onion": three nested rings per song, from
lyric sections (ring 1) to major musical sections (ring 2) to instrument entries and exits
(ring 3) (`ONION_PILOT_REPORT.md`, "Phase 4: local site preview").

The rings were produced by `phase3_pipeline/pipeline/onion.py`, so this phase overlaps phase 3:
the 25-song onion pilot was the first multi-song run of the new pipeline.

## Dates
| Date | Commit / record | Step |
|---|---|---|
| 2026-11-02 | `160143a` … `447a45e` | Arpeggio experiment page and classical listening lab (bepop site) |
| 2026-11-03 → 11-04 | `9009892`, `acf076c`, `fba7f64`, `dccd461` | Song-pattern explorer, instrumental layer explorer, audio host |
| 2026-11-05 | `eb8d891` (tag `legacy-pipelines`) | AMT, MIDI-first and rhythm-layer experiments preserved |
| 2026-11-07 | `ONION_PILOT_REPORT.md`; `3be5495` (branch `onion-home`) | 25-song onion pilot; onion homepage |

## What was built
- `scripts/amt/` (YourMT3 transcription experiments), `scripts/midi_pipeline/` (MIDI-first
  analysis and review workbook), `scripts/rhythm_layers/` (rhythm + vocal-form preview; see its
  README), `scripts/instrumentals/` (instrumental catalog: ingest, separation, analysis, export).
- `instrumental_audio_host/`: Cloudflare Worker and manifests that host preview audio.
- `tools/`: onion pilot selection, run, gate and report writers; reference-song refreshers.
- `pilot/` (25-song pilot state and hand-check sheet), `annotations/`, `reference_songs/`
  (ATTITUDE and Meaningful Love results), `ONION_PILOT_REPORT.md`.
- `history/` and `legacy_audit/PIPELINE_HISTORY.md`: the AMT research, migration audits and
  transcription validations that chose the phase-3 transcription backend.

`pilot/`, `reference_songs/*_RESULTS.md` and several `outputs/` folders are covered by the v1
integrity snapshot (`phase3_pipeline/analysis_v2/v1_snapshot.json`). Don't edit them.

## How it works
`tools/select_onion_pilot.py` froze 25 songs (seed 1717; local-audio tracks only, stratified by
metadata language and style). `tools/run_onion_pilot.py` ran the pipeline per song: tuning,
beats, separation, transcription, lyrics, quantize, layers, patterns, routing, join, rhythm,
timeline and onion. A failed stage leaves an explicit `unavailable` record with its reason, never
an inferred label. The Gate 1 pattern matcher pairs events one-to-one within one quantized step,
with similarity threshold 0.85 and acceptance cutoff 75% (`ONION_PILOT_REPORT.md`, Phase 1).

## Results (`ONION_PILOT_REPORT.md`)
- 25 of 25 frozen IDs reached a terminal record: all three rings, or an explicit unavailable
  onion.
- Genius exact-match hit rate by metadata language: en 4/4, ja 5/5, ko 0/4, zh 1/3. Every
  section passed alignment validation in only 2 of the 16 vocal songs (both ja).
- For those two songs, ring boundaries agreed with lyric boundaries 16.7% and 22.2% of the time,
  against shuffled-downbeat baselines of 5.4% and 14.1% (1,000 shuffles each).
- Storage: 14.57 GB for the 25 pilot folders plus two shared reference caches, 582.62 MB per
  song. The suite had 87 passing tests at pilot completion.

## Unfinished
- `pilot/HAND_CHECK.csv` was created with empty `my_start`/`my_end`/`my_label` columns for a
  listening review (`ONION_PILOT_REPORT.md`, Deliverables).
- The onion homepage lives on branch `onion-home` and in the `onion-site/` worktree (left at
  root, untracked here). Moving that worktree needs `git worktree move` from Windows.
- `scripts/midi_pipeline/review_workbook.py` needs `openpyxl`, which neither venv has.
