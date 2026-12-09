# Phase 4: emotion models on the 325-song MVP (2026-11-12 → 2026-11-22)

The last completed phase. The next phase, Task K (the library replication), is not part of this
folder; see "Next" below.

## What and why
With lyric and rhythmic sections in place, phase 4 asked what the sections *express*. Pretrained
models rate each section in three channels: words, voice and instrumental background. The sample
is the 325-song MVP (300 random + 25 pilot songs, `phase3_pipeline/mvp_325/summary.csv`).
Each round was preregistered before scoring. Model agreement is not evidence of human emotional
accuracy; no human raters exist for these analyses (`emotion/REPORT.md`, `emotion_r2/REPORT.md`).

## Dates
| Date | Commit | Step |
|---|---|---|
| 2026-11-12 | `1a086f4`, `234f010` | Round 1 (Task D) plan registered and bound to pinned models |
| 2026-11-15, 11-17 | `e812719`, `7484df2` | Round 2 (Task F) plan; amendment for the 325-song sample |
| 2026-11-21 → 11-22 | `aff6893` … `051c94d` | Emotion timeline lanes in the local app; display data (Task I) |

## What was built
- `emotion/`: round 1 (protected, frozen): input preparation, text/voice/background scoring,
  aggregation, validation, digest, `REPORT.md`.
- `emotion_r2/`: round 2: section inputs, scorers (`text_scores_r2.py`, `score_text_model.py`,
  `audio_scores_r2.py`, `voicing.py`), statistics and explanations, `digest/`, `display/`
  (Task I), `REPORT.md`. The 325-song outputs (`REPORT.md`, `digest/`, `scores/`, `songs/`,
  `validation/`) are protected.

## How it works
Roles and pinned models are in `emotion_r2/models_amended.json`. Words: T1–T3, plus L1, a
fixed-prompt Qwen3-4B with greedy decoding. Voice: V1–V3 (V2 is a fixed prosody-feature
composite) on the vocal stem, inside a pYIN voice-activity gate. Background: M1–M3 on the
instrumental stem. A channel is trusted when model agreement is ρ ≥ 0.40 and the 10,000-shuffle
repeat test gives p < 0.01 (`emotion_r2/REPORT.md`, "Trust"). H1 compares Genius-sourced
Chorus with Verse sections on background arousal.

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

## Unfinished
- Round-1 modules compute the repo root as their parent folder, now `phase4_emotion/`, so they
  don't run in place. Their outputs are complete; their 17 tests pass.
- Open from round 2: an optional human listening check of the voice gate; M3 licensing and
  M1/M3 training overlap; voice validity on singing; 245 unavailable lyric sections
  (`emotion_r2/REPORT.md`, "Open issues").

## Next: Task K, library replication (incomplete; to be rewritten)
Task K was to repeat the registered round-2 test on the rest of the library. A first attempt was
registered and run from 2026-11-22 to 11-25 (`2a635b5` … `91e3427`). Its state recorded a
stop with an error at `finish analyze` at 2026-12-07T20:31Z, after a resume commit from that
morning (`f8c3344`, only at tag `backup-2026-12-08/codex/library-replication`). On 2026-12-08 its code, docs and run
state were removed so it can be rewritten from scratch (`../meta/README.md`). Its per-song
backend results stay in `outputs/`, and the runner that made them is
`phase3_pipeline/pipeline/library.py`. No replication H1 or chorus/verse statistic is reported
anywhere outside the registered workflow.
