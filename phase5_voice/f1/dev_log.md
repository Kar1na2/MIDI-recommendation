# F1 development log (prereg 8d)

Development data only: the 20 1d calibration sentences and the 30 L3 test sentences (dev set:
breaks at word thirds, dev-only rate seed 1; `common.dev_set`). No gate-set audio exists while
this log is open. Numbers per iteration come from `phase5_voice/f1/gate8b_<r>_dev.json` as it
stood after that iteration (overwritten by the next; values copied here) and from
`phase5_voice/f1/calibration_<r>[_dev_*].json`.

Columns: silence error vs inserted (median) | aligner bias mean [95% CI] ms | E_dur (null) |
phrase-rate error | emphasis hits / 30 (Wilson LB) | UTMOS unmarked -> marked (drop) | WER unmarked/marked.

## R-a (Kokoro-82M af_heart)
Calibration (1d item 2 protocol), aligner bias / silence bias at 150 ms:
- trim 30 dB, fade 10 ms (1d values): 98.9 / 35.5 ms (`calibration_ra_dev1.json`)
- trim 20, fade 5: 78.2 / 13.5 (`calibration_ra_dev_t20_f5.json`)
- trim 15, fade 2: 59.9 / -2.0 (`calibration_ra_dev_t15_f2.json`) -> kept as `calibration_ra.json`

Dev iterations (trim 15 / fade 2 throughout):
1. focus +3 st, N +1.0, dur 1.2; every word = unmarked frames x factor: 0.112 | -70.0 [-100.2, -41.6] | 0.101 (0.200) | 0.064 | 9 (0.167) | 4.50 -> 4.27 (-0.234) | 0.021/0.068. Pause gaps shorter than target: phrase-final words lost their pre-pause lengthening.
2. N +2.0, dur 1.25 (1.3 refused by the [0.6, 1.6] cap: 1.3/0.8 = 1.625); phrase-final word = chunk's own prediction / rate: 0.029 | +36.1 [16.8, 54.1] | 0.112 | 0.068 | 10 (0.192) | 4.50 -> 4.38 (-0.120) | 0.021/0.024.
3. phrase-final word = chunk's own prediction at rate 1: 0.001 | +34.0 [15.2, 51.8] | 0.125 | 0.073 | 12 (0.246) | 4.50 -> 4.42 (-0.088) | 0.021/0.014. Bias depends on the NEXT phrase's rate (next 0.8: gap - inserted ~+150 ms; next 1.25: ~+45): the rate-scaled leading pad token adds quiet onset.
4. + non-focus words F0 -2 st, N -1.0 (deaccenting; total per frame stays within +/-3 st; registered in 8e before any gate render): 0.029 | +32.9 [14.7, 50.4] | 0.123 | 0.078 | 15 (0.332) | 4.50 -> 4.40 (-0.108) | 0.021/0.020.
5. Edge pad tokens of each chunk keep the chunk's own prediction (not / rate): 0.029 | +17.9 [1.8, 34.1] | 0.133 | 0.085 | 16 (0.361) | 4.50 -> 4.43 (-0.079) | 0.021/0.026.
6. Words next to a pause (pre-pause final, post-pause initial) = chunk's own prediction at rate 1; sentence-final word back to unmarked x factor: 0.030 | +17.7 [1.8, 33.6] | 0.131 | 0.096 | 17 (0.392) | 4.50 -> 4.43 (-0.070) | 0.021/0.014.
7. Trailing , ; : stripped from a chunk followed by a pause (the pause is the silence): 0.030 | +16.9 [0.2, 33.5] (150: +4.0, 400: +29.9) | 0.131 | 0.096 | 17 (0.392) | 4.50 -> 4.43 (-0.078) | 0.021/0.014. Gap - inserted still depends on neighbouring phrase rates (next 1.25: ~+32 to +70 ms; next 0.8: ~+75 to +116 ms) although the edge words and pads are now rendered as in calibration; the residual looks like MMS_FA behaviour, not audio at the edge.

## R-b (Qwen3-TTS-12Hz-1.7B-CustomVoice, ryan)
0. Calibration, trim 30 dB / fade 10 ms: aligner bias ~500 ms at every length (`calibration_rb_dev_t30_f10.json`). Raw chunks of 5-11 words are 3.5-8.4 s long: Qwen3 adds 1-5 s of noise/breath at -40..-60 dBFS before and after the words, above the trim threshold.
   Fix (registered in 8e): cut outside [first MMS_FA word start - 100 ms, last word end + 100 ms] before the energy trim; trim 15 dB, fade 2 ms. Calibration: aligner bias 96.7 ms at 150, silence bias +2.0 (`calibration_rb_dev_t15_f2_m100.json` -> `calibration_rb.json`).
1. Cue wording as registered in 8d ("Speak slowly." / "Speak at a natural, steady pace." / "Speak quickly."; "Put strong stress on the word '<word>'." + capitals): 0.062 | +0.6 [-14.6, 14.6] | E_dur 0.223 (null 0.200; not gating for R-b) | 0.208 | 3 (0.035) | 3.92 -> 3.67 (-0.257) | 0.045/0.060. Fails rate (0.208 > 0.20) and emphasis (3/30, measured focus F0 rise median +1.2 st).

## R-a, continued
8. Trim 20 dB, fade 5 ms (calibration `calibration_ra_dev_t20_f5.json` -> `calibration_ra.json`; aligner bias 78.2 ms at 150, silence bias +13.5): 0.048 | +14.4 [-1.6, 30.7] (150: +0.4, 400: +28.5) | 0.135 | 0.094 | 20 (0.488) | 4.50 -> 4.43 (-0.073) | 0.021/0.016.

R-a FROZEN after iteration 8 (settings below, commit = the "F1 freeze R-a" commit). Dev pause
criterion (ii) still fails (CI upper 30.7 > 25): the 400 ms pauses read ~+28 ms long on the dev
set, whose breaks are at word thirds, not natural junctures. Further tuning stopped: what remains
is MMS_FA behaviour, and chasing it on dev data would be searching for a pass.
Frozen R-a settings: trim 20 dB, fade 5 ms, focus +3.0 st, focus N +2.0, focus duration x1.25,
non-focus F0 -2.0 st, non-focus N -1.0; 8e items (1)-(4).

## R-b, continued
2. Stronger wording (0.8 "Speak very slowly, drawing the words out."; 1.25 "Speak very quickly, rushing the words."; emphasis "Say the word '<word>' much louder, higher and longer than the other words, with strong emphasis."): 0.062 | +7.2 [-8.5, 21.6] | E_dur 0.246 | 0.245 | 3 (0.035) | 3.92 -> 3.58 (-0.348) | 0.045/0.071. Worse on rate and MOS; emphasis unchanged (focus F0 rise +5.7 st, but the whole phrase rises with it).

R-b FROZEN with the 8d wording (iteration 1, best on dev), trim 15 dB, fade 2 ms, margin 100 ms.
Dev predicts a fail on emphasis and phrase rate; R-b is still scored on the gate set as 8b requires.
R-a was frozen and gate-scored before this (gate set rendered only from frozen commits).

## Disclosures from the F1 verifier (written after the gate results; no number changed)
1. R-a gate audio was rendered from 65dc250 (calibration re-run with the frozen code), not from
   the freeze commit 28aa18e; code and settings are identical, only `calibration_ra.json` was
   regenerated (8e: calibration re-run whenever trim/fade change).
2. R-b dev iteration 2 ran (and was discarded) after R-a's gate result was committed; no R-b
   gate audio existed then; R-b was frozen at the registered 8d wording.
3. `calibration_rb.json` was regenerated after the R-b freeze without a commit; byte-identical.
4. 8d's heading says ~11:40 KST; its commit is 11:22 KST (order unchanged).
5. The silence criterion is nearly built in (exact-zero inserts); the aligner-bias CI is the
   binding pause test. R-a's 150 ms pauses alone read -28.7 ms; the 40-pause mean -13.8 passes.
   On dev the R-a bias was +14.4 [-1.6, 30.7] (fail); on the gate set it is negative. The E_dur
   null (0.200) follows from the factor plan.
