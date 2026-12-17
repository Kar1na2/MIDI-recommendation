# Phase 0(b) data inventory: what Phase 1 can use (325-song MVP cohort)

Task V2, Phase 0, subagent (b), 2026-12-09. Availability only: presence, counts and confidence
quantiles. No emotion values were looked at beyond present/missing, and no H1, chorus/verse or
emotion-vs-delivery statistic was computed (Task K no-peeking). No lyric text or words are written.

Every number below comes from `phase5_voice/inventory/build_inventory.py` (abbreviated **[B]**),
and is stored in `phase5_voice/inventory/summary.json` (**[S]**, key in brackets) or derived from
`phase5_voice/inventory/per_song.csv` (**[P]**). Inputs come from paths.toml through
`phase1_recommendation.paths`.

## Headline

**English vocal songs with word timings + beats + sections + both labels: 41 (threshold 80).**
[B] → [S] `english_vocal_usable`. The Phase 1 rule therefore applies: other languages join for
language-agnostic rhythm features only. With them the count is 57 (en 41, ko 14, fr 1, zh 1)
[S] `all_language_usable_by_language`. The 41 English songs come from 36 artists
[S] `english_vocal_usable_artists`.

English funnel [S] `english_vocal_funnel`:

| Step | Songs |
|---|---|
| English (round-2 song language `en`), vocal | 118 |
| + LRCLIB word-synced lyrics | 41 |
| + LRCLIB was the accepted lyric source | 41 |
| + beat grid | 41 |
| + registered sections | 41 |
| + ≥1 section with all 3 words-valence and all 3 background-arousal models | 41 |
| (+ ≥1 vocal-melody MIDI note, needed for Gate 1) | 31 |

If line-level timings were accepted instead of word-level ones, all 118 English vocal songs would
pass [S] `english_vocal_usable_if_line_timings_allowed`.

## Where each field comes from

The canonical per-song folder is `phase3_pipeline/outputs/<id>` for `cohort=random` and
`phase3_pipeline/mvp_325/songs/<id>` for `cohort=pilot`. This is the same rule
`phase4_emotion/emotion_r2/genius_word_recovery.py` uses.

| Field | Source | Notes |
|---|---|---|
| Cohort / song list | `phase3_pipeline/mvp_325/summary.csv` (325 rows) | Same 325 IDs as `emotion_r2/songs.csv` and `emotion/songs.csv` (asserted in [B]) |
| Language | `phase4_emotion/emotion_r2/songs.csv` `language` | Method `confidence_weighted_primary_section_votes` (`emotion_r2/language.csv` `method`). Also in [P]: `language_mvp325` (`mvp_325/summary.csv`) and `language_round1` (`emotion/songs.csv`) |
| Vocal yes/no | `phase3_pipeline/mvp_325/summary.csv` `ring1_source != instrumental` | Matches `has_registered_sections` in `emotion_r2/songs.csv` (306 True / 19 False) |
| Word timings | `<folder>/lrclib.json` `lyricsfile` (YAML `lines[].words[].start_ms`), only when `hasWordSync` is true | Word **starts only**: no end time, no confidence. See Gaps 1 |
| Line timings | `<folder>/whisperx.json` and `pilot_whisperx.json`, `lines[]` (`start_s`, `end_s`, `confidence`) | Line level only |
| Beat grid | `<folder>/beats.json` `data.beat_times`, `data.downbeat_times`, `data.bars[].beats_per_bar` | Also `data.dbn_grid`, `data.raw_grid`, `data.auto_choice` |
| Sections | `phase4_emotion/emotion_r2/songs/<id>/sections.json` | 3,726 registered sections, `start_s`/`end_s`, `label`, `set` primary/secondary |
| Words valence | same `sections.json`, `raw.T1_valence`, `raw.T3_valence`, `raw.L1_valence` non-null | Channel membership from `emotion_r2/models_amended.json` |
| Background arousal | same, `raw.M1_arousal`, `raw.M2_arousal`, `raw.M3_arousal` non-null | |
| MIDI | `<folder>/transcription.mid` (MuScriptor full mix) | The vocal melody is the instrument named `voice` |
| Artist | `phase4_emotion/emotion/songs.csv` `artist` | Agrees with `report.json` `artist` in every song where both exist: 0 mismatches [S] `artist_mismatch_round1_vs_report` |

## Counts by language (round-2 song language)

[B] → [S] `by_language`. "Full labels" means all 3 words-valence and all 3 background-arousal
models are present. "Timed words" counts LRCLIB word starts, including 3 songs where LRCLIB was
fetched but was not the accepted lyric source.

| Language | Songs | Vocal | Sections | Primary | Full-label sections | Songs with word timings | Timed words | WhisperX timed lines |
|---|---|---|---|---|---|---|---|---|
| en | 118 | 118 | 1,282 | 770 | 909 | 41 | 15,293 | 3,381 |
| uncertain | 121 | 121 | 1,705 | 695 | 0 | 25 | 7,995 | 3,150 |
| ko | 37 | 37 | 432 | 320 | 349 | 14 | 4,160 | 905 |
| ja | 23 | 23 | 250 | 162 | 194 | 0 | 0 | 1,150 |
| zh | 4 | 4 | 43 | 39 | 39 | 1 | 203 | 53 |
| fr | 3 | 3 | 14 | 7 | 10 | 1 | 272 | 36 |
| unknown | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| instrumental | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **325** | **306** | **3,726** | **1,993** | **1,501** | **82** | **27,923** | **8,675** |

The 10 `unknown` songs have `ring1_source = instrumental` in the MVP summary, so they are counted
as not vocal [S] `vocal_by_language`.

## Other totals

| Item | Value | Source |
|---|---|---|
| Songs (random / pilot) | 325 (300 / 25) | [S] `cohort` |
| Sections with all 3 words-valence models | 1,501 of 3,726 | [S] `sections_words_valence_3` |
| Sections with all 3 background-arousal models | 3,686 of 3,726 | [S] `sections_bg_arousal_3` |
| Sections with both (all / primary) | 1,501 / 1,273 | [S] `sections_full_labels`, `primary_sections_full_labels` |
| Songs with beats / downbeats | 325 / 325 | [S] `songs_with_beats`, `songs_with_downbeats` |
| Most common beats per bar (song mode over bars) | 4: 306; 3: 6; 2: 6; 1: 5; 6: 2 | [S] `beats_per_bar_mode` |
| Stored grid (`data.chosen_grid`) | raw: 325 | [S] `stored_grid` |
| Auto-choice grid (`data.auto_choice.chosen_grid`) | dbn: 219, raw: 106 | [S] `auto_choice_grid` |
| Songs with `transcription.mid` | 324 | [S] `songs_with_midi` |
| Songs with ≥1 `voice` MIDI note | 220 | [S] `songs_with_voice_midi_notes` |
| Songs with LRCLIB word sync (accepted as lyric source) | 82 (79) | [S] `songs_with_word_timings`, `songs_with_word_timings_accepted` |
| Songs with WhisperX timed lines | 153 | [S] `songs_with_whisperx_lines` |

## Artists

[B] → [S] `artists`:
- 243 artists for 325 songs.
- Songs per artist: max 12 (aespa), median 1.
- 14 artists have ≥3 songs, and those artists hold 72 songs between them.
- Top artists: aespa 12, IVE 8, i-dle 7, BABYMONSTER 6, LE SSERAFIM 5, KISS OF LIFE 5, NMIXX 5,
  PSY 4, BLACKPINK 4, Connor Price 4.

## Alignment confidence (quantiles only)

| Measure | n | min | p05 | p10 | p25 | p50 | p75 | p90 | max | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| Word confidence | not available | | | | | | | | | none recorded (Gaps 1) |
| WhisperX line confidence (mean of word CTC scores) | 8,675 | 0.000 | 0.000 | 0.141 | 0.389 | 0.532 | 0.662 | 0.771 | 0.975 | [S] `whisperx_line_confidence_quantiles` |
| Lyric-section match confidence (`lyrics.json` `data.sections[].match_confidence`) | 2,435 | 0.000 | 0.182 | 0.348 | 0.542 | 0.753 | 0.960 | 1.000 | 1.000 | [S] `lyric_section_match_confidence_quantiles` |

Quantiles are nearest-rank. Section match confidence is a text-match measure and not an acoustic
probability (`phase3_pipeline/REPORT_SCHEMA.md`). The pipeline flags values below 0.65.

## Gaps for Phase 1

1. **No retained word-level alignment.**
   - `phase3_pipeline/pipeline/whisperx_runner.py` (lines 61–62) averages WhisperX word scores
     into a single line confidence and keeps only lines.
   - `phase4_emotion/emotion_r2/genius_word_recovery.json` records 77 sections that failed with
     `no_retained_whisperx_word_timings`.
   - The only per-word times are LRCLIB community word syncs: 82 songs, 27,923 words, start times
     only, no end times and no confidence.
   - Consequence: a per-word confidence threshold cannot be fixed on existing data. Phase 1 must
     do one of two things, and decide which before looking at outcomes:
     - re-align words itself (forced alignment on `<folder>/stems/vocals.wav`, which is GPU work
       outside this inventory), or
     - accept LRCLIB word starts, use Gate 1 as the quality check, and take word ends from the next
       word or line end.
2. **English vocal usable = 41 < 80.** The rule applies: text features come from those 41 songs,
   and ko 14, fr 1 and zh 1 add rhythm-only songs (57 total).
3. **121 songs have round-2 language `uncertain`**, and none of their sections has words-valence
   labels. 25 of them have word syncs. Their language was not resolved, and resolving it would be
   new work.
4. **Words valence** is complete in only 1,501 of 3,726 sections. Background arousal is complete in
   3,686.
5. **Grid choice.**
   - The stored beat grid is `raw` for all 325 songs, while the pipeline's auto choice prefers
     `dbn` for 219.
   - Top-level `beats_per_bar` is null for most songs (as-detected meter policy). Use per-bar
     `bars[].beats_per_bar`.
   - 19 songs have a modal meter other than 4.
   - Phase 1 must fix the grid rule before computing features (`analysis_v2` used the auto grid).
6. **MIDI for Gate 1.** 220 of 325 songs have vocal-melody (`voice`) notes, and only 31 of the 41
   usable English songs do. Gate 1's 10-song sample must come from those 31. One song (the
   MVP-325 timeout failure) has no MIDI.
7. **Artist structure.** The median is 1 song per artist and only 14 artists have ≥3 songs.
   Within-artist HV1/HV2 tests and GroupKFold by artist will have few multi-song groups. The 41
   usable English songs span 36 artists.
8. **Not checked here:** whether LRCLIB word timings line up with the analysed recordings. They
   were matched by duration and validated at section level only. Gate 1 checks it.

## Read-only check

Before opening any content, a sha256 manifest of the planned read set was written, and new files
were hashed before they were read. The same set was hashed again after the work:
- 7,169 listed paths, 5,617 existing files, 712,189,486 bytes.
- 0 mismatches.

The manifests are in the session scratchpad (`phase0b_hashes_before.json`,
`phase0b_hashes_after.json`). No `.pyc` files were written under `phase3_pipeline/` or
`phase4_emotion/`.
