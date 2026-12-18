"""F3 focus planner candidate: a local open-weight LLM picks the word a speaker would stress (greedy decoding).
  voice-qwen venv: focus_llm.py   -> <voice_data>/f3/focus_llm_dev.json; prints agreement on the 54 dev set-U sentences.
The prompt was written before any dev score. An unusable reply raises; there is no fallback word."""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT))
from phase1_recommendation.paths import repo_path  # noqa: E402
MODEL, REV = 'Qwen/Qwen3-4B-Instruct-2507', 'cdbee75f17c01a7cc42f958dc650907174af0554'
PROMPT = '''Someone says this sentence aloud, once, with no earlier context. Exactly one word gets the strongest stress: the word that carries the point the speaker most wants to make.

Words, numbered:
{numbered}

Reply with the number of that word only.'''
_M = {}


def load():
    if not _M:
        from phase5_voice.phase0.gate0 import set_cache_env
        set_cache_env()
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        _M['tok'] = AutoTokenizer.from_pretrained(MODEL, revision=REV)
        _M['m'] = AutoModelForCausalLM.from_pretrained(MODEL, revision=REV, dtype=torch.bfloat16, device_map='cuda:0').eval()
    return _M


def focus(text):
    import torch
    m = load(); w = text.split(' ')
    msg = [{'role': 'user', 'content': PROMPT.format(numbered='\n'.join(f'{i + 1}. {x}' for i, x in enumerate(w)))}]
    ids = m['tok'].apply_chat_template(msg, add_generation_prompt=True, return_tensors='pt').to('cuda')
    with torch.inference_mode():
        out = m['m'].generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=8, do_sample=False)
    r = m['tok'].decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()
    k = re.fullmatch(r'(\d+)\.?', r)
    if not k or not 1 <= int(k.group(1)) <= len(w):
        raise ValueError(f'focus LLM gave an unusable reply: {r!r}')
    return int(k.group(1)) - 1


if __name__ == '__main__':
    res = []
    for f in ('l3', 'f2'):
        for s in json.loads((ROOT / f'phase5_voice/{f}/test_sentences.json').read_text()):
            if s['set'] == 'U':
                res.append({'set': f, 'id': s['id'], 'pick': focus(s['text']), 'intended': s['focus_index']})
    repo_path('voice_data', 'f3', 'focus_llm_dev.json').write_text(json.dumps(res))
    print('LLM agreement', sum(r['pick'] == r['intended'] for r in res), 'of', len(res))
