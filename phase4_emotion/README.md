# Phase 4: emotion (2026-11-12 → 2026-11-25; Task K stopped 2026-12-07)

## What and why
With lyric and rhythmic sections in place, phase 4 asked what the sections *express*. Pretrained
models rate each section in three channels: words, voice and instrumental background. Each round
was preregistered before scoring. Model agreement is not evidence of human emotional accuracy;
no human raters exist for these analyses (`emotion/REPORT.md`, `emotion_r2/REPORT.md`).

## Dates
| Date | Commit | Step |
|---|---|---|
| 2026-11-12 | `1a086f4`, `234f010` | Round 1 (Task D) plan registered and bound to pinned models |
| 2026-11-15, 11-17 | `e812719`, `7484df2` | Round 2 (Task F) plan; amendment for the 325-song sample |
| 2026-11-21 → 11-22 | `aff6893` … `051c94d` | Emotion timeline lanes in the local app; display data (Task I) |
| 2026-11-22 → 11-25 | `2a635b5`, `1680005`, `2761c1d`, `91e3427` | Task K: registration, scoring, registered draw, freeze |

## What was built
- `emotion/`: round 1 (protected, frozen): input preparation, text/voice/background scoring,
  aggregation, validation, digest, `REPORT.md`.
- `emotion_r2/`: round 2: section inputs, scorers (`text_scores_r2.py`, `score_text_model.py`,
  `audio_scores_r2.py`, `voicing.py`), statistics and explanations, `digest/`, `display/`
  (Task I), `REPORT.md`. The 325-song outputs (`REPORT.md`, `digest/`, `scores/`, `songs/`,
  `validation/`) are protected.
- `emotion_r2/replication/`: Task K, the registered library replication. Its supervisor is
  `python -B -m phase4_emotion.emotion_r2.replication.supervisor {start,run,status}`. `start`
  resumes from the checkpoints; `launch.ps1` starts it from Windows. See its README.
- `library/`: Task K's backend pass over the rest of the library (protected state).

## How it works
Roles and pinned models are in `emotion_r2/models_amended.json`. Words: T1–T3, plus L1, a
fixed-prompt Qwen3-4B with greedy decoding. Voice: V1–V3 (V2 is a fixed prosody-feature
composite) on the vocal stem, inside a pYIN voice-activity gate. Background: M1–M3 on the
instrumental stem.
A channel is trusted when model agreement is ρ ≥ 0.40 and the 10,000-shuffle repeat test
gives p < 0.01 (`emotion_r2/REPORT.md`, "Trust"). H1 compares Genius-sourced Chorus with Verse
sections on background arousal.

## Results
- Round 1: only background arousal was trusted (ρ 0.564, n = 1,877). Text valence, background
  valence, voice valence and voice arousal were not trusted or not evaluable
  (`emotion/REPORT.md`).
- Round 2, random 300 primary sections: words valence trusted (ρ 0.553); background arousal
  trusted (ρ 0.699); background valence not trusted (ρ 0.353); voice valence and arousal
  PROVISIONAL (ρ 0.504 and 0.93), because the pYIN gate misses many lyric sections.
- Round 2 H1, random cohort, 146 songs: median chorus-minus-verse lift 0.258, 71.9% above zero,
  one-sided Wilcoxon p = 4.34e-12. This is a development robustness check, not confirmation.
  H2/H3 were not run because background valence failed (`emotion_r2/REPORT.md`, "H1").
- Task K preflight: 803 non-MVP songs, 728 with local audio and 75 without
  (`emotion_r2/REPLICATION_PROGRESS.md`). Library backend pass: 724 done, 4 failed
  (timeouts), 64.15 GPU-hours, 3,971 of 5,450 lyric sections validated
  (`library/FULL_RUN_REPORT.md`). No replication H1 or chorus/verse statistic exists outside the
  registered workflow, and none is reported here.

## Unfinished
- Task K stopped with an error at `finish analyze`. `emotion_r2/replication/progress.json`
  records `stopped_error` at 2026-12-07T20:31:57Z; that day's resume commit `f8c3344` exists only
  at tag `backup-2026-12-08/codex/library-replication`. Before it reruns, Task K must be
  re-registered (list in `../meta/README.md`).
- Round-1 modules compute the repo root as their parent folder, now `phase4_emotion/`. They are
  imported, not run: the Task K adapters pass the paths they need explicitly.
- Open from round 2: an optional human listening check of the voice gate; M3 licensing and
  M1/M3 training overlap; voice validity on singing; 245 unavailable lyric sections
  (`emotion_r2/REPORT.md`, "Open issues").
