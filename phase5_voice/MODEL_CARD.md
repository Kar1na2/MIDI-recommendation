# Model card: Voice Full v1 (Task V MVP)

Local research prototype, tag `voice-full-v1`. It reads an English sentence aloud in a stock voice, stresses one word, and
shifts the delivery toward a requested mood. Final test: `phase5_voice/f4/results.json` (60 fresh sentences, prereg 8h).

## Read this first
- **It can't choose the right word by itself.** Left to choose, it stressed the intended word in 6 of 36 sentences. The plain
  voice with no control did it in 11 of 36, and prompted Qwen3-TTS in 7 of 36. Name the word yourself.
- **Its emotion trails prompted Qwen3-TTS.** Arousal moved the right way in 43 of 55 sentences against 50 of 55, and valence in
  27 of 53 against 32 of 53. Valence is at chance level.
- **The song-intention claim is untested.** Word timing in the songs never passed its measurement gate, so whether artists' word
  placement carries intention was never tested. Nothing in this product comes from songs. The one song cue that was tested, speech
  rate, adds nothing over prompted Qwen3 (`phase5_voice/f2/results.json`).
- **Gate 4 (plan-following) is a FAIL.** The 95% interval of the pause-timing bias is -25.004 to 26.58 ms; it had to lie inside
  +/-25 ms. There were only 20 pauses, all 150 ms.
- **No listener has confirmed any of this.** All scores are automatic.

## What works
Given the word, it made that word the most prominent in 17 of 24 sentences, against 1 of 24 for prompted Qwen3-TTS (Holm
p 0.00003). Prominence is computed from duration, pitch and energy, which are the things the product edits.

| 60 test sentences | Product (D) | Prompted Qwen3 (B) | Plain voice (A) | Rules only (C) |
|---|---|---|---|---|
| Given word most prominent | 17/24 | 1/24 | 3/24 | 16/24 |
| Intended word, self-chosen | 6/36 | 7/36 | 11/36 | 5/36 |
| Arousal direction | 43/55 | 50/55 | reference | 31/55 |
| Valence direction | 27/53 | 32/53 | reference | 26/53 |
| Predicted quality (UTMOS) | 4.32 | 3.69 | 4.49 | 4.46 |
| Word error rate | 0.7% | 1.5% | 0.7% | 0.7% |

B's direction is measured against unprompted Qwen3, the others' against A. C has no emotion control and still scores 31 of 55 on
arousal, so 50% is not the right baseline for D. UTMOS compares different voices for B.

## How it works
1. The caller gives text and, optionally, the word to stress, valence, arousal and a style prompt. Missing valence or arousal
   means neutral; they are never guessed from the text.
2. A model trained on human emphasis labels for read speech picks a word if none is given. Pauses also come from a read-speech model.
3. Qwen3-TTS speaks the sentence with and without the style prompt. The differences in speed, pitch, loudness and tone colour are measured.
4. Kokoro-82M renders the sentence with scaled differences and the stress applied. Pitch moves at most 3 semitones.

Run it: `python -B phase5_voice/f3/synth.py "Maria left the blue folder on my desk." --focus blue`, or the local API in
`phase5_voice/f3/api.py`. It needs the local environments and the trained model files, which are not tracked.

## Voices, data and licences
Stock voices only: Kokoro `af_heart` (output) and Qwen3-TTS `ryan` (measured, not output). No artist voice and no cloning.

| Part | Used for | Licence |
|---|---|---|
| Kokoro-82M | speech output | Apache-2.0 (1) |
| Qwen3-TTS-12Hz-1.7B-CustomVoice | emotion reference | Apache-2.0 (1) |
| MMS_FA aligner (torchaudio) | word timing, at run time | **CC BY-NC 4.0** (2) |
| spaCy 3.8 and en_core_web_sm | text features | MIT (3) |
| phonemizer-fork (installed with Kokoro) | pronunciation fallback | GPL-3.0-or-later (3) |
| LibriTTS emphasis annotations | training the word chooser | CC BY 4.0 (4) |
| LibriTTS speech | training the pause model | CC BY 4.0 (5) |
| audeering wav2vec2 emotion model | evaluation only | CC BY-NC-SA 4.0 (1) |
| faster-whisper large-v3 | evaluation only | MIT (1) |
| SpeechMOS (UTMOS22) | evaluation only | MIT (2) |

Checked 2026-12-17: (1) Hugging Face model page; (2) the project's source repository; (3) installed package metadata.
(5) OpenSLR page 60.
(4) From the earlier survey, `phase5_voice/phase0/c_survey_backbones.md`.
The aligner makes the pipeline as a whole non-commercial. Publishing any clip is a separate decision that has not been made.

## Other limits
- English only, one output voice, single sentences. Set M is 8 sentence triples, not 24 independent sentences.
- Emotion comes from one random Qwen3 draw per sentence, so a single sentence can move the wrong way
  (`phase5_voice/f3/dev_log.md`). In the final test the pitch cap was hit on 18.7% of frames.
- Emotion is capped: tone colour at 12 dB per band (reached in 27 of 60 test sentences) and speed at 0.75 to 1.35 times normal
  (reached in 17 of 60). These caps were in the code but not in the pre-registration.
- Without a caller's style prompt, one of 24 fixed prompts is used, except near neutral (about -0.2 to 0.2 on both valence and
  arousal), where no emotion is applied. That path was not part of the final test.
- An empty focus word counts as no focus word, so the product picks one; an empty style prompt counts as none.
- Longer pauses (400 ms) did not occur in the final test.
- One sentence took 27 to 100 s in trial runs, mostly loading models.

## Not for
Commercial use, imitating a real person, or anything where a wrong stress or tone matters.
