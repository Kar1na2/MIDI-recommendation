# CLAUDE.md

Research repo: analyses a personal library of liked songs (beats, transcription, rhythmic and
lyric sections), then model-rated emotion in words, voice and background audio. Research use only.

## Environment
- Python: always `/home/usr/venvs/midi/bin/python`, always with `-B` (or
  `PYTHONDONTWRITEBYTECODE=1`). Protected snapshots include `__pycache__` files, so a stray
  `.pyc` write counts as a protected-hash change.
- Data locations come from `paths.toml` only (loader: `phase1_recommendation/paths.py`, Node:
  `paths.cjs`). Don't hard-code `liked-audio/`, `stems/`, `outputs/` or cache paths in code.
- Run modules from the repo root: `python -B -m phase3_pipeline.pipeline ...`. Frozen code that
  does `import pipeline` needs `PYTHONPATH=phase3_pipeline` (the Makefile sets it).
- Tests: `make test` (240 tests), `make test-all` (+12), or see README.md "Tests".

## Git rules
- Commit locally only. Never push, open a PR, rewrite history, or touch the `pages` branch,
  the `pages-deploy`/`onion-site` worktrees or anything remote.
- Removing tracked files: `git rm`. Removing untracked files: move them, keeping their paths, to
  `/mnt/d/code files/personal/MIDI-recommendation-removed-<date>/` (the user deletes it).
- Never add, move or copy audio, stems, lyric text or model weights into a tracked location.
  `docs/audio/` is tracked audio: leave it exactly where it is. It is pending copyright
  remediation in a separate task.
- Large ignored data (liked-audio, stems, outputs, model caches): never copy. Leave it in place or
  move it with a single same-drive `mv`.

## Protected outputs (content byte-for-byte)
`phase4_emotion/emotion/` (round 1, code included), `phase3_pipeline/mvp_325/`,
`phase3_pipeline/analysis_v2/`, the completed round-2 325-song outputs
(`phase4_emotion/emotion_r2/{REPORT.md,digest,scores,songs,validation}`), and the Task K
state: the non-code files in `phase4_emotion/emotion_r2/replication/` plus
`phase4_emotion/library/`. Integrity snapshots also cover `phase3_pipeline/mvp/`,
`phase2_onion/pilot/`, `phase3_pipeline/batch/BATCH_REPORT.md` and
`phase2_onion/reference_songs/*_RESULTS.md`: don't edit those either. Before anything touches
them, hash every file; if any move, hash again and record old -> new paths
(`meta/path_map.json`, `meta/protected_hashes.json`). Never edit code in `emotion/`,
`mvp_325/` or `analysis_v2/`, even to fix paths. Round-2 and Task K `.py`/`.ps1` tooling is
code, not output: it may change, but a change to a registered source means Task K must be
re-registered.

## Research rules
- Task K no-peeking: no H1 and no chorus/verse statistics on replication (library) songs
  anywhere except inside the registered Task K workflow.
- No silent fallbacks, no invented data, and never lower a threshold to make songs pass. If an
  input is missing, stop and report it.
- Every number in a doc must trace to a source file (path, or path@commit if the file is gone).

## Checkpoint protocol (multi-phase tasks)
After every phase, print this block and send a push notification with its first line:
```
### CHECKPOINT <phase> - <done|partial|blocked> - <time>
Did / Numbers / Files changed / Needs me / Next (+ minutes)
```
Then continue, unless a stop condition hits.

## Stop conditions (stop, notify the user, wait)
- A test that passed before fails, and 3 fix attempts don't solve it.
- A protected hash changes.
- The phase of more than 10% of files is genuinely ambiguous.
- Anything needs a login (Spotify, Genius, GitHub, Cloudflare, ...).

## Current state
- 2026-12-08: the phase reorganisation is done on local branch `reorg/phases` (from `91e3427`,
  not merged). Old -> new paths: `meta/path_map.json`. Protected outputs and state are
  byte-identical (`meta/protected_hashes.json`). `make test` = 240, the same as baseline.
- V0 voice work (`backup-2026-12-08/codex/library-replication`, stash@{0}) was deliberately
  undone; Task V restarts from scratch in `phase5_voice/`. Don't restore it.
- Task K stopped with an error at `finish analyze` on 2026-12-07. Before it reruns, it must be
  re-registered: 9 locked sources differ (`meta/README.md`), and 1 of them, the
  `analysis_v2/ANALYSIS_PLAN.md` addendum, exists only in stash@{0}.
