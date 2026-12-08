# meta/

Files kept only for reproducibility or legal reasons. Nothing here is phase work.

| File | Why it is kept |
|---|---|
| `REORG_PLAN.md` | The 2026-12-08 reorganisation plan: baseline, phase evidence, every directory's and doc's destination. |
| `path_map.json` | Old -> new paths of that reorganisation. Protected snapshots (e.g. `phase3_pipeline/analysis_v2/v1_snapshot.json`) and Task K's registered hashes still name pre-reorg paths; `phase1_recommendation.paths.remap()` translates them through this file. |
| `hashes/` (git-ignored, local) | Full per-file sha256 manifests of the protected outputs before and after the move. |
