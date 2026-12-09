# Task V2 (voice MVP) preregistration

Status: part 1 (Gate 0 protocol) committed 2026-12-09 before any TTS rendering.
Parts 2-4 (HV1/HV2, transfer test, Phase 5 metrics) are added in a later commit, still before
any Phase 1 feature or outcome data exists. Any later change is listed under "Deviations".

## 1. Gate 0: duration and pause following

Question: does a candidate backbone render requested per-word durations and pauses?

Sentences (fixed; not lyrics):
1. I never said she took the money, but I know someone did.
2. When the rain stopped, we walked home slowly through the empty streets.
3. Please call me back tomorrow morning, before the meeting starts.
4. It was not the answer we wanted, yet it was the honest one.
5. The old clock in the hallway kept ticking long after everyone had left.

Voice: one stock voice of the backbone, the same for all renders; no cloning, no reference
audio from songs.

Procedure per backbone:
1. Default render of each sentence with no control. Forced-align it to get per-word durations
   d_default(w).
2. Targets. Word k (1-indexed) gets target duration d_target = d_default * f(k), with
   f cycling through [1.0, 1.4, 0.8, 1.2, 1.6] (k = 1 -> 1.0, k = 2 -> 1.4, ...).
   Pause targets: 150 ms after word 3 and 400 ms after word 7 in every sentence; all other
   gaps keep their default value as target.
3. Controlled render: pass the targets through the backbone's own duration interface
   (phoneme/frame durations; a word target is split over its phonemes in proportion to the
   default prediction) and pause interface (inserted silence tokens or frames).
4. Forced-align the controlled render with the same aligner. Word duration = aligned word
   end - start. Pause = start(word k+1) - end(word k).

Aligner: torchaudio MMS_FA forced alignment (wav2vec2 CTC, character level, words from the
known text), the same for every backbone. If it cannot run, the replacement is named here as
a deviation before any backbone is scored.

Metrics per backbone, pooled over the 5 sentences:
- E_dur = median over words of |observed - target| / target.
- E_pause = median over the 10 scheduled pauses of |observed - target| / target.
- Null reference: the same errors computed with the default render as "observed" (shows how
  far the targets are from doing nothing).

Gate 0 passes for a backbone if E_dur <= 0.20 and E_pause <= 0.20 and both are below their
null reference. The chosen backbone is the passing one with the lowest E_dur + E_pause;
ties broken by Whisper WER on the controlled renders. If no backbone passes, the renderer
falls back to post-hoc time/pitch editing (WORLD or PSOLA) of the default output, flagged as
lower quality. The threshold is not changed after seeing results.

Also reported, not gating: real-time factor (wall time / audio seconds, GPU, after one
warm-up), Whisper WER on default and controlled renders (same Whisper model for all), and
whether pitch/energy control exists.

## Deviations
None yet.
