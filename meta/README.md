# meta/

Files kept only for reproducibility. Nothing here is phase work.

| File | Why it is kept |
|---|---|
| `REORG_PLAN.md` | The 2026-12-08 reorganisation plan: baseline, phase evidence, and every directory's and doc's destination. |
| `path_map.json` | Old → new paths of that reorganisation. Protected snapshots (e.g. `phase3_pipeline/analysis_v2/v1_snapshot.json`) still name pre-reorg paths; `phase1_recommendation.paths.remap()` translates them through this file. |
| `protected_hashes.json` | Summary of the before/after hash check of the protected outputs: counts, old → new target paths, every changed file with both hashes, and the Task K removal check. |
| `REPO_STATE.md` | The 2026-11-16 repository-state audit (Task G). The round-2 report and review bundles cite it; `paths.toml` key `repo_state`. |
| `hashes/` (git-ignored, local) | Full per-file sha256 manifests of the protected outputs before and after the move. |

## Task K removed (2026-12-08)
At the user's request, Task K (the library replication, the next and incomplete phase) will be
rewritten from scratch, so its first attempt was taken out of the phase folders:
- `git rm` of 30 tracked files: `phase4_emotion/emotion_r2/replication/` (26),
  `REPLICATION_NOTES.md`, `REPLICATION_PROGRESS.md`, `replication_development_snapshot.json`,
  `select_replication.py`. They remain in history (e.g. `91e3427`).
- One same-drive `mv` each, into `MIDI-recommendation-removed-2026-12-08/` (same relative paths):
  the untracked and ignored state in `replication/` (stems, scores, checkpoints; about 14 GB),
  `emotion_r2/replication_sample.json`, and `phase4_emotion/library/` (library run state and
  WhisperX cache; 167 MB).
- Kept: the per-song backend results in `outputs/`, and the runner that made them
  (`phase3_pipeline/pipeline/library.py`, `batch --set library`). `paths.toml` key `library`
  points at root `library/` again.

`protected_hashes.json` records the check: every removed or moved file matched its pre-removal
hash (tracked files via `git show HEAD:`; moved files by size and mtime), and every remaining
protected file is unchanged.

Not on this branch: `stash@{0}` (`ba39547`) holds an uncommitted "2026-11-10 fragmentation
ranking implementation correction" addendum to `phase3_pipeline/analysis_v2/ANALYSIS_PLAN.md`.
The committed plan (unchanged since `9630443`) is the one here.
