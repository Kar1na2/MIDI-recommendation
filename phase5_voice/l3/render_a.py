"""L3 system A: plain Kokoro-82M af_heart, default speed, no controls (prereg 4b).
  /home/usr/venvs/voice-kokoro/bin/python -B phase5_voice/l3/render_a.py -> <voice_audio>/l3/A/<id>.wav"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase5_voice.phase0.backbones import kokoro_render as kr  # noqa: E402
import soundfile as sf  # noqa: E402

HERE = Path(__file__).resolve().parent
out = repo_path('voice_audio', 'l3/A'); out.mkdir(parents=True, exist_ok=True)
for s in json.loads((HERE / 'test_sentences.json').read_text()):
    ids, ws, gs, ps = kr.tokenize(s['text'])
    audio, *_ = kr.synth(ids, len(ps))
    sf.write(out / f"{s['id']}.wav", audio, kr.SR)
    print(s['id'], round(len(audio) / kr.SR, 2))
