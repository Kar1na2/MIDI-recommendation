# Phase 3: pipeline and MVP (2026-11-05 → 2026-11-17)

## What and why
Phase 3 turned the onion experiments into one checkpointed backend for the whole library: beat
grid, full-mix transcription, instrument layers and patterns, rhythmic sections, timed lyric
sections, and a joined per-song report. It then tested one question at scale: do lyric section
boundaries line up with rhythmic boundaries more often than chance?

## Dates
Most of this phase was untracked until `75a8327` (2026-11-22). Dates come from file times and the
reports' own timestamps (`meta/REORG_PLAN.md` §3).

| Date | Step | Source |
|---|---|---|
| 2026-11-05 → 11-10 | `pipeline/` modules written | file dates |
| 2026-11-07 → 11-08 | Full-library batch, stopped for the MVP | `batch/BATCH_REPORT.md` |
| 2026-11-09 | 300-song random MVP | `mvp/MVP_REPORT.md` |
| 2026-11-10 | MVP-325 (+25 pilots), `analysis_v2` preregistered (`9630443`), local review app | `mvp_325/`, `frontend/` |
| 2026-11-16 | Repository cleanup (`1890119`) | git |

## What was built
- `pipeline/`: the backend. `python -B -m phase3_pipeline.pipeline --help` lists `run`,
  `diagnose`, `recompute`, `click` and `score-handcheck`. Stages: `tuning`, `beats`, `separation`, `backends/` (MuScriptor, YourMT3),
  `quantize`, `layers`, `patterns`, `routing`, `lyrics` (`lrclib`, `genius`, `whisperx_runner`,
  `line_alignment`), `join`, `onion`. `batch`, `library` and `mvp` are the multi-song runners.
  `runner.py` keys each stage cache on the digest of its source files.
- `tests/` (144 tests), `tools/` (backend checks, MVP inspection, WhisperX probe).
- `frontend/`: the local read-only review app (`server.mjs`) and the static Pages exporter
  (`export_site.mjs` + `verify_export.mjs`); see its README.
- `batch/`, `mvp/`, `mvp_325/`, `analysis_v2/`: run state, samples, reports and the isolated v2
  analysis. `songs.yaml` (untracked) holds per-song inputs; `requirements-whisperx.txt` pins the
  separate WhisperX environment; `REPORT_SCHEMA.md` defines the joined report.

## How it works
Pass 1 per song: tuning → beats → separation → one full-mix MuScriptor Large transcription →
quantize → layers → patterns. Pass 2 (routing) starts only after every song has a Pass 1 outcome
(`batch/BATCH_REPORT.md`). Timed lyric sections come from LRCLIB, Genius or the WhisperX fallback
and are joined with the rhythm timeline. Missing sources and failed stages are recorded rather
than replaced with invented sections; instrumentals need no lyric sections
(`REPRODUCIBILITY.md@91e3427`).

```sh
make run ARGS='--song aespa-attitude'                           # = python -B -m phase3_pipeline.pipeline run
python -B -m phase3_pipeline.pipeline.batch status --set library   # or --set mvp; also start/stop/resume
node phase3_pipeline/frontend/server.mjs                         # Windows Node; http://127.0.0.1:8771/
```

## Results
- Full-library batch: stopped for the MVP at 86 done, 1 failed, 941 remaining of 1,028
  (`batch/BATCH_REPORT.md`, 2026-11-08). The rest of the library was processed later by
  `pipeline/library.py` for Task K; those per-song results are in `outputs/`.
- MVP-300 (seed 20261107; 260 eligible songs): pooled boundary agreement 0.513 against a null
  of 0.471, permutation p 0.000999 (1,000 shuffles), median per-song lift 0.0433: "Lyric and
  rhythmic boundaries align more than chance" (`mvp/MVP_REPORT.md`).
- MVP-325 random 300: 296 ok, 3 ok with warning, 1 failed (timeout); 1,867 of 2,745 lyric
  sections validated (68.0%). The 325 combined cohort is not random (`mvp_325/MVP_REPORT.md`).
- `analysis_v2` registered verdict: the alignment is attributable to accompaniment. Auto grid,
  voice excluded, circular-shift null, ±1 bar: n = 247, pooled p = 9.999e-05, median lift
  +6.37 pp (95% CI +3.39 to +9.68). This is observational support, not causal proof
  (`analysis_v2/REPORT.md`).

## Unfinished
- Pass 2 routing for the rest of the library was on hold and never run. The library runner's
  state folder (`paths.toml` key `library`, root `library/`) doesn't exist until a run creates
  it; the earlier run state was removed with Task K on 2026-12-08.
- `mvp_325/` and `analysis_v2/` are protected and frozen. Their scripts compute the repo root as
  their parent folder, which is now `phase3_pipeline/`, so they don't run in place. Their
  outputs are complete and readable. They import `pipeline` as a top-level name, so the
  Makefile adds `phase3_pipeline/` to `PYTHONPATH`.
