# CLAUDE.md

Research repo: analyses a personal library of liked songs (beats, transcription, rhythmic and
lyric sections), then model-rated emotion in words, voice and background audio. Research use only.

## Environment
- Python: always `/home/usr/venvs/midi/bin/python`, always with `-B` (or
  `PYTHONDONTWRITEBYTECODE=1`). Protected snapshots include `__pycache__` files, so a stray
  `.pyc` write counts as a protected-hash change.
- Data locations come from `paths.toml` only. Don't hard-code `liked-audio/`, `stems/`,
  `outputs/` or cache paths in code.
- Tests: `make test`, or see README.md "Tests".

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
`emotion/` (round 1), `mvp_325/`, `analysis_v2/`, the completed emotion round-2 325-song outputs
(`emotion_r2/{REPORT.md,digest,scores,songs,validation}`), and the Task K replication state
(`emotion_r2/replication/`, `library/`). Before anything touches them, hash every file. If any
move, hash again afterwards and record old -> new paths. Never edit code inside them, even to
fix paths.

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
- 2026-12-08: the phase reorganisation is in progress on local branch `reorg/phases`, started
  from `91e3427`. The V0 voice work (`backup-2026-12-08/codex/library-replication`, stash@{0})
  was deliberately undone and is being restarted from scratch. Don't restore it.
- Task K stopped with an error at `finish analyze` on 2026-12-07. It will be re-registered and
  rerun after the reorg.
