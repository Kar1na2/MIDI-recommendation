"""F1 renderer R-b (prereg 8a, 8d): Qwen3-TTS-12Hz-1.7B-CustomVoice, speaker ryan, cue-driven.
  HF_HOME=phase5_voice/model_cache/hf /home/usr/venvs/voice-qwen/bin/python -B phase5_voice/f1/rb.py calib|dev|gate
Writes raw generations to <voice_audio>/f1/rb/<set>/raw/ (ignored); phase5_voice/f1/assemble.py
(voice-eval venv) trims chunk edges on MMS_FA spans and joins them with exact silence.
"""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
from phase1_recommendation.paths import repo_path  # noqa: E402
import common as C  # noqa: E402
from phase5_voice.phase0.gate0 import set_cache_env  # noqa: E402
set_cache_env()
import torch, soundfile as sf  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

MODEL = 'Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice'
SPEAKER = 'ryan'
_M = {}


def model():
    if not _M:
        _M['m'] = Qwen3TTSModel.from_pretrained(MODEL, device_map='cuda:0', dtype=torch.bfloat16)
    return _M['m']


def gen(text, instruct, seed):
    torch.manual_seed(seed)
    w, sr = model().generate_custom_voice(text=text, speaker=SPEAKER, language='English', instruct=instruct)
    return w[0], sr


def cap_word(w):
    core = ''.join(ch for ch in w if ch.isalpha() or ch == "'")
    return w.replace(core, core.upper(), 1)


def phrase_cue(item, j, S):
    p = item['phrases'][j]
    ws = item['words'][p['start']:p['end']]
    if p['pause_target_ms'] > 0:      # pause rendered as silence (as R-a)
        ws = ws[:-1] + [ws[-1].rstrip(',;:')]
    ins = [S['pace'][str(p['rate'])]]
    if p['start'] <= item['focus'] < p['end']:
        k = item['focus'] - p['start']
        word = ''.join(ch for ch in ws[k] if ch.isalpha() or ch == "'")
        ws = ws[:k] + [cap_word(ws[k])] + ws[k + 1:]
        ins.append(S['emphasis'].format(word=word))
    return ' '.join(ws), ' '.join(ins)


def run_set(name):
    S = C.settings('rb')
    items = {'dev': C.dev_set, 'gate': C.gate_set, 'calib': None}[name]
    raw = repo_path('voice_audio', 'f1', 'rb', name, 'raw'); raw.mkdir(parents=True, exist_ok=True)
    meta = {'renderer': 'rb', 'set': name, 'settings': S, 'model': MODEL, 'speaker': SPEAKER,
            'commit': subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=HERE, capture_output=True, text=True).stdout.strip(),
            'items': {}}
    if name == 'calib':
        for i, t in enumerate(C.calib_set()):
            w = t.split()
            for j, part in enumerate((w[:C.CAL_SPLIT], w[C.CAL_SPLIT:])):
                a, sr = gen(' '.join(part), None, 20261228 + 10 * i + j)
                sf.write(raw / f'c{i:02d}_p{j}.wav', a, sr)
    else:
        for i, it in enumerate(items()):
            a, sr = gen(it['text'], None, 20261227 + i)
            sf.write(raw / f"{it['id']}_unmarked.wav", a, sr)
            cues = []
            for j in range(3):
                text, ins = phrase_cue(it, j, S)
                a, sr = gen(text, ins, 20261228 + 10 * i + j)
                sf.write(raw / f"{it['id']}_p{j}.wav", a, sr)
                cues.append({'text': text, 'instruct': ins})
            meta['items'][it['id']] = {'cues': cues}
            print(it['id'], flush=True)
    (raw / 'meta.json').write_text(json.dumps(meta, indent=1))


if __name__ == '__main__':
    run_set(sys.argv[1])
