# Decisions (Amendment 2 operating mode)

Each entry: id, time KST, decision, why, full prompt, ckpt tag, undo. ckpt tags are never moved
or deleted. Task K and other long background jobs are never rolled back; their state is noted.

## D1 - 2026-12-10 23:51 KST
Decision: correct the Lite report wording (D vs D0 uninformative, not "songs add nothing");
register the Full plan (renderer gate, R-a Kokoro native / R-b Qwen3 renderer, H1 B+song > B,
H2 B+song > B+shuffled, syllables-per-beat-only ablation, stopping rule) before any Full
rendering; verifier check. No rendering, no F-phase work, no Task K outputs read.
Why: Gates 0 and 4 failed and focus is at floor, so the Lite renderer could not express the
plan; Full must first get a renderer that follows the plan, then test songs against the
strongest system (owner, Amendment 2).
Ckpt: `ckpt/D1` on voice/mvp = aaa3f58 (tag voice-lite-v1).
Task K state at dispatch: `finish analyze` running in tmux rc:taskk since 20:24 KST, not touched.
Undo: "rewind D1".
Prompt (coordinator, verbatim):
> Decision D1 (coordinator, under the owner's Amendment 2 operating mode; the owner's message is attached).
>
> First action: `git tag ckpt/D1` on voice/mvp. Then create phase5_voice/DECISIONS.md (if missing) and append D1: id, time KST, decision, why, this full prompt, ckpt tag, undo = "rewind D1". Also copy Amendment 2 ("Operating mode") verbatim into phase5_voice.md under the MVP plan.
>
> D1 scope. Do not render anything, do not start F-phase work, and do not read Task K outputs.
> 1. Correct the Lite report (phase5_voice.md L3 entry + STATUS). Gates 0 and 4 failed, so the renderer did not follow the plan, and the WORLD edits cost about 0.5 predicted MOS. Focus accuracy of 2 vs 2 of 30 is at floor, so the renderer can't express emphasis and D vs D0 is UNINFORMATIVE. That does NOT show the songs add nothing. Replace any "song layer adds nothing" wording with this. Keep every number unchanged.
> 2. Register in prereg.md, as a new section committed before any Full rendering, the Full plan:
>    - F-renderer gate: the renderer must pass Gate 0 (plan-following, under the 1d definition, on fresh sentences) before any hypothesis test.
>    - R-a: Kokoro native controls. First verify, from code or docs, whether per-word or per-phrase duration and pitch control exists. Don't assume it.
>    - R-b: Qwen3-TTS as the renderer, with the planner output turned into its style instruction plus emphasis and pause cues.
>    - Pick whichever renderer passes Gate 0. If neither passes, report that and stop the renderer work.
>    - Hypotheses: H1 B+song > B (the same LLM prompt plus planner-derived cues) on focus accuracy and on arousal direction; H2 B+song > B+shuffled cues (control); ablation of syllables-per-beat-only vs the full song signal. Fix the margins, CIs and n now.
>    - Stopping rule: if nothing beyond syllables per beat survives by end of F2, the write-up reports the null and the product is the best working system with the emotion layer, described honestly.
> 3. Verifier subagent: confirm that the prereg commit precedes any Full output and that the Lite numbers are unchanged.
> Then report in the thread-report format and keep monitoring Task K. Do not start the L3 audit; that will be a separate thread after Task K finishes.

## D2 - 2026-12-11 02:00 KST
Decision: independent L3 audit of Voice Lite (tag `voice-lite-v1` plus the D1 rewording), as a
separate thread. Read-only except for the audit report (appended to phase5_voice.md) and this file.
Why: Amendment 1 requires an audit after L3, and Amendment 2 says no F-phase thread starts
before AUDIT L3 passes.
Ckpt: `ckpt/D2` on voice/mvp = 8eea9d7.
Task K state at dispatch: complete 724/728 (4 timeouts), analysis done 01:47 KST, commit 93f113f
on taskk/resume; not read, not touched (no-peeking).
Undo: "rewind D2" (the audit only writes a report; nothing else changes).
Prompt (coordinator, verbatim):
> Decision D2: run an independent audit of Voice Lite (after L3) as its own thread. You are the only thread working in the repo right now.
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp, current tip 8eea9d7. Read CLAUDE.md and phase5_voice.md first. Use the Python path in CLAUDE.md. Data paths come only from paths.toml.
>
> First action: run `git tag ckpt/D2` on voice/mvp. Then append a D2 entry to phase5_voice/DECISIONS.md with the id, the time in KST, the decision (L3 audit), why (the plan requires an audit after L3 and before any F-phase), this prompt, the ckpt tag, and how to undo it (rewind D2; the audit only writes a report).
>
> Task: report AUDIT PASS or FAIL against the audit checklist in phase5_voice.md for tag voice-lite-v1. Check every item. That includes: each reported number recomputed from its source file; gate outcomes stated honestly (Gates 0, 1, 2 and 4 failed or were replaced, as the log records); prereg.md committed before outcome data was looked at, with all deviations listed (in particular the Gate 1 LRCLIB check, and the Task K restore of the stashed Nov 10 plan amendment that was used to clear the source lock, which must be listed as a deviation in prereg.md and not only logged); D1's rewording of the Lite report as "uninformative" with no numbers changed; protected phase 3/4 hashes unchanged; no audio, stems, lyrics, weights or generated speech tracked in git; stock voices only, with no cloning; no silent fallbacks.
>
> Constraints: this is read-only except for the audit report and DECISIONS.md. Do not fix anything you find; list it. Do not read Task K results (the no-peeking rule applies). Never push. Never remove the taskk worktree. Use subagents for parallel checks, and use a separate verifier subagent before you report.
>
> Report in the standard thread format (### L3 audit - done|partial|blocked - date; Did / Numbers with source paths / AUDIT PASS|FAIL with each failed item / Files changed / Needs owner / Next). Append it to phase5_voice.md and commit locally. If something you need is missing, stop and say exactly what it is.
