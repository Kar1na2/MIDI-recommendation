# F3 development log (D11)
Development only: the 60 F2 sentences, already scored in F2. Nothing here is a confirmatory result.

## Emotion transfer from the Qwen3 style prompt to R-a
Method (`transfer.py`, `product.py`): measure prompted minus unprompted Qwen3 audio of the same sentence (rate, median F0,
F0 range, level, third-octave spectrum) and apply a scaled copy to R-a. Emphasis = frozen F1 settings. The F0 cap of
+/-3 st per frame covers emotion plus emphasis. Scales are in the order rate, F0, range, level, EQ.
Scores from `dev_score.py` (rows in `<voice_data>/f3/dev_scores.jsonl`, ignored). Direction is against R-a unmarked (A).
F2 reference: prompted Qwen3 arousal 48/56, given-word focus 2/24, UTMOS 3.74; F2 EARS layer 37/56, 12/24, 4.47.

| Variant | Scales | Arousal /56 | Valence /47 | Given-word focus /24 | Set U focus /36 | UTMOS |
|---|---|---|---|---|---|---|
| none | 0,0,0,0,0 | 29 | 23 | 13 | 3 | 4.459 |
| t1 | 1,1,1,1,0 | 41 | 24 | 9 | 2 | 4.449 |
| t2 | 1,1,1,1,1 | 47 | 25 | 7 | 2 | 4.396 |
| eqonly | 0,0,0,0,1 | 41 | 26 | 12 | 3 | 4.408 |
| a | 1,0.3,0.5,1,1 | 45 | 23 | 9 | 1 | 4.399 |
| b | 1,0,0,1,1 | 44 | 23 | 14 | 2 | 4.399 |
| c | 0.5,0.3,0,1,1.5 | 43 | 24 | 10 | 4 | 4.321 |
| d | 0.5,0.5,0,1,1 | 45 | 24 | 7 | 3 | 4.404 |
| e | 1,0.2,0,1,1.5 | 46 | 23 | 13 | 2 | 4.308 |
| g | 0,0.3,0,1,1 | 42 | 25 | 9 | 4 | 4.406 |

Reading: copying Qwen3's pitch shift uses up the pitch cap and costs emphasis. The spectrum shape carries much of the arousal.
Ten variants were tried on the same 60 sentences, so differences of 1-3 items are within noise and the best row is optimistic.
WER of the chosen variant e: 0.0041 (A 0.0027), inside the +2 point limit.
Valence direction stays near chance (23-26 of 47) in every variant.

## Focus planner, set U (word not given), 54 dev sentences (18 L3 + 36 F2)
4c LibriTTS model 7/54; last content word 6/54; local LLM Qwen3-4B-Instruct-2507 (revision cdbee75f) 6/54
(`<voice_data>/f3/focus_llm_dev.json`). Chosen by the 8h rule: 4c. None is clearly better than picking a word at random
(about 1 in 12). So automatic word choice does not work yet; the reliable use is a focus word given by the caller.

## Product pipeline (frozen at the commit that adds this section)
`synth.py` (command line) and `api.py` (POST /synthesize) run: phrases and focus -> Qwen3 with and without the style prompt ->
measured difference -> R-a. One sentence takes about 80 s, mostly loading models in separate environments.
- Without a style prompt from the caller, one of 24 fixed prompts is used (`style_table.json`, nearest valence/arousal); the
  neutral cell applies no emotion. Writing prompts with the local LLM was dropped: loading it took over 7 minutes.
- F4 gives D the same per-sentence prompts as B, so F4 does not test the fixed table.
- The Qwen3 difference comes from one draw of each render, so it is noisy for a single sentence. In the first smoke test
  (arousal +0.6) it made the speech slower and lower, the wrong way.
