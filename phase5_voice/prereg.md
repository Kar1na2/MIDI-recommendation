# Task V2 (voice MVP) preregistration

Status: part 1 (Gate 0 protocol) committed 2026-12-09 (f52b4df) before any TTS rendering.
Parts 2-7 committed 2026-12-09 after the Phase 0 data inventory (availability counts only,
`phase5_voice/inventory/`) and before any Phase 1 feature, emotion-delivery relation or other
outcome data exists. Covers Voice Lite and Voice Full (Amendment 1). Any later change is listed
under "Deviations".

Phase map (Amendment 1): Lite = L0 setup (Gate 0), L1 features (Gate 1), L2 placement model +
transfer test (Gate 2), L3 render + evaluation (Gate 4). Full = F1 3-backbone comparison +
HV1/HV2 on the dev set, F2 calibration + planner v2 + API, F3 Task K confirmation, F4 full
evaluation.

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

## 2. HV1 and HV2 (Phase 2a)

Source: the Task V plan, `docs/voice/ANALYSIS_PLAN_V.md@b4d0a40`, "Registered hypotheses".
Changes for the MVP: genre slopes are removed (HV4 and the genre random slopes are out of
scope); delivery mode is dropped as a covariate (its rule, `MODE_RULE.md@b4d0a40`, is not
re-registered); HV3 and HV5 are not run in the MVP. Each change is a scope cut decided before
any feature exists, not a result-driven deviation.

Labels: words valence = mean of T1, T3, L1; background arousal = mean of M1, M2, M3 (phase-4
round 2). A section enters only with all six channels present; no imputation. V1/V3 voice
scores are never labels or inputs.

Cohort: the vocal songs of the 325-song MVP set (phase 4) with word timings, a beat grid and
sections, after the Phase 1 alignment-confidence drop. Task K replication songs are not used.
Language rule: the inventory (`phase5_voice/inventory/summary.json`) finds 118 English vocal
songs, all with a vocal stem, lyric text, beats, sections and >= 1 fully labelled section; the
stored per-word timings (LRCLIB word starts, 41 English songs, no end times, no confidence) are
not enough. Phase 1 therefore re-aligns words (section 5), and the English cohort is the 118
English vocal songs minus songs that lose all words to the confidence drop. Text features and
HV1/HV2 use English songs only (>= 80 expected, so other languages do not join; if fewer than
80 English songs survive Phase 1, ko/ja/zh/fr vocal songs join for the language-agnostic
rhythm features only, as the plan says, and the split is reported). Songs labelled
`uncertain` or `unknown` language are excluded.

Within-artist predictors: for valence and arousal, x_within = x - mean of x over the artist's
sections, and x_between = the artist mean. Both enter; the within term is the test.

- **HV1 (primary).** Lower words valence predicts fewer syllables per beat.
  Unit: section. Outcome: syllables per beat = sum of word syllable counts / beats spanned
  from the first word onset to the last word offset of the section. Model (statsmodels
  MixedLM, REML): spb ~ valence_within + valence_between + arousal_within + arousal_between
  + log(n_words), random intercepts for artist and song (song nested in artist).
  Test: coefficient of valence_within > 0, one-sided, alpha 0.01 (Wald z). Effect size:
  coefficient in SD units of spb per SD of valence_within, with a 95% CI (and the 98% CI
  matching the one-sided test).
- **HV2 (secondary, Holm over 2a and 2b, one-sided alpha 0.05).** Greater background arousal
  predicts (2a) higher vocal-to-backing level (dB, vocal stem RMS minus backing RMS over the
  section's voiced frames) and (2b) higher clarity (mean WhisperX word confidence in the
  section). Same model form with arousal_within as the test term.
  If vocal stems are missing for a song, it is missing for HV2a (counted, not imputed).

Sensitivity (HV1 only; reported, not re-tested):
- S1: exclude the top-40 songs of the delivery-blind contradiction ranking
  (`docs/voice/CONTRADICTION_RANKING.csv@b4d0a40`, ranks 1-40; read with `git show`, not
  restored).
- S2: exclude 40 random songs, 200 draws, numpy seed 20261209; report the median and the
  2.5-97.5 percentiles of the valence_within coefficient.
Nulls are reported as nulls with their CIs.

HV1 and HV2 run in Full (F1 on the dev set, F3 on Task K), not in Lite.

## 3. Transfer test and Gate 2 (Phase 2c)

Data: the speech prominence dataset approved in Phase 0 (word-level prominence labels, and
pauses from its alignments). Speech data is used only for evaluation of the song-trained
model; no hyperparameter is chosen on it.

Song-trained model: gradient boosting (LightGBM or sklearn HistGradientBoosting; fixed in
Phase 2b) trained on song words with GroupKFold by artist, using only text features that
exist for both songs and speech (POS, content/function, lexical stress, position in line and
sentence, punctuation, clause boundary, repetition, first mention, negation/contrast markers).
Emotion inputs are set to neutral (0) on speech. Two targets:
- emphasis: song target = metrical-strength deviation (observed - meter-only expected);
  speech label = binary prominence (or the dataset's prominence classes collapsed to
  prominent / not, fixed when the dataset is chosen, before scoring).
- pause: song target = rest-after deviation in beats; speech label = pause after the word
  (silence >= 100 ms in the dataset's alignment).

Baselines and ceiling:
- punctuation-only baseline (the gate comparator): logistic regression on punctuation after
  the word (none / comma / other mark / sentence end) and sentence-final position, fitted on
  the speech data with the same folds as the ceiling.
- content-word baseline (reported, not gating): content/function and lexical stress only.
- ceiling: the same text-feature gradient boosting trained on the speech data, GroupKFold by
  speaker (or by document if speakers are not given).

Metric: AUROC of each model's word scores against the speech label, per target.
Uncertainty: 95% CI of the difference (song model - punctuation baseline) by cluster
bootstrap over speakers (or documents), 2000 resamples, seed 20261209.

**Gate 2** is evaluated per target. It passes for a target if the AUROC difference is
>= 0.02 and its 95% CI lower bound is > 0. The local layer uses the song-trained model only
for targets that pass; otherwise it uses the speech-trained ceiling model, and song data then
feeds only the emotion shifts that HV1/HV2 support. Results go in plainly either way.

Dataset fixed 2026-12-09 (L0, before download or any look at labels): crowdsourced emphasis
annotations on LibriTTS (Morrison et al. 2024; data CC-BY-4.0), pending owner approval.
- Utterances with >= 4 annotations only (974 per the dataset description).
- Emphasis label: prominent if the word's prominence score (fraction of annotators) >= 0.5.
- Pause label: words aligned with torchaudio MMS_FA to the LibriTTS audio; pause after = gap
  to the next word >= 100 ms (sentence-final words excluded from the pause target).
- Clusters for the bootstrap and folds: LibriTTS speaker id.
If the owner does not approve it, the replacement dataset and its label rule are registered
here before use.

## 4. Phase 5 evaluation

Systems: A backbone default; B instruction-following expressive TTS with a style prompt
written by an LLM; C rules only (emotion-corpus deltas + punctuation pauses + explicit accent
on a marked focus word); D ours (planner + backbone). All use stock voices only.

Test set: 60 new sentences (not lyrics), written and committed before any rendering, each with
a target (valence, arousal) and an intended focus word:
- Set U, 36 sentences: the focus word is the one the writer judges natural from the text
  alone. No system is told the focus word. (Primary: tests whether learned placement finds it.)
- Set M, 24 sentences = 8 contrastive triples on the same words ("I didn't say SHE took it").
  The focus word is given to every system that can take it (B in the prompt, C and D as an
  explicit accent; A cannot). Secondary.
B's LLM receives the text and the target valence/arousal (and, in set M only, the focus word)
and writes the style prompt; the prompt template is committed with the test set.

Metrics:
- Focus accuracy (primary): word prominence = mean of within-utterance z-scores of word
  duration / phone count, max F0 (semitones, pYIN or CREPE, fixed in Phase 4) and RMS energy
  (dB). Correct if the intended word has the highest prominence. Chance = 1 / words.
- Emotion direction accuracy: a dimensional speech-emotion recogniser (named and
  license-checked in Phase 4) scores arousal and valence; for each sentence and dimension
  with |target| >= 0.25 (on a -1..1 scale), correct if sign(SER(render) - SER(system A
  render of the same sentence)) = sign(target). System A is the neutral reference and is not
  scored on this metric.
- Whisper WER (same Whisper model as Phase 0), text-normalised.
- Predicted MOS (UTMOS-family model, named in Phase 4).
- Plan-following error: E_dur and E_pause as in section 1, for C and D.

Decision rules:
- Primary claim, set U: D's focus accuracy > A and D > B, each by exact one-sided McNemar
  test on paired sentences, Holm over the two, alpha 0.05. "Unique" requires D > B.
- Guardrails: D's WER no more than 2 points (absolute) above A's, and D's predicted MOS no
  more than 0.3 below A's. Failing a guardrail is reported next to the primary result.
- Set M, emotion direction accuracy, and the 20-pair listening test (D vs B, D vs A;
  binomial vs 0.5) are reported descriptively with CIs.
A verifier subagent recomputes every table from the files.

Voice Lite evaluation (L3): 30 new sentences frozen before rendering: set U 18, set M 12
(4 contrastive triples); systems A, B, D; automatic metrics only (focus accuracy, emotion
direction, WER, plan-following error). The same decision rule as above, on 18 set-U
sentences; with n = 18 a null is likely and is reported as such (low power, stated up front).
Gate 4 (Lite and Full): rendered durations and pauses follow the plan within 20% median
error (E_dur and E_pause as in section 1). Also reported, not gating (added 2026-12-09 after
the L0 verifier found 4 of 5 aligner-measured 150 ms gaps within 4 dB of speech level): for
each planned pause, gap RMS level relative to median speech level, and the fraction of planned
pauses >= 20 dB below speech. Making this gating needs the owner's go-ahead.

## 5. Phase 1 (L1) feature rules fixed in advance

- Word timing: forced alignment of the accepted lyric text (`lyrics.json` of each song) to
  `stems/vocals.wav` with torchaudio MMS_FA (the Gate 0 aligner), on the GPU. Each lyric line
  is aligned inside its WhisperX line window when one exists, else inside its section. Word
  confidence = mean CTC posterior over the word's aligned frames.
- Confidence drop: words with confidence < 0.50 are dropped before any rhythm feature is
  computed. The fraction dropped is reported per song and overall. If more than 40% of words
  are dropped overall, Phase 1 stops and reports; the threshold is not lowered.
- LRCLIB word starts (41 songs) are used only as a cross-check of the alignment (median
  absolute start difference reported), never as a fallback.
- Beat grid: the pipeline's auto grid choice (as `analysis_v2` used), not the stored raw grid.
  Metrical strength: downbeat 1.0, beat 3 of 4/4 0.75, other beats 0.5, 8th offbeats 0.25,
  16ths 0.125, finer 0.
- Syllables: CMUdict; words missing from CMUdict use pyphen en_US, counted and reported
  (a registered rule, not a silent fallback).
- Meter-only expectation per line: syllables spread evenly over the line's aligned span, and
  each lexically stressed syllable snapped to the nearest beat with strength >= 0.5;
  deviation = observed - expected.
- Gate 1 sample: 10 songs drawn (numpy seed 20261209) from the English cohort songs that
  have voice-track MIDI notes (83 of 118 in the inventory), 3 random words each.

## 6. Task K confirmation set (Full)

- Membership: the Task K (library) songs whose backend and all registered scoring stages are
  complete at Fri 2026-12-18 18:00 KST. The list (track ids) and its hash are added to this
  file in a commit before any of them is analysed for Task V. If Task K is restored from its
  2026-12-08 backup and already complete, the cutoff still applies and the list is recorded
  the same way.
- Eligibility inside the set: the same rules as the dev set (English, vocal, Phase 1 rules of
  section 5, same thresholds). Task K's own no-peeking rule stays: no H1 and no chorus/verse
  statistics on these songs outside the registered Task K workflow; Task V uses no section-type
  contrast on them.
- F3 order: (1) features; (2) the frozen dev-trained placement model is scored on Task K words
  (AUROC per target vs the punctuation-only baseline, as in section 3) BEFORE any retraining;
  (3) HV1/HV2 confirmation with the section 2 models: confirmed if the test coefficient has
  the registered sign with one-sided p < 0.05 (HV2 Holm over 2a/2b); (4) only then retrain on
  dev + Task K for the release model.

## 7. Backbone choice

Lite uses the one backbone chosen in L0 (lowest E_dur + E_pause among Gate 0 passers).
F1 compares three backbones on the section 1 protocol; the backbone is switched only if
another one passes Gate 0 and beats the current one on both E_dur and E_pause.

## Deviations
None. (Section 3 dataset paragraph added 2026-12-09 fills an item the plan left open
"fixed when the dataset is chosen", before any data was downloaded. Section 4 non-gating acoustic pause check added the same
day; it changes no gate.)
