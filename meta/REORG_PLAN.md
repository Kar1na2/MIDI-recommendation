# REORG_PLAN.md: phase reorganisation (2026-12-08)

> **Change after execution (2026-12-08, the user's decision):** the folders end at the last
> completed phase, phase 4 (emotion models on the 325-song MVP). Task K, the next and
> incomplete phase, will be rewritten from scratch, so its code, docs and run state were removed
> (`meta/README.md`, "Task K removed"), and the `phase5_voice/` placeholder was dropped. Where
> this plan still mentions Task K inside `phase4_emotion/`, `library/` there, or `phase5_voice/`,
> it describes the state before that change.

Branch `reorg/phases`, started from `91e3427` (the user's choice, 2026-12-08). The V0 voice work
undone that morning, at tag `backup-2026-12-08/codex/library-replication` (`f8c3344`) and in
stash@{0}, is used only as context and is not restored.

## 1. Decisions already made with the user
- **Base commit:** current HEAD `91e3427`. No V0 code or markdown enters the branch.
- **Task K:** "move all, re-register later". Task K is stopped (`progress.json` phase
  `stopped_error` at `finish analyze`, 2026-12-07T20:31Z) and will be rerun after the reorg. Its
  integrity checks get an old->new path map (`meta/path_map.json`). Registered source files whose
  bytes change are listed in section 7 so the user can re-register them.
- **Protected outputs:** `emotion/`, `mvp_325/`, `analysis_v2/`, `emotion_r2/{REPORT.md,digest,
  scores,songs,validation}` and the Task K state (`emotion_r2/replication/`, `library/`) move only as
  whole-directory renames on the same drive. No byte inside them changes, including their code. All
  of `emotion_r2/` and the v1-snapshot inputs `mvp/`, `pilot/`, `BATCH_REPORT.md`,
  `docs/{ATTITUDE,MEANINGFUL_LOVE}_RESULTS.md` were hashed too.
  *Correction during execution (2026-12-08):* the sentence above contradicted section 7.5, which edits
  Task K's code (`audit.py`, `controls.py`, `supervisor.py`, ...) so the supervisor and resume work
  after the move, as the brief requires. As executed, the protected Task K *state* is the non-code
  files in `emotion_r2/replication/` plus `library/`; those, `emotion/` (code included), `mvp_325/`,
  `analysis_v2/` and the round-2 outputs are byte-identical. The `.py`/`.ps1` files that changed are
  listed in `meta/protected_hashes.json` for the user to confirm.
- **Media rule:** no audio, stem, lyric text or model weight becomes tracked or visible to git.
  Ignored media that already sit inside a moved directory (e.g. `emotion/stems`,
  `emotion_r2/replication/stems`, model caches) move with it in a single `mv` and stay ignored; this
  is verified after every move. Standalone media/data dirs stay at root. `docs/audio/` (75 tracked MP3s)
  stays exactly where it is, pending remediation.

## 2. Baseline (before any move)
| Suite | Command | Result |
|---|---|---|
| backend | `unittest discover -s tests` | 144 OK |
| emotion r1 | `unittest discover -s emotion -p 'test_*.py'` | 17 OK |
| emotion r2 + Task K | `unittest discover -s emotion_r2 -p 'test_*.py'` | 37 OK |
| frontend (py) | `unittest discover -s frontend -p 'test_*.py'` | 2 OK |
| frontend (node) | `node --test frontend/test*.mjs` (4 files) | 40 pass |
| display | `unittest discover -s emotion_r2/display` (not in `make test`) | 6 OK |
| audio host | `node --test instrumental-audio-host/worker.test.mjs` | 5 pass |
| rhythm player | `node --test scripts/rhythm_layers/test_player.cjs` | 1 pass |
| legacy scripts | `unittest discover -s scripts -t .` | 4 import errors (missing `mir_eval`, `yt_dlp`, `stable_whisper`; midi_pipeline needs a clean interpreter) |
| legacy midi_pipeline | `unittest scripts.midi_pipeline.test_pipeline` | 40 run, 39 OK, 1 error (no `transformers` metadata) |
| legacy workbook | `unittest scripts.midi_pipeline.test_review_workbook` | import error (no `openpyxl`) |

`make test` total: 240 passing (144+17+37+2+40). Protected hash baseline: 43,703 files, 46,806,875,012
bytes, sha256 per file (local manifest `meta/hashes/protected_before.json`). Baseline tests changed no
protected file. CLI baselines: `archive/fetch_liked_songs.py` (no credentials) prints
`Authentication failed: No client_id...` and exits 1. `python -m emotion_r2.replication.supervisor
status` prints the `stopped_error` state. `python -m pipeline.batch status --set library` reports
`complete`, 724 done / 4 failed / 0 remaining.

## 3. Phases derived from git history and docs
| Phase | Dates | Evidence | Correction to the brief |
|---|---|---|---|
| 1 recommendation | 2026-07-23 -> 2026-10-30 | `1b13ccf` initial; `afc9384` Spotify/download/Basic Pitch prototype (09-05); `77b4e49` Demucs/Basic Pitch/ADTLib stages + `lib/` (09-13); `ff3f03b` chord/note similarity (09-13); `875026a` bepop web UI (09-14) -> `59d33b6` (09-16); `78c514b` 1,128 liked songs + corpus report (10-30) | **bepop site moves here.** It was built on 2026-09-14 (`875026a`) as the similarity UI. Phase 2 later added pages to it. |
| 2 onion | 2026-11-02 -> 2026-11-07 | `160143a`..`c198bfb` arpeggio lab (11-02); `9009892` song-pattern explorer, `acf076c`/`fba7f64`/`dccd461` instrumental layer explorer + audio host (11-03/04); rhythm-layer preview, AMT and MIDI-first experiments preserved by `eb8d891` (tag `legacy-pipelines`, 11-05); ATTITUDE/Silo reference runs (11-06/07); 25-song onion pilot with three rings (`ONION_PILOT_REPORT.md`, 11-07); `3be5495` onion homepage (branch `onion-home`, 11-07) | The "rhythm rings / onion layers" were produced by `pipeline/onion.py`, so phases 2 and 3 **overlap**: the onion pilot was the first 25-song run of the new pipeline. |
| 3 pipeline / MVP | 2026-11-05 -> 2026-11-17 | `pipeline/` files dated 11-05..11-10; full-library batch (`BATCH_REPORT.md`, 11-07/08); MVP-300 (`mvp/`, 11-09); MVP-325 (`mvp_325/`, 11-10); `9630443` registered alignment test `analysis_v2` (11-10); `dc638a1` consolidated homepage on `pages` (11-10); local review app `frontend/` (11-10); `1890119` cleanup (11-16) | `pipeline/` lives here (it is the user's "beats, transcription, rhythmic + lyric sections"). Phase 2 tools import it from here. |
| 4 emotion | 2026-11-12 -> 2026-11-25 | `1a086f4`/`b5cdbc8`/`234f010` round 1 preregistration (11-12); `e812719` round 2 (11-15), `7484df2` amendment (11-17); `aff6893`..`75a8327` emotion lanes in frontend (11-21/22); `2a635b5`..`91e3427` Task K (11-22..25); Dec 7 resume `f8c3344` undone | `library/` (Task K backend pass) belongs here, not in phase 3. |
| 5 voice | 2026-12-02 -> 2026-12-03 | `388e019`..`b4d0a40` at the backup tag | Undone on 2026-12-08 and restarting from scratch. The phase dir holds a README only. |

Genuinely ambiguous: `pipeline/` (46 tracked files, 2.5% of 1,804), which was created during the
onion phase dates and is assigned to phase 3 per the brief. Below the 10% stop threshold.

## 4. Target layout
```
README.md CLAUDE.md paths.toml Makefile pyproject.toml uv.lock .gitignore .python-version
phase1_recommendation/  archive/ lib/ scripts/ ground_truth/ ground_truth_anchor/ bepop_site/ history/ reports/ ROADMAP.md paths.py
phase2_onion/           scripts/{amt,midi_pipeline,rhythm_layers,instrumentals} instrumental_audio_host/ tools/ pilot/ annotations/ reference_songs/ legacy_audit/ history/ ONION_PILOT_REPORT.md
phase3_pipeline/        pipeline/ tests/ tools/ frontend/ batch/ mvp/ mvp_325/ analysis_v2/ songs.yaml requirements-whisperx.txt REPORT_SCHEMA.md
phase4_emotion/         emotion/ emotion_r2/ library/
phase5_voice/           README.md
meta/                   README.md path_map.json protected_hashes.json REPO_STATE.md (hashes/ local, ignored)
stays at root (ignored data, located via paths.toml): liked-audio/ audio/ k-indie/ stems/ midi/ merged/ chords/ corrected/
  output/ outputs/ run-logs/ preview/ instrumentals/ data/; tools/ (local toolchain builds: ADTLib venv,
  Python 3.7 base, Vamp build + plugins); docs/audio/ (pending remediation);
  worktrees onion-site/ and frontend/scratch/ (pages-deploy)
```
Each phase dir has a README.md and an `__init__.py`. Imports become explicit, e.g.
`phase3_pipeline.pipeline`, `phase4_emotion.emotion_r2.replication`. `phase1_recommendation/paths.py`
is the one loader for `paths.toml`. It lives in phase 1 because every later phase may import from
there. Protected code (`emotion/`, `mvp_325/`, `analysis_v2/`) cannot be edited. Where it is still
imported (the emotion round-1 tests and `analysis_v2.language`), the Makefile adds
`phase3_pipeline/` to `PYTHONPATH` so its frozen `import pipeline` keeps working.

## 5. Every top-level and depth-2 directory
Deeper content travels with its parent. Data dirs that stay at root are listed only at top level.

| Path | Files (tracked/untracked/ignored) | Size | Last commit | Destination | Reason |
|---|---|---|---|---|---|
| `.cache` | 1 (0/0/1) | 0.0 MB | - | stays | local Spotify token cache, ignored |
| `.claude/` | 2 (1/0/1) | 0.0 MB | 2026-09-05 | stays | Claude Code project settings (tool config) |
| `.codex-attachments/` | 5 (0/0/5) | 0.0 MB | - | stays | prompt attachments, ignored |
| `.env` | 1 (0/0/1) | 0.0 MB | - | stays | local credentials, ignored |
| `.gitignore` | 1 (1/0/0) | 0.0 MB | 2026-11-16 | stays | root config |
| `.python-version` | 1 (1/0/0) | 0.0 MB | 2026-09-05 | stays | root config |
| `.spotify-cache-liked` | 1 (0/0/1) | 0.0 MB | - | stays | local Spotify token cache, ignored; importer default --cache-path |
| `Makefile` | 1 (1/0/0) | 0.0 MB | 2026-11-21 | stays | root config |
| `analysis_v2/` | 3988 (1/3974/13) | 3.2 GB | 2026-11-10 | phase3_pipeline/analysis_v2/ | registered alignment test (9630443, 2026-11-10) - PROTECTED |
| `analysis_v2/__pycache__/` | 9 (0/0/9) | 0.1 MB | - | phase3_pipeline/analysis_v2/__pycache__/ | travels with parent |
| `analysis_v2/diagnostic_first_pass/` | 3 (0/3/0) | 0.0 MB | - | phase3_pipeline/analysis_v2/diagnostic_first_pass/ | travels with parent |
| `analysis_v2/model_cache/` | 1 (0/0/1) | 145.3 MB | - | phase3_pipeline/analysis_v2/model_cache/ | travels with parent |
| `analysis_v2/scratch/` | 3 (0/0/3) | 0.1 MB | - | phase3_pipeline/analysis_v2/scratch/ | travels with parent |
| `analysis_v2/songs/` | 3911 (0/3911/0) | 3.0 GB | - | phase3_pipeline/analysis_v2/songs/ | travels with parent |
| `annotations/` | 1 (0/1/0) | 0.0 MB | - | phase2_onion/annotations/ | hand listening notes moved out of rhythm_layers (2026-11-04) |
| `archive/` | 19 (9/0/10) | 0.5 MB | 2026-11-05 | phase1_recommendation/archive/ | Spotify liked/playlist import, YouTube download, v0 Basic Pitch prototype (2026-07-23..10-30) |
| `archive/__pycache__/` | 9 (0/0/9) | 0.1 MB | - | phase1_recommendation/archive/__pycache__/ | travels with parent |
| `audio/` | 68 (0/0/68) | 269.9 MB | - | stays | original 68-song audio (ignored); paths.toml audio |
| `batch/` | 16 (0/15/1) | 2.0 MB | - | phase3_pipeline/batch/ | full-library batch state (2026-11-07/08) |
| `batch/resume_test/` | 5 (0/5/0) | 0.5 MB | - | phase3_pipeline/batch/resume_test/ | travels with parent |
| `chords/` | 2256 (0/0/2256) | 170.8 MB | - | stays | v1 Chordino output (ignored); paths.toml chords |
| `corrected/` | 4502 (0/0/4502) | 79.4 MB | - | stays | v1 corrected MIDI (ignored); paths.toml corrected |
| `data/` | 4642 (0/3030/1612) | 341.6 MB | - | stays | Genius API/HTML caches and queue (cache); paths.toml genius_cache |
| `docs/` | 3665 (102/1630/1933) | 419.5 MB | 2026-11-16 | phase1_recommendation/bepop_site/ | bepop static site: similarity UI (875026a, 2026-09-14) + phase-2 experiment/layer pages; docs/data travels with it |
| `docs/app-data/` | 1617 (0/1617/0) | 137.3 MB | - | **delete** (to removed folder) | generated export data duplicated on branch pages; not read by any code |
| `docs/audio/` | 75 (75/0/0) | 234.3 MB | 2026-09-14 | stays | tracked published audio: PENDING COPYRIGHT REMEDIATION, left exactly in place |
| `docs/css/` | 4 (4/0/0) | 0.0 MB | 2026-11-04 | phase1_recommendation/bepop_site/css/ | travels with parent |
| `docs/data/` | 1933 (0/0/1933) | 46.5 MB | - | phase1_recommendation/bepop_site/data/ | travels with parent |
| `docs/history/` | 9 (9/0/0) | 0.2 MB | 2026-11-16 | phase2_onion/history/ | AMT / MIDI-first experiment write-ups (2026-11-05) |
| `docs/js/` | 5 (5/0/0) | 0.1 MB | 2026-11-04 | phase1_recommendation/bepop_site/js/ | travels with parent |
| `emotion/` | 10156 (40/1401/8715) | 10.4 GB | 2026-11-22 | phase4_emotion/emotion/ | emotion round 1 (1a086f4, 2026-11-12) - PROTECTED |
| `emotion/__pycache__/` | 3 (0/0/3) | 0.1 MB | - | phase4_emotion/emotion/__pycache__/ | travels with parent |
| `emotion/digest/` | 368 (0/368/0) | 38.8 MB | - | phase4_emotion/emotion/digest/ | travels with parent |
| `emotion/explanations/` | 2 (0/2/0) | 3.0 MB | - | phase4_emotion/emotion/explanations/ | travels with parent |
| `emotion/model_cache/` | 115 (0/0/115) | 3.1 GB | - | phase4_emotion/emotion/model_cache/ | travels with parent |
| `emotion/private/` | 325 (0/0/325) | 1.4 MB | - | phase4_emotion/emotion/private/ | travels with parent |
| `emotion/scratch/` | 1345 (0/0/1345) | 143.4 MB | - | phase4_emotion/emotion/scratch/ | travels with parent |
| `emotion/songs/` | 975 (0/650/325) | 70.6 MB | - | phase4_emotion/emotion/songs/ | travels with parent |
| `emotion/stems/` | 650 (0/0/650) | 6.1 GB | - | phase4_emotion/emotion/stems/ | travels with parent |
| `emotion/validation/` | 355 (0/355/0) | 2.8 MB | - | phase4_emotion/emotion/validation/ | travels with parent |
| `emotion/vendor/` | 5952 (0/0/5952) | 907.2 MB | - | phase4_emotion/emotion/vendor/ | travels with parent |
| `emotion_r2/` | 28148 (758/6636/20754) | 27.4 GB | 2026-11-25 | phase4_emotion/emotion_r2/ | emotion round 2 + Task K replication + display (e812719..91e3427) |
| `emotion_r2/__pycache__/` | 12 (0/0/12) | 0.2 MB | - | phase4_emotion/emotion_r2/__pycache__/ | travels with parent |
| `emotion_r2/digest/` | 409 (0/409/0) | 23.3 MB | - | phase4_emotion/emotion_r2/digest/ | travels with parent |
| `emotion_r2/display/` | 4741 (669/2581/1491) | 30.0 MB | 2026-11-22 | phase4_emotion/emotion_r2/display/ | travels with parent |
| `emotion_r2/labels/` | 325 (0/325/0) | 1.2 MB | - | phase4_emotion/emotion_r2/labels/ | travels with parent |
| `emotion_r2/model_cache/` | 139 (0/0/139) | 12.5 GB | - | phase4_emotion/emotion_r2/model_cache/ | travels with parent |
| `emotion_r2/private/` | 325 (0/0/325) | 1.2 MB | - | phase4_emotion/emotion_r2/private/ | travels with parent |
| `emotion_r2/replication/` | 15180 (26/4/15150) | 14.5 GB | 2026-11-25 | phase4_emotion/emotion_r2/replication/ | travels with parent |
| `emotion_r2/scores/` | 2259 (0/2259/0) | 58.9 MB | - | phase4_emotion/emotion_r2/scores/ | travels with parent |
| `emotion_r2/scratch/` | 148 (0/0/148) | 4.8 MB | - | phase4_emotion/emotion_r2/scratch/ | travels with parent |
| `emotion_r2/sections_input/` | 325 (0/325/0) | 3.0 MB | - | phase4_emotion/emotion_r2/sections_input/ | travels with parent |
| `emotion_r2/songs/` | 975 (0/650/325) | 36.6 MB | - | phase4_emotion/emotion_r2/songs/ | travels with parent |
| `emotion_r2/validation/` | 24 (0/24/0) | 11.6 MB | - | phase4_emotion/emotion_r2/validation/ | travels with parent |
| `emotion_r2/vendor/` | 3164 (0/0/3164) | 168.2 MB | - | phase4_emotion/emotion_r2/vendor/ | travels with parent |
| `frontend/` | 20461 (677/4/19780) | 2.2 GB | 2026-11-24 | phase3_pipeline/frontend/ | local review app + pages exporter (2026-11-10; emotion lanes added 2026-11-21); scratch/ stays |
| `frontend/data/` | 655 (655/0/0) | 113.5 MB | 2026-11-21 | phase3_pipeline/frontend/data/ | travels with parent |
| `frontend/pages-release/` | 1640 (0/1/1639) | 137.5 MB | - | phase3_pipeline/frontend/pages-release/ | travels with parent |
| `frontend/scratch/` | 16517 (0/0/16517) | 1.8 GB | - | stays | holds the pages-deploy worktree of branch pages + V0 history-rewrite scratch (ignored) |
| `frontend/screenshots/` | 1 (0/1/0) | 0.0 MB | - | phase3_pipeline/frontend/screenshots/ | travels with parent |
| `frontend/site-export/` | 1624 (0/0/1624) | 137.4 MB | - | phase3_pipeline/frontend/site-export/ | travels with parent |
| `ground_truth/` | 10 (10/0/0) | 0.0 MB | 2026-09-13 | phase1_recommendation/ground_truth/ | hand-labelled transcription ground truth (2026-09-05) |
| `ground_truth/163braces - 過期 (lyrics music video)/` | 3 (3/0/0) | 0.0 MB | 2026-09-13 | phase1_recommendation/ground_truth/163braces - 過期 (lyrics music video)/ | travels with parent |
| `ground_truth/1nonly - Meaningless Love (Official Music Video)/` | 3 (3/0/0) | 0.0 MB | 2026-09-13 | phase1_recommendation/ground_truth/1nonly - Meaningless Love (Official Music Video)/ | travels with parent |
| `ground_truth/Alice U (앨리스유) - 도주 (Official Video)/` | 3 (3/0/0) | 0.0 MB | 2026-09-13 | phase1_recommendation/ground_truth/Alice U (앨리스유) - 도주 (Official Video)/ | travels with parent |
| `ground_truth_anchor/` | 15 (7/0/8) | 27.8 MB | 2026-09-13 | phase1_recommendation/ground_truth_anchor/ | anchor excerpts for transcription evaluation (2026-09-05; media ignored) |
| `ground_truth_anchor/1nonly - Meaningless Love (Official Music Video)_excerpt/` | 7 (3/0/4) | 12.5 MB | 2026-09-13 | phase1_recommendation/ground_truth_anchor/1nonly - Meaningless Love (Official Music Video)_excerpt/ | travels with parent |
| `ground_truth_anchor/Alice U (앨리스유) - 도주 (Official Video)_excerpt/` | 7 (3/0/4) | 15.3 MB | 2026-09-13 | phase1_recommendation/ground_truth_anchor/Alice U (앨리스유) - 도주 (Official Video)_excerpt/ | travels with parent |
| `instrumental-audio-host/` | 7 (7/0/0) | 0.6 MB | 2026-11-04 | phase2_onion/instrumental_audio_host/ | Cloudflare Worker hosting instrumental previews (2026-11-03/04); renamed to an identifier |
| `instrumental-audio-host/.wrangler/` | 0 (0/0/0) | 0.0 MB | - | phase2_onion/instrumental_audio_host/.wrangler/ | travels with parent |
| `instrumentals/` | 2863 (0/2/2861) | 21.6 GB | - | stays | instrumental catalog audio/stems (21.6 GB, ignored) + its source_overrides.json; paths.toml instrumentals |
| `k-indie/` | 30 (0/0/30) | 123.8 MB | - | stays | K-indie playlist audio (ignored); paths.toml k_indie |
| `lib/` | 24 (8/0/16) | 0.2 MB | 2026-09-13 | phase1_recommendation/lib/ | chord/note similarity + alignment library (77b4e49, 2026-09-13) |
| `lib/__pycache__/` | 16 (0/0/16) | 0.1 MB | - | phase1_recommendation/lib/__pycache__/ | travels with parent |
| `library/` | 19 (0/17/2) | 174.7 MB | - | phase4_emotion/library/ | Task K backend library pass state (2026-11-22..24) |
| `library/model_cache/` | 1 (0/0/1) | 145.3 MB | - | phase4_emotion/library/model_cache/ | travels with parent |
| `liked-audio/` | 1056 (0/0/1056) | 6.7 GB | - | stays | source MP3s (6.7 GB, ignored); paths.toml liked_audio |
| `merged/` | 1128 (0/0/1128) | 45.0 MB | - | stays | v1 merged MIDI (ignored); paths.toml merged |
| `midi/` | 3388 (0/0/3388) | 46.9 MB | - | stays | v1 Basic Pitch/ADTLib MIDI (ignored); paths.toml midi |
| `mvp/` | 22 (0/22/0) | 8.0 MB | - | phase3_pipeline/mvp/ | MVP random-300 run state and report (2026-11-09; v1-snapshot input) |
| `mvp_325/` | 1098 (0/1002/96) | 5.7 GB | - | phase3_pipeline/mvp_325/ | MVP-325 (300 random + 25 pilot) - PROTECTED |
| `mvp_325/__pycache__/` | 24 (0/0/24) | 0.2 MB | - | phase3_pipeline/mvp_325/__pycache__/ | travels with parent |
| `mvp_325/songs/` | 654 (0/583/71) | 5.5 GB | - | phase3_pipeline/mvp_325/songs/ | travels with parent |
| `mvp_325/timelines/` | 324 (0/324/0) | 52.4 MB | - | phase3_pipeline/mvp_325/timelines/ | travels with parent |
| `mvp_325/tuning_recheck/` | 26 (0/25/1) | 83.9 MB | - | phase3_pipeline/mvp_325/tuning_recheck/ | travels with parent |
| `onion-site/` | 2074 (0/1997/77) | 268.8 MB | - | stays | separate git worktree of branch onion-home (registered with a Windows path) |
| `output/` | 37886 (0/0/37886) | 8.4 GB | - | stays | v1/v1b/v1c generated analysis (8.4 GB, ignored); paths.toml legacy_output |
| `outputs/` | 45994 (0/0/45994) | 192.0 GB | - | stays | per-song pipeline outputs (192 GB, ignored; v1-snapshot inputs); paths.toml outputs |
| `pilot/` | 269 (0/269/0) | 14.2 MB | - | phase2_onion/pilot/ | 25-song onion pilot state and reworks (2026-11-07; v1-snapshot inputs) |
| `pilot/archive/` | 1 (0/1/0) | 0.0 MB | - | phase2_onion/pilot/archive/ | travels with parent |
| `pilot/lyrics_backend/` | 73 (0/73/0) | 0.5 MB | - | phase2_onion/pilot/lyrics_backend/ | travels with parent |
| `pilot/lyrics_rework/` | 133 (0/133/0) | 10.9 MB | - | phase2_onion/pilot/lyrics_rework/ | travels with parent |
| `pilot/ring2_rework/` | 29 (0/29/0) | 2.4 MB | - | phase2_onion/pilot/ring2_rework/ | travels with parent |
| `pipeline/` | 130 (46/0/84) | 1.5 MB | 2026-11-22 | phase3_pipeline/pipeline/ | beat-grid rhythm + lyric-section pipeline package (2026-11-05..10; tracked 75a8327) |
| `pipeline/__pycache__/` | 69 (0/0/69) | 1.0 MB | - | phase3_pipeline/pipeline/__pycache__/ | travels with parent |
| `pipeline/backends/` | 22 (7/0/15) | 0.1 MB | 2026-11-22 | phase3_pipeline/pipeline/backends/ | travels with parent |
| `preview/` | 5 (0/0/5) | 4.0 MB | - | stays | rhythm-layer preview output (ignored); paths.toml rhythm_preview |
| `pyproject.toml` | 1 (1/0/0) | 0.0 MB | 2026-11-22 | stays | root config |
| `run-logs/` | 29 (0/0/29) | 4.2 MB | - | stays | v1 run logs (ignored); paths.toml run_logs |
| `scripts/` | 267 (114/0/153) | 3.4 MB | 2026-11-05 | phase1_recommendation/scripts/ | v1 stage scripts: separation, transcription, chords, correction, export, evaluation, analysis, webexport (77b4e49) |
| `scripts/__pycache__/` | 4 (0/0/4) | 0.0 MB | - | phase1_recommendation/scripts/__pycache__/ | travels with parent |
| `scripts/amt/` | 28 (10/0/18) | 0.2 MB | 2026-11-05 | phase2_onion/scripts/amt/ | YourMT3 AMT experiment (2026-11-05, legacy-pipelines tag) |
| `scripts/analysis/` | 56 (20/0/36) | 0.5 MB | 2026-11-05 | phase1_recommendation/scripts/analysis/ | travels with parent |
| `scripts/chords/` | 9 (3/0/6) | 0.1 MB | 2026-09-13 | phase1_recommendation/scripts/chords/ | travels with parent |
| `scripts/correction/` | 15 (6/0/9) | 0.2 MB | 2026-09-16 | phase1_recommendation/scripts/correction/ | travels with parent |
| `scripts/evaluation/` | 8 (4/0/4) | 0.1 MB | 2026-09-13 | phase1_recommendation/scripts/evaluation/ | travels with parent |
| `scripts/export/` | 6 (2/0/4) | 0.0 MB | 2026-09-13 | phase1_recommendation/scripts/export/ | travels with parent |
| `scripts/instrumentals/` | 28 (11/0/17) | 0.4 MB | 2026-11-04 | phase2_onion/scripts/instrumentals/ | instrumental layer explorer pipeline (acf076c, 2026-11-03) |
| `scripts/midi_pipeline/` | 30 (25/0/5) | 0.5 MB | 2026-11-05 | phase2_onion/scripts/midi_pipeline/ | MIDI-first migration experiment (2026-11-05) |
| `scripts/rhythm_layers/` | 32 (13/0/19) | 0.5 MB | 2026-11-05 | phase2_onion/scripts/rhythm_layers/ | rhythm-harmony layer preview (2026-11-04/05) |
| `scripts/separation/` | 6 (2/0/4) | 0.0 MB | 2026-10-30 | phase1_recommendation/scripts/separation/ | travels with parent |
| `scripts/transcription/` | 20 (6/0/14) | 0.1 MB | 2026-11-05 | phase1_recommendation/scripts/transcription/ | travels with parent |
| `scripts/webexport/` | 24 (11/0/13) | 0.8 MB | 2026-11-03 | phase1_recommendation/scripts/webexport/ | travels with parent |
| `songs.yaml` | 1 (0/1/0) | 0.0 MB | - | phase3_pipeline/songs.yaml | per-song pipeline inputs read by pipeline/config.py |
| `stems/` | 4513 (0/0/4513) | 161.5 GB | - | stays | v1 Demucs stems (162 GB, ignored); paths.toml stems |
| `tests/` | 28 (11/1/16) | 0.4 MB | 2026-11-22 | phase3_pipeline/tests/ | pipeline/onion/MVP/library backend tests (144) |
| `tests/__pycache__/` | 16 (0/0/16) | 0.3 MB | - | phase3_pipeline/tests/__pycache__/ | travels with parent |
| `tests/fixtures/` | 1 (0/1/0) | 0.0 MB | - | phase3_pipeline/tests/fixtures/ | travels with parent |
| `tools/` | 25373 (1/17/25355) | 1.0 GB | 2026-09-05 | split (rows below) | split by file: onion tools -> phase2, MVP tools -> phase3; local toolchain builds stay |
| `tools/__pycache__/` | 14 (0/0/14) | 0.3 MB | - | **delete** (to removed folder) | bytecode cache of the split tools/ dir (ignored, regenerable) |
| `tools/adtlib-env/` | 15833 (0/0/15833) | 810.3 MB | - | stays | Python 3.7 ADTLib drum env: local toolchain build kept at root (2026-12-08 correction: venv shebangs/symlinks and CMake caches embed absolute `tools/` paths, so moving broke the ADTLib venv) |
| `tools/python3.7-base/` | 9196 (0/0/9196) | 217.5 MB | - | stays | Python 3.7 base for ADTLib: local toolchain build kept at root (2026-12-08 correction: venv shebangs/symlinks and CMake caches embed absolute `tools/` paths, so moving broke the ADTLib venv) |
| `tools/vamp-build/` | 310 (1/0/309) | 4.8 MB | 2026-09-05 | stays | Chordino/NNLS Vamp build (README tracked): local toolchain build kept at root (2026-12-08 correction: venv shebangs/symlinks and CMake caches embed absolute `tools/` paths, so moving broke the ADTLib venv) |
| `tools/vamp-plugins/` | 3 (0/0/3) | 0.4 MB | - | stays | built Vamp plugins: local toolchain build kept at root (2026-12-08 correction: venv shebangs/symlinks and CMake caches embed absolute `tools/` paths, so moving broke the ADTLib venv) |
| `uv.lock` | 1 (1/0/0) | 0.3 MB | 2026-11-22 | stays | root config |

Single root files: `README.md`, `CLAUDE.md`, `Makefile`, `pyproject.toml`, `uv.lock`, `.gitignore`,
`.python-version` stay. `paths.toml` is new. `songs.yaml` and `requirements-whisperx.txt` go to
`phase3_pipeline/`. `BATCH_REPORT.md` goes to `phase3_pipeline/batch/` and `ONION_PILOT_REPORT.md` to
`phase2_onion/`. Section 6 covers the remaining `.md` files.

`tools/` split by file: `adtlib-env/ python3.7-base/ vamp-build/ vamp-plugins/` stay at root (local builds with
absolute paths inside).
`refresh_attitude_lyrics refresh_attitude_results meaningful_love_sources write_meaningful_love_report
preflight_check followup_regression onion_gate write_onion_gate_report select_onion_pilot
run_onion_pilot export_onion rework_pilot_lyrics rework_pilot_ring2 write_onion_pilot_report_final`
(all dated 2026-11-06/07) -> phase 2. `mvp_inspect whisperx_probe final_backend_checks` (2026-11-07,
MVP prep) -> phase 3. `tools/__pycache__/` -> removed folder.

## 6. Every .md and .txt file
Not listed individually: 31 per-song digest cards under `emotion*/digest/cards/` and
`emotion_r2/digest/charts/NOT_RUN.md`, which travel with protected dirs, and 13 files in the
`onion-site/` worktree, which stays. References come from a basename grep over code, Makefile and docs.

| File | Purpose (first line) | Last commit | Referenced by | Destination |
|---|---|---|---|---|
| `BATCH_REPORT.md` | Full-library backend batch report | untracked | code: analysis_v2/integrity.py, pipeline/batch_report.py, pipeline/library.py; docs: ONION_PILOT_REPORT.md, docs/REPO_STATE.md | phase3_pipeline/batch/BATCH_REPORT.md |
| `ONION_PILOT_REPORT.md` | Onion 25-song pilot report | untracked | code: tools/write_onion_gate_report.py, tools/write_onion_pilot_report_final.py; docs: docs/REPO_STATE.md | phase2_onion/ONION_PILOT_REPORT.md |
| `PUBLICATION_REVIEW.md` | Candidate files for a later publication commit | untracked | none | **delete** (to removed folder) |
| `ROADMAP.md` | Music similarity evidence roadmap | untracked | docs: docs/REPO_STATE.md, docs/history/AMT_MIGRATION_AUDIT.md | phase1_recommendation/ROADMAP.md |
| `analysis_v2/ANALYSIS_PLAN_REGISTERED.md` | Pre-registration: 300-song MVP v2 analysis | untracked | code: analysis_v2/report.py, analysis_v2/validate.py; docs: PUBLICATION_REVIEW.md, analysis_v2/REPORT.md | phase3_pipeline/analysis_v2/ANALYSIS_PLAN_REGISTERED.md |
| `analysis_v2/REPORT.md` | 300-song MVP — isolated v2 analysis | untracked | code: (name too generic to grep) | phase3_pipeline/analysis_v2/REPORT.md |
| `analysis_v2/TIMEOUT_DIAGNOSIS.md` | Timeout diagnosis — 2CbGuO0LtVvbh3umN3mDwM | untracked | code: analysis_v2/report.py, pipeline/library.py; docs: analysis_v2/REPORT.md | phase3_pipeline/analysis_v2/TIMEOUT_DIAGNOSIS.md |
| `analysis_v2/input_inventory.txt` | interpreter: /home/usr/venvs/midi/bin/python | untracked | none | phase3_pipeline/analysis_v2/input_inventory.txt |
| `analysis_v2/requirements.txt` | langid==1.1.6 | untracked | docs: PUBLICATION_REVIEW.md | phase3_pipeline/analysis_v2/requirements.txt |
| `batch/README.md` | Full-library backend batch | untracked | code: (name too generic to grep) | phase3_pipeline/batch/README.md |
| `batch/RESUME_TEST.md` | Two-song interruption test | untracked | code: pipeline/batch_report.py; docs: BATCH_REPORT.md | phase3_pipeline/batch/RESUME_TEST.md |
| `docs/ATTITUDE_RESULTS.md` | ATTITUDE rhythm and lyric pipeline results | untracked | code: analysis_v2/integrity.py, tools/refresh_attitude_results.py, pipeline/library.py | phase2_onion/reference_songs/ATTITUDE_RESULTS.md |
| `docs/MEANINGFUL_LOVE_RESULTS.md` | Meaningful Love — follow-up analysis | untracked | code: analysis_v2/integrity.py, tools/write_meaningful_love_report.py, tools/write_onion_gate_report.py, pipeline/library.py | phase2_onion/reference_songs/MEANINGFUL_LOVE_RESULTS.md |
| `docs/REPORT_SCHEMA.md` | Rhythm and lyric report schema — rhythm-lyrics/1 | untracked | docs: docs/history/README_legacy.md | phase3_pipeline/REPORT_SCHEMA.md |
| `docs/RETIRED_PAGES.md` | Retired Bepop pages | untracked | docs: docs/REPO_STATE.md | **delete** (to removed folder) |
| `emotion/REPORT.md` | Task D: Words, voice and background emotion congruence | untracked | code: (name too generic to grep) | phase4_emotion/emotion/REPORT.md |
| `emotion/SCHEMA.md` | Task D output schema | untracked | code: emotion/digest/build_digest.py, emotion/finalize_task_d.py, emotion/postprocess.py, emotion/verify_outputs.py, emotion_r2/build_complete_bundle.py, emo... | phase4_emotion/emotion/SCHEMA.md |
| `emotion/digest/DIGEST.md` | Emotion analysis: what the models can support | untracked | code: emotion/digest/build_digest.py, emotion_r2/build_digest_r2.py; docs: PUBLICATION_REVIEW.md, emotion_r2/CONTINUATION_STATUS.md, emotion_r2/STATUS.md, RE... | phase4_emotion/emotion/digest/DIGEST.md |
| `emotion/digest/SONG_CARDS.md` | Showcase song cards | untracked | code: emotion/digest/build_digest.py, emotion_r2/build_digest_r2.py | phase4_emotion/emotion/digest/SONG_CARDS.md |
| `emotion/digest/caveats.md` | Presentation caveats | untracked | code: emotion/digest/build_digest.py, emotion_r2/build_digest_r2.py; docs: emotion/digest/DIGEST.md | phase4_emotion/emotion/digest/caveats.md |
| `emotion/digest/frontend_options.md` | Front-end options — planning only | untracked | code: emotion/digest/build_digest.py, emotion_r2/build_digest_r2.py | phase4_emotion/emotion/digest/frontend_options.md |
| `emotion/validation/plan_commit.txt` | 234f010f5edabadd7e3ecde63af18cbd8d48f6fe | untracked | code: emotion/commit_plan.sh, emotion/guards.py, emotion/postprocess.py, emotion/text_scores.py | phase4_emotion/emotion/validation/plan_commit.txt |
| `emotion_r2/CONTINUATION_STATUS.md` | Task F continuation status — 2026-11-17 | untracked | code: emotion_r2/build_complete_bundle.py, emotion_r2/build_review_bundle.py | phase4_emotion/emotion_r2/CONTINUATION_STATUS.md |
| `emotion_r2/INHERITED_RUN_AUDIT.md` | Audit of the inherited Task F run | untracked | code: emotion_r2/build_complete_bundle.py, emotion_r2/build_review_bundle.py; docs: emotion_r2/STATUS.md | phase4_emotion/emotion_r2/INHERITED_RUN_AUDIT.md |
| `emotion_r2/REPORT.md` | Task F — emotion round 2 on the 325-song sample | untracked | code: (name too generic to grep) | phase4_emotion/emotion_r2/REPORT.md |
| `emotion_r2/REVIEW_README.md` | Task F: preliminary results for review | untracked | code: emotion_r2/build_review_bundle.py | phase4_emotion/emotion_r2/REVIEW_README.md |
| `emotion_r2/SCHEMA.md` | Round-two output schema | untracked | code: emotion/digest/build_digest.py, emotion/finalize_task_d.py, emotion/postprocess.py, emotion/verify_outputs.py, emotion_r2/build_complete_bundle.py, emo... | phase4_emotion/emotion_r2/SCHEMA.md |
| `emotion_r2/STATUS.md` | Task F round-2 status | untracked | code: emotion_r2/build_complete_bundle.py, emotion_r2/build_review_bundle.py | phase4_emotion/emotion_r2/STATUS.md |
| `emotion_r2/digest/DIGEST.md` | Emotion round 2: what this sample supports | untracked | code: emotion/digest/build_digest.py, emotion_r2/build_digest_r2.py; docs: PUBLICATION_REVIEW.md, emotion_r2/CONTINUATION_STATUS.md, emotion_r2/STATUS.md, RE... | phase4_emotion/emotion_r2/digest/DIGEST.md |
| `emotion_r2/digest/SONG_CARDS.md` | Random-300 Genius-qualified songs: 10 largest chorus lifts, then 5 smallest; ties by track | untracked | code: emotion/digest/build_digest.py, emotion_r2/build_digest_r2.py | phase4_emotion/emotion_r2/digest/SONG_CARDS.md |
| `emotion_r2/digest/caveats.md` | Caveats | untracked | code: emotion/digest/build_digest.py, emotion_r2/build_digest_r2.py; docs: emotion/digest/DIGEST.md | phase4_emotion/emotion_r2/digest/caveats.md |
| `emotion_r2/digest/frontend_options.md` | Frontend options for future work | untracked | code: emotion/digest/build_digest.py, emotion_r2/build_digest_r2.py | phase4_emotion/emotion_r2/digest/frontend_options.md |
| `frontend/UPDATE_REPORT.md` | Bepop local preview — 325-song update | untracked | docs: frontend/README.md | phase3_pipeline/frontend/UPDATE_REPORT.md |
| `library/FULL_RUN_REPORT.md` | Full-library Pass 1 (v1 profile) | untracked | code: emotion_r2/replication/finish.py, pipeline/library.py | phase4_emotion/library/FULL_RUN_REPORT.md |
| `mvp/MVP_REPORT.md` | 300-song random backend MVP | untracked | code: mvp_325/report.py, pipeline/mvp.py; docs: mvp/README.md | phase3_pipeline/mvp/MVP_REPORT.md |
| `mvp/README.md` | 300-song backend MVP | untracked | code: (name too generic to grep) | phase3_pipeline/mvp/README.md |
| `mvp/REFERENCE_REGRESSION.md` | Cached reference backend regression | untracked | code: tools/final_backend_checks.py; docs: mvp/README.md | phase3_pipeline/mvp/REFERENCE_REGRESSION.md |
| `mvp_325/MVP_REPORT.md` | 325-song backend review view | untracked | code: mvp_325/report.py, pipeline/mvp.py; docs: mvp/README.md | phase3_pipeline/mvp_325/MVP_REPORT.md |
| `mvp_325/REFERENCE_COMPARISON.md` | Hinted and unhinted reference comparison | untracked | code: mvp_325/reference_report.py, mvp_325/report.py; docs: mvp_325/MVP_REPORT.md | phase3_pipeline/mvp_325/REFERENCE_COMPARISON.md |
| `pilot/lyrics_backend/REPORT.md` | Core pilot lyric source-order regression | untracked | code: (name too generic to grep) | phase2_onion/pilot/lyrics_backend/REPORT.md |
| `pilot/lyrics_rework/REPORT.md` | Pilot lyric rework | untracked | code: (name too generic to grep) | phase2_onion/pilot/lyrics_rework/REPORT.md |
| `pilot/ring2_rework/REPORT.md` | Cached-pilot Ring 2 rework | untracked | code: (name too generic to grep) | phase2_onion/pilot/ring2_rework/REPORT.md |
| `pilot/site_orphan_proof.txt` | --- js/app.js --- | untracked | code: tools/write_onion_pilot_report_final.py; docs: ONION_PILOT_REPORT.md | phase2_onion/pilot/site_orphan_proof.txt |
| `requirements-whisperx.txt` | Separate Python 3.11 environment: WhisperX's Torch 2.8 constraint conflicts | untracked | code: pipeline/__main__.py; docs: PUBLICATION_REVIEW.md, REPRODUCIBILITY.md, docs/history/README_legacy.md | phase3_pipeline/requirements-whisperx.txt |
| `CLAUDE.md` | CLAUDE.md | 2026-12-08 | none | stays |
| `LIKED_SONGS_ANALYSIS_REPORT_2026-10-30.md` | Liked Songs Harmonic and Melodic Analysis | 2026-10-30 | code: scripts/analysis/generate_corpus_report.py; docs: PROJECT_OVERVIEW.md, docs/REPO_STATE.md, docs/history/AMT_MIGRATION_AUDIT.md, docs/history/LIKED_SONG... | phase1_recommendation/reports/LIKED_SONGS_ANALYSIS_REPORT_2026-10-30.md |
| `PIPELINE_MAP.md` | PIPELINE_MAP.md | 2026-10-30 | code: lib/chord_canonicalization.py, scripts/webexport/build_web_data.py; docs: PROJECT_OVERVIEW.md, RUN_REPORT_2026-09-12.md, docs/REPO_STATE.md, docs/histo... | **delete** (git rm) |
| `PROJECT_OVERVIEW.md` | PROJECT_OVERVIEW.md | 2026-10-30 | docs: ROADMAP.md, docs/REPO_STATE.md, docs/history/AMT_MIGRATION_AUDIT.md | **delete** (git rm) |
| `README.md` | MIDI recommendation research | 2026-11-24 | code: (name too generic to grep) | stays |
| `REPOSITORY_GUIDE.md` | Repository guide | 2026-11-16 | docs: REPRODUCIBILITY.md | **delete** (git rm) |
| `REPRODUCIBILITY.md` | Reproduction and methodology | 2026-11-24 | docs: PUBLICATION_REVIEW.md, README.md | **delete** (git rm) |
| `RUN_REPORT_2026-09-12.md` | RUN_REPORT_2026-09-12.md | 2026-09-13 | docs: docs/REPO_STATE.md, docs/history/AMT_MIGRATION_AUDIT.md | **delete** (git rm) |
| `analysis_v2/ANALYSIS_PLAN.md` | Pre-registration: 300-song MVP v2 analysis | 2026-11-10 | code: analysis_v2/report.py, analysis_v2/validate.py, emotion/commit_plan.sh, emotion/finalize_task_d.py, emotion/guards.py, emotion/text_scores.py, emotion_... | phase3_pipeline/analysis_v2/ANALYSIS_PLAN.md |
| `docs/PIPELINE_HISTORY.md` | Pipeline history | 2026-11-05 | code: tools/refresh_attitude_results.py; docs: docs/ATTITUDE_RESULTS.md, docs/history/README_legacy.md | phase2_onion/legacy_audit/PIPELINE_HISTORY.md |
| `docs/README.md` | bepop — frontend (Phase 5) | 2026-11-03 | code: (name too generic to grep) | phase1_recommendation/bepop_site/README.md |
| `docs/REPO_STATE.md` | Repository state after Task G | 2026-11-16 | code: emotion_r2/build_complete_bundle.py, emotion_r2/build_review_bundle.py, emotion_r2/write_final_report.py; docs: PUBLICATION_REVIEW.md, emotion_r2/REPOR... | meta/REPO_STATE.md |
| `docs/history/AMT_MIGRATION_AUDIT.md` | AMT migration audit | 2026-11-16 | docs: docs/REPO_STATE.md | phase2_onion/history/AMT_MIGRATION_AUDIT.md |
| `docs/history/AMT_RESEARCH.md` | Learned music transcription for MIDI pattern analysis | 2026-11-16 | code: scripts/amt/bootstrap_yourmt3.py; docs: docs/REPO_STATE.md, docs/history/AMT_MIGRATION_AUDIT.md | phase2_onion/history/AMT_RESEARCH.md |
| `docs/history/LIKED_SONGS_IMPORT_NOTES.md` | Liked Songs import notes | 2026-11-16 | docs: docs/REPO_STATE.md | phase1_recommendation/history/LIKED_SONGS_IMPORT_NOTES.md |
| `docs/history/MIDI_FIRST_MIGRATION.md` | MIDI-first transcription and analysis migration | 2026-11-16 | docs: docs/REPO_STATE.md | phase2_onion/history/MIDI_FIRST_MIGRATION.md |
| `docs/history/PHASE3C_TRANSCRIPTION_INSPECTION.md` | Phase 3C transcription inspection: Silo — Meaningful Love | 2026-11-16 | code: scripts/midi_pipeline/phase3c.py; docs: docs/REPO_STATE.md | phase2_onion/history/PHASE3C_TRANSCRIPTION_INSPECTION.md |
| `docs/history/PHASE3_TRANSCRIPTION_VALIDATION.md` | Phase 3: YourMT3+ transcription validation | 2026-11-16 | code: scripts/midi_pipeline/phase3b.py; docs: docs/REPO_STATE.md | phase2_onion/history/PHASE3_TRANSCRIPTION_VALIDATION.md |
| `docs/history/README_legacy.md` | Rhythm + lyric-section pipeline | 2026-11-16 | docs: docs/REPO_STATE.md | **delete** (git rm) |
| `docs/history/REPOSITORY_GUIDE_legacy.md` | Repository guide | 2026-11-16 | docs: REPOSITORY_GUIDE.md, docs/REPO_STATE.md | **delete** (git rm) |
| `emotion/ANALYSIS_PLAN.md` | Task D analysis plan — registered before song scoring | 2026-11-12 | code: analysis_v2/report.py, analysis_v2/validate.py, emotion/commit_plan.sh, emotion/finalize_task_d.py, emotion/guards.py, emotion/text_scores.py, emotion_... | phase4_emotion/emotion/ANALYSIS_PLAN.md |
| `emotion_r2/ANALYSIS_PLAN.md` | Task F round-2 analysis plan — registered before any round-2 scoring | 2026-11-17 | code: analysis_v2/report.py, analysis_v2/validate.py, emotion/commit_plan.sh, emotion/finalize_task_d.py, emotion/guards.py, emotion/text_scores.py, emotion_... | phase4_emotion/emotion_r2/ANALYSIS_PLAN.md |
| `emotion_r2/REPLICATION_NOTES.md` | Task K operational decisions — 2026-11-22 | 2026-11-22 | code: emotion_r2/replication/controls.py, emotion_r2/replication/finish.py, emotion_r2/replication/test_controls.py, emotion_r2/replication/test_freeze.py; d... | phase4_emotion/emotion_r2/REPLICATION_NOTES.md |
| `emotion_r2/REPLICATION_PROGRESS.md` | Task K — library replication progress | 2026-11-22 | code: emotion_r2/replication/controls.py, emotion_r2/replication/supervisor.py; docs: emotion_r2/replication/README.md | phase4_emotion/emotion_r2/REPLICATION_PROGRESS.md |
| `emotion_r2/display/README.md` | Task I — per-model lyric display data | 2026-11-22 | code: (name too generic to grep) | phase4_emotion/emotion_r2/display/README.md |
| `emotion_r2/display/l1_reading_prompt.txt` | Give your interpretation of the tone and themes of the passage below in one or two short s | 2026-11-22 | code: emotion_r2/display/export_readings.py, emotion_r2/display/finish_export.py, emotion_r2/display/verify_export.py, emotion_r2/replication/controls.py, em... | phase4_emotion/emotion_r2/display/l1_reading_prompt.txt |
| `emotion_r2/l1_prompt.txt` | You rate the emotion of a short passage of song lyrics. | 2026-11-15 | code: emotion_r2/build_complete_bundle.py, emotion_r2/build_review_bundle.py, emotion_r2/display/export_readings.py, emotion_r2/replication/controls.py, emot... | phase4_emotion/emotion_r2/l1_prompt.txt |
| `emotion_r2/models_sha256.txt` | bab8f1a06d8232a62a0e01bd61ea0991725a713d402498b2da53043615d52fae | 2026-11-15 | code: emotion_r2/build_models_manifest.py; docs: docs/REPO_STATE.md | phase4_emotion/emotion_r2/models_sha256.txt |
| `emotion_r2/replication/README.md` | Task K operations | 2026-11-22 | code: (name too generic to grep) | phase4_emotion/emotion_r2/replication/README.md |
| `frontend/README.md` | Bepop front page — local preview | 2026-11-24 | code: (name too generic to grep) | phase3_pipeline/frontend/README.md |
| `ground_truth/_sample.txt` | Evaluation sample, seed=0, 3 songs | 2026-09-05 | code: scripts/evaluation/evaluate_transcription.py, scripts/evaluation/select_eval_sample.py | phase1_recommendation/ground_truth/_sample.txt |
| `ground_truth_anchor/_anchors.txt` | 2026-09-01 00:31:18 | 2026-09-05 | code: scripts/evaluation/select_anchor_excerpts.py | phase1_recommendation/ground_truth_anchor/_anchors.txt |
| `instrumental-audio-host/README.md` | Instrumental audio hosting | 2026-11-04 | code: (name too generic to grep) | phase2_onion/instrumental_audio_host/README.md |
| `scripts/amt/requirements-yourmt3.txt` | Install into an isolated environment reusing the project's torch installation. | 2026-11-05 | docs: docs/history/AMT_MIGRATION_AUDIT.md, docs/history/AMT_RESEARCH.md | phase2_onion/scripts/amt/requirements-yourmt3.txt |
| `scripts/midi_pipeline/requirements-review.txt` | XLSX authoring; Mido is already part of the project's MIDI environment. | 2026-11-05 | none | phase2_onion/scripts/midi_pipeline/requirements-review.txt |
| `scripts/midi_pipeline/requirements-wsl-tested.txt` | Tested in WSL CPython 3.11.14 using the existing project venv through | 2026-11-05 | docs: docs/history/MIDI_FIRST_MIGRATION.md | phase2_onion/scripts/midi_pipeline/requirements-wsl-tested.txt |
| `scripts/rhythm_layers/README.md` | Rhythm + vocal-form review | 2026-11-05 | code: (name too generic to grep) | phase2_onion/scripts/rhythm_layers/README.md |
| `tools/vamp-build/README.md` | Building Chordino (NNLS-Chroma) without sonic-annotator | 2026-09-05 | code: (name too generic to grep) | stays (`tools/vamp-build/README.md`) |

## 7. Code changes needed
1. **`paths.toml` + `phase1_recommendation/paths.py`** (`ROOT`, `path(key)`): data (`liked_audio`,
   `audio`, `k_indie`, `stems`, `midi`, `merged`, `chords`, `corrected`, `legacy_output`, `outputs`,
   `run_logs`, `rhythm_preview`, `instrumentals`, `genius_cache`), caches (model caches live inside
   their protected dirs), state (`batch`, `mvp`, `mvp_325`, `analysis_v2`, `pilot`, `library`,
   `emotion`, `emotion_r2`, `replication`), config (`songs_yaml`, `whisperx_requirements`), tools
   (`adtlib_python`, `vamp_path`), export (`site_export`, `pages_worktree`), reports.
   `frontend/paths.mjs` reads the same file for Node.
2. **ROOT computation:** every editable `Path(__file__).resolve().parents[N]` or `HERE.parent` used as
   the repo root becomes `paths.ROOT`. Every `ROOT/'<dir>'` or bare `'<dir>/...'` data literal becomes
   `path('<key>')`.
3. **Imports:** `pipeline.` -> `phase3_pipeline.pipeline.`; `tools.` -> `phase2_onion.tools.` /
   `phase3_pipeline.tools.`; `lib.` -> `phase1_recommendation.lib.`; `scripts.<p1>` ->
   `phase1_recommendation.scripts.`; `scripts.{amt,midi_pipeline,rhythm_layers,instrumentals}` ->
   `phase2_onion.scripts.`; `emotion_r2.` -> `phase4_emotion.emotion_r2.`; `analysis_v2.` ->
   `phase3_pipeline.analysis_v2.`; `tests.` -> `phase3_pipeline.tests.`. `sys.path` inserts of
   `ROOT/'emotion'` and the vendor dirs go through `path()`.
4. **Subprocess / `-m` entry points:** `-m pipeline.batch|library`,
   `-m emotion_r2.replication.supervisor|worker|...`, `-m scripts.*` and Makefile targets are
   rewritten. Process-name checks (`b'pipeline.batch' in cmdline`) still match as substrings.
5. **Task K:** `audit.integrity()` resolves the `v1` snapshot's repo-relative names through
   `meta/path_map.json`. The other three snapshots are relative to their own moved dirs and need no
   map. `controls.py`'s registered-source check and `git show HEAD:` paths resolve through the same
   map. `commit([...])` paths are rewritten. Registered files whose bytes change (to be re-registered):
   any of `emotion_r2/{audio_scores_r2,voicing,score_text_model,language_weighted,statistics_r2,
   explanation_repair,recover_lyrics,label_cached,registration}.py`,
   `emotion_r2/display/export_readings.py`, `pipeline/v2_stats.py` that need path/import edits; the
   final list is recorded in `meta/README.md`. `emotion/*` and `analysis_v2/ANALYSIS_PLAN.md` stay
   byte-identical.
6. **Frozen code (cannot be edited):** `emotion/`, `mvp_325/`, `analysis_v2/` compute ROOT as their
   parent folder. After the move that resolves to the phase dir, so their scripts no longer run in
   place. Their tests still pass (they import siblings), and their outputs stay readable.
   Documented in the phase READMEs.
7. **Makefile:** test targets point at the new dirs (and add the display, audio-host and player
   suites), `PYTHONPATH` vendor dirs move, plus the frozen-code compat path. `run`/`diagnose` use
   `-m phase3_pipeline.pipeline`.
8. **JS/PowerShell:** `frontend/{export_site,verify_export,server,build_emotion_data}.mjs`,
   `instrumental_audio_host`, and the `launch*.ps1`/`keep_awake.ps1` launchers get new paths.
9. **.gitignore:** root-anchored rules move with their dirs (`/docs/data/` -> `/phase1_recommendation/
   bepop_site/data/`, `/archive/liked_songs.json`, `/tools/...`, `/batch/*.pid`, `/library/*.pid`,
   `/frontend/site-export/`, `ground_truth_anchor/*/*.wav` etc.). Add `/meta/hashes/`. The
   `!/docs/audio/...` exceptions stay unchanged.
10. **Docs/comments** that name moved files are updated. Mentions of deleted files cite
    `path@91e3427`.

## 8. Order of work
Phase 2: create the phase dirs, READMEs (stubs), `meta/`, `paths.toml`; apply deletions. Phase 3:
one commit per phase dir (moves + path/import fixes), then verification (tests vs section 2,
imports, every `--help`, old-path grep, Task K status dry run, Spotify `No client_id`, full re-hash).
Phase 4: README and phase READMEs.

## 9. Needs the user / pending remediation
- `docs/audio/` (75 tracked MP3s, 234 MB) and the published copies on `pages`: copyright task.
- `.claude/settings.local.json` is tracked although `.gitignore` lists it. Untracking it is the
  user's call.
- `onion-site/` and `frontend/scratch/pages-deploy` are git worktrees registered with Windows paths.
  WSL git reports them as "prunable", so **never run `git worktree prune` from WSL**. Moving them
  needs `git worktree move` from Windows.
- Task K must be re-registered (new paths, changed source hashes) before it is rerun.
