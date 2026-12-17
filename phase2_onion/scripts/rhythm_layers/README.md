# Rhythm + vocal-form review

This feature keeps vocal form separate from instrumental pattern analysis. It does not train a classifier or compare songs with one another.

The analysis modules remain. The local player and its page export (`build_preview.py`, `serve_preview.py`, `validate_preview.py`, `test_player.cjs`, `diagnose_other.py`) were removed on 2026-12-09 with the other frontend experiments. They are in history at `26f8de8`; the untracked `preview/` output is in `MIDI-recommendation-removed-2026-12-08/preview/`. Their generated reports stay in `phase2_onion/data/analysis/` (paths.toml `phase2_analysis`).

## Files

| File | Responsibility |
| --- | --- |
| `common.py` | ID-based inventory, historical source aliases, and generated paths; never opens the active SQLite catalog |
| `fetch_lyrics.py` | Public Genius source lookup and robust section-heading parsing; stores full text only in ignored private data |
| `source_overrides.json` | Supplied URLs, known language, timing review targets, and explicitly attributed listening annotations |
| `align_vocals.py` | Stable-ts word alignment against known text, preserved source-section splits, and independent bounded ASR review |
| `patterns.py` | Binary attack grids, normalized harmonic sequences, recurrent figures, two pattern rings, and instrumental/original clock matching |
| `test_rhythm.py` | Gain/ramp invariance, source-heading timing, drum pitch independence, private-data export, and clock safety checks |

## Dependencies and commands

Run analysis in the repository's WSL `.venv` with its existing librosa, NumPy, SciPy, SoundFile, Numba, PyTorch, and CUDA setup. The optional lyric-alignment additions are `stable-ts==2.19.1`, `beautifulsoup4`, and `rapidfuzz`. The default aligner is Whisper large-v3.

```sh
.venv/bin/python -m phase2_onion.scripts.rhythm_layers.fetch_lyrics --limit 3
.venv/bin/python -m phase2_onion.scripts.rhythm_layers.align_vocals --limit 3
```

Use `--track-id <Spotify ID>` to inspect one recording. Fetch/alignment scripts retain their local indexes; `--force` refreshes a selected record. Missing lyric sources remain pending; it does not invent section names or assign another version's lyrics.

Normal public page failures, source ambiguity, and access restrictions are recorded. No access controls are bypassed. A source title marked instrumental is excluded from vocal-lyric alignment even when a related lyric URL is supplied.

## What the rings mean

- Main record: vocal sections, broad instrumental rhythm/harmony sections, finer motifs/variations.
- Bass/Drums/Other: two pattern rings each. Vocals never enter these features.
- Attacks use spectral-flux onset detection, then binary event positions. Section comparison uses event timing and normalized pitch-class sequences, with a small texture contribution; it does not use RMS or loudness-trend labels.
- Drum recurrence uses attack positions without assigning melodic pitch-class meaning to percussion.
- A beat grid is estimated. Four subdivisions per beat and four beats per Tidal-style cycle are display conventions, not a confirmed meter or a playable note transcription.
- Broad rings retain the strongest four automatic changes; finer rings retain the strongest six plus inherited cuts. Supplied listening anchors are visibly attributed. No extra split is required simply to fill a ring.
- Dedicated instrumental versions can have different intros or edits. A constrained onset/harmony match maps them to the original MP3. Unreliable mappings disable main-disc pattern playback while stem WAV windows retain their own clock.

Vocal timings are model candidates. Preserved source-heading splits are preferred over fallback token/character grouping. Source/ASR text agreement is useful evidence, not proof of word accuracy. Long gaps without aligned source lyrics receive explicit gap windows; ad-libs may still exist. Listen before treating any timing as ground truth.

## Local and public data

`phase2_onion/data/analysis/rhythm_layers/private/` contains lyric text and full word/ASR results, and remains ignored. `common.assert_no_lyrics` rejects transcript/word fields in anything meant for display. `phase2_onion/data/analysis/RHYTHM_VOCAL_PREVIEW_REPORT.md` is the review artifact.

## Inspect a missed Other pattern

The removed `diagnose_other.py` reran the Silo Other cuts without the supplied listening anchors. Its charts and metrics are in `phase2_onion/data/analysis/meaningful_love_other/`, and its findings are in `phase2_onion/data/analysis/MEANINGFUL_LOVE_OTHER_DIAGNOSTIC.md` (both ignored, local).
