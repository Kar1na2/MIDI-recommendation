"""F3 dev: render the 60 F2 sentences (F2 focus and breaks, no song rate) for named scale sets. voice-kokoro venv.
  dev_render.py name=rate,f0,range,level,eq ...   -> <voice_audio>/f3dev/<name>/"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
from phase1_recommendation.paths import repo_path  # noqa: E402
import product as P  # noqa: E402
import torch, soundfile as sf  # noqa: E402
S = P.C.settings('ra'); cal = P.C.load_calib('ra')
plans = json.loads((HERE.parent / 'f2/plans.json').read_text())['plans']['song']
D = json.loads(repo_path('voice_data', 'f3', 'dev_deltas.json').read_text())
for a in sys.argv[1:]:
    name, v = a.split('='); E = dict(zip(('rate', 'f0', 'range', 'level', 'eq'), map(float, v.split(',')), strict=True))
    out = repo_path('voice_audio', 'f3dev', name); out.mkdir(parents=True, exist_ok=True); clip = fr = pk = 0
    for i, (sid, p) in enumerate(plans.items()):
        torch.manual_seed(20261231 + i)
        x, info = P.render(p, D[sid], E, S, cal)
        clip += info['st_clipped_frames']; fr += info['frames']; pk += info['peak_limited']
        sf.write(out / f'{sid}.wav', x, P.SR)
    print(name, E, 'clipped frames', round(clip / fr, 3), 'peak limited', pk, flush=True)
