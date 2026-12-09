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

## MVP plan
Task V2, the 2-week voice MVP. Copied verbatim from the owner's kickoff message
(project thread, 2026-12-09 14:49 UTC). Branch `voice/mvp` (from `reorg/phases` @ `b96e068`).

> Start Task V2, the 2-week voice MVP. All threads run locally on my PC, one at a time.
> First copy this whole message into phase5_voice.md (section "MVP plan"), then run Phase 0.
> Propose each next phase's thread and start it yourself once the previous gate passes;
> only wait for me where a phase says "Needs owner".
>
> ## Goal
> Input: plain text (+ optional valence/arousal). Output: speech whose global delivery fits
> the emotion and whose local delivery (emphasis, pauses, lengthening) carries intention.
> The claim to test: rhythmic placement learned from songs makes TTS delivery more
> intentional than (a) plain TTS and (b) an instruction-following expressive TTS driven by
> an LLM-written style prompt. (b) is the competitor that decides whether this is unique.
>
> ## Out of scope for the MVP (deferred, not dropped)
> Genre-specific slopes; human contradiction labelling; recording the owner's voice;
> training an acoustic model from scratch; anything public.
>
> ## Phase 0 - Ground truth and choices (days 1-2)
> One thread, three subagents in parallel:
> a) Repo and machine: state of branch reorg/phases (2nd pass done? merged?); do not merge,
>    ask me. Branch voice/mvp from the reorg/phases tip. Task K status, GPU (nvidia-smi:
>    model, VRAM, in use?), free disk. Copyright status, report only: are site MP3s still
>    tracked, and does one Worker audio URL still answer (HEAD request).
> b) Data inventory from phase3/phase4 outputs: per song language, vocal yes/no, word-level
>    timings, beat grid, sections, Task F words valence and background arousal per section.
>    Counts of songs/sections/words by language, and songs per artist.
> c) Survey, current as of today: open TTS models with a license allowing non-commercial
>    research, that run on this GPU, with per-word/phoneme duration control and ideally
>    pitch/energy control. Also the best instruction-following expressive TTS for baseline
>    (b). Shortlist 3 backbones, run each on 5 sentences, report real-time factor, Whisper
>    WER, and a control demo. Also: emotional-speech corpora (license, size, emotions,
>    language, download) and one speech prominence/emphasis dataset for evaluation.
> Write phase5_voice/prereg.md (HV1, HV2 from the Task V plan, genre slopes removed; the
> Phase 2 transfer test and its margin; the Phase 5 metrics) and commit it.
> Gate 0: one backbone follows requested per-word durations and pauses within 20% median
> error (forced alignment). If none does, the renderer falls back to post-hoc time/pitch
> editing (WORLD or PSOLA) of the default output, flagged as lower quality.
> Needs owner (one batched message): approve backbone, corpus and prominence dataset; any
> token or license acceptance.
>
> ## Phase 1 - Features (CPU, days 3-4)
> Unit: word, with line and section aggregates. Text features use English songs only
> (the TTS speaks English); if there are fewer than 80 English vocal songs, other languages
> join for language-agnostic rhythm features only. Report the split.
> - Rhythm per word: onset vs beat grid (signed, in beats), metrical strength of its landing
>   position, duration in beats, rest before/after (beats), syllables per beat for its line,
>   phrase-final lengthening, held vs its syllable count.
> - Meter-only expectation per word (stress -> strong beat, even syllable spacing). Store
>   deviation = observed - expected. Deviations are the "artist's choice" signal; raw
>   placement mostly reflects the meter.
> - Text per word: POS, content/function, lexical stress, position in line and sentence,
>   punctuation, clause boundary, repetition and rhyme, first mention vs repeat,
>   negation/contrast markers.
> - Labels per section: words valence, background arousal.
> - Drop words whose alignment confidence is under a threshold fixed before looking at
>   outcomes; report the fraction dropped.
> Gate 1: a verifier subagent checks 30 random words from 10 songs against the beat and
> MIDI files; at least 90% land within one 16th note of the computed position.
>
> ## Phase 2 - Registered tests and placement model (days 5-6)
> a) HV1 and HV2 as registered (mixed models, within artist). Sensitivity: re-run HV1 with
>    the top-40 delivery-blind contradiction candidates (Task V plan, step 1) excluded,
>    and with 40 random songs excluded. Effect sizes with CIs; nulls are fine.
> b) Placement model: predict per-word deviation targets (rest before, lengthening,
>    emphasis = metrical-strength deviation) from text features + emotion. Small model
>    (gradient boosting first). GroupKFold by artist.
> c) Transfer test, the crux: on the speech prominence dataset, does the song-trained model
>    predict emphasis and pause locations better than a punctuation-only baseline? Also
>    train a text-only model on that speech data as the ceiling to compare against.
> Gate 2: the song-trained model beats the punctuation baseline on speech by the
> pre-registered margin, with a CI excluding 0. If it fails, say so plainly: the local
> layer then uses the speech-trained model, and song data only feeds the emotion shifts
> that HV1/HV2 support.
>
> ## Phase 3 - Calibration and planner (days 7-8)
> - From the emotional-speech corpus: relative deltas vs neutral, per valence/arousal
>   region, for rate, pause rate and length, F0 mean and range, energy, spectral tilt.
> - Song -> speech: map within-artist song deltas to speech deltas by quantile matching,
>   never absolute values. Clamp every control to the corpus' observed range.
> - Planner: (text, valence, arousal, intensity) -> per-word {duration scale, pause after
>   in ms, accent strength, energy} + global {rate, F0 range}. Default valence comes from
>   the Task F lyric valence model run on the input text. No validated text-arousal model
>   exists, so arousal defaults to neutral unless supplied, and the API says so.
> Gate 3: unit tests pass; controls stay in range; same input gives the same plan.
>
> ## Phase 4 - Renderer and API (days 9-10)
> Backbone from Phase 0, driven by the plan (fallback: post-hoc editing). CLI plus local
> FastAPI POST /synthesize {text, valence?, arousal?, intensity} returning the wav path
> (under audio/voice/) and the plan as JSON (emphasized words, pauses) for inspection.
> Gate 4: rendered durations and pauses follow the plan within 20% median error.
>
> ## Phase 5 - Evaluation and write-up (days 11-13)
> Systems: A backbone default; B instruct-expressive TTS with an LLM-written style prompt;
> C rules only (corpus deltas + punctuation pauses); D ours.
> Test set: 60 new sentences (not lyrics), each with a target valence/arousal and an
> intended focus word, including contrastive-focus sets ("I didn't say SHE took it").
> Written and frozen (committed) before anything is rendered.
> Automatic metrics: speech-emotion-recognizer direction accuracy for the targets; Whisper
> WER; predicted MOS; focus accuracy (does the intended word get the highest acoustic
> prominence, from duration + F0 + energy z-scores); plan-following error.
> A verifier subagent recomputes every table.
> Needs owner (~15 min, the only listening): a local HTML page with 20 blinded,
> randomized A/B pairs (D vs B, D vs A) that saves my choices to a file.
> Deliverables: results in phase5_voice.md with every number traced to a file; model card
> (data, licenses, limits, no artist voices); local demo page. Day 14 is buffer.

## Running log
