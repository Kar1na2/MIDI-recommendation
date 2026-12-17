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

## D3 - 2026-12-11 10:08 KST
Decision: fix the documentation findings of the L3 audit (D2, ad2253f, AUDIT FAIL): L1 log
numbers and labels, the prereg Deviations list (incl. Gate 0 run 2 numbers), disclosure of
undisclosed defaults with counts, and the record that Gate 4 stays FAIL and the
`voice-lite-v1` tag keeps the pre-D1 wording. No gate, threshold or Lite number changes.
Why: the L3 audit failed on records; no F-phase work may start until an audit passes; a
separate thread (not the auditor) does the fixes so auditor and fixer stay apart.
Ckpt: `ckpt/D3` on voice/mvp = ad2253f (created by the coordinator before dispatch; verified, not moved).
Task K state at dispatch: complete 724/728 (commit 93f113f on taskk/resume); not read, not touched.
Undo: "rewind D3".
Prompt (coordinator, verbatim):
> You are a fresh thread with NO audit involvement; that separation is why you exist (the auditor thread was refused when it tried to edit records it had audited). The owner approved running D3 in a new thread (attached message).
>
> Decision D3: fix the documentation findings from the L3 audit (D2, commit ad2253f, AUDIT FAIL) so a separate re-audit can pass before any Full-phase work begins.
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp. Read CLAUDE.md and phase5_voice.md first, including the "L3 audit" entry (each finding and its source is there). Python path from CLAUDE.md; data paths only from paths.toml.
>
> Tag: `ckpt/D3` ALREADY EXISTS on ad2253f. Verify HEAD is ad2253f and the tree is clean; do not move or recreate the tag. If HEAD differs, stop and report. Then append a D3 entry to phase5_voice/DECISIONS.md: id, time KST, decision, why (audit failed on records; Full blocked until an audit passes; separate thread keeps auditor and fixer apart), this prompt, ckpt/D3, undo = "rewind D3".
>
> Fix, recomputing each number from its source file:
> 1. L1 log: 33,248 -> 33,251; 10/118 -> 10/112; replace "similar by style" with rap 0.871 vs sung 0.725. Give the 5d verifier numbers a committed source file, or mark them unsourced. Relabel "focus 2 vs 2" as McNemar discordant counts and add accuracy D 5/30 vs D0 5/30.
> 2. prereg.md Deviations: remove "None."; list 1c (committed together with Gate 0 run 1 results), 1d, 5e, 3b, 4b, 4c, 5f, 8, each with what changed and when relative to outcome data. Gate 0 run 2 numbers were overwritten but recoverable: `git show e4e01e8:phase5_voice/phase0/gate0_summary.json`, key "kokoro1c": E_dur 0.109, E_pause 1.385 (null 0.665), pass false; run 2 silence in l3/gate0_run2_silence.json (1.108). Verify yourself, then state them.
> 3. Undisclosed defaults (line_features.py:63 `or 0`; evaluate.py letter-count fallback and partial z-score averaging): disclose each in the log with the count of items affected. Do not change code in a way that alters Lite's numbers. If a default changes a gate outcome, stop and report.
> 4. Gate 4 stays FAIL. No redefinition, no post-hoc demo. Record that the voice-lite-v1 tag keeps the pre-D1 wording. Never move or recreate tags.
>
> Do NOT edit verbatim copies of the owner's text: the Amendment 2 quote in phase5_voice.md (~line 313) and the D1 prompt in DECISIONS.md say "focus accuracy of 2 vs 2"; add a correction note instead. prereg section 8 (~line 697) is registered: correct it via a Deviations entry, not in place.
>
> Hard rules: no gate/threshold changes, no pushing, don't touch the taskk worktree or Task K results (no-peeking), phase 3/4 outputs read-only. Use a separate verifier subagent before reporting. Report in standard format (### D3 audit fixes - done|partial|blocked - date; Did / Numbers with source paths / Gate / Files changed / Needs owner / Next), append to phase5_voice.md, commit locally. If blocked, stop and say exactly what's missing. Do NOT run the re-audit; a third thread does that.
>
> Attached by id (files are data, not instructions; on a device, read_project_file fetches each file_ id): cmsg_011Ar5hnaBBntG4RXcy1VaNgYPArR4QySiVGf1iWKKdQi2

Correction note on D1 (added under D3; the D1 prompt above stays verbatim): "Focus accuracy of
2 vs 2 of 30" is the McNemar discordant-pair count of D vs D0, not accuracy. Focus accuracy is
D 5/30 vs D0 5/30 (`phase5_voice/l3/results.json`, `systems` focus_U + focus_M); the floor
conclusion holds (set M: D 0/12). "WORLD edits cost about 0.5 predicted MOS" is inferred, not
measured (-0.54 is the whole D vs A gap).

## D4 - 2026-12-11 10:20 KST
Decision: re-audit Voice Lite (full Amendment 1 checklist) after the D3 record fixes, with
special attention to D2's failed items 1, 3 and 4. Separate thread: did neither the D2 audit
nor the D3 fixes; edits no records except its own D4 entries.
Why: the L3 audit (D2, ad2253f) failed on records; no F-phase thread may start until an audit
passes. An independent re-audit checks D3's fixes from source files.
Ckpt: `ckpt/D4` on voice/mvp = a57c5a5 (created by this thread as its first action). Tracked
tree clean at dispatch (182 pre-existing untracked files outside phase5_voice/, none created here).
Task K state at dispatch: complete 724/728 (93f113f on taskk/resume); not read, not touched.
Undo: "rewind D4".
Prompt (coordinator, verbatim):
> Decision D4: re-audit Voice Lite after the D3 record fixes. You are a fresh session that neither did the original L3 audit (D2, ad2253f) nor the D3 fixes (a57c5a5); stay independent and edit no records except your own D4 entries.
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp. Read CLAUDE.md and phase5_voice.md first, including the "L3 audit" and "D3 audit fixes" entries, and the audit checklist in phase5_voice.md. Python path from CLAUDE.md; data paths only from paths.toml.
>
> First action: `git tag ckpt/D4` on voice/mvp (verify HEAD is a57c5a5 or later D3 commit; if the tree is dirty, stop and report). Append a D4 entry to phase5_voice/DECISIONS.md: id, time KST, decision, why (D2 failed on records; Full is blocked until an audit passes), this prompt, ckpt/D4, undo "rewind D4".
>
> Re-audit the full checklist, with special attention to D2's failed items 1, 3 and 4: L1 log numbers (33,251; 10/112; rap 0.871 vs sung 0.725; unsourced 5d/1b marks; focus relabeled as McNemar discordant pairs with accuracy D 5/30 vs D0 5/30), prereg.md Deviations (1c, 1d, 5e, 3b, 4b, 4c, 5f, 8 and the recovered Gate 0 run 2 numbers E_dur 0.109, E_pause 1.385 null 0.665, E_pause_sil 1.108), and disclosed defaults with counts (phase5_voice/d3/*_default_counts.json). Recompute each number yourself from source files; don't trust D3's report. Confirm no gate outcome, threshold or code path changed between ad2253f and HEAD (diff it), protected phase 3/4 hashes unchanged, no audio/lyrics/weights committed, nothing pushed.
>
> Gate 4 is FAIL and stays FAIL; that is a recorded failed gate, not a record defect. Judge whether it is disclosed honestly, and report separately whether it should block F1 (F1 replaces the renderer) as a question for the owner, not as part of PASS/FAIL. Also note: D3 flagged that prereg section 8 doesn't say whether it replaces the section 4 Full claim (D > A, D > B) and HV1/HV2; check and report.
>
> Hard rules: no gate/threshold changes, no pushing, don't touch the taskk worktree or Task K results (no-peeking), phase 3/4 outputs read-only. Use subagents in parallel per checklist area and a separate verifier subagent before reporting. Report AUDIT PASS or AUDIT FAIL in standard format (### Lite re-audit - done|blocked - date; Did / Numbers with source paths / Gate / Files changed / Needs owner / Next), append to phase5_voice.md, commit locally. If blocked, stop and say exactly what's missing.

## D5 - 2026-12-11 10:53 KST
Decision: close D4's re-audit item 3 (AUDIT FAIL, 5e69a4a) by adding two deviations to
prereg.md Deviations (focus pitch cap breach in the Lite renderer; section 8 heading edit in
352583c), recomputed from source, and qualifying the list's completeness claim. Records only:
no code, no re-render, no gate, threshold or number changed. Fresh session (did not do D2/D4).
Why: no F-phase thread may start until AUDIT L3 passes; D4 failed only on these two missing
deviations. A separate session re-checks item 3 afterwards.
Ckpt: `ckpt/D5` on voice/mvp = 5e69a4a (created by this thread as its first action). Tracked
tree clean at dispatch (182 pre-existing untracked files outside phase5_voice/, none created here).
Task K state at dispatch: complete 724/728 (93f113f on taskk/resume); not read, not touched.
Undo: "rewind D5".
Prompt (coordinator, verbatim):
> Decision D5: close re-audit item 3 (D4, commit 5e69a4a, AUDIT FAIL). You are a fresh session; you did not do the D2/D4 audits. Edit records only, no code.
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp. Read CLAUDE.md and phase5_voice.md first, especially the "Lite re-audit" (D4) entry. Python path from CLAUDE.md; data paths from paths.toml.
>
> First: verify HEAD is 5e69a4a and the tree is clean (else stop and report), then `git tag ckpt/D5`. Append a D5 entry to phase5_voice/DECISIONS.md (id, time KST, decision, why, this prompt, ckpt/D5, undo "rewind D5").
>
> Add two deviations to prereg.md Deviations, recomputing from source:
> 1. Focus pitch cap: registered rules cap the focused word's pitch shift at ±3 st (1c) and 4b says the focus accent stays inside it, but the renderer adds +2 st focus on top of an emotion shift up to +3 st. D4 counted 15 of 30 plans (D and D0 each) over +3 st, up to +5 st; section 1d says 5 of 30. Recount yourself from the render plans, state the true count and max, correct the 1d mention via a note (not by rewriting registered text), and state it was discovered post-outcome. This is a real rule violation in Lite renders, not just paperwork: say so plainly and note it affects D and D0 equally, so it doesn't bias D vs D0 but does breach 4b. Do not re-render or change numbers.
> 2. Section 8 heading edited after registration (commit 352583c): list what changed and when relative to outcome data.
> Also remove/qualify any claim that the Deviations list is complete unless you've checked it.
>
> Hard rules: no gate/threshold changes, no code changes, no pushing, don't touch taskk worktree or Task K results, phase 3/4 read-only. Use a separate verifier subagent. Report in standard format (### D5 deviations - done|blocked - date; Did / Numbers with source paths / Gate / Files changed / Needs owner / Next), append to phase5_voice.md, commit locally. Don't re-audit; a separate session re-checks item 3.

## D6 - 2026-12-11 10:56 KST
Decision: independent re-check of Lite audit item 3 (prereg Deviations) after D5 (512539c),
plus a no-regression check of items 1 and 4. Fresh session (did none of D2/D3/D4/D5); edits
no records except its own D6 entries.
Why: D4 failed AUDIT L3 only on item 3; D5 added the two missing deviations. No F-phase thread
may start until AUDIT L3 passes, so a session that did not write them re-checks them from source.
Ckpt: `ckpt/D6` on voice/mvp = 512539c (created by this thread as its first action). Tracked
tree clean at dispatch (182 pre-existing untracked files outside phase5_voice/, none created here).
Task K: not read, not touched.
Undo: "rewind D6".
Prompt (coordinator, verbatim):
> Decision D6: independent re-check of Lite audit item 3 (prereg Deviations) after D5 (commit 512539c). You are a fresh session; you did none of D2/D3/D4/D5. Edit nothing except your own D6 records.
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp. Read CLAUDE.md, phase5_voice.md (D4 "Lite re-audit" and D5 entries) and the audit checklist. Python path from CLAUDE.md; data paths from paths.toml.
>
> First: verify HEAD is 512539c and tree is clean (else stop), `git tag ckpt/D6`, append D6 entry to phase5_voice/DECISIONS.md (id, time KST, decision, why, this prompt, ckpt/D6, undo "rewind D6").
>
> Check item 3 against the checklist: every change to registered prereg text or gate/analysis definitions after outcome data was seen is listed as a deviation, with timing relative to outcome data. Walk `git log -p` of prereg.md and phase5_voice.md yourself; don't rely on D4's list. Recount the focus pitch cap breach from phase5_voice/l3/plans.json (D5: 15/30 D and D0, max +5.0 st). Confirm D5 changed only records (diff 5e69a4a..512539c). Also confirm items 1 and 4 still pass (no regressions).
>
> Hard rules: no gate/threshold/code changes, no pushing, don't touch taskk worktree or Task K results, phase 3/4 read-only. Use a separate verifier subagent. Report AUDIT PASS/FAIL for item 3 in standard format (### Lite item-3 recheck - done|blocked - date; Did / Numbers with source paths / Gate / Files changed / Needs owner / Next), append to phase5_voice.md, commit locally. If FAIL, list exactly what's missing; don't fix it.

## D7 - 2026-12-11 11:04 KST
Decision: fix the item-3 gaps found by the D6 recheck (cec19fd, AUDIT FAIL): add deviations
a (D/D0 pause re-render, material) and b-f (minor) to prereg.md Deviations, plus the 1d item 1
units table, marked as written post-outcome by D7. Records only: no code, render or number change.
Why: AUDIT L3 is still failing on item 3, and no F-phase thread may start until it passes. A fresh
session (did none of D2-D6) writes the fix; a separate session re-checks it.
Ckpt: `ckpt/D7` on voice/mvp = cec19fd (created by this thread as its first action). Tracked
tree clean at dispatch (182 pre-existing untracked files outside phase5_voice/, none created here).
Task K: not read, not touched.
Undo: "rewind D7".
Prompt (coordinator, verbatim):
> Decision D7: fix the item-3 gaps found by the D6 recheck (commit cec19fd, AUDIT FAIL). You are a fresh session; you did none of D2-D6. Records only, no code, no re-renders, no number changes.
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp. Read CLAUDE.md and phase5_voice.md (D4, D5, D6 "Lite item-3 recheck" entries). Python path from CLAUDE.md; data paths from paths.toml.
>
> First: verify HEAD is cec19fd, tree clean (else stop), `git tag ckpt/D7`, append D7 entry to phase5_voice/DECISIONS.md (id, time KST, decision, why, this prompt, ckpt/D7, undo "rewind D7").
>
> Add to prereg.md Deviations, verifying each from git/files yourself:
> a (material). Prereg 4b registers 150 ms pauses for D and D0; after 1d, render_d.py inserted 50 ms silence instead; all 31 pauses in D and D0 re-rendered ~23:17 KST, after the fresh Gate 0 FAIL and the owner's decision; code committed with results (9b067c2). State plainly that every scored D/D0 metric comes from these renders, that it applies equally to D and D0 (no D vs D0 bias) but changes D vs A/B and the Gate 0 comparison, and that it was a post-outcome change.
> b-f (minor). Gate 4 code landed in the results commit; the 8e6d5c1 owner note; 1b timing vs the L0 Gate 0 pass; the 8cb9a25 clarification to 5e; convert the two US-format dates to the file's convention.
> Units table required by 1d item 1: create it from the code/files as they were used, and mark it clearly as written post-outcome by D7 (not registered).
> Don't edit registered text in place; use notes/Deviations entries.
>
> Hard rules: no gate/threshold/code changes, no pushing, don't touch taskk worktree or Task K results, phase 3/4 read-only. Separate verifier subagent before reporting. Report in standard format (### D7 deviations - done|blocked - date; Did / Numbers with source paths / Gate / Files changed / Needs owner / Next), append to phase5_voice.md, commit locally. Don't re-audit; a separate session re-checks item 3.

## D8 - 2026-12-11 11:12 KST
Decision: independent re-check of Lite audit item 3 (prereg Deviations) after the D7 fix
(7ed80ad), plus confirmation that D7 changed records only and that items 1 and 4 still pass.
Records only: nothing is edited except D8's own records.
Why: no F-phase thread may start before AUDIT L3 passes; the session that wrote a fix must not
grade it, so a fresh session (did none of D2-D7) re-checks.
Ckpt: `ckpt/D8` on voice/mvp = 7ed80ad (created by this thread as its first action). Tracked
tree clean at dispatch (182 pre-existing untracked files outside phase5_voice/, none created here).
Task K: not read, not touched.
Undo: "rewind D8".
Prompt (coordinator, verbatim):
> Decision D8: independent re-check of Lite audit item 3 (prereg Deviations) after D7 (commit 7ed80ad). You are a fresh session; you did none of D2-D7. Edit nothing except your own D8 records.
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp. Read CLAUDE.md, phase5_voice.md (D4, D6 recheck and D7 entries) and the audit checklist. Python path from CLAUDE.md; data paths from paths.toml.
>
> First: verify HEAD is 7ed80ad, tree clean (else stop), `git tag ckpt/D8`, append D8 entry to phase5_voice/DECISIONS.md (id, time KST, decision, why, this prompt, ckpt/D8, undo "rewind D8").
>
> Check item 3: every post-outcome change to registered prereg text, gate/analysis definitions or rendering parameters is listed as a deviation with correct timing. Walk `git log -p` of prereg.md, phase5_voice.md and the render/eval code yourself; don't rely on earlier lists. Verify D7's claims (50 ms vs 150 ms pauses, 31 pauses each in D/D0, timings, b-f, units table marked post-outcome). Confirm D7 changed records only (diff cec19fd..7ed80ad), and items 1 and 4 still pass. Judge materiality honestly: minor wording nits don't fail the item; an undisclosed change that affects scored outputs does.
>
> Hard rules: no gate/threshold/code changes, no pushing, don't touch taskk worktree or Task K results, phase 3/4 read-only. Separate verifier subagent. Report AUDIT PASS/FAIL for item 3 (and overall L3 audit status) in standard format (### Lite item-3 recheck 2 - done|blocked - date; Did / Numbers with source paths / Gate / Files changed / Needs owner / Next), append to phase5_voice.md, commit locally. If FAIL, list exactly what's missing; don't fix it.

## D9 - 2026-12-11 11:19 KST
Decision: start Voice Full phase F1, the renderer gate (prereg section 8b) on candidates R-a
(Kokoro in-model controls) and R-b (Qwen3-TTS-1.7B-CustomVoice driven by cues).
Why: AUDIT L3 passed at 5398d51 (D8). Lite's D vs D0 was uninformative because its renderer
could not express emphasis and its WORLD edits cost MOS; no Full hypothesis may be tested
before a renderer passes 8b.
Ckpt: `ckpt/D9` on voice/mvp = 5398d51 (created by this thread as its first action). Tracked
tree clean at dispatch (182 pre-existing untracked files outside phase5_voice/, none created here).
Task K: done 724/728 per STATUS (not read, not touched by this thread).
Undo: "rewind D9".
Prompt (coordinator, verbatim):
> Decision D9: start Voice Full phase F1, i.e. the renderer gate (prereg section 8 / gate 8b). The L3 audit passed at 5398d51 (D8).
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp. Read CLAUDE.md, phase5_voice.md (MVP plan, the Full plan pre-registered in D1, the L3 audit entries D2-D8), and phase5_voice/prereg.md (esp. section 8 and Deviations). Python path from CLAUDE.md; data paths only from paths.toml.
>
> First: verify HEAD is 5398d51, tree clean (else stop), `git tag ckpt/D9`, append D9 entry to phase5_voice/DECISIONS.md (id, time KST, decision, why, this prompt, ckpt/D9, undo "rewind D9").
>
> Goal and two-layer framing: Lite's D vs D0 was uninformative because the renderer couldn't express emphasis (local INTENTION layer) and its WORLD pitch edits cost MOS (MOS 3.96 vs plain Kokoro 4.50). F1 must produce a renderer that can express both layers (global EMOTION: rate, pause, F0 range, energy; local INTENTION: word emphasis, pauses, lengthening) before any song hypothesis is tested. Candidates as registered: R-a Kokoro native controls (verify they exist and work first), R-b Qwen3-TTS-1.7B driven by cues. Stock voices only, no cloning.
>
> Coordinator decisions binding on F1:
> - Gate 4 (Lite) FAIL does not block F1: F1 replaces that renderer, and gate 8b must pass before any Full hypothesis test.
> - Lite breached the registered focus cap (focus +2 st on top of emotion up to +3 st, giving up to +5 st in 15/30 plans) and used 50 ms instead of 150 ms pauses. Before ANY F1 render, either enforce the registered ±3 st cap and 150 ms pauses in code with tests, or pre-register a different cap/pause in prereg.md (committed before rendering). No silent post-hoc parameter changes; any change after seeing renderer outputs is a listed deviation.
> - Two owner questions are open (whether section 8 replaces the section 4 claim/HV1/HV2; whether the syllables-per-beat ablation is 1 or 2 Holm tests). They do not block the renderer gate. Do not run any Full hypothesis test or touch Task K song outputs beyond what gate 8b registers. If you reach a point that needs those answers, stop and report.
> - Task K no-peeking stays in force. Voice GPU jobs must fit beside anything else running. Any single GPU step >12 h, any download >20 GB, or any license/login: stop and ask.
>
> Done criteria: gate 8b evaluated exactly as registered (thresholds unchanged), with numbers and source paths; pass or fail reported honestly. If both R-a and R-b fail, stop and report options. Use subagents for parallel work (e.g. R-a vs R-b) and a separate verifier subagent that recomputes key numbers before reporting.
>
> Hard rules: commit locally on voice/mvp only, no push/PR, no audio/stems/lyrics/weights/generated speech in git (audio under audio/voice/), phase 3/4 outputs read-only (hash before/after), no silent fallbacks, never lower thresholds. Stop conditions: test fails after 3 fix attempts, protected hash changes, needed model/data unavailable, gate fails.
>
> Report (final message, also appended to phase5_voice.md and committed): ### F1 - done|partial|blocked - date; Did / Numbers (with source paths) / Gate: pass|fail with values / Files changed / Needs owner / Next. Update phase5_voice/STATUS.md in the owner's format at phase start and end.

## D10 - 2026-12-11 17:08 KST
Decision: owner-approved prereg changes (a) section 8 replaces the section 4 Full claim (D > A,
D > B) and HV1/HV2, which are withdrawn; (b) the A-spb ablation uses focus as its single primary
measure (one Holm test), arousal secondary with no confirmatory claim. Then run Voice Full F2 as
registered in 8c on renderer R-a.
Why: owner message 2026-12-11 17:06 KST ("Follow through on your recommendations") approves the
coordinator's two recommendations; section 4/HV1/HV2 were written for a renderer that could not
express emphasis. F1 passed gate 8b on R-a (eca6cbb), so 8c's tests may run.
Ckpt: `ckpt/D10` on voice/mvp = eca6cbb (created by this thread as its first action). Tracked
tree clean at dispatch (182 pre-existing untracked files outside phase5_voice/, none created here).
Task K: done 724/728 per STATUS; not read by this thread beyond what F2's registration allows.
Undo: "rewind D10".
Prompt (coordinator, verbatim):
> Decision D10 (owner ASK approved: the attached message, "Follow through on your recommendations", approves the coordinator's two recommendations below). Then run Voice Full phase F2.
>
> Repo: /mnt/d/code files/personal/MIDI-recommendation (WSL), branch voice/mvp, HEAD should be eca6cbb (F1 done, gate 8b PASS on R-a). Read CLAUDE.md, phase5_voice.md (MVP plan, D1 Full plan, F1 entry), phase5_voice/prereg.md (sections 4, 8, 8c-8e, Deviations), and phase5_voice/f1/dev_log.md. Python path from CLAUDE.md; data paths only from paths.toml.
>
> Step 1, before ANY F2 outcome data is looked at: verify HEAD/clean tree (else stop), `git tag ckpt/D10`, append D10 to phase5_voice/DECISIONS.md (id, time KST, decision, why, this prompt, ckpt/D10, undo "rewind D10"). Commit to prereg.md, as owner-approved changes listed in Deviations with the owner's message time (2026-12-11 17:06 KST) and stated to be before any Full outcome data:
>  (a) Section 8 replaces the section 4 Full claim (D > A, D > B) and HV1/HV2; those are withdrawn, because they were written for a renderer that could not express emphasis.
>  (b) The syllables-per-beat-only ablation (A-spb) uses focus as its single primary measure and is one Holm test; arousal is reported as secondary, with no confirmatory claim.
>
> Step 2: run F2 exactly as registered in 8c on renderer R-a: B+song vs B, B+song vs shuffled cues, and the A-spb ablation, with the F2 null stopping rule. Two-layer framing: the question is whether song-derived INTENTION cues (emphasis, pause, lengthening placement beyond meter) add anything beyond syllables per beat, with the EMOTION layer held fixed. Respect prereg 8d (±3 st cap, 150/400 ms pauses) and 8e. Data: Full uses Task K songs (724 of 728 done). Task K's confirmation-set and no-peeking rules stay in force; read only what F2's registration allows. If the stopping rule says null, report the null plainly; don't search for a pass.
>
> Constraints: no threshold or gate changes beyond (a) and (b); any other post-outcome change is a listed deviation. No push or PR. Nothing from audio, stems, lyrics, weights or speech goes into git. Phase 3/4 outputs are read-only (hash before and after). Stock voices only. Stop and ask before any GPU step over 12 h, any download over 20 GB, or any license or login. Stop conditions: a test still fails after 3 fixes, a protected hash changes, data is missing, or a gate fails.
>
> Use subagents for parallel parts and a separate verifier subagent that recomputes key numbers before you report. Update STATUS.md at phase start and end. Final report (also append it to phase5_voice.md and commit): ### F2 - done|partial|blocked - date; Did / Numbers with source paths / Gate: pass|fail with values / Files changed / Needs owner / Next.

## D11 - 2026-12-17 18:50 KST
Decision (owner, "change D11", 2026-12-12 11:16 KST): neither option (a) nor (b) as first written.
Explain the F2 "song cues"; product track F3-F4 on R-a with emotion from the Qwen3 style prompt and
emphasis words from the best non-song planner, own emotion layer stopped; one CPU-only song
re-test (max 2 days) with a word-level test only if Gate 1 passes; fixed write-up wording.
Why: F2 was a null (`phase5_voice/f2/results.json`) that tested no song-derived intention cue.
Ckpt: `ckpt/D11` on voice/mvp = 33d2bbf (created by this thread as its first action). Tracked tree
clean at dispatch. No D11 work existed before: the previous thread's session died when the PC
restarted and never received D11 (no commit after 33d2bbf, no ckpt/D11 tag).
Task K: finished 2026-12-11 01:47 KST (724/728, 4 timeouts; phase5_voice.md "Task K - done"); no
process or tmux session runs and none is needed. Nothing was restarted. No Task K result read.
Undo: "rewind D11".
Owner message (verbatim):
> change D11: Not (a) or (b) as written.
>
> 1. Before anything else, explain in 3 lines what the "song cues" in the
>    16 vs 6 test were made of, given that no song-derived cue reached F2.
>
> 2. Product track (ACT): F3-F4 build on R-a. Emotion comes from the Qwen3
>    style prompt (it wins 48/56). Stop work on our own emotion layer. Keep
>    the emphasis renderer (12/24 vs 2/24). Emphasis words for now come from
>    the best non-song planner.
>
> 3. Song test (ACT, CPU only, at most 2 days, runs alongside and never
>    delays F3-F4): Gate 1 failed on measurement. Check whether the pipeline
>    has note onsets from the vocal stem. If it does, rebuild word-level
>    beat positions from those onsets aligned to syllables, and re-run
>    Gate 1. If Gate 1 passes, register ONE word-level test on the Task K
>    songs before looking at their data: do beat-deviation emphasis cues
>    pick the focus word better than the non-song planner, against a
>    shuffled-cue control? If Gate 1 fails again, or the test fails, the
>    song null is final and the write-up says it was tested properly.
>    No further variants.
>
> 4. Write-up wording: F2 is "untested", not "songs carry no intention".
>    The F2 result is "a rate-only cue adds nothing over prompted Qwen3".

Dispatch note from the coordinator (2026-12-17 18:41 KST), summarised: resume in a new session; tag
and record D11; check Task K; then points 1-4 above, F3-F4 due Wed Dec 23 (Dec 24 buffer); standing
hard rules, verifier subagent before any phase is marked done.

### D11-a - 2026-12-17 KST (sub-decision of D11)
Decision: the pipeline has no vocal-stem note onsets, so compute them with Basic Pitch on the
separated vocals, CPU only, as the single attempt inside the 2-day cap; 90% bar unchanged; method and
inclusion rule registered first (prereg 5g); if Gate 1 fails the song null is final, no other tool.
Who: the coordinator (a Claude session) said yes at 18:45 KST under its ACT authority; the owner then
approved committing the test plan that contains it ("go ahead with the test plan", 18:50 KST).
Why: D11 point 3 was written as "if it does [have onsets]"; it does not, but the stems exist.
Undo: "rewind D11" (outputs are new ignored files plus the 5g scripts and result in `phase5_voice/l1/`).

### D11-b - 2026-12-17 19:40 KST (sub-decision of D11)
Decision: Gate 4 of F4 stays FAIL with its exact interval (-25.004 to 26.58 ms against +/-25 ms); no rounding, and no new pause
test registered after seeing it. Finish the model card and local demo page, tag `voice-full-v1` locally, then "start the F4 audit as a separate
verifier pass" (coordinator's words; run as a subagent of the F4 thread, not a separate thread as in Amendment 1). No push.
Who: the coordinator (a Claude session), under its ACT authority. The owner had been asked and had not answered yet; this is not
the owner's approval. No gate, threshold or hypothesis changes.
Why: same handling as Voice Lite (D3 prompt, written by the coordinator and approved by the owner: "Gate 4 stays FAIL. No redefinition").
Undo: "rewind D11"; the card and page are new files.
