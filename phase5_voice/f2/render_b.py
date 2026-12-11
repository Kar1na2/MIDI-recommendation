"""F2 system B and B-unmarked (prereg 8g): Qwen3-TTS-12Hz-1.7B-CustomVoice, speaker ryan, bf16.
  /home/usr/venvs/voice-qwen/bin/python -B phase5_voice/f2/render_b.py
B: instruct = LLM style prompt (phase5_voice/f2/b_style_prompts.json), seed 20261229 + i.
B-unmarked: instruct=None, seed 20261230 + i. Audio -> <voice_audio>/f2/{B,Bu}/<id>.wav (ignored).
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from phase1_recommendation.paths import repo_path  # noqa: E402
from phase5_voice.phase0.gate0 import set_cache_env  # noqa: E402
set_cache_env()
import torch, soundfile as sf  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

sents = json.loads((HERE / 'test_sentences.json').read_text())
prompts = {p['id']: p['instruct'] for p in json.loads((HERE / 'b_style_prompts.json').read_text())}
if set(prompts) != {s['id'] for s in sents}:
    raise RuntimeError('style prompts do not cover the test set exactly')
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', device_map='cuda:0', dtype=torch.bfloat16)
for name, seed0, instr in (('B', 20261229, lambda s: prompts[s['id']]), ('Bu', 20261230, lambda s: None)):
    out = repo_path('voice_audio', 'f2', name); out.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(sents):
        torch.manual_seed(seed0 + i)
        w, sr = m.generate_custom_voice(text=s['text'], speaker='ryan', language='English', instruct=instr(s))
        sf.write(out / f"{s['id']}.wav", w[0], sr)
        print(name, s['id'], round(len(w[0]) / sr, 2), flush=True)
