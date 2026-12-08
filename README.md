# MIDI recommendation research

**Research use only.** The outputs are model ratings and research statistics, not verified
measures of anyone's emotions, and not a product.

## Goal
Understand a personal library of liked songs from the audio itself. The project started by
finding songs that share chords or melodies. It then described how each song is built (beats,
transcription, instrument layers, rhythmic and lyric sections). Next it asked what those sections
express in words, voice and background audio. It is now restarting a model of emotive prosody
in the singing voice.

## Timeline (from git; details and evidence in `meta/REORG_PLAN.md` §3)
| Dates | Phase | Milestones |
|---|---|---|
| 2026-07-23 → 10-30 | 1 recommendation | `1b13ccf` start; `ff3f03b` chord/note similarity (09-13); `875026a` bepop site (09-14); `78c514b` 1,128 liked songs (10-30) |
| 2026-11-02 → 11-07 | 2 onion | `160143a` arpeggio lab (11-02); layer explorers + audio host (11-03/04); `eb8d891` legacy pipelines (11-05); 25-song onion pilot (11-07) |
| 2026-11-05 → 11-17 | 3 pipeline / MVP | backend `pipeline/`; full-library batch (11-07/08); MVP-300 (11-09); MVP-325 and `9630443` analysis_v2 (11-10) |
| 2026-11-12 → 11-25 | 4 emotion | `234f010` round 1 (11-12); `e812719`/`7484df2` round 2 (11-15/17); `2a635b5` … `91e3427` Task K (11-22 → 11-25) |
| 2026-12-02 → 12-03 | 5 voice | Task V design, undone on 12-08 and restarting |
| 2026-12-08 | reorganisation | this layout, branch `reorg/phases` from `91e3427` |

Phases 2 and 3 overlap: the onion rings came from the phase-3 pipeline's first multi-song run.

## Phases
- **[Phase 1: recommendation](phase1_recommendation/README.md).** Spotify liked-songs import
  and download, Demucs/Basic Pitch/ADTLib/Chordino stages, and cross-song chord and melody
  alignment. Also the bepop similarity site and the shared `paths.py` loader.
- **[Phase 2: onion](phase2_onion/README.md).** Arpeggio, pattern and instrumental-layer
  explorers, transcription experiments, and the three-ring "onion" pilot on 25 songs.
- **[Phase 3: pipeline and MVP](phase3_pipeline/README.md).** The checkpointed backend (beats,
  full-mix transcription, layers, patterns, rhythmic and lyric sections, joined report), the
  300/325-song MVP, the registered lyric/rhythm alignment test, and the local review app.
- **[Phase 4: emotion](phase4_emotion/README.md).** Preregistered emotion rounds 1 and 2 on
  words, voice and background, and Task K, the registered library replication (stopped; to be
  re-registered).
- **[Phase 5: voice](phase5_voice/README.md).** Task V, emotive prosody. Restarting from
  scratch; nothing here yet.

## Architecture (current)
```mermaid
flowchart LR
    S[Spotify liked songs<br/>phase1 archive/fetch_liked_songs] --> A[liked-audio/<br/>local MP3s]
    A --> P[phase3 pipeline<br/>beats · transcription · layers · patterns]
    A --> L[phase3 lyric sections<br/>LRCLIB · Genius · WhisperX]
    P --> J[outputs/&lt;track_id&gt;/<br/>joined report]
    L --> J
    J --> M[MVP-300/325 + analysis_v2]
    J --> E[phase4 emotion<br/>words · voice · background]
    E --> K[Task K library replication]
    E --> V[phase5 voice<br/>Task V, restarting]
    J --> F[phase3 frontend<br/>local app + Pages export]
    E --> F
```

## Layout
| Path | What |
|---|---|
| `phase1_recommendation/` … `phase5_voice/` | Code, scripts and small tracked outputs of each phase |
| `meta/` | Files kept for reproducibility: reorganisation plan, old → new path map, hash check |
| `paths.toml` | The only place data locations are defined |
| `liked-audio/ stems/ outputs/ midi/ …` | Large ignored data, left at root |
| `tools/` | Local toolchain builds (ADTLib venv, Python 3.7 base, Vamp) |
| `docs/audio/` | Published MP3s, pending copyright remediation; don't move or add to them |

Code reads data paths through `phase1_recommendation/paths.py` (Node: `paths.cjs`). Run modules
from the repo root, e.g. `python -B -m phase3_pipeline.pipeline run --song aespa-attitude`.
Working rules for agents and contributors are in [CLAUDE.md](CLAUDE.md).

## Tests
```sh
make test       # 240: pipeline 144, emotion r1 17, emotion r2 + Task K 37, frontend 2 (py) + 40 (node)
make test-extra # 12: emotion display 6, audio-host worker 5, rhythm player 1
make test-all   # both
```
The Makefile uses `/home/usr/venvs/midi/bin/python` and Windows Node
(`/mnt/c/Program Files/nodejs/node.exe`); override `PYTHON=` and `NODE=` elsewhere. Phase 1/2
legacy scripts need the root `.venv` (`uv run`); see their READMEs.
