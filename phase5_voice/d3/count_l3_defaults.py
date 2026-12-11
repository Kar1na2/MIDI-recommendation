"""D3: count the items hit by the L3 defaults the audit found, plus the Gate 0 run 2 medians and
the D0 F0-maximum counts the log quotes. Read-only (imports l3 code, changes nothing). Repo root:
  /home/usr/venvs/voice-eval/bin/python -B phase5_voice/d3/count_l3_defaults.py
-> phase5_voice/d3/l3_default_counts.json (sentence ids and counts only)"""
import csv, io, json, statistics, subprocess, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R), str(R / 'phase5_voice/l2'), str(R / 'phase5_voice/l3')]
from phase1_recommendation.paths import repo_path  # noqa: E402
import cmudict  # noqa: E402
from textfeat import tok  # noqa: E402
import evaluate as ev  # noqa: E402
import gate0_fresh as g0  # noqa: E402
from gate0_1c import segments  # noqa: E402
import soundfile as sf  # noqa: E402

S = ev.SENTS; cmu = cmudict.dict(); plans = json.loads((R / 'phase5_voice/l3/plans.json').read_text())
out = {'d3': 'phase5_voice.md "D3 audit fixes"'}
# evaluate.py:38 letter-count fallback (same token rule as phones())
fb = [(s['id'], k) for s in S for k, w in enumerate(s['text'].split()) if tok(w).strip("'") not in cmu]
out['letter_fallback'] = {'tokens_total': sum(len(s['text'].split()) for s in S), 'tokens_hit': len(fb), 'rows': fb}
# evaluate.py:130-132 partial z-score mean
pz = {}
for n in ('A', 'B', 'D', 'D0'):
    M = {r['id']: r for r in json.loads(repo_path('voice_data', f'l3/measures_{n}.json').read_text())}
    miss = {k: sum(p[k] is None for s in S for p in M[s['id']]['parts']) for k in ('dur_per_phone', 'f0_max_st', 'rms_db')}
    dropped = sum(not (np.isfinite(np.array([np.nan if p[k] is None else p[k] for p in M[s['id']]['parts']], float)).sum() >= 2
                       and np.nanstd(np.array([np.nan if p[k] is None else p[k] for p in M[s['id']]['parts']], float)) > 0)
                  for s in S for k in ('dur_per_phone', 'f0_max_st', 'rms_db'))
    focus_partial = [s['id'] for s in S if any(M[s['id']]['parts'][s['focus_index']][k] is None for k in ('f0_max_st', 'rms_db'))]
    argmax_partial = []
    for s in S:
        am = int(np.argmax(ev.prominence(M[s['id']]['parts'])))
        if any(M[s['id']]['parts'][am][k] is None for k in ('f0_max_st', 'rms_db')):
            argmax_partial.append({'id': s['id'], 'argmax': am, 'focus_index': s['focus_index']})
    pz[n] = {'words_missing': miss, 'utterance_measures_dropped': dropped, 'intended_focus_word_partial': focus_partial,
             'argmax_word_partial': argmax_partial}
    if n == 'D0':  # F0-maximum check quoted in the L3 log
        f0arg = {s['id']: int(np.nanargmax([np.nan if p['f0_max_st'] is None else p['f0_max_st'] for p in M[s['id']]['parts']])) for s in S}
        pz[n]['f0max_is_intended_focus'] = {g: sum(f0arg[s['id']] == s['focus_index'] for s in S if s['set'] == g) for g in 'UM'}
        pz[n]['f0max_is_planned_focus_U'] = sum(f0arg[s['id']] == plans['D0'][s['id']]['focus']['index'] for s in S if s['set'] == 'U')
out['partial_z'] = pz
# evaluate.py:167-170 Gate 4 skips model spans <= 0
g4 = {}
for n in ('D', 'D0'):
    rend = json.loads(repo_path('voice_data', f'l3/render_{n}.json').read_text())
    meas = {r['id']: r for r in json.loads(repo_path('voice_data', f'l3/measures_{n}.json').read_text())}
    sp = [(mb - ma) for sid in plans[n] for _, (ma, mb) in zip(meas[sid]['spans'], rend[sid]['model_spans'])]
    g4[n] = {'words': len(sp), 'skipped_t_le_0': sum(t <= 0 for t in sp)}
out['gate4_skip'] = g4
# gate0_fresh.py:71 stretch only inside one speech segment
tg = json.loads((g0.DAT / 'targets.json').read_text()); al = json.loads((g0.DAT / 'align_pass1.json').read_text())
need_n = skip = 0
for i in range(len(g0.SENTS)):
    x, sr = sf.read(g0.wav('pass1', i), dtype='float32')
    need = {k for k, (w, t) in enumerate(zip(al[i], tg[i]['words'])) if abs((w['end'] - w['start']) * 1000 - t['target_ms']) / t['target_ms'] > 0.20}
    inside = set()
    for kind, a, b in segments(x):
        if kind == 'sp':
            inside |= {k for k in need if a / sr <= al[i][k]['start'] and al[i][k]['end'] <= b / sr}
    need_n += len(need); skip += len(need - inside)
out['gate0_fresh_stretch'] = {'words_total': sum(len(t['words']) for t in tg), 'words_needing_stretch': need_n, 'skipped_cross_segment': skip}
# Gate 0 run 2 (overwritten by run 3): medians from the e4e01e8 per-word CSV
rows = [r for r in csv.DictReader(io.StringIO(subprocess.run(['git', 'show', 'e4e01e8:phase5_voice/phase0/gate0_words.csv'], cwd=R, capture_output=True, text=True, check=True).stdout)) if r['backbone'] == 'kokoro1c']
summ = json.loads(subprocess.run(['git', 'show', 'e4e01e8:phase5_voice/phase0/gate0_summary.json'], cwd=R, capture_output=True, text=True, check=True).stdout)['kokoro1c']
r2 = json.loads((R / 'phase5_voice/l3/gate0_run2_silence.json').read_text())
out['gate0_run2'] = {'summary_e4e01e8_kokoro1c': summ,
                     'csv_median_word_rel_err': statistics.median(abs(float(r['observed_ms']) - float(r['target_ms'])) / float(r['target_ms']) for r in rows if r['kind'] == 'word'),
                     'csv_median_pause_rel_err': statistics.median(abs(float(r['observed_ms']) - float(r['target_ms'])) / float(r['target_ms']) for r in rows if r['kind'] == 'pause'),
                     'silence_1b': r2['gate0_1b'],
                     'silence_median_recomputed': statistics.median(r['rel_err'] for r in r2['controlled']['rows'])}
(R / 'phase5_voice/d3/l3_default_counts.json').write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out, indent=1)[:4000])
