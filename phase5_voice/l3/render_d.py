"""L3 systems D and D0: section 1c renderer from phase5_voice/l3/plans.json.
  /home/usr/venvs/voice-kokoro/bin/python -B phase5_voice/l3/render_d.py
-> <voice_audio>/l3/{D,D0}/<id>.wav and <voice_data>/l3/render_{D,D0}.json (model spans, peaks)."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
from phase1_recommendation.paths import repo_path  # noqa: E402
import soundfile as sf  # noqa: E402
from renderer import render, inserted_for, SR  # noqa: E402

plans = json.loads((HERE / 'plans.json').read_text())
for name in ('D', 'D0'):
    out = repo_path('voice_audio', f'l3/{name}'); out.mkdir(parents=True, exist_ok=True); meta = {}
    for sid, plan in plans[name].items():
        p = dict(plan)
        # prereg 1d item 3: planner pause targets (150/400 ms) are aligner units -> calibrated silence
        p['chunks'] = [{**c, 'pause_ms': inserted_for(c['pause_ms'])} for c in plan['chunks']]
        if p.get('focus'):
            p['focus'] = {k: p['focus'][k] for k in ('index', 'st', 'db')}
        x, spans, peak = render(p)
        sf.write(out / f'{sid}.wav', x, SR)
        meta[sid] = {'model_spans': spans, 'peak_before_guard': peak, 'dur_s': len(x) / SR}
    repo_path('voice_data', 'l3').mkdir(parents=True, exist_ok=True)
    repo_path('voice_data', f'l3/render_{name}.json').write_text(json.dumps(meta))
    print(name, len(meta), 'clip-guarded', sum(m['peak_before_guard'] > 0.99 for m in meta.values()))
