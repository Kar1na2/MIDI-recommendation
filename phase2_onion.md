# Phase 2: onion (2026-11-02 → 2026-11-07)

Folder: [`phase2_onion/`](phase2_onion/).

## What and why
Phase 1 compared songs by chord and melody. Phase 2 moved toward how a song is *arranged*: which
instruments enter and leave, and where the rhythmic sections sit. A sequence of explorer pages
and transcription experiments led to the "onion", three nested rings per song
(`phase2_onion/ONION_PILOT_REPORT.md`, "Phase 4: local site preview"):
- ring 1: lyric sections
- ring 2: major musical sections
- ring 3: instrument entries and exits

The rings were produced by `phase3_pipeline/pipeline/onion.py`, so this phase overlaps phase 3.
The 25-song onion pilot was the first multi-song run of the new pipeline.

## Dates
| Date | Commit / record | Step |
|---|---|---|
| 2026-11-02 | `160143a` … `447a45e` | Arpeggio experiment page and classical listening lab (bepop site) |
| 2026-11-03 → 11-04 | `9009892`, `acf076c`, `fba7f64`, `dccd461` | Song-pattern explorer, instrumental layer explorer, audio host |
| 2026-11-05 | `eb8d891` (tag `legacy-pipelines`) | AMT, MIDI-first and rhythm-layer experiments preserved |
| 2026-11-07 | `ONION_PILOT_REPORT.md`; `3be5495` (branch `onion-home`) | 25-song onion pilot; onion homepage |

## What was built
- Scripts:
  - `scripts/amt/`: YourMT3 transcription experiments.
  - `scripts/midi_pipeline/`: MIDI-first analysis and review workbook.
  - `scripts/rhythm_layers/`: rhythm and vocal-form analysis; see its README.
  - `scripts/instrumentals/`: the instrumental catalog (ingest, separation, analysis, export of the
    layer data).
- `instrumental_audio_host/`: Cloudflare Worker and manifests that host preview audio for the
  live site.
- `tools/` (untracked): onion pilot selection, run, gate and report writers; reference-song
  refreshers.
- Pilot records:
  - `pilot/`: 25-song pilot state and hand-check sheet
  - `annotations/`
  - `reference_songs/`: ATTITUDE and Meaningful Love results
  - `ONION_PILOT_REPORT.md`
- `history/` and `legacy_audit/PIPELINE_HISTORY.md`: the AMT research, migration audits and
  transcription validations that chose the phase-3 transcription backend.
- Ignored working data (paths.toml `[data]`):
  - `data/amt/`: YourMT3 checkout, its venv and runs (`amt_output`)
  - `data/midi_pipeline/`
  - `data/analysis/`: rhythm-layer, instrumental and Other-diagnostic outputs and reports
    (`phase2_analysis`)
  - `data/instrumentals/`: the catalog JSON/SQLite and overrides
  - `data/instrumental_layers/`: per-track layer analysis and media config
  - `logs/`
- Instrumental audio and stems live in `audio/originals/instrumentals/` and
  `audio/separated/instrumentals/`.

`pilot/`, `reference_songs/*_RESULTS.md` and several `phase3_pipeline/outputs/` folders are
covered by the v1 integrity snapshot (`phase3_pipeline/analysis_v2/v1_snapshot.json`). Don't edit
them.

Removed on 2026-12-09 with the other frontend efforts (last tracked at `26f8de8`; untracked parts
in `MIDI-recommendation-removed-2026-12-08/`):
- the rhythm-layer preview player and its exporter, tests and Other diagnostic (`build_preview`,
  `serve_preview`, `validate_preview`, `diagnose_other`, `test_player.cjs`)
- the untracked `preview/` output and `tools/export_onion.py`
- the `onion-site/` worktree of branch `onion-home`. The branch itself is untouched.

## How it works
1. `tools/select_onion_pilot.py` froze 25 songs: seed 1717, local-audio tracks only, stratified by
   metadata language and style.
2. `tools/run_onion_pilot.py` ran the pipeline per song: tuning, beats, separation, transcription,
   lyrics, quantize, layers, patterns, routing, join, rhythm, timeline and onion.
3. A failed stage leaves an explicit `unavailable` record with its reason, never an inferred label.
4. The Gate 1 pattern matcher pairs events one-to-one within one quantized step. Its similarity
   threshold is 0.85 and its acceptance cutoff is 75% (`ONION_PILOT_REPORT.md`, Phase 1).

## Results (`phase2_onion/ONION_PILOT_REPORT.md`)
- 25 of 25 frozen IDs reached a terminal record: all three rings, or an explicit unavailable
  onion.
- Genius exact-match hit rate by metadata language: en 4/4, ja 5/5, ko 0/4, zh 1/3.
- Every section passed alignment validation in only 2 of the 16 vocal songs (both ja).
- For those two songs, ring boundaries agreed with lyric boundaries 16.7% and 22.2% of the time.
  The shuffled-downbeat baselines were 5.4% and 14.1% (1,000 shuffles each).
- Storage: 14.57 GB for the 25 pilot folders plus two shared reference caches, 582.62 MB per
  song.
- The suite had 87 passing tests at pilot completion.

## Unfinished
- `pilot/HAND_CHECK.csv` was created with empty `my_start`/`my_end`/`my_label` columns for a
  listening review (`ONION_PILOT_REPORT.md`, Deliverables).
- `scripts/midi_pipeline/review_workbook.py` needs `openpyxl`, which neither venv has.
- `git worktree list` still shows `onion-site` (and `frontend/scratch/pages-deploy`) as
  "prunable". The worktree was registered with a Windows path, so don't run `git worktree
  prune` from WSL.
