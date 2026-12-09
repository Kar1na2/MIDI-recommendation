# Phase 5: voice (Task V)

Folder: [`phase5_voice/`](phase5_voice/) (empty: `.gitkeep` only).

**Status: planned; V0 work reverted 2026-12-08.** There are no results. The V0 attempt (design,
preregistration and a first feature extractor, 2026-12-02 → 12-03, `388e019`, `b4d0a40`) was
deliberately undone on 2026-12-08 and will restart from scratch. It survives only in history:
- tag `backup-2026-12-08/codex/library-replication`
- `stash@{0}`

It is not restored here.

## The plan (from the reverted design; to be re-registered)
Sources: `docs/voice/DESIGN.md@b4d0a40` and `docs/voice/ANALYSIS_PLAN_V.md@b4d0a40`.

- **Question.** How is a section's vocal *delivery* related to the emotion it carries? Delivery
  covers timing, pitch, energy, voice quality and clarity. The study treats this as delivery
  style plus a speech-rendering system, not an artist-voice model.
- **Data.** The vocal subset of the fixed 325-song set from phase 4, minus preregistered
  exclusions.
  - Intended emotion uses only the trusted phase-4 channels: words valence (T1/T3/L1) and
    background arousal (M1–M3).
  - Voice models V1/V3 stay provisional and are neither inputs nor labels.
  - The Task K cohort is confirmation-only, after Task K is complete. No H1 or chorus/verse
    comparison is run on replication songs.
- **Features.** Per section, a CPU extractor measures:
  - rate and timing: syllable rate, pauses, phrase-final lengthening, onset offset
  - pitch: F0 range and variability, vibrato
  - energy: vocal-to-backing level, dynamic range
  - voice quality: CPP, HNR, spectral tilt, H1–H2
  - ASR confidence and WER

  Missing inputs stay missing, never imputed. Onset-based tests are gated on a median absolute
  onset error below 20 ms against synthetic clicks and hand-checked onsets.
- **Hypotheses.** Mixed models with artist and song random effects.
  - HV1 (primary, one-sided α 0.01): lower words valence predicts fewer syllables per beat.
  - HV2–HV5 are secondary and Holm-corrected: energy and clarity with arousal, onset timing,
    genre heterogeneity, and contradiction sections.
  - Genre estimates are reported only at ≥ 15 songs and ≥ 100 sections.
- **Planner and rendering.** Map emotion, genre family, mode and text features to prosody
  controls.
  - Ridge and gradient boosting are tested before any MLP, on held-out artists.
  - The planner must beat a literature-based rule baseline.
  - Evaluation includes a blind listening test with ≥ 5 listeners and 24 items.
- **Gates.**
  - No artist timbre is learned, stored or imitated, and no song-derived speaker embeddings are
    used. Output is limited to the developer's own recorded voice or a suitably licensed TTS
    voice.
  - Code, weight and corpus licenses must be recorded before use.
  - No audio, stems, lyric text, weights or embeddings are released.

## Before it restarts
- Re-register the design and analysis plan from scratch. Commit the genre/mode rules and frozen
  exclusions before any prosody–emotion comparison.
- Task K (the library replication) is incomplete and is being rewritten. See
  [phase4_emotion.md](phase4_emotion.md), "Next".
