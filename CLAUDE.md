# CLAUDE.md

Research repo: analyses a personal library of liked songs (beats, transcription, rhythmic and
lyric sections), then model-rated emotion in words, voice and background audio. Research use only.

## Environment
- Python: always `/home/usr/venvs/midi/bin/python`, always with `-B` (or
  `PYTHONDONTWRITEBYTECODE=1`). Protected snapshots include `__pycache__` files, so a stray
  `.pyc` write counts as a protected-hash change.
- Data locations come from `paths.toml` only (loader: `phase1_recommendation/paths.py`, Node:
  `phase1_recommendation/paths.cjs`). Don't hard-code `audio/…`, `phase3_pipeline/outputs/`,
  phase `data/` folders or cache paths in code.
- Paths recorded before a reorganisation: resolve them with `remap()` / `current_path()`
  (Node: `remap()` / `currentPath()`); never rewrite a protected snapshot. This covers the
  `outputs/…` and `/mnt/d/…/liked-audio/…` names in snapshots, manifests and `tuning.json`.
- Run modules from the repo root: `python -B -m phase3_pipeline.pipeline ...`. Frozen code that
  does `import pipeline` needs `PYTHONPATH=phase3_pipeline` (the Makefile sets it).
- Tests: `make test` (225 tests), `make test-all` (+11), or see README.md "Tests".

## Layout (since 2026-12-09)
- Seven root directories: `audio/ frontend/ phase1_recommendation/ … phase5_voice/`.
- Root files: README.md, CLAUDE.md, `phase1_recommendation.md` … `phase5_voice.md`, Makefile,
  pyproject.toml, uv.lock, paths.toml, .gitignore, .python-version.
- Hidden local files stay at root (all ignored): `.venv/`, `.env`, `.cache`,
  `.spotify-cache-liked`.
- `audio/` holds only audio and is entirely ignored. `frontend/` holds only the live Pages
  site's source and export.
- Each phase folder keeps its code, tests, small tracked results, and its own ignored `data/`
  and `logs/`.

## Git rules
- Commit locally only. Never push, open a PR, rewrite history, or touch anything remote.
- Don't touch the `pages` branch or the `frontend/scratch/pages-deploy` worktree.
- Both worktrees were registered with Windows paths: `pages-deploy`, and `onion-site` (moved to
  the removed folder 2026-12-09). Don't run `git worktree prune`/`move` from WSL.
- Removing tracked files: `git rm`. Removing untracked files: move them, keeping their paths, to
  `/mnt/d/code files/personal/MIDI-recommendation-removed-<date>/` (the user deletes it).
- Never add, move or copy audio, stems, lyric text or model weights into a tracked location.
  - No audio is tracked.
  - The 75 MP3s that `docs/audio/` tracked until 2026-12-09 are untracked in
    `audio/site-previews/`. They are still in history: copyright remediation is a separate task.
- Large ignored data (audio, stems, outputs, model caches): never copy. Leave it in place or move
  it with a single same-drive `mv`.

## Protected outputs (content byte-for-byte)
- Protected:
  - `phase4_emotion/emotion/` (round 1, code included)
  - `phase3_pipeline/mvp_325/` and `phase3_pipeline/analysis_v2/`
  - the completed round-2 325-song outputs
    (`phase4_emotion/emotion_r2/{REPORT.md,digest,scores,songs,validation}`)
- Integrity snapshots also cover the following; don't edit those either:
  - `phase3_pipeline/mvp/`, `phase2_onion/pilot/`
  - `phase3_pipeline/batch/BATCH_REPORT.md`, `phase2_onion/reference_songs/*_RESULTS.md`
  - the `phase3_pipeline/outputs/` files named in `analysis_v2/v1_snapshot.json`
- Before anything touches them, hash every file. If any move, hash again and record old -> new
  paths:
  - `phase1_recommendation/reorg/path_map.json`
  - manifests in the ignored `phase1_recommendation/reorg/hashes/`
  - a summary here
- Never edit code in `emotion/`, `mvp_325/` or `analysis_v2/`, even to fix paths. Round-2 `.py`
  tooling is code, not output.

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

## Reorganisation 2026-12-09 (second pass, seven root directories)
Old (2026-12-08) -> new. The full list with reasons is `phase1_recommendation/reorg/path_map.json`
-> `second_pass`. Every move was a single same-drive `mv`.

| Old | New |
|---|---|
| `liked-audio/` (MP3s) | `audio/originals/liked/` |
| `liked-audio/{download_manifest.json,_download_failures.tsv,download.log}` | `phase1_recommendation/data/downloads/` |
| `audio/` (68-song corpus) | `audio/originals/corpus-68/` |
| `k-indie/` | `audio/originals/k-indie/` |
| `stems/` | `audio/separated/v1-stems/` (its `_failures.log` -> `phase1_recommendation/logs/separate_stems_failures.log`) |
| `instrumentals/audio/`, `instrumentals/stems/` (+ `.partial/separation/`) | `audio/originals/instrumentals/`, `audio/separated/instrumentals/` |
| `instrumentals/` (catalog, overrides) | `phase2_onion/data/instrumentals/` |
| `docs/audio/` (75 tracked MP3s) | `audio/site-previews/` (untracked by `git rm --cached`) |
| `run-logs/` | `phase1_recommendation/logs/` |
| `midi/ merged/ chords/ corrected/` | `phase1_recommendation/data/{midi,merged,chords,corrected}/` |
| `output/` | `phase1_recommendation/data/output/` |
| `output/{amt,midi_pipeline}/`, `output/amt-*.log` | `phase2_onion/data/{amt,midi_pipeline}/`, `phase2_onion/logs/` |
| `output/analysis/` phase-2 items (rhythm_layers, instrumentals, Other diagnostic, 4 reports/figures) | `phase2_onion/data/analysis/` |
| `tools/` | `phase1_recommendation/tools/` (venv paths and symlink re-pointed; ADTLib import verified) |
| `outputs/` | `phase3_pipeline/outputs/` |
| `data/` (Genius caches) | `phase3_pipeline/genius_cache/` |
| `library/` (paths key; folder absent) | `phase3_pipeline/library/` |
| `phase3_pipeline/frontend/` | `frontend/` |
| `phase1_recommendation/bepop_site/data/instrumentals/` | `phase2_onion/data/instrumental_layers/` |
| `meta/path_map.json`, `meta/hashes/` | `phase1_recommendation/reorg/` |
| `meta/REPO_STATE.md` | `phase4_emotion/REPO_STATE.md` |
| `meta/{README.md,REORG_PLAN.md,protected_hashes.json}` | folded into `phase1_recommendation.md`; `git rm` (cite `…@26f8de8`) |
| `phaseN_*/README.md` | `phaseN_*.md` at the root |

Deleted, other frontend efforts:
- `git rm`, 34 files: `phase1_recommendation/bepop_site/` (15), `phase1_recommendation/scripts/webexport/`
  (11), 5 rhythm-layer preview files, 3 folded `meta/` files.
- Moved to `MIDI-recommendation-removed-2026-12-08/`: 57 items, 22,339 files, 2,133,371,250 bytes.
  These include `onion-site/`, `preview/`, the old site exports and `frontend/scratch/` leftovers.

Protected hash check. Manifests: `phase1_recommendation/reorg/hashes/second_pass_{before,after}.json`.
The scope is the protected set above, with all of `phase4_emotion/emotion_r2/`.
- Before: 36,054 files, 97,763,998,904 bytes, 0 missing (manifest sha256 `9f4c4789…`).
- After: 36,054 files, 97,763,998,936 bytes, 0 missing (manifest sha256 `0eca564d…`).
- 36,052 are byte-identical under their new paths. The `outputs/` files are now under
  `phase3_pipeline/outputs/`.
- The 2 that changed are round-2 `.py` tooling edited on purpose (code, not output):
  `emotion_r2/audit_round1_reuse.py` and `emotion_r2/build_review_bundle.py`.

## Current state
- 2026-12-09: the second reorganisation pass is done on local branch `reorg/phases`, which is not
  merged. Root = the seven directories above.
  - `make test` = 225.
  - `make test-extra` = 11 (12 minus the removed rhythm-player check).
  - The frontend export (`node frontend/export_site.mjs` -> `frontend/site-export/`) reproduces
    the `pages` `docs/` tree apart from audio. The `pages` files it doesn't produce are the
    retired bepop assets.
- 2026-12-08: the first pass moved code into the phase folders (from `91e3427`). Its record is
  summarised in `phase1_recommendation.md`, "Reorganisations".
- Phases end at the last completed one, phase 4 (emotion models on the 325-song MVP).
- Task K (the library replication) is the next, incomplete phase and will be rewritten from
  scratch.
  - Its code, docs, supervisor and run state were removed on 2026-12-08: tracked files with
    `git rm`, state moved to `MIDI-recommendation-removed-2026-12-08/`.
  - Its per-song backend results stay in `phase3_pipeline/outputs/`. The library runner
    (`phase3_pipeline/pipeline/library.py`) stays; its state folder doesn't exist.
- Phase 5 (voice) is planned (`phase5_voice.md`); `phase5_voice/` holds only `.gitkeep`.
  - V0 voice work (`backup-2026-12-08/codex/library-replication`, stash@{0}) was deliberately
    undone. Don't restore it.
- `stash@{0}` also holds an uncommitted 2026-11-10 addendum to
  `phase3_pipeline/analysis_v2/ANALYSIS_PLAN.md`; it is not on this branch.
