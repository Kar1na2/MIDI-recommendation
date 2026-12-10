"""L3 system B: Qwen3-TTS-12Hz-1.7B-CustomVoice, speaker ryan, LLM style prompt (prereg 4b + deviations).
  HF_HOME=<voice_model_cache>/hf /home/usr/venvs/voice-qwen/bin/python -B phase5_voice/l3/render_b.py
Writes <voice_audio>/l3/B/<id>.wav (ignored)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
import torch, soundfile as sf  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

HERE = Path(__file__).resolve().parent
sents = json.loads((HERE / 'test_sentences.json').read_text())
prompts = {p['id']: p['instruct'] for p in json.loads((HERE / 'b_style_prompts.json').read_text())}
out = repo_path('voice_audio', 'l3/B'); out.mkdir(parents=True, exist_ok=True)
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', device_map='cuda:0', dtype=torch.bfloat16)
for i, s in enumerate(sents):
    torch.manual_seed(20261217 + i)
    w, sr = m.generate_custom_voice(text=s['text'], speaker='ryan', language='English', instruct=prompts[s['id']])
    sf.write(out / f"{s['id']}.wav", w[0], sr)
    print(s['id'], round(len(w[0]) / sr, 2), flush=True)
