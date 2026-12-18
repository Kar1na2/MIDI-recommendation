# MIDI recommendation research

**Research use only.** The outputs are model ratings and research statistics, not verified
measures of anyone's emotions, and not a product.

## Goal
Understand a personal library of liked songs from the audio itself:
1. The project started by finding songs that share chords or melodies.
2. It then described how each song is built: beats, transcription, instrument layers, and
   rhythmic and lyric sections.
3. The latest completed phase asked what those sections express in words, voice and background
   audio, on the 325-song MVP.

Task K, which replicates that test on the rest of the library, finished its run on 2026-12-11 (724 of
728 songs); its report is on the local branch `taskk/resume`, not here. The current phase builds a
text-to-speech prototype that stresses a chosen word and shifts emotion, the latter less reliably than
prompted Qwen3-TTS (phase 5, in progress).

## Timeline
From git. Details and evidence are in `meta/REORG_PLAN.md@26f8de8` §3.

| Dates | Phase | Milestones |
|---|---|---|
| 2026-07-23 → 10-30 | 1 recommendation | `1b13ccf` start; `ff3f03b` chord/note similarity (09-13); `875026a` bepop site (09-14); `78c514b` 1,128 liked songs (10-30) |
| 2026-11-02 → 11-07 | 2 onion | `160143a` arpeggio lab (11-02); layer explorers + audio host (11-03/04); `eb8d891` legacy pipelines (11-05); 25-song onion pilot (11-07) |
| 2026-11-05 → 11-17 | 3 pipeline / MVP | backend `pipeline/`; full-library batch (11-07/08); MVP-300 (11-09); MVP-325 and `9630443` analysis_v2 (11-10) |
| 2026-11-12 → 11-22 | 4 emotion on 325 songs | `234f010` round 1 (11-12); `e812719`/`7484df2` round 2 (11-15/17); display data (11-21/22) |
| 2026-11-22 → 12-07 | next: Task K | first attempt `2a635b5` … `91e3427`, stopped with an error 12-07; removed 12-08 for a rewrite |
| 2026-12-02 → 12-03 | 5 voice (Task V) | V0 design, undone 12-08 |
| 2026-12-09 → now | 5 voice (Task V2) | Text-to-speech MVP, in progress |
| 2026-12-08, 12-09 | reorganisation | phase folders, then seven root directories; branch `reorg/phases` from `91e3427` |

Phases 2 and 3 overlap: the onion rings came from the phase-3 pipeline's first multi-song run.

## Phases
- **[Phase 1: recommendation](phase1_recommendation.md).** Spotify liked-songs import and
  download, the Demucs/Basic Pitch/ADTLib/Chordino stages, and cross-song chord and melody
  alignment. Also the shared `paths.py` loader and the reorganisation path map.
- **[Phase 2: onion](phase2_onion.md).** Transcription experiments, the instrumental catalog and
  audio host, and the three-ring "onion" pilot on 25 songs.
- **[Phase 3: pipeline and MVP](phase3_pipeline.md).** The checkpointed backend (beats, full-mix
  transcription, layers, patterns, rhythmic and lyric sections, joined report), the 300/325-song
  MVP, and the registered lyric/rhythm alignment test.
- **[Phase 4: emotion models on 325 songs](phase4_emotion.md).** Preregistered emotion rounds 1
  and 2 on words, voice and background. The latest completed phase.
  - Its "Next" section covers Task K, the library replication. That run has since finished (see above).
- **[Phase 5: voice](phase5_voice.md).** In progress: a text-to-speech MVP with
  pre-registered tests. It stresses a word it is given (17 of 24 test sentences, against 1 for prompted
  Qwen3-TTS) but can't choose the word itself (6 of 36; the plain voice gets 11). The final test failed its
  plan-following gate on pause timing. A rate-only song cue adds nothing over prompted Qwen3; song-derived
  intention is untested. See the [model card](phase5_voice/MODEL_CARD.md).

## Directories
| Directory | What |
|---|---|
| [`audio/`](audio/) | Ignored. Local audio only (originals, separated stems, site previews); nothing tracked |
| [`frontend/`](frontend/) | Source and static export of the live GitHub Pages site (branch `pages` @ `4af4daf`) |
| [`phase1_recommendation/`](phase1_recommendation/) | Phase 1 code, the `paths.py`/`paths.cjs` loader, path map, MIDI data, toolchain |
| [`phase2_onion/`](phase2_onion/) | Phase 2 experiments, instrumental catalog, audio host, onion pilot |
| [`phase3_pipeline/`](phase3_pipeline/) | The pipeline backend, its tests, MVP runs, per-song `outputs/`, Genius cache |
| [`phase4_emotion/`](phase4_emotion/) | Emotion rounds 1 and 2 on the 325-song MVP |
| [`phase5_voice/`](phase5_voice/) | Text-to-speech MVP: code, preregistration, decisions and results |

`paths.toml` is the only place data locations are defined. Code reads them through
`phase1_recommendation/paths.py` (Node: `paths.cjs`). Run modules from the repo root, e.g.
`python -B -m phase3_pipeline.pipeline run --song aespa-attitude`. Working rules for agents and
contributors are in [CLAUDE.md](CLAUDE.md).

## Architecture
```mermaid
flowchart LR
    S[Spotify liked songs<br/>phase1_recommendation/archive] --> A[audio/originals/liked<br/>local MP3s]
    A --> V[phase1 v1 stages<br/>audio/separated/v1-stems → phase1_recommendation/data]
    A --> P[phase3_pipeline/pipeline<br/>beats · transcription · layers · patterns]
    A --> L[phase3 lyric sections<br/>LRCLIB · Genius · WhisperX]
    P --> J[phase3_pipeline/outputs/&lt;track_id&gt;/<br/>joined report]
    L --> J
    J --> M[phase3_pipeline/mvp_325 + analysis_v2]
    J --> E[phase4_emotion<br/>words · voice · background]
    E -.-> K[Task K<br/>library replication, on branch taskk/resume]
    E -.-> VO[phase5_voice<br/>in progress]
    J --> F[frontend/<br/>local app + Pages export]
    E --> F
```

## Tests
```sh
make test       # 225: pipeline 144, emotion r1 17, emotion r2 22, frontend 2 (py) + 40 (node)
make test-extra # 11: emotion display 6, audio-host worker 5
make test-all   # both
```
The Makefile uses `/home/usr/venvs/midi/bin/python` and Windows Node
(`/mnt/c/Program Files/nodejs/node.exe`); override `PYTHON=` and `NODE=` elsewhere. Phase 1/2
legacy scripts need the root `.venv` (`uv run`); see the phase documents.
