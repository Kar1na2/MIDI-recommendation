# Task V2 L0 verification

Verifier: independent L0 check, 2026-12-09, branch `voice/mvp`. I checked these files myself and
did not do the work. Everything was read-only except this file. I committed nothing and
re-rendered no audio.

My scripts are in the session scratchpad (`verify_align.py`, `hashset.py`, `inv.py`, `lrc.py`).
None of them imports `gate0.py` or `build_inventory.py`.
- Alignment: `/home/usr/venvs/voice-eval/bin/python -B`, which has torchaudio 2.8.0 with
  `forced_align`. `voice-kokoro` has no torchaudio.
- Everything else: `/home/usr/venvs/midi/bin/python -B`.

**Verdict: PASS. All gating claims match.** One non-gating finding: most of the scheduled
150 ms pauses are not acoustic silences (A3).

## Check A: Gate 0 (Kokoro-82M)

### A1. Targets and scores from `gate0_words.csv`

| Claim | My value | Result |
|---|---|---|
| The 5 registered sentences are used exactly | `gate0.py` `SENTENCES` == prereg §1 list (string equality) | MATCH |
| 60 words, 10 pauses | 60 word rows, 10 pause rows | MATCH |
| Pauses: 150 ms after word 3 and 400 ms after word 7, in all 5 sentences | Pause rows are only (3, 150.0) and (7, 400.0), 2 per sentence | MATCH |
| Targets = default aligned duration × f, with f cycling [1.0, 1.4, 0.8, 1.2, 1.6] | Compared with my own default-render alignment × f: max \|diff\| 0.05 ms, median 0.02 ms over 60 words (CSV rounds to 0.1 ms) | MATCH |
| E_dur 0.110 | 0.1101 from the CSV's rounded ms values (0.11015 from my alignment, A2) | MATCH |
| E_pause 0.197 | 0.1977 from the CSV's rounded values (0.19742 from my alignment, A2) | MATCH |
| Null E_dur 0.250 | 0.2500 (median of \|1-f\|/f) | MATCH |
| Null E_pause 0.665 | 0.6652. The CSV has no default gaps, so I took them from my own alignment of `default/s*.wav` | MATCH |
| PASS (both ≤ 0.20 and below null) | 0.110 ≤ 0.20 and < 0.250; 0.197 ≤ 0.20 and < 0.665 | MATCH |

E_pause passes by a small margin: 0.197 against the 0.20 threshold.

### A2. Independent re-alignment

Renders: `audio/voice/phase0/kokoro/{default,controlled}/s1-s5.wav`.

Method:
- My own MMS_FA script: `torchaudio.pipelines.MMS_FA`, `with_star=False`, log-softmax,
  `torchaudio.functional.forced_align` + `merge_tokens`.
- Words are lower-cased, with letters and apostrophes kept.
- Weights come from `phase5_voice/model_cache/torch`.

| Claim | My value | Difference | Result |
|---|---|---|---|
| E_dur 0.11015051 | 0.11015051 | 0 | MATCH |
| E_pause 0.19742445 | 0.19742445 | 0 | MATCH |
| null E_dur 0.25 | 0.25 | 0 | MATCH |
| null E_pause 0.66518151 | 0.66518151 | 0 | MATCH |
| Per-word observed ms (CSV) | max \|CSV - mine\| = 0.0 ms over 70 rows | 0 | MATCH |

I did not recompute WER (default 0.000, controlled 0.017), because it needs Whisper and was not
part of my check list.

### A3. Acoustic level of the 10 scheduled pauses (not gating)

- Gap = audio between the aligned end of word k and the start of word k+1 in the controlled
  render, from my alignment.
- Speech level = median of 20 ms frame RMS (dBFS) inside the aligned word spans.

| Sentence | After word | Target ms | Gap ms | Gap RMS dB | Speech median dB | Below speech dB |
|---|---|---|---|---|---|---|
| 1 | 3 | 150 | 120.5 | -30.1 | -26.5 | 3.6 |
| 1 | 7 | 400 | 542.5 | -39.7 | -26.5 | 13.2 |
| 2 | 3 | 150 | 100.3 | -26.0 | -26.4 | -0.4 |
| 2 | 7 | 400 | 441.3 | -35.4 | -26.4 | 8.9 |
| 3 | 3 | 150 | 160.2 | -27.4 | -25.7 | 1.7 |
| 3 | 7 | 400 | 380.4 | -31.4 | -25.7 | 5.7 |
| 4 | 3 | 150 | 100.3 | -50.1 | -25.8 | 24.3 |
| 4 | 7 | 400 | 481.6 | -51.1 | -25.8 | 25.3 |
| 5 | 3 | 150 | 120.2 | -25.6 | -25.7 | -0.1 |
| 5 | 7 | 400 | 400.7 | -41.2 | -25.7 | 15.5 |

**Only 2 of 10 pauses are ≥ 20 dB below speech** (both in sentence 4).
- 4 of the 5 short gaps (s1, s2, s3, s5) are within 4 dB of speech level. The aligner places a
  word boundary there, but the audio is not silent.
- The 400 ms gaps are 5.7-25.3 dB below speech.

My gap levels agree with `phase5_voice/data/phase0/kokoro/gap_levels_controlled.json`. The
survey (`c_survey_backbones.md` lines 140-143) already discloses this. It means E_pause measures
aligner boundaries, not acoustic silence. That matters for L3/Gate 4, but Gate 0 was registered
on aligned gaps.

### A4. Render timing

| Claim | Value | Result |
|---|---|---|
| Renders came after prereg commit f52b4df | f52b4df committed 2026-12-09T06:52:57-08:00. `default/*.wav` mtimes 07:02:52.24-07:02:52.79 -0800; `controlled/*.wav` 07:04:01.06-07:04:01.98 -0800; the dev renders folder 07:01 | MATCH (about 10 min after) |

## Check B: inventory

### Read-only check

Before reading anything, I hashed my read set:
- `emotion_r2/songs.csv`, `emotion/songs.csv`, `mvp_325/summary.csv`.
- For all 325 IDs: `sections.json`, plus `lyrics.json`/`beats.json` in both `outputs/<id>` and
  `mvp_325/songs/<id>`.
- `lrclib.json` for the 118 English vocal songs.
- `vocals.wav`: size and mtime only. I checked existence and did not read the file.

Results:
- 2,278 + 118 entries.
- The before and after manifests are byte-identical. sha256 `dc258409…` (main) and `ce520b5d…`
  (lrclib).
- **0 mismatches.**
- No new `.pyc` under `phase3_pipeline/` or `phase4_emotion/`.

### Counts

| Claim | My value | Result |
|---|---|---|
| 325 songs (random 300 / pilot 25) | 325 unique IDs, same set in `mvp_325/summary.csv`, `emotion_r2/songs.csv` and `emotion/songs.csv`; 300 / 25 | MATCH |
| Vocal 306 (`ring1_source != instrumental`) | 306 | MATCH |
| Languages: en 118, uncertain 121, ko 37, ja 23, unknown 10, instrumental 9, zh 4, fr 3 | identical | MATCH |
| English vocal songs | 118 | MATCH |
| ... with `stems/vocals.wav` | 118 (114 in `outputs/`, 4 pilot songs only in `mvp_325/songs/`) | MATCH |
| ... with `lyrics.json` | 118 (same split) | MATCH |
| ... with `beats.json` | 118 (same split) | MATCH |
| English vocal songs with ≥1 section having all of T1, T3, L1 valence and M1, M2, M3 arousal non-null (coordinator check) | 118 (909 such sections, matching `by_language.en.sections_full_labels`) | MATCH |
| ... of which LRCLIB `hasWordSync` true | 41 (116 of 118 have `lrclib.json`) | MATCH |
| 243 artists (`emotion/songs.csv` `artist`) | 243 | MATCH |

Note: the task said "folders under `phase3_pipeline/outputs/`". 4 of the 118 English songs are
pilot songs, and their files are only in `phase3_pipeline/mvp_325/songs/<id>`. The inventory
already states this folder rule.

Task K no-peeking: I read model columns only as present or null. I computed no valence or arousal
value, no H1 statistic and no chorus/verse statistic.

## Check C: git

| Claim | My value | Result |
|---|---|---|
| No audio, weights or lyric text tracked | `git ls-files` has 0 files with audio or weight extensions (wav, mp3, flac, ogg, m4a, opus, pt, pth, ckpt, safetensors, bin, onnx, npz, h5, lrc). Largest tracked file: 1.87 MB (`frontend/data/emotion/*.readings.json`). Files matching lyric/genius/lrclib/whisperx are code or ground-truth CSV names. Under `phase5_voice/` only code, docs, CSV/JSON results and `.gitkeep` are tracked; `gate0_words.csv` holds the registered non-lyric sentences | MATCH |
| Nothing pushed | `git rev-list origin/reorg/phases..voice/mvp --count` = 11 local-only commits. `git branch -r --contains voice/mvp` is empty. `voice/mvp` has no upstream configured. Not fetched | MATCH |
