# meta/

Files kept only for reproducibility. Nothing here is phase work.

| File | Why it is kept |
|---|---|
| `REORG_PLAN.md` | The 2026-12-08 reorganisation plan: baseline, phase evidence, and every directory's and doc's destination. |
| `path_map.json` | Old → new paths of that reorganisation. Protected snapshots (e.g. `phase3_pipeline/analysis_v2/v1_snapshot.json`) and Task K's registered hashes still name pre-reorg paths; `phase1_recommendation.paths.remap()` translates them through this file. |
| `protected_hashes.json` | Summary of the before/after hash check of the protected outputs: counts, old → new target paths, and every changed file with both hashes. |
| `REPO_STATE.md` | The 2026-11-16 repository-state audit (Task G). The round-2 report and review bundles cite it; `paths.toml` key `repo_state`. |
| `hashes/` (git-ignored, local) | Full per-file sha256 manifests of the protected outputs before and after the move. |

## Task K re-registration (needed before Task K reruns)
`phase4_emotion/emotion_r2/replication/registered_source_hashes.json` locks 30 sources. Against
the files as they are now, 9 differ:

- **Changed by the reorganisation** (imports and `paths.toml` lookups only):
  `emotion_r2/{audio_scores_r2,score_text_model,language_weighted,explanation_repair,`
  `recover_lyrics,label_cached,registration}.py` and `emotion_r2/display/export_readings.py`.
  `registration.py` now finds the plan amendment with `git log --follow --diff-filter=M`. It
  still resolves to `7484df2`, as before the move.
- **Already different before the reorganisation:** `analysis_v2/ANALYSIS_PLAN.md`. The lock
  records `b40768dd…`, the version with an uncommitted "2026-11-10 fragmentation ranking
  implementation correction" addendum. That version now exists only in `stash@{0}` (`ba39547`).
  The committed file (`ea6c0025…`, unchanged since `9630443`) is byte-identical to the
  pre-move hash.

Task K's own code (`emotion_r2/replication/*.py`, `launch.ps1`) is not in the lock, but it was
edited for the new paths. The changed files are listed in `protected_hashes.json`. Registered
names stay pre-reorg; `controls.py` reads them through `remap()`.
