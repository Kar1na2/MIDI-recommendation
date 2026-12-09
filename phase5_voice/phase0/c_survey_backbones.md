# Phase 0 (c): TTS survey, backbone run, Gate 0

Subagent (c), 2026-12-09, branch `voice/mvp`. Scope follows Amendment 1: a lean survey, then
Gate 0 on one backbone. The second candidate is run only if the first fails. Kokoro passed, so
no second backbone was run.

Machine (`nvidia-smi`, 06:53 local): NVIDIA GeForce RTX 4060 Ti, 16,380 MiB VRAM, 1,233 MiB
used at idle by Xwayland. No other compute process ran during these jobs: free VRAM was checked
before each one and stayed at about 14.9 GB.

Licence claims below come from the cited pages, fetched on 2026-12-09. A claim marked "not
verified here" is from memory and must be checked before anyone relies on it.

## 1. Survey

### 1.1 TTS backbones with duration control

| Model | Code licence | Weight licence | Size / VRAM | English quality | Duration control | Pitch / energy | Stock voices | Gated download |
|---|---|---|---|---|---|---|---|---|
| **Kokoro-82M** (StyleTTS2 family) | Apache-2.0 (pip `kokoro` 0.9.4) | Apache-2.0 [1] | 82M params [1]; 0.67 GB peak allocated (measured) | High; WER 0.0 here | The duration predictor outputs frames per phoneme token (25 ms each); we override them before the alignment matrix is built. Needs a small wrapper around `KModel` internals; no retraining. | Yes: the predicted F0 and energy (N) curves are scaled per frame before the decoder (demo in §3) | Many (`af_heart` used) | No |
| Matcha-TTS | MIT [2] | Checkpoints are fetched from a Google Drive folder [2]. The weight licence was not stated on the page. | Small (not stated [2]) | Good (LJSpeech) | The README documents only a global `--speaking_rate` [2]. The code has an internal duration vector that could be overridden (not verified here). | No explicit control | LJSpeech (1 voice) | No |
| ESPnet FastSpeech2 + HiFiGAN (LJSpeech) | Apache-2.0 (ESPnet; not verified here) | CC-BY-4.0 [3] | Small | Fair to good, older | Explicit: the inference API takes durations (not verified here) | Explicit pitch and energy inputs (FastSpeech2 design) | 1 (LJSpeech) | No [3] |
| StyleTTS2 (LJSpeech / LibriTTS) | MIT [4] | You must tell listeners the speech is synthetic; inference needs a GPL package [4] | ~0.2 GB | High | Same duration-predictor hook as Kokoro | F0 / N curves | LJSpeech; LibriTTS needs reference audio | No |
| Piper (VITS) | GPL-3.0 (piper1-gpl) [5] | Licence varies per voice (docs/LICENSING.md, not fetched) | Tiny, CPU | Fair | Global `length_scale` in the ONNX export; no per-phoneme API (not verified here) | No | Many | No |
| MOSS-TTS (2026) | Apache-2.0 per [6] | Not verified | Large (LM-based) | Not tested | "Token-level duration control" [6] | Not mentioned | Cloning-oriented | Not checked |
| IndexTTS-2.5 | See repo [7] | Not verified | Large | Not tested | Global 0.5-2.0x factor only; precise duration control "not yet enabled" [6][7] | Emotion control | Cloning-oriented | Not checked |

Recommendation: **Kokoro-82M.**
- Its code and weights are Apache-2.0, with no gate and no disclosure clause.
- It is tiny (0.67 GB) and fast (RTF 0.018), so it fits easily beside a Task K job.
- Its model card says it was trained "exclusively on permissive/non-copyrighted audio" [1].
- It exposes all three controls the planner needs (per-phoneme duration, F0, energy) through
  the same internals. Section 2 shows that it passes Gate 0.

Next-best candidate, if Kokoro is ever dropped: ESPnet FastSpeech2. It has explicit
duration, pitch and energy inputs and CC-BY-4.0 weights, but its quality is lower.

### 1.2 Instruction-following expressive TTS for baseline (b)

| Model | Licence | Instruction interface | Runs locally here? |
|---|---|---|---|
| **Qwen3-TTS-12Hz-1.7B-CustomVoice** (+ VoiceDesign) | Apache-2.0 for the models and tokenizer [8][9] | The `instruct` argument takes a natural-language style for 9 preset speakers. VoiceDesign builds a voice from a text description [9]. | Likely: 1.7B parameters in fp16 is about 3.5 GB of weights (an estimate, not measured). `pip install -U qwen-tts` [9]. |
| Parler-TTS Mini v1.1 | Apache-2.0 [10] | The description prompt covers gender, rate, pitch, expressiveness and noise. 34 named speakers [10]. | Yes: 0.9B parameters, not gated [10] |
| Breeze-TTS-2 (2026-08) | See card [11] | Open-ended instruction following [11] | Not checked |

Recommendation for (b): **Qwen3-TTS 1.7B-CustomVoice with `instruct`.** It is a current, strong
open instruct model under Apache-2.0, with fixed stock speakers, so no cloning is needed.
Fallback: Parler-TTS Mini v1.1. Neither was installed or run here: the amendment limits this
phase to one backbone.

### 1.3 Emotional-speech corpora

| Corpus | Licence | Size | Speakers | Labels | Lang | Download / agreement |
|---|---|---|---|---|---|---|
| **MSP-Podcast** | Academic licence; also reported as CC BY-NC-ND 4.0 [12][13] | 409 h in the final release [13] | >3,641 [13] | **Valence, arousal, dominance** (>=5 raters) + categories [13] | EN | **Signed academic licence (owner action)** |
| IEMOCAP | Non-commercial; release form [14] | ~12 h [14] | 10 actors | Categories + valence/activation/dominance (1-5) | EN | **Form with an academic email; manual approval in 3-5 days** [14] |
| ESD | "Research purpose" only [15] | 350 parallel utterances per speaker [15] | 10 EN + 10 ZH | Neutral, happy, angry, sad, surprise | EN/ZH | **Licence form emailed to the maintainer** [15] |
| CREMA-D | Open Database License [16] | 7,442 clips | 91 actors | 6 categories x 4 intensity levels; crowd ratings, no V/A [16] | EN | Git LFS (~7.55 GB), no login [16] |
| RAVDESS | CC BY-NC-SA 4.0 [17] | 1,440 speech audio files | 24 actors | 8 emotions x 2 intensities [17] | EN (2 sentences) | Zenodo, no login |
| EmoV-DB | LICENSE.md on GitHub (fetch timed out, unverified) [18] | ~1.4 GB | 4 | Neutral, sleepy, angry, disgust, amused [18] | EN | OpenSLR 115 tarballs, no login |
| Expresso (Meta) | CC BY-NC 4.0 [19] | ~40 h [19] | 4 | 8 read styles + 26 improvised styles [19] | EN | 36 GB tar, no login |
| EARS (Meta) | CC BY-NC 4.0 [20] | 100 h | 107 | 22 emotions + 7 reading styles (loud, fast, slow, high/low pitch) [20] | EN | GitHub releases, no login |

Recommendation:
- Primary: **MSP-Podcast**. It is the only large corpus with dimensional valence/arousal labels
  that match the planner's inputs, but it needs a signed academic licence.
- Use no-login **EARS** (CC BY-NC 4.0, 100 h, 107 speakers, 22 emotions plus rate/pitch/loudness
  styles) for neutral-relative deltas in Phase 3 until MSP-Podcast is approved, or if it is
  refused. Its categories can be mapped to valence/arousal regions with a fixed table written
  before looking at deltas.
- CREMA-D (ODbL) is a no-login cross-check.

### 1.4 Prominence / emphasis dataset (for the Phase 2 transfer test)

| Dataset | Licence | Size | Labels | Download |
|---|---|---|---|---|
| **Crowdsourced emphasis on LibriTTS** (Morrison et al., ICASSP 2024) | Data CC-BY-4.0, code MIT [21][22] | 3,626 utterances, 6.42 h, 69,809 words, 18 speakers [21] | Binary per annotator; per-word prominence 0-1 = mean of the labels; >=2 annotations for 2,259 utterances, >=8 for 453 [21] | `python -m emphases.download`, no login [22] |
| Helsinki Prosody Corpus | MIT according to a third-party listing only [23] | 262.5 h, 1,230 speakers [23] | Automatic (wavelet) 0/1/2 per word [23] | GitHub, no login |
| EmphAssess | CC BY-NC 4.0 [24] | Small | Emphasis | GitHub [24] |
| Buckeye (in Morrison et al.) | Restricted; its annotations are not redistributed [22] | - | - | Licence needed |

Recommendation: **the crowdsourced LibriTTS emphasis set.**
- Its labels are human and word-level, and its licence is CC-BY-4.0, with no login.
- Words with a single annotation are noisy, so Phase 2 should fix an annotation-count filter in
  the prereg (for example >= 4 annotations, 974 utterances [21]) before it looks at outcomes.
- Helsinki labels are automatic, so they can serve as a larger secondary set only.

## 2. Backbone run: Kokoro-82M, Gate 0 (prereg.md section 1, unchanged)

Setup:
- Venvs:
  - `/home/usr/venvs/voice-kokoro`: Python 3.11, torch 2.8.0+cu128, kokoro 0.9.4,
    misaki 0.9.4, spaCy `en_core_web_sm` 3.8.0 wheel from GitHub.
  - `/home/usr/venvs/voice-eval`: torch/torchaudio 2.8.0+cu128, faster-whisper,
    praat-parselmouth, jiwer.
- Weights: all under `phase5_voice/model_cache/` (4.4 GB total).
  - `hf/` 313 MB: Kokoro and its voice.
  - `torch/` 1.2 GB: MMS_FA.
  - `faster-whisper/` 2.9 GB.
  - `xdg/` 15 MB.
- HF token isolation: `HF_HOME` points into the cache and `HF_HUB_DISABLE_IMPLICIT_TOKEN=1` is
  set, so the stored HF token on this machine was never used.
- Voice: `af_heart`, the stock default. There was no reference audio and no cloning.
- Aligner: `torchaudio.pipelines.MMS_FA`, character-level CTC, words from the known text, 20 ms
  frames. It ran without problems, so there is **no aligner deviation**. torchaudio 2.8 prints
  a deprecation warning for `forced_align`, which is removed in 2.9, so keep torchaudio at
  2.8 or earlier.
- Whisper: `faster-whisper large-v3`, fp16, beam 5, language en. The same model would be used
  for every backbone.

Interface: `phase5_voice/phase0/backbones/kokoro_render.py`. Each phoneme token in word k gets
the default predicted frames scaled by target/default-aligned. The word total is rounded and
split in proportion to the default frames by largest remainder, with at least 1 frame each.
- Scheduled pause after word k: the gap tokens (the space and any punctuation) get their
  default frames plus (target - default aligned gap) / 25 ms.
- Before rendering the 5 registered sentences, this interface was built and checked on 2 other
  sentences (`DEV_SENTENCES` in gate0.py): E_dur 0.063, E_pause 0.149, null 0.250 / 0.399
  (`phase5_voice/data/phase0/kokoro/dev_score.txt`).
- The registered set was then rendered and scored once, with no changes afterwards.

### Results (`phase5_voice/phase0/gate0_summary.json`, per-word rows in `gate0_words.csv`)

| Measure | Kokoro-82M |
|---|---|
| E_dur (60 words) | **0.110** (null reference 0.250) |
| E_pause (10 scheduled pauses) | **0.197** (null reference 0.665) |
| Gate 0 (both <= 0.20 and both below null) | **PASS** |
| Whisper WER, default renders | 0.000 |
| Whisper WER, controlled renders | 0.017 (1 error in 60 words: "clock" -> "clocks") |
| RTF default (GPU, after warm-up) | 0.018 (0.358 s wall for 19.95 s of audio) |
| RTF controlled (includes the extra prediction pass) | 0.028 |
| Peak VRAM: Kokoro | 670 MB allocated by torch (excluding CUDA context) |
| Peak VRAM: MMS_FA | 1,333 MB allocated by torch |
| Peak VRAM: Whisper large-v3 fp16 | about 4.1 GB device total (nvidia-smi peak 5,295 MiB minus 1,157 MiB idle) |

Caveats, all reported and none changing the outcome:
- E_pause = 0.197 is only just under the 0.20 threshold.
  - The 400 ms pauses are followed well: 0.2 to 35.6% error, mostly overshooting after commas.
  - The 150 ms pauses mostly undershoot: observed 100-160 ms.
- Gap audio levels (`phase5_voice/data/phase0/kokoro/gap_levels_controlled.json`):
  - The 400 ms gaps are 6-25 dB below the sentence level, so they are real near-silence.
  - Several 150 ms "gaps" are within about 4 dB of speech level (s2, s3, s5). The aligner
    places a boundary gap there, but it is not an acoustic pause.
  - Phase 4 should check pause realisation with an energy measure as well as alignment.
- The worst word errors are on very short function words. For example, "me" has a 32 ms
  target and 60 ms observed. MMS_FA's 20 ms frames and Kokoro's 25 ms frames floor these words.

Gate 0 tie-break and fallback: not needed. Kokoro is the only backbone run, and it passes.

## 3. Control demo (Kokoro): pitch and energy on one word

Setup:
- Sentence 1, word 7 "money". Durations were held at the default prediction.
- The F0 curve was scaled x1.25 over the word's frames, a requested +3.86 semitones.
- Separately, +1.0 was added to the energy curve N over the same frames.
- Measurement: Praat autocorrelation pitch via parselmouth (5 ms step, 75-600 Hz) on the
  MMS_FA-aligned word span. Data: `phase5_voice/data/phase0/kokoro/demo.json`.
- Audio: `audio/voice/phase0/kokoro/demo/`.

| Render | Word median F0 | Change on the word | Change on the other words |
|---|---|---|---|
| reference | 171.3 Hz | - | - |
| F0 x1.25 | 205.9 Hz | **+3.19 st** (requested +3.86) | -0.04 st |
| energy N +1.0 | - | **+1.59 dB RMS** | -0.20 dB |

Pitch control works locally: 83% of the requested shift lands on the word, and the rest of the
sentence is unchanged. The energy offset has a smaller, positive effect. Its units are model
internal and would need calibration in Phase 3/4.

## 4. Licences, and whether generated audio may be redistributed

This is a report, not legal advice.
- **Kokoro-82M**: Apache-2.0 weights; training data is "permissive/non-copyrighted" [1].
  Redistributing generated demo clips is permitted.
- **Qwen3-TTS** and **Parler-TTS Mini v1.1**: Apache-2.0 [8][10]. Generated audio may be
  redistributed. Parler's 34 named speakers are real speakers; check their dataset terms first.
- **ESPnet FS2 LJSpeech**: CC-BY-4.0 [3], so attribution is required. LJSpeech itself is public
  domain (not verified here).
- **StyleTTS2**: listeners must be told the speech is synthetic [4]. That is fine for a demo
  that says so; the GPL dependency [4] matters only if code is distributed.
- **Piper**: depends on the per-voice licence; some voices are non-commercial.
- Datasets: MSP-Podcast, IEMOCAP, ESD, RAVDESS (NC), Expresso, EARS and EmphAssess (NC) are
  non-commercial or restricted. They are fine for research. Audio from these corpora must not be
  published. Derived statistics are generally fine but must be checked for each licence.
  CREMA-D (ODbL) and the LibriTTS emphasis set (CC-BY-4.0) are the most permissive.

## 5. Needs the owner

1. **Approve the backbone**: Kokoro-82M, voice `af_heart` (Apache-2.0). Gate 0 passed.
2. **Approve the baseline (b)**: Qwen3-TTS-12Hz-1.7B-CustomVoice (Apache-2.0, preset speaker, no
   cloning), with Parler-TTS Mini v1.1 as the fallback. Not yet installed.
3. **Approve the corpus**: MSP-Podcast needs a **signed academic licence agreement** from the
   owner. Interim choice with no login: EARS (CC BY-NC 4.0). Optional: IEMOCAP (form plus
   academic email) and ESD (emailed licence form). These are not needed if MSP-Podcast or EARS
   is approved.
4. **Approve the prominence dataset**: crowdsourced LibriTTS emphasis (CC-BY-4.0, no login).
5. No model used here needed a login, token or licence click. Unverified items to check if they
   become relevant: MOSS-TTS and IndexTTS-2.5 licences, the EmoV-DB LICENSE.md, and the
   Helsinki Prosody licence.
6. Note: a stored Hugging Face token exists in `~/.cache/huggingface/`. It was deliberately not
   used.

## Files

Code:
- `phase5_voice/phase0/gate0.py`: aligner, targets, metrics, WER, F0/energy measurement, gap
  levels. Reusable for Gate 4.
- `phase5_voice/phase0/backbones/kokoro_render.py`

Results (tracked):
- `phase5_voice/phase0/gate0_words.csv`
- `phase5_voice/phase0/gate0_summary.json`

Ignored:
- `phase5_voice/data/phase0/kokoro/`: renders metadata, alignments, targets, WER hypotheses,
  demo, gap levels, dev scores.
- `audio/voice/phase0/kokoro/{default,controlled,dev_default,dev_controlled,demo}/`

## Sources
[1] https://huggingface.co/hexgrad/Kokoro-82M ·
[2] https://github.com/shivammehta25/Matcha-TTS ·
[3] https://huggingface.co/espnet/kan-bayashi_ljspeech_joint_finetune_conformer_fastspeech2_hifigan ·
[4] https://github.com/yl4579/StyleTTS2 ·
[5] https://github.com/OHF-Voice/piper1-gpl ·
[6] https://github.com/wildminder/awesome-ai-voice and https://ai.miraheze.org/wiki/MOSS-TTS ·
[7] https://github.com/index-tts/index-tts ·
[8] https://arxiv.org/html/2601.15621 ·
[9] https://github.com/QwenLM/Qwen3-TTS ·
[10] https://huggingface.co/parler-tts/parler-tts-mini-v1.1 ·
[11] https://huggingface.co/BreezeBlue/Breeze-TTS-2 ·
[12] https://www.researchgate.net/publication/395474359_The_MSP-Podcast_Corpus ·
[13] https://arxiv.org/html/2509.09791v1 ·
[14] https://sail.usc.edu/iemocap/iemocap_release.htm (certificate error on fetch; terms are
from search snippets) ·
[15] https://github.com/HLTSingapore/Emotional-Speech-Data ·
[16] https://github.com/CheyneyComputerScience/CREMA-D ·
[17] https://zenodo.org/records/1188976 ·
[18] https://www.openslr.org/115/ ·
[19] https://github.com/facebookresearch/textlesslib/tree/main/examples/expresso/dataset ·
[20] https://github.com/facebookresearch/ears_dataset ·
[21] https://arxiv.org/html/2310.08464 ·
[22] https://github.com/interactiveaudiolab/emphases ·
[23] https://arxiv.org/pdf/1908.02262 (and https://github.com/Helsinki-NLP/prosody) ·
[24] https://github.com/facebookresearch/emphassess
