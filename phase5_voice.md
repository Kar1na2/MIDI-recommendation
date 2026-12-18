# Phase 5: voice (Task V)

Folder: [`phase5_voice/`](phase5_voice/). Live status: [`phase5_voice/STATUS.md`](phase5_voice/STATUS.md).

**Status (2026-12-17): MVP in progress (Task V2), phase F4 of L0-F4: deliverables finished and tagged
`voice-full-v1`, Gate 4 FAIL, audit corrections applied.** Final test, 60 fresh
sentences (`phase5_voice/f4/results.json`):
- When the caller names the word to stress, the product makes it most prominent in 17 of 24, against 1 for a
  prompted Qwen3-TTS (prereg P2, supported). Measured automatically, not by listeners.
- When it must choose the word itself it does no better: 6 of 36 against 7 (P1, not supported); the plain voice scores 11.
- It moves arousal the right way in 43 of 55, less often than prompted Qwen3-TTS (50 of 55). Valence is at chance (27 of 53).
- Gate 4 (plan-following) failed on one criterion, the confidence interval of pause timing.
- A rate-only song cue adds nothing over prompted Qwen3 (F2). Song-derived word emphasis is untested: word timing
  never passed its measurement gate. Failed gates are in the running log below.

**Earlier V0 work, reverted 2026-12-08.** The V0 attempt (design,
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

### Amendment 1 (2026-12-09)
Copied verbatim from the owner's message (project chat, 2026-12-09 14:56 UTC).

> Amendment 1 (2026-12-09). Read all of it before starting the next thread, and pass the
> parts that apply to the thread running now. Update phase5_voice.md ("MVP plan") and the
> project instructions to match. Nothing here relaxes a hard rule unless it says so.
>
> ## Two deliverables
> - Voice Lite (like mvp_325): works end to end on the 325-song dev set. Done by Sun Dec 13
>   KST; hard cap Mon Dec 14.
> - Voice Full: confirmed on the Task K songs. Done by Wed Dec 23; Thu Dec 24 is buffer.
> Lite cuts scope, never rigor: prereg, gates, verifier and no-fallback rules apply to both.
>
> ## T0 - Task K restart (first, about 2 h, before the next voice thread)
> Diagnose the stop on unmapped GM programs 115/116, fix the mapping (log the decision; no
> silent defaults), dry-run, then resume Task K detached in its own tmux window so it runs
> while the voice threads work. Measure throughput over the first hour and report an ETA for
> all pending songs. Task K writes only to its own paths; voice threads read only the 325 dev
> outputs until Full. Voice GPU jobs must fit beside Task K; if they don't, tell me.
> If Task K's ETA is later than Fri Dec 18 18:00 KST, tell me. Default: the confirmation set
> is frozen to the songs finished by then, recorded in prereg.md before any is analysed.
>
> ## Lite phases (one thread each; start the next when the gate passes)
> L0 Setup (Dec 10): the Phase 0 already running, trimmed. Survey timeboxed to 4 h, ONE
>    backbone chosen by end of day (the 3-way comparison moves to Full). Corpus, speech
>    prominence dataset, prereg.md covering Lite and Full, including the Task K
>    confirmation set and its cutoff rule. Gate 0 as written.
> L1 Features (Dec 11): Phase 1 on the English dev songs. Gate 1.
> L2 Models (Dec 12): Phase 2b placement model and 2c transfer test (Gate 2). Emotion layer
>    = corpus deltas only (Phase 3, first bullet). HV1/HV2 move to Full.
> L3 Render + eval (Dec 13): renderer + CLI; 30 frozen test sentences; systems A, B, D;
>    automatic metrics only (focus accuracy, SER direction, WER, plan-following error).
>    "Lite results" section in phase5_voice.md, local demo page in frontend/voice-demo/
>    (not deployed). Gate 4 + verifier. Local tag voice-lite-v1.
>
> ## Full phases
> F1 (Dec 14-15): 3-backbone comparison (switch only if one clearly wins on the Gate 0
>    metrics); HV1/HV2 on the dev set as registered.
> F2 (Dec 16-18): song->speech quantile calibration (full Phase 3); planner v2; FastAPI
>    (Phase 4).
> F3 (Dec 19-20): features on the frozen Task K confirmation set; HV1/HV2 confirmation;
>    placement model evaluated on Task K songs BEFORE any retraining; then retrain on dev +
>    Task K for the release model.
> F4 (Dec 21-23): full Phase 5 (60 sentences, A/B/C/D, listening page for me), model card,
>    write-up. Local tag voice-full-v1.
>
> ## Site
> Demos stay local. Putting one on the site is my later decision: it needs a TTS license
> that allows redistributing outputs, and only pre-rendered clips of our own test
> sentences. Prepare, don't deploy.
>
> ## Status updates
> Keep phase5_voice/STATUS.md current, committing at each update, in exactly this format:
> STATUS <Lite|Full> <phase id + name> - <YYYY-MM-DD HH:MM KST>
> 1. Current phase: <id name> (<n> of 8)
> 2. Done in this phase: <bullets, each with a number or file path>
> 3. Left in this phase: <bullets>
> 4. ETA: this phase <date time KST> (<high|med|low> confidence, why); Lite <date>;
>    Full <date>
> Gates: L0 . L1 . L2 . L3 . F1 . F2 . F3 . F4 (pass/fail/pending) | Task K: <done>/<total>,
> ETA <time>
> Blocked on me: <none | item>
> Post it:
> - at each phase start and end, and whenever a gate fails;
> - at the first step boundary after 09:00 and 21:00 KST while a thread is running (push
>   notification with lines 1 and 4; full block in STATUS.md);
> - whenever I write "status" here (reply with the block, refreshed).
> ETAs come from measured progress. When one slips, say so and why.
>
> ## Audits
> - Every phase: the verifier subagent from the project instructions.
> - After L3 and after F4, and whenever I write "audit <phase>": a separate thread that did
>   not do the work. It reports AUDIT PASS/FAIL with a list covering:
>   - every number in the report recomputed from its source file;
>   - prereg.md committed before the first commit that reads outcome data (git log order);
>   - no gate, threshold or hypothesis changed after registration without a listed
>     deviation;
>   - the phase diff has no silent fallbacks (bare except/pass, defaults substituted for
>     missing data, swallowed model-load errors);
>   - test counts equal or higher; protected hashes unchanged;
>   - git ls-files has no audio, weights or lyric text; nothing pushed;
>   - demo audio follows its plan JSON (forced alignment) for every frozen sentence.

### Amendment 2 (2026-12-10 23:50 KST): operating mode
> Amendment 2: operating mode. Add the "Operating mode" section below to the project
> instructions (keep everything else), then apply it starting with the two pending calls.
>
> # Operating mode
> You run the agents directly. I am not a relay. For every thread report or event:
> 1. Read it critically, the way you already do.
> 2. Decide the next step yourself, inside the plan and the hard rules.
> 3. Write the thread prompt yourself and start the thread (or send it to the running
>    thread), then tell me what you did. Don't hand me prompts to copy unless the step is
>    an ASK (below).
> 4. When a thread asks a question that you have the authority to answer, answer it
>    yourself. Only questions in the ASK list come to me.
>
> ## ACT vs ASK
> ACT (do it, then report): anything reversible with git or by re-running. That covers
> choosing the next phase, re-scoping inside the goal, retries, fixes, swapping a model or
> dataset that is already approved, ordering threads, audits, and new pre-registrations
> (committed before any data they cover is looked at).
> ASK (post the ready prompt and wait for my "go D<n>"): everything already on the go-ahead
> list in the instructions, plus dropping the song-derived component entirely, changing or
> abandoning a hypothesis that is already registered, anything public, and any single step
> estimated at more than 12 GPU hours. There is no timeout: ASK waits.
>
> ## Every dispatch gets a decision record
> Before starting or redirecting a thread:
> - Give the decision an id D<n> (counting up from D1).
> - Have the thread's first action be `git tag ckpt/D<n>` on voice/mvp (and on any other
>   branch it will touch). Never move or delete ckpt tags.
> - The thread appends to phase5_voice/DECISIONS.md: id, time KST, decision, why (1-3
>   lines), the full prompt, the ckpt tag, and how to undo it.
> Task K and other long background jobs are never rolled back; their state is only noted.
>
> ## Thread prompts you write
> Make each one standalone: the goal and how it serves the two-layer claim; the input paths;
> what is already known (with numbers and paths); the constraints (hard rules, prereg); the
> done criteria (gate with thresholds); the report format; and what to do if blocked
> (stop and say exactly what is missing). The thread uses subagents for parallel work and a
> verifier subagent before reporting done.
>
> ## Posts to me (under 15 lines; push-notify the first line)
> ## <event> - <YYYY-MM-DD HH:MM KST>
> What happened: 2-5 bullets, numbers with source paths
> My read: 1-3 honest sentences, including what the result does NOT show
> Did: D<n> <one line>, thread "<name>", checkpoint ckpt/D<n>
>    (for an ASK: "Needs you: <question>" and the prompt collapsed under it)
> Next: what runs now, and when you'll post next
> Undo: "rewind D<n>"
> The STATUS block (Amendment 1) keeps its own schedule and format.
>
> ## My commands
> - "pause": start nothing new. Tell running threads to stop at the next safe point and
>   commit. Background jobs (Task K) keep running. Reply with the latest STATUS.
> - "resume": continue from where you paused.
> - "rewind D<n>": start a thread that creates branch voice/rewind-D<n> from ckpt/D<n> and
>   moves voice/mvp there; the old tip stays on voice/pre-rewind-D<n>. Nothing is deleted.
>   Mark later decisions in DECISIONS.md as rewound, then propose the next step.
> - "go D<n>", or "change D<n>: <edit>", for ASK items.
> - "status", "audit <phase>" as before.
>
> # Apply now to the two pending calls
> Before deciding, weigh these points:
> - Gates 0 and 4 failed: the renderer didn't follow the plan, and the WORLD edits cost about
>   0.5 MOS. Focus accuracy of 2 vs 2 out of 30 is at the floor. That means the renderer
>   can't express emphasis at all, so D vs D0 is uninformative. It does NOT show that the
>   songs add nothing. Write the Lite report with that wording.
> - So Full's first job is a renderer that can express the plan. Then test the song signal
>   against the strongest system, not only against our own ablation:
>   * R-a: Kokoro's native controls, if they allow per-word or per-phrase duration and
>     pitch (verify, don't assume).
>   * R-b: Qwen3 as the renderer, with the planner's output turned into its style
>     instruction plus emphasis and pause cues. Test B (LLM-written prompt) vs B+song
>     (the same prompt with planner-derived cues) and B+song vs B+shuffled cues (control).
>   Pick whichever renderer passes Gate 0 (plan-following). If neither does, report that
>   and stop the renderer work there.
> - Register the new hypotheses (renderer gate, B+song > B on focus and arousal direction,
>   shuffled-cue control, and the syllables-per-beat-only ablation) before any Full
>   rendering. If nothing beyond syllables per beat survives by the end of F2, the write-up
>   reports the null and the product is the best working system with the emotion layer,
>   described honestly.
> - Audit: waiting for Task K (about 02:00 KST) is fine. No F-phase thread starts before
>   AUDIT L3 passes.
> These are ACT decisions: decide, dispatch, and post using the format above.

Correction note (D3, 2026-12-11; the quote above stays verbatim): "Focus accuracy of 2 vs 2 out
of 30" is the McNemar discordant-pair count of the D vs D0 focus comparison, not accuracy. Focus
accuracy is D 5/30 vs D0 5/30 (`phase5_voice/l3/results.json`, `systems` focus_U + focus_M). The
floor conclusion still holds (set M: D 0/12). "The WORLD edits cost about 0.5 MOS" is inferred:
-0.54 is the whole D vs A predicted-MOS gap.

## Running log

### L0 Setup (was Phase 0) - done - 2026-12-10 KST
**Did:** branch `voice/mvp`; plan + Amendment 1 copied here; prereg.md for Lite and Full
(Gate 0 protocol committed `f52b4df` before any render; rest `b9a5b91`, `9260180`); repo and
machine check; data inventory; TTS/corpus/prominence survey; Gate 0 on one backbone;
independent verifier. T0 (Task K) diagnosed, restart waits on the owner.

**Numbers**
- GPU RTX 4060 Ti 16,380 MiB; `make test` 225 pass (`phase5_voice/phase0/a_repo_machine.md`).
- 325 songs, 306 vocal, 118 English vocal; all 118 have vocal stem, lyrics, beats and >= 1
  section with all six labels (909 sections); only 41 have stored word starts (LRCLIB), none
  have stored per-word WhisperX timings; 243 artists, median 1 song
  (`phase5_voice/inventory/summary.json`, `per_song.csv`; verified `phase5_voice/phase0/VERIFY_L0.md`).
- Gate 0, Kokoro-82M `af_heart`: E_dur 0.110 (null 0.250, 60 words), E_pause 0.197 (null
  0.665, 10 pauses); WER default 0.000, controlled 0.017; RTF 0.018 / 0.028; peak VRAM 0.7 GB
  (+1.3 GB aligner, ~4.1 GB Whisper large-v3) (`phase5_voice/phase0/gate0_summary.json`,
  `gate0_words.csv`; E values recomputed exactly by the verifier from its own re-alignment).
- Control demo: F0 x1.25 on one word -> +3.19 st measured (requested +3.86), others -0.04 st;
  energy offset -> +1.59 dB on the word (`phase5_voice/phase0/c_survey_backbones.md`).
- Caveat: only 2 of 10 scheduled pauses are >= 20 dB below speech; 4 of 5 150 ms gaps are
  within 4 dB (aligner boundary, not silence) (`VERIFY_L0.md`). Added to Gate 4 as a reported
  check.

**Gate 0: pass** (E_dur 0.110 <= 0.20, E_pause 0.197 <= 0.20, both below null). Pause margin thin.

**Files changed:** phase5_voice.md, phase5_voice/{prereg.md, STATUS.md, inventory/, phase0/},
paths.toml (3 keys), .gitignore (2 lines). Ignored: audio/voice/phase0/kokoro/ (17 wavs),
phase5_voice/{data,model_cache}/ (4.4 GB weights). Venvs /home/usr/venvs/voice-{kokoro,eval}.

**Needs owner:** approve backbone Kokoro-82M; baseline (b) Qwen3-TTS-12Hz-1.7B-CustomVoice
(Parler-TTS Mini fallback); corpus (MSP-Podcast needs your signed academic licence; EARS
CC BY-NC as interim); prominence set (LibriTTS crowdsourced emphasis, CC-BY-4.0); Task K
restore vs rewrite.

**Next:** L1 Features (word re-alignment on vocal stems, prereg section 5, Gate 1). Notes for
L1: 4 pilot songs live only under `phase3_pipeline/mvp_325/songs/`; keep torchaudio <= 2.8
(`forced_align`).

### L1 Features - blocked - 2026-12-10 KST
**Did:** registered L1 implementation details (prereg 5b, `dca7c0d`, `0de9ac6`) before any
alignment output; rebuilt each section's lyric text with the round-1 rule and checked it
against the round-2 `text_sha256` (0 mismatches); re-aligned every word of the 118 English
vocal songs on `stems/vocals.wav` with MMS_FA (GPU, 184 s); applied the registered 0.50
confidence drop. The registered stop rule fired, so no rhythm or text feature was computed
and Gate 1 was not run. Timing-only diagnostics (no outcome data) were run to inform the
decision. (D3 note: "no outcome data" is too strong. These diagnostics compare MMS_FA onsets
with LRCLIB word starts and voice-MIDI notes, which later served as Gate 1 reference data in 5c
and 5d. 5d discloses the LRCLIB look; see prereg Deviations.)

**Numbers**
- 43,028 words in 880 aligned sections: 9,634 kept, 33,101 below 0.50, 282 unalignable,
  11 in 1 line window too short to align. Dropped 77.6% overall, above the 40% stop limit
  (`phase5_voice/l1/align_summary.json`).
- Word confidence quantiles p10/p25/p50/p75/p90 = 0.006 / 0.034 / 0.204 / 0.475 / 0.747
  (`phase5_voice/l1/align_diagnostics.json`). Per-song kept share median 0.18; 5 of 118
  songs keep >= 60% (`align_summary.json`).
- Not a window artefact: lines aligned in WhisperX windows keep 10.4% (993 / 9,535); whole
  LRCLIB sections keep 25.8% (8,641 / 33,493) (computed from `<voice_data>/l1/align/*.json`).
- Timing check vs LRCLIB word starts (41 songs, cross-check only): kept words median
  |diff| 0.162 s (63.0% within 0.25 s); dropped words 0.306 s (44.1%)
  (`align_diagnostics.json`). Confidence carries timing information, but even kept words are
  often more than one 16th note off.
- Voice-track MIDI is a weak reference: at least 25% of word onsets are more than
  23 s from any voice note; within 0.10 s: kept 45.1%, dropped 41.6%, onset-shift null 32.6%
  (`align_diagnostics.json`).
- Protected inputs (773 files) hashed before and after: 0 changed, 0 missing; manifest sha256
  `b38515a0…` both times (`phase5_voice/l1/hash_check.json`).

**Gate:** L1 not reached. Prereg 5 stop rule: fail (77.6% dropped > 40%).

**Files changed:** phase5_voice/prereg.md (section 5b), phase5_voice/l1/{align.py,
align_diagnostics.py, hash_inputs.py, align_summary.json, align_diagnostics.json,
hash_check.json}, STATUS.md. Ignored: `<voice_data>/l1/` (word alignments with lyric words,
hash manifests). Venv /home/usr/venvs/voice-feat (spaCy 3.8 + en_core_web_sm 3.8.0, cmudict,
pyphen) for the feature step.

**Needs owner:** choose how L1 continues (any change is a listed deviation; 0.50 is not
lowered by me): (1) replace the confidence rule with a two-aligner agreement rule (keep a word
when MMS_FA and WhisperX word starts agree within one 16th note), 40% stop rule kept, one
re-run; (2) stop the song-based local layer for Lite (L2 local layer = speech-trained model,
song data feeds emotion only); (3) another rule you name.

**Next:** waits on the owner's choice. Under (1): register the rule in prereg first, then
WhisperX word alignment of the 118 songs (~2-3 h), features, Gate 1.

### Owner decisions on L0 - 2026-12-10 KST (owner message in the project thread, 16:17 KST)
1. Backbone Kokoro-82M: approved. 2. Baseline Qwen3-TTS-12Hz-1.7B-CustomVoice, Parler-TTS
Mini fallback: approved. 3. Emotion corpus: EARS (CC BY-NC) now; MSP-Podcast licence will
not be signed during this MVP. 4. Prominence set LibriTTS crowdsourced emphasis: approved.
5. Task K: restore (not rewrite). 6. Real silence >= 20 dB below speech is a hard Gate 4
requirement; re-check Gate 0's pause error with it (prereg section 1b, registered before
computing). L1: if re-alignment does not bring the word drop under 40%, stop and give options;
the 0.50 threshold is not lowered.

### Gate 0 re-check (prereg 1b) - fail - 2026-12-10 KST
**Numbers:** Kokoro-82M controlled E_pause_sil 0.629 (limit 0.20), null 0.871; silent ms per
pause (after word 3 / 7): s1 0/420, s2 20/110, s3 70/0, s4 150/460, s5 20/340
(`phase5_voice/phase0/gate0_silence.json`). Independent verifier recomputed all 20 values
exactly; a 5 ms frame shift gives 0.617, still FAIL (UNSOURCED, D3: the 5 ms-shift value is in
no committed file; the D2 auditor's scratch recompute gave 0.6167).
**Gate:** Gate 0 under 1b: FAIL. Nothing adjusted. Registered fallback (prereg section 1):
post-hoc time editing (WORLD/PSOLA), or another backbone in F1.
**Task K diagnosis:** analysis stopped 2026-12-07T20:31Z a second time: `finish.py` line 272
calls `family_features` without the program_112-119 / english_horn aliases that `f8c3344`
added to the fit, so the audit refit raises "Unknown explanation instrument". No song
was mid-write (transcription finished 2026-11-24; no Task K process since 12-07). The code
requires branch `codex/library-replication` and the pre-reorg layout; run state (14 GB) is in
`../MIDI-recommendation-removed-2026-12-08/phase4_emotion/emotion_r2/replication/`.

### L1 Features - blocked (Gate 1 fail) - 2026-12-10 KST
**Did:** registered 5c (two-aligner rule, kept+dropped Gate 1, bias report, line-level
fallback) and 1c (Lite renderer) before running (`334b158`); drop breakdown; WhisperX second
alignment on the same stems/text/windows (GPU, 537 s); agreement rule; Gate 1 sample; Lite
features (8th-note resolution) and bias report; independent Gate 1 verifier (own code).

**Numbers**
- Breakdown of the 5b drop: text-mismatch sections hold 2.6% of dropped words; WhisperX-text
  sections (text = what ASR heard) drop 89.6%; 41% of drops are in songs with no ASR reference;
  rap 71.5% vs sung 81.1% dropped; 0 repeat markers detected. Rule: no text fix
  (`phase5_voice/l1/drop_breakdown.json`).
- WhisperX: 42,878 words timed, 150 in groups with a word-count mismatch
  (`align_wx_summary.json`).
- Agreement (1/16 note at local tempo): 33,255 kept, 9,323 disagree, 282 + 11 MMS failures,
  18 off grid, 139 count mismatch; dropped 22.7% (stop limit 40%, not fired)
  (`agree_summary.json`). Median MMS-WX onset difference 0.021 s.
- Gate 1 (independent verifier, `gate1_verify.json`, code `gate1_verify_independent.py`):
  (a) beat position 60/60 exact; (b) voice-MIDI note within 1/16: kept 11/30, dropped 9/30;
  chance baseline (kept shifted +0.37 s) 8/30. Most failures are 1-232 beats from any voice
  note (voice track covers only parts of several songs). Restricted to words within 4 beats
  of a voice note: kept 11/14, dropped 9/12 (post hoc, not a gate).
- Bias (`bias_report.json`): kept rate by song p10 0.51, median 0.79; 10 of 112 songs < 0.5
  (118 - 112 = 6 songs have no word with an MMS_FA onset); similar by metrical strength
  (0.76-0.80), but NOT by style: rap 0.871 (15,512 words) vs sung 0.725 (27,223 words), so the
  agreement rule keeps rap words more often (a real selection bias). Onset-deviation SD kept
  0.55 beat (n 33,248 kept words with an MMS_FA onset) vs 0.95 for all MMS-onset words
  (selection narrows the target).
- Lite features written for 33,251 kept words (`features_summary.json`
  `kept_words_with_features`); not used until Gate 1 passes.
- (Corrected under D3, 2026-12-11: "10 of 118" -> "10 of 112", "33,248" -> "33,251", and
  "similar by ... style" replaced with the rap/sung rates; all from the files named.)

**Gate:** Gate 1 FAIL (11/30 kept words pass, need >= 27). Nothing adjusted. The kept vs dropped
pass rates (37% vs 30%) do not show that agreement selects better-timed words.

**Needs owner:** see thread options. **Next:** waits on the owner.

### L1 Features - partial (Gate 1 fail under 5d; line-level fallback) - 2026-12-10 KST
**Did:** registered 5d before reading LRCLIB for it (`c28d3f8`); scored Gate 1 on LRCLIB word
starts (`gate1_lrclib.py`); independent verifier reimplemented it; switched to the registered
line-level layer without waiting, as the owner instructed (`line_features.py`).
**Numbers** (`phase5_voice/l1/gate1_lrclib.json`)
- 41/41 songs qualify (LRCLIB duration within 2 s). Test halves: 4,171 kept, 737 dropped words.
- Kept within 1/16: 0.718 [95% CI 0.621, 0.824]; dropped 0.273 [0.187, 0.388]; difference
  0.446 [0.301, 0.563]; chance (kept +0.37 s) 0.068. Median error kept 0.10 beat, dropped 1.02.
- Secondary 30-word sample: 23/30.
- Verifier (own code): kept 0.721 [0.625, 0.824], dropped 0.254, diff 0.467, chance 0.066;
  same verdict. UNSOURCED (D3): the verifier's output was never committed, so these verifier
  numbers, "best 0.735" and "~0.84" below exist only in this paragraph. The gate verdict rests
  on `gate1_lrclib.json`, not on them. Small count differences come from line matching (it parsed the YAML with
  BaseLoader; `yaml.safe_load` in the builder turns words such as "yes"/"no" into booleans,
  which unmatches those lines) and the word order of the split. No reading of the unspecified
  details reaches 0.90 (best 0.735, highest CI bound ~0.84).
- Line-level layer: 6,135 lines; edges from kept words 3,696, WhisperX windows 665, missing
  1,774; coverage syllables/beat 71%, final lengthening 66%, pause before/after 52%
  (`line_features_summary.json`). Medians: 2.34 syllables/beat, lengthening 1.66.
**Gate:** Gate 1 (5d) FAIL: criterion (i) 0.718 < 0.90; criterion (ii) passes. The agreement rule
does select better-timed words (kept 72% vs dropped 27% vs chance 7%), but not precisely enough
for word-level features. Word-level emphasis comes from the LibriTTS model (5c fallback).
**Next:** text features and line/section aggregates on the line layer; then L2.

### L1 Features - done (line-level layer; word-level Gate 1 failed twice) - 2026-12-10 KST
**Did (since the 5d report):** owner decisions of 19:33 KST registered as prereg 5e before L2
(missing vs zero, inference unit = phrase breaks + per-phrase pacing, Gate 2 at break level on
LibriTTS); missingness report; text features (spaCy 3.8.0) and section aggregates; tracked
pre-commit guard on voice/mvp; read-only stash inventory; independent verifier recomputed the L1
numbers.
**Numbers**
- Missing vs real zero, all 6,135 lines (`phase5_voice/l1/missingness.json`): syllables/beat
  missing 29.0%, zero 0.5%; pauses missing 48.4%, zero 25.9%; final lengthening missing 34.2%.
  Missing is higher for sung than rap (syll/beat 33% vs 20%) and rises with tempo (23/27/36%).
  31 syllables/beat "zeros" are lines with no countable syllables (digits/symbols); flagged for
  L2: they will be treated as missing, listed as a deviation before training.
- Text (`text_features_summary.json`): 880 sections, all with both labels (all 3 channels
  present; consensus = mean of the three z-scores within 1e-12, verifier); 6,135 lines;
  negation in 1,069, contrast in 328, rhyme in 1,953.
- Verifier: agreement counts, line edges/coverage, missingness and text counts all MATCH
  (word-by-word status and onsets to 1e-9). Note: `beats_per_bar` is null in beats.json (in 78
  of the 118 songs; count added under D3), so
  `select_grid` gets None; using the per-song mode instead gives identical beat times in all
  118 songs.
- Hook (`.githooks/pre-commit`, `check_staged.py`): refused a force-added .mp3, a symlink and an
  LRC lyric line. Stash inventory (`phase5_voice/inventory/stash_inventory_2026-12-10.tsv`):
  one stash, 147 files; 115 pre-Dec-1 (111 deletions), 5 V0, 27 undetermined (git keeps no
  file times and no identical copy exists on disk).
**Gate:** word-level Gate 1 FAIL (5c 11/30; 5d 0.718 < 0.90). Phase continues on the registered
line-level layer; L1 is done on that layer, not at word level.
**Files changed:** phase5_voice/prereg.md (5c, 5d, 5e, 1b, 1c, deviations), phase5_voice/l1/*,
phase5_voice/inventory/stash_inventory_2026-12-10.tsv, .githooks/.
**Deviations (listed in prereg):** Task K restored plan bytes; mislabelled commit `9627ac1`.
**Next:** L2: break model + pacing model on lines, Gate 2 on LibriTTS test-clean (download ~1.2 GB),
emotion layer on EARS.

### L2 Models - done (gate fail -> registered fallback) - 2026-12-10
Did: song break model and per-line pacing model (5e); Gate 2 on LibriTTS test-clean; registered
5f before reading train-clean-100; LibriTTS break model; EARS emotion layer (3b, 30 speakers).
Numbers:
- Song break model: 42,148 junctures, 94 artists, OOF F1 0.642, AUROC 0.920, threshold 0.33;
  punctuation-only on songs F1 0.063 (`phase5_voice/l2/break_model.json`).
- Pacing (`pacing_model.json`): OOF R2 syll/beat 0.054 (n 4,325), final lengthening -0.098
  (n 4,039), pause after -0.023 (n 3,164). Only syll/beat beats the mean; the other two use the
  median (no text signal).
- Gate 2 (`gate2.json`): 500 utts, 35 speakers, 11,487 junctures, 947 pauses. F1 song 0.190 vs
  punctuation 0.618, diff -0.429 [-0.474, -0.379]. FAIL.
- 5f (`libritts_break_model.json`, `gate2_libritts_model.json`): 5,000 train-clean-100 utts,
  232 speakers, OOF F1 0.674 (train punctuation 0.667); test-clean F1 0.621 vs punctuation
  0.618, diff +0.003 [-0.007, +0.011]. Planner uses it per 5f; in practice it is punctuation.
- EARS (`ears_layer.json`), per unit arousal: F0 +2.65 st [1.80, 3.62], energy +5.08 dB
  [4.33, 6.14], tilt +4.60 dB [3.75, 5.30], rate +0.095 log [0.049, 0.152]. Valence: tilt
  -0.57 dB [-0.90, -0.07], rate -0.028 [-0.046, -0.005]; F0/energy CIs span 0. Pause length not
  estimable (515/660 files have no pause >= 150 ms; CIs degenerate).
Gate: Gate 2 fail (-0.429 vs +0.10 required). Fallback per 5e/5f: breaks from LibriTTS model,
songs set per-phrase pacing only (syllables per beat).
Verification: independent subagent recomputed all numbers: match. One definition deviation
(punctuation before a closing quote, 6 junctures; no outcome changes), listed in prereg.
Files changed: phase5_voice/l2/*.py, *.json; prereg 5f + deviations.
Needs owner: none. Honest read: songs add little to phrasing or pacing beyond syll/beat;
the intention layer in Lite is thin.
Next: L3 (1c renderer, Gate 0 re-run, render + eval).

### L3 Render + eval - done (Gate 0 FAIL, Gate 4 FAIL, primary claim not supported) - 2026-12-10
Did: registered 4b (song = punctuation-like breaks + song syllables/beat pacing + EARS emotion;
ablation D0), 4c (emphasis model), 1d (owner's pause redefinition); froze 30 sentences, B
prompts (separate agents); built the 1c renderer; Gate 0 runs 1-3 and the 1d re-run; rendered
A (Kokoro), B (Qwen3-TTS ryan + LLM prompt), D, D0; scored per section 4 Lite.
Numbers (`phase5_voice/l3/results.json` unless noted):
- Focus, set U (18; chance 1.5): A 1, B 3, D 5, D0 3. D>A 5 vs 1, Holm p 0.22; D>B 3 vs 1,
  Holm p 0.31. Primary claim not supported (low power, stated up front). Set M (12, focus
  given): A 0, B 1, D 0, D0 2: the +2 st / +3 dB accent rarely makes the word the most
  prominent (the focus word was the F0 maximum in 3/12 M, 5/18 U for D0). (D3 correction: the
  5/18 counts the PLANNED set-U word (emphasis model's choice); for the INTENDED focus word it
  is 2/18 (`phase5_voice/d3/l3_default_counts.json`, partial_z.D0).)
- Emotion direction vs A (valence / arousal, of 26 each): B 14 / 26, D 13 / 19, D0 13 / 15.
- Songs test D vs D0: focus McNemar discordant pairs 2 vs 2 (p 1.0; focus accuracy D 5/30 vs
  D0 5/30, from `systems` focus_U + focus_M); emotion discordant pairs 4 vs 0 (p 0.125); MOS +0.003
  [-0.107, 0.110]; WER -0.003 [-0.010, 0.0]. UNINFORMATIVE: Gates 0 and 4 failed (the
  renderer did not follow the plan) and focus is at floor (the renderer cannot express
  emphasis), so this comparison cannot detect a song effect. It does NOT show that the songs
  add nothing. (Wording corrected 2026-12-10 under D1; numbers unchanged.)
- MOS: A 4.50, B 3.91, D 3.96, D0 3.96. Guardrail D vs A: MOS -0.54 (limit -0.3) FAIL; WER
  -0.3 points pass.
- Gate 0: FAIL (runs 1-3 in `phase5_voice/l3/`; 1d fresh set `gate0_fresh.json`: E_dur 0.111,
  silence error 0.264, aligner bias +13.5 ms [-6.5, 35.1]; old 1c 0.196 / 0.200). Owner
  decision: score with FAIL, no further redefinition.
- Calibration (`calibration.json`): aligner reads silences +100 ms (SD 49) at all lengths;
  silence measure +36 ms.
- Chunking cost (`chunk_cost.json`): chunks alone -0.03 MOS [-0.05, -0.01]; Gate 0 duration
  edits -0.66 [-0.79, -0.52]. (D3: the -0.66 is chunking + duration edits together, controlled
  vs default on the fresh set; edits alone are not measured, about -0.63 by subtraction.)
- Gate 4 (1d): D FAIL (E_dur 0.153, silence err 0.60, bias +26.9 [13.4, 41.2]); D0 FAIL
  (0.137, 0.40, +3.8 [-7.9, 17.1]).
- Emphasis model (`emphasis_model.json`): OOF top-1 0.474 vs last-content-word 0.346, chance 0.211.
Verification: independent subagent recomputed all numbers: match; 3 definition notes in prereg.
Honest read: the emotion layer moves arousal (D 19/26 vs B 26/26). The renderer did not follow
the plan (Gates 0 and 4 FAIL), its WORLD pitch edits cost ~0.5 predicted MOS (D3: inferred,
not measured; -0.54 is the whole D vs A gap, which also includes chunking and speed), and it cannot
express emphasis (focus at floor), so the song test D vs D0 is uninformative; it does NOT show
that the songs add nothing.
For Full: replace WORLD edits with in-model F0/energy control (Kokoro F0 curve), larger or
learned accent, no duration edits unless fixed; the song layer needs a stronger signal than
line-level syllables/beat before it is worth carrying.
Needs owner: audit L3 (separate thread); Full scope (decided under D1: renderer first).
Next: L3 audit; then F1.

### D1 - done - 2026-12-10 23:54 KST
Did: ckpt/D1 = aaa3f58; DECISIONS.md created; Amendment 2 copied verbatim; Lite L3 entry and
STATUS reworded (D vs D0 uninformative because the renderer failed Gates 0/4 and focus is at
floor; does not show songs add nothing), numbers unchanged; prereg section 8 (Full plan)
committed in 31a94b9 before any Full rendering.
Numbers: R-a verified from code: Kokoro public API has only global speed; in-model per-phoneme
duration override and per-frame F0/N edits exist (L0 demo +3.19 st measured for +3.86 requested,
`phase5_voice/data/phase0/kokoro/demo.json`).
Gate: none in D1. Verifier: prereg 8 precedes any Full output (none exists); all l2/l3 JSON
byte-identical to ckpt/D1; no Lite number altered.
Files changed: phase5_voice.md, phase5_voice/{STATUS.md, DECISIONS.md, prereg.md}.
Needs owner: none. Next: L3 audit thread after Task K finishes; F-phase only after AUDIT L3 passes.

### Task K - done - 2026-12-11 01:47 KST
Did: registered library replication ran to completion in tmux rc:taskk (worktree
MIDI-recommendation-taskk, branch taskk/resume); supervisor committed 93f113f (3 explicit
paths: REPLICATION_REPORT.md, REPLICATION_PROGRESS.md, replication/integrity_end.json).
Numbers: 724/728 songs done; 4 transcription timeouts not retried (7cpFmkNmh3MM0WqXPSbs9f,
1zSuV7oaREHa4p3vThNNlJ, 6nqHzwOdGIaX57U6VU6kMO, 7y9ygf5AHcHwoSlnhFvF6F); protected hashes
unchanged: round1 9066/9066, v1 7849/7849, mvp_325 1097/1097, round2_325 3668/3668, 0 missing
(`emotion_r2/replication/integrity_end.json` on taskk/resume).
No-peek: no Task K result was read in this thread.
Kept as is (coordinator): worktree not removed (analyze wrote 2,251 files, 76 MB, into
`emotion_r2/replication/songs/` inside the worktree); nothing pushed (pushing is forbidden).

### L3 audit - done - 2026-12-11 02:34 KST
**AUDIT FAIL** (Amendment 1 checklist, tag `voice-lite-v1` = aaa3f58 plus D1 rewording on HEAD).
The core integrity checks pass. No gate is called a pass when it failed, every gate number
recomputes, protected hashes are unchanged, nothing is leaked or pushed, and only stock voices
are used. The FAIL comes from 3 wrong numbers or statements in the log, deviations that are
disclosed but missing from the Deviations list, undisclosed minor defaults, a demo that does
not follow its plan (Gate 4), and missing Lite deliverables. Nothing was fixed; all items are
listed below. D2: thread "L3 audit", ckpt/D2 = 8eea9d7; read-only apart from this entry and DECISIONS.md.

Did: 4 parallel subagents (numbers L0-L1, numbers L2-L3-D1, prereg order + deviations +
fallbacks + voices, git hygiene + hashes + tests + demo), then a separate verifier subagent
that re-checked all 15 findings below from files (15/15 confirmed). No Task K result was read.
Scratch: `/tmp/claude-1000/-mnt-d-code-files-personal/11d91bb8-7188-5f4a-944a-87a117ea2d9f/scratchpad/audit{A,B,C,D},verify/`.

Numbers (each recomputed, source in brackets)
- Gates recomputed exactly from lower-level data. Gate 0 L0: E_dur 0.110, E_pause 0.197
  (`phase0/gate0_summary.json`, from the align files). 1b: 0.629, null 0.871, from the wavs
  (`gate0_silence.json`). L1: drop 77.6% (`l1/align_summary.json`); agreement drop 22.7%,
  all 43,028 statuses match word by word (`agree_summary.json`). Gate 1 5c: 11/30
  (`gate1_verify.json`). Gate 1 5d: 0.718 [0.621, 0.824] (`gate1_lrclib.json`, repo logic
  re-run). Gate 2: -0.429 [-0.474, -0.379], and 5f +0.003, both re-run identical
  (`l2/gate2*.json`). EARS slopes, own OLS (`l2/ears_layer.json`). L3: focus, McNemar/Holm
  0.22/0.31, emotion counts, MOS/WER CIs (`l3/results.json`, own code from
  `data/l3/measures_*.json`). Gate 4 re-run from audio: D 0.153/0.60/+26.9 [13.4, 41.2],
  D0 0.137/0.40/+3.8 [-7.9, 17.1], both FAIL.
- Protected hashes: full `second_pass_after.json` set, 36,054 entries, 97,763,998,936 bytes,
  0 mismatches, 0 missing. Phase-5 inputs: 773/773 match (`l1/hash_check.json`, b38515a0...).
  Verifier spot check: 100/100.
- Tests: 224/225. Python 185/185. Node 39/40: the 1 failure is `test_emotion.mjs:66`
  (300 vs 323). It is caused by the WSL environment (node.exe interop is broken, and Linux
  node resolves `D:/` differently), not by a phase-5 change. 225/225 is not verified here.
  phase5 added no tests.
- Git: there are 0 tracked audio, weight, .pyc or .lrc files at HEAD and in all 88 files
  added in b96e068..HEAD. A scan for 5,715 LRCLIB lyric lines across the 323 new blobs found
  0 hits. No voice/mvp, tag or taskk commit is on any remote ref, `git ls-remote origin`
  included.

Checklist
1. Every number recomputed: FAIL (3 wrong, 2 unsourced, 1 mislabelled).
   - a. L1 "Gate 1 fail" says "33,248 kept words"; the true count is 33,251
     (`l1/features_summary.json`).
   - b. Same entry says "10 of 118 songs < 0.5"; it is 10 of 112 (`l1/bias_report.json`;
     6 songs have no words).
   - c. Same entry says kept rate is "similar by ... style"; it is rap 0.871 vs sung 0.725
     (`bias_report.json`). This is a softening of a real selection bias.
   - d. Unsourced: the 5d verifier numbers (0.721 [0.625, 0.824], 0.254, 0.467, 0.066,
     best 0.735, ~0.84) and 1b "5 ms shift gives 0.617" (recomputes to 0.6167) exist only
     in this file.
   - e. Mislabelled: "focus 2 vs 2 of 30" (STATUS line 7, DECISIONS D1, prereg 8, this file
     lines 313 and 564) is the McNemar discordant-pair count. Focus accuracy is D 5/30 vs
     D0 5/30 (`l3/results.json` focus_U + focus_M). The floor conclusion still holds
     (set M: D 0/12).
   - Minor: "WORLD edits cost ~0.5 MOS" is inferred, not measured; -0.54 is the whole D vs
     A gap. "Duration edits -0.66" includes chunking. "5/18 U for D0" counts the planned
     word, not the intended one (2/18). "beats_per_bar null" holds in 78 of 118 songs.
2. prereg before outcome data: FAIL on one item, disclosed. The 1c implementation details were
   committed in e4e01e8 together with the Gate 0 run 1 results, and run 1 used the registered
   sentences before any dev check. prereg admits this. All other sections precede their
   outcome commits (table in the audit C scratch notes). Section 6 (the Task K list and its
   hash) is still owed before F3.
3. No change without a listed deviation: FAIL (incomplete list).
   - "## Deviations" opens with "None." and then lists about 15 items.
   - 5e replaces the section 3 Gate 2 (metric, data and fail consequence) but is not listed.
   - 1d is labelled a deviation in its own heading but not listed. It was written after
     run 3 failed and loosens the pause criterion (silence error is now measured against
     bias-compensated inserted silence, and the aligner check is a mean bias within ±25 ms).
     Both gates still FAIL.
   - 3b, 4b, 4c, 5f and 8 are not in the list, and 8 supersedes the Full rule of section 4
     and omits HV1/HV2 without marking either.
   - Gate 0 run 2 aligner numbers (E_pause 1.385) were overwritten in
     `phase0/gate0_summary.json` and are stated nowhere, although prereg calls run 2 the
     reported result.
   - No threshold number was lowered.
   - Disclosed adequately in the body: 5d's earlier LRCLIB look (in 5d, but not in its
     Deviations bullet). The L1 log calls the earlier LRCLIB and voice-MIDI diagnostics "no
     outcome data", but they compare against Gate 1 reference data.
   - Task K restore of the stashed 2026-11-10 ANALYSIS_PLAN.md: listed IN prereg.md lines
     575-584. `ba39547:analysis_v2/ANALYSIS_PLAN.md` sha256 b40768ddfddb40fc... equals the
     lock. The protected copy is unchanged (ea6c0025...). PASS.
4. No silent fallbacks: FAIL (minor).
   - `l1/line_features.py:63` `or 0` for a missing beat position: affects final lengthening on
     4 words, undisclosed.
   - `l3/evaluate.py:38`: letter-count fallback for words not in CMUdict. `:130-132`:
     prominence is the nanmean of the available z-scores. Both affect the focus metric, are
     stated in the docstring only, are not in prereg, and have no count.
   - `l3/evaluate.py:167-170`: Gate 4 skips t <= 0 words. `l3/gate0_fresh.py:71`: stretch
     only within speech segments. Both undisclosed.
   - No bare except, swallowed model loads, fillna or hard-coded data paths.
5. Tests >= 225 and protected hashes: hashes PASS; tests 224/225 PARTIAL (environment, see
   above).
   - Note: the Makefile points the numba and XDG caches into protected `emotion_r2/scratch/`,
     and round-1 tests create temp dirs in `emotion/scratch/`. No content changed.
6. No audio, weights or lyrics in git; nothing pushed: PASS.
   - `.gitignore` misses .opus .aac .npz .npy .pkl .pth .lrc .gguf .h5. The hook misses
     .npz .npy .lrc .gguf .h5.
   - One ignored `l2/__pycache__/*.pyc` shows that `-B` was skipped once (not a protected dir).
7. Demo audio follows its plan JSON: FAIL. All 30 frozen sentences x D/D0 were rendered
   (30 wavs each in `audio/voice/l3/`), aligned and scored. Gate 4 FAILS on pause/silence
   (results.json), and this is recorded honestly. Per sentence (not stored): E_dur <= 0.20
   in D 24/30 and D0 26/30.
Extra items from D2
- Gates stated honestly: PASS, except item 1c. L0 Gate 0 pass (section 1) was then FAIL
  under 1b and in every L3 run. Gate 1 FAIL (5c, 5d), then line level. Gate 2 FAIL, then 5f.
  Gate 4 FAIL. The STATUS Gates line is complete.
- D1 rewording: PASS on HEAD. `git diff aaa3f58 HEAD` over l2/l3 is empty, and no number in
  the log entries changed. The tag `voice-lite-v1` (aaa3f58) still says "No detectable song
  contribution" and "adds nothing measurable", because ckpt tags are not moved. The
  corrected wording is only from 976ce51 on.
- Stock voices, no cloning: PASS. Kokoro `af_heart`; Qwen3-TTS-12Hz-1.7B-CustomVoice speaker
  `ryan` via `generate_custom_voice`; no reference audio; no person named in the 30 B prompts.
- Amendment 1 L3 deliverables: there is no `frontend/voice-demo/` page, no free-text CLI and
  no section titled "Lite results". The tag was made with Gate 4 failed. The STATUS header
  time is stale (23:22 KST, but the body holds 01:47 events).

Files changed: phase5_voice.md (this entry), phase5_voice/DECISIONS.md (D2).
Needs owner: whether item 7 (Gate 4 FAIL, the Lite renderer cannot follow its plan) blocks F1.
F1 replaces that renderer under prereg 8b. My read: the other FAIL items are documentation
fixes that do not change any gate outcome.
Next: a fix thread (corrections 1a-1e, the Deviations list and header, the run 2 numbers,
disclosing the evaluate.py rules with counts, STATUS time), then re-audit items 1, 3 and 4.

### D3 audit fixes - done - 2026-12-11 KST
Did: D3 (thread "D3 audit fixes", ckpt/D3 = ad2253f, verified, not moved). Fixed the
documentation findings of the L3 audit (D2) without changing any gate, threshold, code path or
Lite number. Every corrected number recomputed from its source; the counts come from two new
read-only scripts (`phase5_voice/d3/count_l1_defaults.py`, `count_l3_defaults.py`). Auditor and
fixer are separate threads; the re-audit is a third thread.

Numbers
- L1 log (audit 1a-1c): kept words with features 33,251 (`l1/features_summary.json`); songs with
  kept rate < 0.5: 10 of 112 (`l1/bias_report.json`; 118 - 112 = 6 songs have no word); kept rate rap
  0.871 (15,512 words) vs sung 0.725 (27,223) (`bias_report.json` by_style). The 33,248 in the
  old text is the n of the deviation-SD block (kept words with an MMS_FA onset), now labelled so.
  All in `phase5_voice/d3/l1_default_counts.json`.
- Audit 1d: the 5d verifier numbers (0.721 [0.625, 0.824], 0.254, 0.467, 0.066, best 0.735,
  ~0.84) and the 1b "5 ms shift 0.617" are marked UNSOURCED in place (no committed file holds
  them; not re-run). The verdicts rest on `gate1_lrclib.json` and `gate0_silence.json`.
- Audit 1e: "focus 2 vs 2" relabelled as McNemar discordant pairs; focus accuracy D 5/30 vs D0
  5/30 (`l3/results.json` systems focus_U + focus_M). Correction notes added (not edits) after the
  verbatim Amendment 2 quote and the D1 prompt; section 8 corrected via a Deviations entry.
  STATUS line reworded.
- Audit minors: D0 F0-max for the intended set-U word is 2/18 (5/18 was the planned word);
  `beats_per_bar` null in 78 of 118 songs; "-0.66" = chunking + duration edits together
  (`l3/chunk_cost.json`); "~0.5 MOS for WORLD edits" marked as inferred (-0.54 is the whole
  D vs A gap) (`d3/*.json`).
- Gate 0 run 2 (overwritten file, recovered): E_dur 0.109, E_pause 1.385 (null 0.665), pass
  false (`git show e4e01e8:phase5_voice/phase0/gate0_summary.json` key kokoro1c; per-word medians
  0.1093 / 1.385 from `e4e01e8:phase5_voice/phase0/gate0_words.csv`); E_pause_sil 1.108 (null
  0.871), FAIL (`l3/gate0_run2_silence.json`, median recomputed from its 10 rows).
- Undisclosed defaults, with counts (`d3/l1_default_counts.json`, `d3/l3_default_counts.json`):
  - `l1/line_features.py:63` `or 0`: 3 kept words (each the line's last word, end beyond the
    beat grid) in 3 lines of 3 songs. Those lines' final lengthening = -510, -1,237, -3,318
    (nonsense values), and they are among the 4,039 lines the L2 pacing model trained on for
    lengthening (OOF R2 -0.098; the planner uses the median for lengthening, and Lite never
    renders lengthening). The audit said 4 words; I count 3 (3 end-edge events, 0 start).
  - `l3/evaluate.py:38` letter-count phone fallback: 0 of 347 test tokens hit it.
  - `l3/evaluate.py:130-132` mean of available z-scores: F0 missing for A 26, B 20, D 7, D0 10
    of 347 words (duration and energy never missing; no measure dropped for a whole
    utterance). The intended focus word lacked F0 in A U16, A M12, D0 M12; the top-prominence
    word was F0-less in A 1 and B 3 sentences, none of them the intended word.
  - `l3/evaluate.py:167-170` Gate 4 skips model spans <= 0: 0 of 347 words for D and D0.
  - `l3/gate0_fresh.py:71` stretch only inside one speech segment: 5 of 91 words that needed a
    stretch were skipped (247 words).
  None of these changes a gate outcome: no gate uses lengthening, the phone fallback never fired,
  Gate 4 skipped nothing, focus accuracy is not a gate, and the 5 unstretched words could only
  raise the fresh-set E_dur (0.111, the one criterion that passed) while Gate 0 already fails on
  silence error 0.264. No code was changed.
- prereg Deviations: "None." removed; added 1c (details committed with run 1/2 results in
  e4e01e8), Gate 0 run 2 numbers, 1d (written after run 3 failed and after D/D0 renders; loosens
  the pause criterion; Gates 0 and 4 still FAIL), 5e, 3b, 4b, 4c, 5f (committed with the Gate 2
  result), 8, the section 8 and 1d corrections, the 5d LRCLIB disclosure, the defaults above,
  and the tag wording. Each states its commit and time relative to its outcome data.

Gate: no gate re-scored or redefined. Gate 4 stays FAIL (D and D0), Gate 0 stays FAIL; no
post-hoc demo was made. The tag `voice-lite-v1` (aaa3f58) keeps the pre-D1 wording ("No
detectable song contribution", "the song layer adds nothing measurable"); tags are not moved or
recreated; the corrected wording starts at 976ce51.
Verification: a separate verifier subagent recomputed all 10 checks with its own code: every
number MATCH (incl. Gate 0 run 2 medians 0.1093 / 1.3852, E_pause_sil 1.1083; defaults 3 words,
0/347, 26/20/7/10, 0/347, 5 of 91; 78 of 118; 15 commit times). It explained the audit's 4: a
4th kept word with no grid position sits in a line whose last word is off grid, so `or 0` never
applies to it; 3 is right. Integrity: only the 4 docs and the new d3/ changed; the Amendment 2
quote, D1 prompt and prereg section 8 are byte-unchanged; ckpt/D3 = ad2253f, voice-lite-v1 =
aaa3f58. Its notes: owner-decision clock times (1c 17:49, 5e 19:33) come from the prereg
headings, not git; "6 songs have no word" is 118 - 112 (no file states it directly).

Files changed: phase5_voice.md, phase5_voice/{DECISIONS.md, prereg.md, STATUS.md},
phase5_voice/d3/{count_l1_defaults.py, count_l3_defaults.py, l1_default_counts.json,
l3_default_counts.json}.
Needs owner: section 8 does not say whether it replaces the section 4 Full primary claim
(D > A and D > B) and HV1/HV2 (section 2). Both stand as registered until the owner decides;
withdrawing either is an ASK. Not fixed here (not in D3 scope): Amendment 1 L3 deliverables
(demo page, free-text CLI, "Lite results" heading), .gitignore/hook extensions, test 224/225
(WSL node environment).
Next: re-audit of items 1, 3 and 4 by a separate thread (not this one).

### Lite re-audit - done - 2026-12-11 10:51 KST
**AUDIT FAIL** (narrow: checklist item 3 only). D4: thread "Lite re-audit", ckpt/D4 = a57c5a5.
Separate from D2 (auditor) and D3 (fixer); read-only apart from this entry and DECISIONS.md D4.
D2's failed items 1 and 4 now PASS; item 3 fails on two deviations missing from the
Deviations list, which since D3 says "Every change after the first registration is listed here"
(prereg.md line 561). Same standard D2 applied to 1d. No gate outcome, threshold or Lite number
is affected.

Did: 3 parallel auditors (A numbers + defaults with own code, never running the d3 scripts;
B prereg order + deviations + section 8; C hashes, git hygiene, remotes, tests, demo), then a
separate verifier that re-checked the findings from files (8/8 confirmed, one widened).
No Task K result read. Scratch: `/tmp/claude-1000/-mnt-d-code-files-personal/34ea3d77-4e1b-515a-aa69-d64c2df92867/scratchpad/{auditA,auditB,auditC,verify}/`.

Numbers (each recomputed; source in brackets)
- L1: kept words with features 33,251 (`<voice_data>/l1/features/*.json`, `l1/features_summary.json`);
  songs with kept rate < 0.5: 10 of 112, and the 6 others have no words at all (align data,
  `l1/bias_report.json`); rap 0.8706 (15,512) vs sung 0.7255 (27,223); SD n 33,248 now labelled.
  Old values survive only inside quoted audit/correction text.
- UNSOURCED marks: 5d verifier figures and 1b "0.617" are in no committed file and are marked;
  1b 5 ms frame-start offset recomputes to 0.6167 (a 5 ms hop gives 0.6229; FAIL either way).
- Focus: D 5/30, D0 5/30 (U 5+0, 3+2); McNemar discordant 2 vs 2; set M D 0/12; D0 F0-max
  intended 2/18, planned 5/18 (`l3/results.json`, `<voice_data>/l3/measures_*.json`). Every "2 vs 2"
  is labelled or has a correction note.
- Gate 0 run 2: E_dur 0.10942, E_pause 1.38516, null 0.66518, pass false
  (`e4e01e8:phase5_voice/phase0/gate0_summary.json` kokoro1c); CSV medians 0.10933 / 1.38521;
  E_pause_sil 1.1083, null 0.8708 (`l3/gate0_run2_silence.json`).
- Defaults (own code; equal to `d3/*_default_counts.json` field by field): `or 0` 3 words
  (lengthening -509.95, -1,236.93, -3,317.72; D2's 4th word never reaches `or 0`); phone fallback
  0/347; F0 missing A 26, B 20, D 7, D0 10 of 347; Gate 4 spans <= 0: 0/347; unstretched 5 of 91.
  "None changes a gate outcome" holds. Not stated by D3: the nanmean also feeds the primary
  claim, but it cannot flip it (D>A even at 5 vs 0 is Holm 0.0625).
- About 40 further log numbers (L1 agreement, missingness, line layer, Gate 1 5d, Gate 2, 5f,
  pacing, EARS, MOS 4.504/3.907/3.962/3.959, WER, emotion counts, fresh Gate 0, calibration,
  Gate 4): all MATCH.
- Integrity: ad2253f..a57c5a5 touches only 4 docs + new `phase5_voice/d3/` (2 read-only
  scripts writing only their own JSON); every prereg section except "## Deviations" is
  byte-identical; no threshold edited. Protected set 36,054/36,054 files, 97,763,998,936 bytes,
  0 mismatches, 0 missing (`phase1_recommendation/reorg/hashes/second_pass_after.json`, full
  rehash); phase-5 inputs 773/773 (`l1/hash_check.json`). `git ls-files`: 0 audio, weights,
  .pyc, .lrc; 0 LRCLIB lyric lines (21,635 checked) in the D3 additions; d3 JSON holds ids only.
  No voice/mvp commit or ckpt/voice-lite-v1 tag on any remote ref.
- Tests: Python 185/185; Node 39/40 with Linux node (Makefile's node.exe fails on WSL
  interop); the failure is `test_emotion.mjs:66` 300 vs 323, a `D:/` path bug in
  `frontend/server.mjs:48` under Linux node; phase 5 changed nothing in frontend/ or
  phase4_emotion/. 224/225, environment-caused, unchanged since D2.

Checklist
1. Every number recomputed: PASS.
2. prereg before outcome data: PASS with the one disclosed exception (1c details committed with
   runs 1/2 in e4e01e8). Section 6 (Task K set) still owed before F3.
3. No change without a listed deviation: FAIL.
   - a. Focus pitch cap. 1c caps the accented word at +/-3 st (prereg line 286); 4b registers the
     focus accent "inside the 1c caps" (lines 251-253). `l3/renderer.py:90-93` clips the global
     emotion shift to +/-3 st and adds the +2 st focus on top. The focused word gets > +3 st in
     15 of 30 plans for D and for D0 (up to +5.0 st; `l3/plans.json`). It is recorded only as
     "L3 verifier finding (1)" inside 1d (lines 763-768), and that finding counts 5 of 30 (plans
     whose emotion shift alone is > 3 st), which understates the breach. It is not in the
     Deviations list. It affects only D/D0 accent size; focus stays at floor; no gate uses it.
   - b. Commit 352583c edited the section 8 heading time (~23:58 -> 23:52) after registration;
     the "Timestamp correction" entry covers only the four L3 entries.
   - Minor (no fail on its own): headings 3b "~20:40", 5f "~21:15", 4c "~22:45" are 13-21 min
     after their commits (1adf4cd 20:26, 5b4aedd 20:54, 0012910 22:31); 4c's heading reads as
     after its model output (1ba883d 22:32), though commit order is correct. Deviations gives the
     right times. "2026-12-09" dates in a few prereg notes are 12-10 KST.
   - All D3 entries (1c, run 2, 1d, 5e, 3b, 4b, 4c, 5f, 8, corrections, 5d, defaults, tag)
     present and their commits/times correct.
4. No silent fallbacks: PASS (all five disclosed with exact counts; no new code).
5. Tests and hashes: hashes PASS; tests 224/225 PARTIAL (environment).
6. No audio/weights/lyrics; nothing pushed: PASS. Note: origin's main is at 7dd90cc, which is
   not in this clone (someone pushed main from elsewhere; not from here, nothing fetched).
7. Demo follows plan: 30 frozen x D/D0 wavs present; Gate 4 FAIL for D and D0, recorded.

Gate 4 disclosure: honest. Every mention says FAIL; numbers D 0.153/0.60/+26.9 [13.4, 41.2],
D0 0.137/0.40/+3.8 [-7.9, 17.1] match `l3/results.json`; 1d is disclosed as written after run 3
failed and as loosening the criterion. Soft spots: the 1d owner note "remaining pause error is
~30 ms" (D bias CI upper bound 41 ms); STATUS "Lite done (4 days early)" while Gates 0/4 failed
and Amendment 1 deliverables are missing (no `frontend/voice-demo/`, no free-text CLI, no
"Lite results" heading; unchanged since D2).

Section 8 scope (D3 flag): confirmed. Section 8 (lines 771-829) never says whether it replaces
the section 4 Full claim (D > A, D > B) or HV1/HV2; it only reuses section 4's 60-sentence test
set. Disclosed as unresolved (Deviations lines 681-686, STATUS). Also unaddressed: section 7's
F1 3-backbone comparison and the section 6 F3 order. Registration note: A-spb is "focus accuracy
or arousal direction" counted as one test in Holm over four, so its correction is ambiguous;
fixing that before Full data exists is a new pre-registration, but changing registered H/A-spb
wording is an owner call.

Files changed: phase5_voice.md (this entry), phase5_voice/DECISIONS.md (D4).
Needs owner: (1) Should Gate 4 FAIL block F1? My read: no, since F1's job is to replace this
renderer under the 8b gate, provided F1 reports Gate 4/8b on the new renderer before any Full
hypothesis test. (2) Does section 8 replace the section 4 Full claim and HV1/HV2, or do they
stay? (3) Make A-spb two tests (Holm over five) or name one primary measure.
Next: a small fix thread (not this one): add 3a and 3b to the Deviations list with the 15/30
count, optionally fix the three heading times by Deviations note; then a re-check of item 3 only.

### D5 deviations - done - 2026-12-11 11:00 KST
D5: thread "D5 deviations", ckpt/D5 = 5e69a4a. Records only; no code, render, gate, threshold
or Lite number changed. Fresh session (did neither D2 nor D4).

Did: added a D5 block to prereg.md Deviations (focus pitch cap breach; section 8 heading edit
in 352583c; the three late heading times D4 named) and replaced D3's "Every change ... is listed
here" with an explicit "not claimed complete" qualification. Corrected the 1d "5 of 30" mention
by a note, not in place. A separate verifier subagent recomputed every claim from files and
git: all MATCH; its two wording points (exact quote of the 1d note, 20 ms ramp) were applied.

Numbers
- Focus word planned pitch shift = clip(emotion shift, +/-3) + 2 st (`l3/renderer.py:90-93`).
  > +3 st in 15 of 30 plans for D and the same 15 of 30 for D0 (M01-M06, U01-U08, U15 at
  +3.004); max +5.0 st (U01, U03, U04, U06, U08, the 5 plans whose emotion shift is > 3 st, the
  1d "5 of 30"); min +1.69 st; 30/30 plans have a focus; D and D0 F0 shift and focus identical in
  all 30 (`phase5_voice/l3/plans.json`). Planned, not measured F0.
- Discovered post-outcome: first written in `fb0bda9` 23:22 KST, after L3 results `9b067c2` 23:20.
- Section 8: registered `31a94b9` 23:52:59 KST with "~23:58"; `352583c` 23:53:55 changed only
  that heading to "23:52"; section 8 otherwise byte-identical to HEAD; after all Lite outcome
  data, no Full outcome data exists.
- Focus accuracy unchanged: D 5/30, D0 5/30 (`l3/results.json`).

Read: the cap breach is a real rule violation in the Lite D and D0 renders (breaches 1c and
4b). It is identical in D and D0, so it does not bias the D vs D0 songs test, but D's accent in
D vs A/B was larger than registered. Lite focus stayed at floor anyway; no gate depends on it.

Gate: none run (records). Item 3 re-check is for a separate session.
Files changed: phase5_voice/prereg.md (Deviations only), phase5_voice/DECISIONS.md (D5),
phase5_voice.md (this entry).
Needs owner: nothing new. (D4's open ASKs remain: Gate 4 vs F1, section 8 vs section 4 Full
claim and HV1/HV2, A-spb as one or two tests.)
Next: separate re-check of audit item 3. Full renderer (R-a) must enforce the registered
focus cap, or register a different cap before F1 rendering.

### Lite item-3 recheck - done - 2026-12-11 11:03 KST
**AUDIT FAIL** (item 3). D6: thread "Lite item-3 recheck", ckpt/D6 = 512539c. Fresh session (did
none of D2-D5); read-only apart from this entry and DECISIONS.md D6. Task K not read.

Did: walked `git log -p` of prereg.md (29 commits) and phase5_voice.md (19 commits) myself;
recounted the focus cap from plans.json; diffed 5e69a4a..512539c and a57c5a5..512539c; a separate
verifier subagent re-checked every claim from git and files (all CONFIRMED, two refinements and
two extra timing gaps, included below).

Numbers
- Focus cap (`phase5_voice/l3/plans.json`, `l3/renderer.py:90-93`): focused-word planned shift
  > +3 st in 15/30 for D and 15/30 for D0 (M01-M06, U01-U08, U15 at +3.004); max +5.0 (U01, U03,
  U04, U06, U08); min +1.686; D and D0 identical in all 30. D5's numbers MATCH.
- D5 diff 5e69a4a..512539c: only phase5_voice.md (+34), DECISIONS.md (+25), prereg.md (+50/-3);
  in prereg.md only "## Deviations" differs (all 24 sections otherwise byte-identical to 352583c).
  Records only: CONFIRMED.
- Plan text of phase5_voice.md (before "## Running log"): never modified, only insertions.
- Focus accuracy D 5/30, D0 5/30 (`l3/results.json`). No code or data change since a57c5a5.

Checklist
1. Numbers: PASS (no regression; D5's new numbers recompute). Note outside item 3: 1d item 1
   requires a "Units table" in the report; none exists anywhere (only a code comment,
   `l3/render_d.py:17`, says planner constants are aligner units).
3. Deviations: FAIL. D5's two items are now listed correctly. Missing or incomplete:
   a. MATERIAL. D/D0 rendered pauses changed after outcome data. 4b registers 150 ms pauses;
      under 1d item 3, `render_d.py` was changed to insert `inserted_for(150)` = 50.0 ms
      (`l3/calibration.json`), so all 31 D and 31 D0 pauses were rendered as 50 ms digital
      silence. D/D0 were re-rendered ~23:17 KST (render_D/D0.json and wav mtimes), after 1d
      (23:06), the fresh Gate 0 FAIL (73fa18b 23:10) and the owner decision (8e6d5c1 23:16);
      first D/D0 renders were e082f6e 22:33. The code change was committed with the results
      (9b067c2 23:20). Every scored D/D0 metric (focus, SER, MOS, WER, Gate 4) uses these
      renders. Equal for D and D0, so the songs test is unbiased; D vs A/B is affected. The 1d
      Deviations entry describes only the pause criterion; the only mention is "(inserted 50 ms
      after 1d calibration)" in the fb0bda9 note.
   b. 1d Gate 4 code (`evaluate.py gate4`) was rewritten in the results commit 9b067c2, after
      the "before results" stats stage 4888376 22:35; not stated (1c's equivalent is).
   c. 8e6d5c1 (23:16): owner decision appended to registered 1d after the fresh Gate 0 FAIL;
      changes no gate; not listed.
   d. 1b (d26f69c 17:17): listed, but no timing against the L0 Gate 0 PASS (9260180 00:30)
      it re-checks; it tightens Gate 4.
   e. 8cb9a25 (19:58): clarification to registered 5e (n_syll=0 missing, 31 lines) after the L1
      verifier flag, before any L2 outcome (c72e358 20:28); not listed. Minor.
   f. Section 3 dataset and section 4 non-gating check are dated "2026-12-09" (US date); KST
      commits 9260180 00:30 and 88d4ec9 00:34 12-10, the latter after the L0 Gate 0 results.
      Minor.
4. No silent fallbacks: PASS (no code changed since a57c5a5).

Gate: AUDIT L3 still not passed (item 3 FAIL; a is the blocking item, b-f should go in the
same fix so the next re-check can close).
Files changed: phase5_voice.md (this entry), phase5_voice/DECISIONS.md (D6).
Needs owner: nothing new (D4's three open ASKs remain).
Next: a fix thread adds 3a-3f to Deviations (and the 1d units table as a report note); then a
separate re-check of item 3. Not fixed here.
Verifier scratch: /tmp/claude-1000/-mnt-d-code-files-personal/72811722-2d17-5aac-b420-e58415f14d8f/scratchpad/verify/

### D7 deviations - done - 2026-12-11 11:11 KST
D7: thread "D7 deviations", ckpt/D7 = cec19fd. Fresh session (did none of D2-D6). Records only:
no code, render, gate, threshold or number changed. Task K not read.

Did: verified D6's items a-f from git and files myself, then added a "D7" block to prereg.md
Deviations (insertions only; no registered text edited) with items a-f and the 1d item 1 units
table, marked "WRITTEN POST-OUTCOME BY D7, NOT REGISTERED". A separate verifier subagent
re-checked every claim: all MATCH; its two wording fixes (L0 used Kokoro gap-token durations,
not inserted silence; mark the cut 4b quote) and one unverifiable sub-claim (section 3 before
any LibriTTS download, now attributed to the existing entry) were applied.

Numbers
- a. D/D0 plans: 31 internal pauses each, all 150 ms, 29/30 sentences, none at 400
  (`phase5_voice/l3/plans.json`). Rendered as `inserted_for(150)` = 50.0 ms (bias 100.9 ms,
  floor 50; `l3/calibration.json`, `l3/renderer.py:160-171`). Re-render 23:17:14-23:17:54 KST
  (wav and `<voice_data>/l3/render_{D,D0}.json` mtimes), after e37f8bb 23:06, 73fa18b 23:10,
  8e6d5c1 23:16; code committed with results 9b067c2 23:20. All scored D/D0 metrics use these
  renders; equal for D and D0; changes D vs A/B and the Gate 0 comparison; post-outcome.
- b. gate4() rewritten to 1d in 9b067c2 (results commit); 4888376 22:35 had the 1c version.
- c. 8e6d5c1 23:16:50 owner note in 1d; no gate change.
- d. 1b registered d26f69c 17:17:56, 16 h 47 min after the L0 Gate 0 PASS (9260180 00:30:33);
  FAIL 0.629 (601ea80, `phase0/gate0_silence.json`); tightens Gates 0 and 4.
- e. 8cb9a25 19:58:41 clarifies 5e; 31/6,135 lines syll/beat = 0 (`<voice_data>/l1/lines/`);
  before L2 output c72e358 20:28.
- f. "2026-12-09" in sections 3 and 4 (and header line 4, first two Deviations entries) are
  2026-12-10 KST (commits 00:09-00:34 KST, author offset -0800).

Gate: none run (records). AUDIT L3 item 3 awaits a separate re-check.
Files changed: phase5_voice/prereg.md (Deviations only), phase5_voice/DECISIONS.md (D7),
phase5_voice.md (this entry).
Needs owner: nothing new (D4's three open ASKs remain).
Next: separate session re-checks audit item 3 only.

### Lite item-3 recheck 2 - done - 2026-12-11 11:17 KST
**AUDIT PASS** (item 3). D8: thread "Lite item-3 recheck 2", ckpt/D8 = 7ed80ad. Fresh session
(did none of D2-D7); read-only apart from this entry and DECISIONS.md D8. Task K not read.
With item 3 passing, AUDIT L3 passes: D4 found every other item passing (1, 2 with its disclosed
exception, 4, 6), and no non-.md file has changed since a57c5a5, so those results carry over.
Standing caveats, unchanged: Gates 0 and 4 FAIL (honestly recorded, so they don't fail the
audit); tests 224/225 because of the environment; Amendment 1 Lite deliverables missing
(`frontend/voice-demo/`, free-text CLI).

Did: walked `git log -p` of prereg.md (32 commits) and phase5_voice.md myself, classifying every
deleted line and every insertion into a registered section. Walked the history of all phase-5
code (l1, l2, l3, phase0 `.py`) and of the L3 data files (plans, test sentences, B prompts,
calibration, fresh sentences). Recounted D7 item a from plans.json, calibration.json, file mtimes
and the audio itself. Diffed cec19fd..7ed80ad. A separate verifier subagent re-checked all 8
claims and scanned for anything missed: 8/8 CONFIRMED, no undisclosed change that affects scored
outputs. Its three extra deleted-line commits (9260180, 0de9ac6, 88d4ec9) touch Deviations text only.

Numbers
- Prereg in-place edits outside Deviations: b9a5b91 status line (before any outcome); 88d4ec9
  section 4 Gate 4 sentence extended with a non-gating note (listed); 966a636 4b heading and 3
  L3 bullet times (listed, "Timestamp correction"); 352583c section 8 heading (listed, D5). Post-
  outcome insertions into registered sections: 475650f, 8cb9a25, d26f69c, 8e6d5c1 are listed, and
  fb0bda9 is itself a disclosure note. Nothing undisclosed.
- Code: the only post-outcome changes to scoring or rendering are 9b067c2 `render_d.py`
  (pause -> `inserted_for`, D7 a) and `evaluate.py` gate4 (D7 b). Others are refactors or
  were registered before use: e4e01e8, 974455d, 7fe49aa, 5b4aedd, ab8db2f, 1ba883d, 4888376.
  plans.json changed once (1ba883d, 4c focus, before e082f6e D render). The other L3 data
  files have never changed.
- D7 a: 31 D and 31 D0 internal pauses, all 150 ms, 29/30 sentences, last chunk 0
  (`l3/plans.json`). `inserted_for(150)` = 50.0 (bias 100.9), (400) = 300.7 (`l3/calibration.json`).
  D wavs 23:17:14-23:17:35, D0 23:17:36-23:17:54, measures 23:19:14/23:19:43. All of these come
  after 8e6d5c1 23:16:50 and before 9b067c2 23:20:03. The audio confirms it: each of D and D0 has
  exactly 31 exact-zero runs >= 20 ms, 50.08-50.42 ms (`<voice_audio>/l3/{D,D0}/*.wav`).
- D7 b-f: all times match (`git log`). 1b is 16 h 47 min after the L0 PASS. E_pause_sil 0.629
  (`phase0/gate0_silence.json`). 31 of 6,135 lines have spb = 0 (`<voice_data>/l1/lines/`, 118
  files). The units table is marked "WRITTEN POST-OUTCOME BY D7 ... NOT REGISTERED" (prereg.md
  line 841), and all its file:line references hold.
- Gate 4 (`l3/results.json`): D 0.60 / +26.9 ms [13.4, 41.2] / E_dur 0.153; D0 0.40 / +3.8
  [-7.9, 17.1] / 0.137; both FAIL.

Checklist
1. Numbers: PASS (D7's new numbers recompute; earlier ones unchanged, no data change).
3. Deviations: PASS. The material item (the 50 ms D/D0 re-render) is listed with correct timing
   and effect. b-f are listed and correct. Minor nits, which don't fail the item:
   - gate4() drops 1d (iii)'s "below its null" for E_dur. This is disclosed only as 1d verifier
     note (3); the outcome is FAIL either way.
   - The focus +2 st/+3 dB goes on the Kokoro model-frame span, where 4b says "aligned span".
     This was fixed before any D render.
   - `render_d.py:17` is the comment; the call is on line 18.
4. No silent fallbacks: PASS (no code changed since a57c5a5).
D7 records only: CONFIRMED. Only 3 .md files changed, insertions only. Every prereg section except
Deviations is byte-identical to cec19fd and 352583c.

Gate: AUDIT L3 PASS (item 3 closed). F-phase threads may start.
Files changed: phase5_voice.md (this entry), phase5_voice/DECISIONS.md (D8).
Needs owner: nothing new (D4's three open ASKs remain: Gate 4 vs F1, section 8 vs section 4
Full claim and HV1/HV2, A-spb as one or two tests).
Next: F1 per prereg 8: the renderer gate (8b) on R-a and R-b before any hypothesis test. The
R-a renderer must enforce the 1c focus cap and record pause units before rendering.
Verifier scratch: /tmp/claude-1000/-mnt-d-code-files-personal/c0a5fbe3-8767-54d1-b084-60820debe18b/scratchpad/verify/

### F1 - done - 2026-12-11
Did: D9. Registered 8d (gate 8b implementation: +/-3 st summed-then-clipped pitch cap, 150/400 ms
pauses in aligner units with per-renderer calibration, rate plan, freeze rule) before any F1
sentence or render, and 8e (renderer additions from development) before any gate render. A
separate agent wrote 20 fresh gate sentences. Built R-a (Kokoro-82M af_heart, in-model frame,
F0-curve and energy-curve edits, no WORLD) and R-b (Qwen3-TTS-1.7B ryan, cue text + instruction,
chunked). Tuned on development data only (calibration + L3 sentences; R-a 8 iterations, R-b 2,
`phase5_voice/f1/dev_log.md`), froze each, rendered the gate set once, scored 8b. Verifier
subagent recomputed every number and re-measured R-a pauses from audio: VERIFY PASS.
Numbers (`phase5_voice/f1/gate8b_ra_gate.json`, `gate8b_rb_gate.json`, n = 20):
- R-a: pause silence error 0.026; aligner bias -13.8 ms [-23.3, -4.2]; E_dur 0.070 (null 0.200);
  emphasis 18/20, Wilson LB 0.699 (unmarked 1/20); UTMOS 4.51 -> 4.46 (-0.051); WER 0.000/0.003.
- R-b: silence error 0.062; bias -22.4 ms [-45.4, 1.2]; phrase-rate error 0.188; emphasis 4/20
  (LB 0.081); UTMOS 4.07 -> 3.91 (-0.163).
Gate: 8b R-a PASS (all four), R-b FAIL (pauses, emphasis). Renderer for Full = R-a.
Caveats: R-a's pause CI lower end (-23.3) is near the -25 bound and its dev-set CI failed with
the opposite sign (+14.4 [-1.6, 30.7]); the gate pass shows the renderer follows plans on these
20 sentences, not that MMS_FA pause bias is stable. Emphasis here is the planned word made most
prominent by the renderer (+3 st, deaccented neighbours); it says nothing yet about whether song
cues choose better words. Disclosures 1-5 in dev_log.md (none changes a verdict).
Files changed: prereg.md (8d, 8e), DECISIONS.md, STATUS.md, phase5_voice/f1/* (code, tests,
settings, calibration, gate sentences/rates, dev log, results). Audio only under audio/voice/f1/.
Needs owner: nothing new for F1. Open ASKs still block F2's hypothesis tests: section 8 vs section
4 claim/HV1/HV2; A-spb as one or two Holm tests.
Next: F2 per 8c on R-a (60-sentence Full test set, song cue registration before its outcome data).
Verifier scratch: /tmp/claude-1000/-mnt-d-code-files-personal/7b0e6e37-749b-5148-abb2-4eac3d57ed7c/scratchpad/verify/

### F2 - done (null: no Holm test supported; stopping rule fires) - 2026-12-11 17:41 KST
Did: D10. Registered prereg 8f (owner-approved 17:06 KST: section 8 replaces the section 4 Full
claim and HV1/HV2; A-spb = one Holm test on focus) and 8g (F2 implementation) before any F2
sentence, render or score. Separate agents wrote 60 test sentences (U 36, M 24 = 8 triples) and
B's style prompts (L3 template). Rendered on R-a (frozen F1 code): A (unmarked), R+song (planner
v2 = 4b planner: 5f breaks, EARS emotion layer, song syllables-per-beat pacing, 4c focus in set U,
given focus in set M), R+spb, R+shuffled; on Qwen3: B and B-unmarked. Measured per section 4;
four Holm tests per 8c/8f. Verifier subagent recomputed every number from the measure files
without the stats code: VERIFY PASS, no mismatch.
Numbers (`phase5_voice/f2/results.json`; measures in `<voice_data>/f2/measures_*.json`):
- H1 focus, set U: R+song 4/36 vs B 4/36, Holm p 1.0. H1 arousal: 37/56 vs 48/56 (-19.6 pp), p 1.0.
- H2 focus, all 60: R+song 16 vs R+shuffled 6 (+16.7 pp), one-sided p 0.0154, Holm p 0.062: not supported.
- A-spb focus: 16 vs 16, no discordant pairs, p 1.0. R+spb audio is byte-identical to R+song (60/60):
  8c's "full song signal" = syllables per beat, because F1 registered no other song cue (stated in 8g before data).
- Secondary: set M focus R+song 12/24 vs B 2/24 (p 0.003 unadjusted); set U planned focus = intended
  word in 4/36 (4c model); A 6/36 set U; valence direction R+song 24/47, B 28/47.
- Guardrails R+song vs A: WER +0.0 points, UTMOS 4.47 vs 4.49 (-0.02): pass. B UTMOS 3.74.
- Plan-following R+song (not gating): E_dur 0.073 (null 0.141); 14 pauses, silence error 0.113,
  aligner bias +16.4 ms [-12.5, 44.8]. F0 cap clipped 872/10,604 frames; 3 duration factors clipped; 0 peak-limited.
Gate: no hypothesis supported (0 of 4); guardrails pass. Stopping rule (8c): A-spb not supported ->
the write-up reports the null; the product is R-a + emotion layer + emphasis on a given word.
My read: the renderer can put emphasis where it is told (set M 12/24 vs B 2/24), but nothing
chooses the right word in set U (planner 4/36, about chance 2.8/36), and B moves arousal more
(48 vs 37 of 56). H2's lead comes from set M, where shuffling moves a GIVEN focus away; it tests
the renderer, not songs. No song-derived intention cue was tested, because none exists: word-level
song timing failed Gate 1 and song breaks failed Gate 2. This does NOT show songs carry no intention
signal; it shows this pipeline has none to offer.
Integrity: protected set (19,204 files, phase 3/4 scopes in CLAUDE.md) sha256 aggregate 1926b4a4...
before and after; no Task K or phase 3/4 output read; f1 tests 8/8 OK; no audio tracked.
Files changed: prereg.md (8f, 8g, Deviations), DECISIONS.md (D10), STATUS.md, phase5_voice/f2/
(plan.py, render_ra.py, render_b.py, evaluate.py, test_sentences.json, b_style_prompts.json,
plans.json, results.json). Audio only under audio/voice/f2/.
Needs owner: whether to register a NEW song-derived intention cue (would be a new hypothesis, ASK)
or accept the null and build the product on R-a + emotion layer.
Next: F3/F4 per owner decision; HV1/HV2 are withdrawn, so F3's Task K step needs re-scoping.

### D11 point 1: what the F2 "song cues" were - 2026-12-17 KST
1. Only one number per phrase came from songs: predicted syllables per beat, used as a speech-rate
   factor (0.85-1.15). It never enters the choice of the stressed word (`f2/plan.py`: set M focus =
   the given word, set U focus = the LibriTTS-trained 4c model; breaks = LibriTTS model).
2. "Shuffled" moved the stressed word itself, so 16 vs 6 compares stress on the planned word with
   stress on a random one: set M 12 vs 0 (the word was GIVEN), set U 4 vs 6 (`f2/results.json`).
3. So 16 vs 6 shows that the renderer puts stress where it is told. It is not evidence about songs;
   47 of 60 plans have a single phrase, where the rate factor is one constant for the whole sentence
   (`f2/plans.json`).

Wording rule from D11 for the write-up: F2 leaves song-derived intention UNTESTED (not "songs carry
no intention"); the F2 result is "a rate-only cue adds nothing over prompted Qwen3".

### D11 song re-test (prereg 5g) - done (Gate 1 FAIL; the song null is final) - 2026-12-17 KST
Did: checked for vocal-stem note onsets (the pipeline had none), computed them with Basic Pitch 0.4.0
defaults on the 118 vocal stems (CPU), matched them to syllables and re-ran Gate 1 once, as registered
in 5g (ef46b17) with code committed before any onset existed (02c989e; one import fix after that, no logic change).
Numbers (`phase5_voice/l1/gate1_5g.json`, `gate1_5g_old_onsets.json`, `onset_words_summary.json`):
- Kept words within one 16th note of LRCLIB: 0.717 [0.626, 0.808]; needed 0.90. Before (5d): 0.718.
- Dropped words 0.561 [0.444, 0.678]; difference 0.157 [0.062, 0.257] (this criterion passes); chance 0.062.
- 57.3% of the 43,028 words dropped (18,382 kept); the limit is 40%, so the drop rule also fails.
- The same kept words with their old onsets score 0.740, so the vocal onsets did not improve timing.
Gate: Gate 1 FAIL (kept rate and drop rule). Thresholds unchanged. No Task K data was read. By the owner's
D11 rule no further variant is tried and no word-level song test is registered.
What this does and does not show: word timing in these songs was measured three ways (5c, 5d, 5g) and never reached
the bar, so whether artists' word placement carries intention was never tested. LRCLIB, the reference, has timing
errors of its own that are not measured here. The final null is "no usable song cue", not "songs carry no intention".
Integrity: 773 protected inputs unchanged (`l1/hash_check_5g.json`).
Files changed: prereg.md (5g), DECISIONS.md (D11-a), l1/{vocal_onsets,onset_words}.py, gate1_lrclib.py (output name as
an argument; 5d result reproduces byte for byte), hash_inputs.py (parallel), the JSON files above.
Needs owner: nothing. Next: the product track only.

### F3 Product build - done - 2026-12-17
Did: emotion transfer from prompted Qwen3-TTS to R-a (`f3/transfer.py`), planner choice, CLI, API, tests; frozen in 40e62c3
before any F4 render.
Numbers (`phase5_voice/f3/dev_log.md`; development sentences already scored earlier, best of ten variants, so optimistic):
arousal 46/56, valence 23/47, given-word focus 13/24, set U focus 2/36, UTMOS 4.308, WER 0.0041. Planner on 54 dev
sentences: 4c 7, last content word 6, local LLM 6 (all near chance); 4c kept.
Gate: none registered for F3; the 8h selection rules were met. `test_f3.py` 5/5.
Files changed: `phase5_voice/f3/`, prereg.md 8h. Not checked: the API has not been run; the style table (used when no
prompt is given) has no test, and in the one smoke run (arousal +0.6) it made the speech slower and lower, the wrong way (arousal itself was not scored).

### F4 Final test - blocked (Gate 4 FAIL) - 2026-12-17
Did: rendered 60 fresh sentences (U 36, M 24 = 8 triples) in five systems, scored them once as registered in 8h, built the
blinded listening page. A separate verifier recomputed every number with its own code: no mismatch.
Numbers (`phase5_voice/f4/results.json`; A = plain R-a voice, B = prompted Qwen3, C = rules only, D = product):
- P1 focus, set U: D 6/36 vs B 7/36, Holm p 0.73: NOT supported. A 11/36, C 5/36; chance about 3/36. The planner chose the
  writer's word in 5/36; D stressed its own planned word in 24/36.
- P2 focus, set M (word given): D 17/24 vs B 1/24 (+66.7 points), Holm p 0.00003: supported. C 16/24, A 3/24. D leads in all 8 triples (verifier).
- Arousal direction: D 43/55 vs B 50/55 (-12.7 points [-25.5, 0.0]). C, which has no emotion control, scores 31/55, so chance is not the
  right floor for D. Valence: D 27/53, B 32/53, C 26/53.
- UTMOS: D 4.32, A 4.49, B 3.69 (different voices). WER: D 0.7%, A 0.7%, B 1.5%.
- Guardrails, D vs A: UTMOS -0.17 (limit -0.30), WER +0.0 points (limit +2): pass.
Gate: Gate 4 FAIL. Duration error 0.081 (<= 0.20 and below null 0.140) and silence error 0.113 (<= 0.20) pass. Aligner bias is
-1.3 ms with 95% CI [-25.004, 26.58]; the registered limit is inside +/-25 ms, so it fails at both ends. There are 20 pauses, all
150 ms commas. Sensitivity (verifier, not used for the gate): 17.5% of 200 other bootstrap seeds would pass; with 20,000
resamples the registered seed still fails. The data are too few to show the bias is within 25 ms; they do not show a clear offset.
What this does NOT show: that listeners hear the stress (the metric measures the same duration, pitch and energy that D edits);
that the product picks the right word by itself; that it matches Qwen3 on emotion; anything about songs.
Other limits: D hit the 3-semitone cap on 18.7% of frames and the speech-rate limits in 17 of 60 sentences (verifier). In the listening
test, D vs B pairs use different stock voices, so voice preference is mixed in.
Deviations from 8h (corrected after the audit; this line first said "none found"): the EQ cap (+/-12 dB, active in 27/60 sentences)
and the speech-rate cap (0.75-1.35, active in 17/60) were in the frozen code but not in 8h. See prereg.md, Deviations.
Unprompted Qwen3 focus: set U 8/36, set M 4/24, so the style prompt did not help Qwen3 stress the word.
Prominence uses the scores that exist: words with no measurable F0 (of 655) are A 33, B 29, unprompted Qwen3 49, C 50, D 65;
the intended word itself in 1, 2, 6, 1 and 5 sentences. Same rule as L3.
Files changed: `phase5_voice/f4/`; audio and listening page only under `audio/voice/f4/` (ignored).
Needs owner: how to proceed after the Gate 4 failure; 20 listening pairs (about 15 min).
Next: on the owner's word, model card, local demo page, tag `voice-full-v1`, then the separate F4 audit. Nothing is tagged yet.

### F4 deliverables after the Gate 4 failure (D11-b) - done - 2026-12-17
Did: model card (`phase5_voice/MODEL_CARD.md`), local demo page (`frontend/voice-demo/index.html`, all 60 sentences with their plans;
not deployed and not in `frontend/export_site.mjs`), first run of the API.
Checks: the page's focus counts are asserted equal to `f4/results.json` when `build.py` runs; all 180 clips load in a headless
browser. API: two bad requests are refused (422) and a neutral request with a given word returned a wav and its plan in 27 s;
a sad, calm request (fixed style prompt) took 100 s.
Correction to the licence notes: the MMS_FA aligner, used at run time, is CC BY-NC 4.0, so the pipeline as a whole is
non-commercial although both speech models are Apache-2.0.
Gate: F4 stays FAIL on Gate 4. Tag `voice-full-v1` marks the finished deliverables, not a passed gate.

### F4 audit (checklist of Amendment 1) - AUDIT FAIL (narrow), corrections applied - 2026-12-17 19:55 KST
Who: a separate subagent that did none of the F4 work, started from the F4 thread, not a separate thread as Amendment 1 asks
(coordinator's instruction, D11-b). Range 33d2bbf..voice-full-v1 (d8ddbbd).
- Passed: all reported numbers; registration before outcomes; tests (225, 11, 8, 5); 19,204 protected files unchanged (aggregate
  1926b4a4...); no audio, weights or lyrics tracked; model card wording.
- Failed items: 3 and 4 (B1 and undisclosed defaults) and 7 (the recorded Gate 4 failure). Item 6: files pass, push open (B2).
- Not checked: whether the writer agents were independent, the state of the remote, web licences, and re-running the MOS, WER and
  emotion models.
- B1 (blocking): two caps in the frozen code were not in 8h while the report said "none found". Corrected above, in prereg.md
  (Deviations) and in the model card. No number, render or threshold changed.
- B2 (blocking until answered): `origin/voice/mvp` is at 9e86f9a, pushed 2026-12-17 18:49:44 KST. The owner had said at 18:45 that
  they would push then. This session posted the push command for the owner at 18:49:09, 35 s before the push. No Bash
  command in the 55 session and subagent transcripts on this PC modified since about 6 Dec runs a push (checked by the auditor).
  Owner to confirm.
- Forced alignment of all 60 product clips: word-duration error median 0.081, 90th percentile 0.252; 7 of 20 pauses within
  25 ms of the 150 ms plan (range 40 to 301 ms). This is the Gate 4 failure seen per sentence.
- Minor corrections made in the F3/F4 reports, the model card and README.md. `l1/hash_check_5g.json` was written by an uncommitted
  one-off command; the audit checked its content. The tag `voice-full-v1` keeps the pre-correction text and is not moved.
- Re-check by the same auditor (2026-12-17 19:57 KST, commit 1b669cb): corrections PASS; its five wording fixes are applied here. B2 is still open.
