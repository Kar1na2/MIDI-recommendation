# Phase 0 (a): repo and machine state

Written 2026-12-09 (about 14:57 UTC) by subagent (a) of Task V2, Phase 0. Report only: nothing
was committed, moved or deleted. All git checks used local refs only (no fetch). Commands were run
from the repo root.

## 1. Branch `reorg/phases`

**Is the second pass done?** Yes, as far as the repo records it. CLAUDE.md "Current state" says
the second pass is done on local branch `reorg/phases`, not merged. `phase1_recommendation.md`
("Reorganisations") lists both passes and points to CLAUDE.md for the 2026-12-09 table and hash
check. `git log --oneline -3 reorg/phases` shows the last three second-pass commits:
`b96e068` (phase documents at the root; fold meta/), `67955da` (working data, logs, toolchain),
`e72fdcf` (frontend/ holds only the live Pages site). `git branch -vv` shows `reorg/phases` at
`b96e068`. `git log reorg/phases..voice/mvp --oneline` gives one commit, `f52b4df`, so
`voice/mvp` is `reorg/phases` plus one commit. `git diff --stat reorg/phases voice/mvp`
touches 4 files: `.gitignore` (+4), `paths.toml` (+3), `phase5_voice.md` (+111),
`phase5_voice/prereg.md` (+55).

**Merged into main?** No.
- `git merge-base --is-ancestor reorg/phases main; echo $?` gives exit code 1 (not an ancestor).
- `git log main..reorg/phases --oneline | wc -l` gives 58.
- `git log reorg/phases..main --oneline | wc -l` gives 0, so main is behind, with nothing of its
  own. `main` is at `17ca75f` and equals `origin/main` (`git branch -vv`).

**Ahead/behind origin (local refs only)?** `git rev-list --left-right --count
reorg/phases...origin/reorg/phases` gives `4 0`: the local branch is 4 commits ahead and 0
behind. `git branch -vv` says the same ("ahead 4"). `origin/reorg/phases` is at `26f8de8`
(the end of the first pass).

**Untracked files.** `git status --short | wc -l` gave 182 entries at the start. Untracked
directories are collapsed to one entry each, so it counts entries, not files.
Grouped by top two path levels (`git status --short | awk '{print $2}' | cut -d/ -f1-2 | sort | uniq -c`):

| Folder | Entries |
|---|---|
| `phase4_emotion/emotion_r2` | 74 |
| `phase3_pipeline/analysis_v2` | 62 |
| `phase4_emotion/emotion` | 30 |
| `phase3_pipeline/` (tools, tests/fixtures, songs.yaml, requirements-whisperx.txt, mvp_325, mvp, batch, REPORT_SCHEMA.md) | 8 |
| `phase2_onion/` (tools, reference_songs, pilot, legacy_audit/LEGACY_REMOVALS.json, annotations, ONION_PILOT_REPORT.md) | 6 |
| `phase1_recommendation/ROADMAP.md`, `frontend/audit.mjs` | 2 |

Nearly all protected outputs in CLAUDE.md are untracked, so git does not hold them. Only their
code is tracked. Tracked files (`git ls-files <dir> | wc -l`) compared with files on disk
(`find <dir> -type f | wc -l`):

| Protected path | Tracked | On disk |
|---|---|---|
| `phase4_emotion/emotion/` | 40 | 10,156 |
| `phase4_emotion/emotion_r2/` | 728 | 12,962 |
| `phase3_pipeline/mvp_325/` | 0 | 1,098 |
| `phase3_pipeline/analysis_v2/` | 1 | 3,988 |
| `phase3_pipeline/mvp/` | 0 | 22 |
| `phase2_onion/pilot/` | 0 | 269 |
| `phase2_onion/reference_songs/` | 0 | 5 |
| `phase3_pipeline/batch/` | 0 | 17 |

The untracked entries include all of the protected round-2 outputs
(`emotion_r2/{REPORT.md,digest/,scores/,songs/,validation/}`, `songs.csv`). They also include
round 1's `REPORT.md`, `digest/`, `songs/`, `validation/` and logs, all of `mvp_325/`, `mvp/`,
`batch/` (`BATCH_REPORT.md`), `pilot/` and `reference_songs/`. This is not new. On
`91e3427` (before both reorganisations) `git ls-tree -r --name-only 91e3427 | grep -E
'(emotion/REPORT.md|mvp_325/|emotion_r2/REPORT.md|BATCH_REPORT)'` matches nothing, and
`git log --all --oneline -1 -- '*emotion_r2/REPORT.md'` returns nothing. These outputs have never
been committed on any ref. They are covered only by the ignored hash manifests in
`phase1_recommendation/reorg/hashes/`. Nothing was changed.

A note on the working tree: after the test run (section 5), `git status --short` showed 183
entries. The new one is ` M phase5_voice/prereg.md`, a tracked-file change. This subagent did not
make it; it came from a concurrent writer. The test suites did not create untracked files.

## 2. Task K status

- CLAUDE.md "Current state" says Task K (library replication) is the next phase. It is incomplete
  and will be rewritten from scratch. Its code, docs, supervisor and run state were removed on
  2026-12-08. Its per-song backend results stay in `phase3_pipeline/outputs/`, and the runner
  `phase3_pipeline/pipeline/library.py` stays.
- `phase4_emotion.md` lines 77-89 ("Next: Task K ... incomplete; to be rewritten") agree.
  The first attempt ran 2026-11-22 to 11-25 (`2a635b5` … `91e3427`). It stopped with an error at
  `finish analyze` at 2026-12-07T20:31Z, after resume commit `f8c3344` (only at tag
  `backup-2026-12-08/codex/library-replication`). No replication H1 or chorus/verse statistic is
  reported outside the registered workflow.
- `ls -la phase3_pipeline/library` gives "No such file or directory". `paths.toml` line 42
  defines `library = "phase3_pipeline/library"` with the comment "created by a run. Task K state
  was removed 2026-12-08."
- Task K state that still exists:
  - Outside the repo: `../MIDI-recommendation-removed-2026-12-08/phase4_emotion/library/`, 19
    files (`find ... -type f | wc -l`), for example `FULL_RUN_REPORT.md`, `daemon.log`,
    `manifest.json`, `lyrics_progress.json`, `launch_library_pass1.ps1`.
  - In git: branch `codex/library-replication` (`91e3427`, "ahead 2" of its origin) and tag
    `backup-2026-12-08/codex/library-replication` (-> `f8c3344`).
  - `stash@{0}` ("On library-replication: V0 uncommitted tracked changes").
- A `find` in the repo (to depth 4, skipping `audio/` and `frontend/scratch`) for `*task_k*`,
  `*replication*`, `library_state*` or a directory named `library` found nothing.

## 3. GPU, torch, disk, RAM

Commands: `nvidia-smi`;
`nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv`;
`/home/usr/venvs/midi/bin/python -B -c "import torch; print(torch.__version__,
torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0))"`;
`df -h /mnt/d / /home`; `free -h`.

| Item | Value |
|---|---|
| GPU | NVIDIA GeForce RTX 4060 Ti |
| VRAM total / used | 16,380 MiB / 1,233 MiB (idle, P8, 0% util) |
| GPU processes | PID 997 `/Xwayland` (type G, no per-process memory reported); no compute processes |
| Driver | 610.88 (KMD; `nvidia-smi` header also shows 610.57.01) |
| CUDA (driver UMD) | 13.3 |
| torch (midi venv) | 2.11.0+cu130, built for CUDA 13.0, `cuda.is_available()` = True, device = RTX 4060 Ti |
| Disk `/mnt/d` (D:\) | 1.8T size, 1.2T used, 708G free (62%) |
| Disk `/` | 1007G size, 116G used, 840G free (13%) |
| Disk `/home` | same filesystem as `/` (`/dev/sdd`): 840G free |
| RAM | 15Gi total, 715Mi used, 14Gi available |
| Swap | 4.0Gi, 0B used |

## 4. Copyright status (report only)

Tracked MP3 counts, from `git ls-files | grep -ci '\.mp3$'` on the current branch and
`git ls-tree -r --name-only <ref> | grep -ci '\.mp3$'` on every local branch, remote-tracking ref
and tag:

- 0 MP3s: `voice/mvp` (current), `reorg/phases`, `main`, `origin/main`, `origin/HEAD`, tags
  `backup-2026-12-08/main`, `backup-2026-12-08/pages` (-> `4c078af`) and
  `backup-2026-12-08/codex/library-replication` (-> `f8c3344`).
- 75 MP3s: `pages`, `origin/pages`, `public/pages`, `origin/reorg/phases` (the first-pass tip
  `26f8de8`; the untracking commit is not pushed), `codex/emotion-timeline`,
  `codex/library-replication`, `codex/rhythm-vocal-preview`, `onion-home`, `legacy-pipelines`,
  their `origin/codex/*` counterparts, and tags `backup-2026-12-08/{codex/emotion-timeline,
  codex/rhythm-vocal-preview,onion-home}`.

So the site MP3s are still tracked on the live `pages` branch and on several pushed refs. They
are also in history. The current branch does not track them.

**Worker check.** `phase2_onion/instrumental_audio_host/wrangler.toml` gives Worker
`song-pattern-audio` (`workers_dev = true`, R2 bucket `song-pattern-previews`).
`verification.json` gives `audio_base_url = https://song-pattern-audio.bepop.workers.dev`
(checked 2026-11-04: 2,853 objects, 22,579,981,818 bytes, 0 failures).

One HEAD request was sent:
`curl -sI -m 20 https://song-pattern-audio.bepop.workers.dev/songs/7fm5r6dD04emTplbHD5wDP/original.mp3`.
It exited with code 28 (timeout after 20 s): no status line and no headers came back.

Two caveats:
- The path was not the Worker's public route. `worker.mjs` line 26 only serves
  `/v1/<trackId>/(original.mp3|bass.wav|drums.wav|other.wav)`. A correct request would have been
  `.../v1/7fm5r6dD04emTplbHD5wDP/original.mp3`, and the request I sent would at best have had a
  non-audio reply.
- The timeout is at the connection level, so it says nothing about the route.
  `getent hosts song-pattern-audio.bepop.workers.dev` resolves only to IPv6 addresses
  (`2606:4700:3037::6815:395`, `2606:4700:3031::ac43:82e1`). This WSL instance probably cannot
  reach them.

To keep to the one-request limit, I sent no second request. **Whether the Worker still serves
audio publicly is unverified from this machine.** It needs a single HEAD to the `/v1/...` route,
from a machine with IPv6 or with `curl -4`.

## 5. `make test`

`make test` (Makefile lines 22-28): unittest on `phase3_pipeline/tests`,
`phase4_emotion/emotion`, `phase4_emotion/emotion_r2` and `frontend`, then `node --test` on 4
frontend files. It was run twice: the first run's output reached me cut off, so I ran it again
with output saved to a scratch log. Both exited 0. Second run (`make test > log 2>&1; echo $?`
gives `exit=0`):

- `Ran 144 tests ... OK` (phase3_pipeline/tests)
- `Ran 17 tests ... OK` (emotion)
- `Ran 22 tests ... OK` (emotion_r2)
- `Ran 2 tests ... OK` (frontend Python)
- `tests 40, pass 40, fail 0` (node)

The total is 144 + 17 + 22 + 2 + 40 = **225 passing, 0 failing**, matching CLAUDE.md. The new
`paths.toml` keys did not break any paths test. Tests ran with `-B` (Makefile), and
`git status --short` showed no new untracked files afterwards.

## Addendum (coordinator, 2026-12-09 15:00 UTC): Worker re-check
One HEAD request over IPv4 to the path `worker.mjs` serves:
`curl -4 -sI -m 20 https://song-pattern-audio.bepop.workers.dev/v1/5sjnkOfTLCLNfkkchI2re2/original.mp3`
-> `HTTP/2 200`, `content-type: audio/mpeg`, `content-length: 5560845`,
`access-control-allow-origin: *`, `cache-control: public, max-age=86400`.
The Worker still serves full original MP3s publicly. Report only; nothing changed.
(`getent ahosts` resolves 172.67.130.225 here, so the earlier timeout was the wrong path or a transient, not IPv6-only DNS.)
