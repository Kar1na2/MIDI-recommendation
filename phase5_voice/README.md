# Phase 5: voice (Task V)

## What and why
Phase 4 left voice emotion PROVISIONAL: the models agree, but the pYIN gate misses many lyric
sections, and the agreement may come from shared acoustic shortcuts
(`../phase4_emotion/emotion_r2/REPORT.md`). Task V is meant to model emotive prosody in the
singing voice directly.

## Dates and status
- 2026-12-02 → 2026-12-03: a first version (V0) registered a design and built a CPU feature
  scaffold, in commits `388e019` … `b4d0a40`.
- 2026-12-08: V0 was deliberately undone and is restarting from scratch. Its commits exist only
  at tag `backup-2026-12-08/codex/library-replication`, for context. They are not part of this
  branch and must not be restored here; nor should `stash@{0}`.

## What is here
Nothing yet besides this README. `voice/features.py`, listed as an active tool in the
reorganisation brief, does not exist on this branch because it was V0 code.

## Unfinished
Everything: design, preregistration, features and model. New code takes data locations from
`/paths.toml` (see `../CLAUDE.md`).
