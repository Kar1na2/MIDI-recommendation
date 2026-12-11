"""F1 renderer gate (prereg 8b, 8d): shared plan, caps, pause mapping and chunk joining.
Pure numpy; importable from every voice venv. Caps raise instead of clipping silently, except the
pitch cap, which 8d registers as "summed then clipped" to +/-3 st.
"""
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

RATES = (0.8, 1.0, 1.25)
PAUSE_B1_MS, PAUSE_B2_MS = 150.0, 400.0      # aligner units (8b -> 1d items 1, 3)
FLOOR_MS = 50.0
ST_CAP = 3.0
DUR_CAP = (0.6, 1.6)
N_CAP = (0.0, 2.0)
FOCUS_DUR_MAX = 1.3
TRIM_DB_RANGE = (15.0, 40.0)
FADE_MS_RANGE = (2.0, 10.0)
CAL_LENGTHS = [100, 150, 250, 400, 700]
CAL_SPLIT = 5


def settings(renderer):
    s = json.loads((HERE / 'settings.json').read_text())[renderer]
    check_settings(s)
    return s


def check_settings(s):
    if not (TRIM_DB_RANGE[0] <= s['trim_db'] <= TRIM_DB_RANGE[1]):
        raise ValueError(f"trim_db {s['trim_db']} outside {TRIM_DB_RANGE}")
    if not (FADE_MS_RANGE[0] <= s['fade_ms'] <= FADE_MS_RANGE[1]):
        raise ValueError(f"fade_ms {s['fade_ms']} outside {FADE_MS_RANGE}")
    if 'focus_st' in s and not (0 <= s['focus_st'] <= ST_CAP):
        raise ValueError(f"focus_st {s['focus_st']} outside [0, {ST_CAP}]")
    if 'focus_n' in s and not (N_CAP[0] <= s['focus_n'] <= N_CAP[1]):
        raise ValueError(f"focus_n {s['focus_n']} outside {N_CAP}")
    if 'other_st' in s and not (OTHER_ST_RANGE[0] <= s['other_st'] <= OTHER_ST_RANGE[1]):
        raise ValueError(f"other_st {s['other_st']} outside {OTHER_ST_RANGE}")
    if 'other_n' in s and not (OTHER_N_RANGE[0] <= s['other_n'] <= OTHER_N_RANGE[1]):
        raise ValueError(f"other_n {s['other_n']} outside {OTHER_N_RANGE}")
    if 'align_margin_ms' in s and not (0 <= s['align_margin_ms'] <= 200):
        raise ValueError(f"align_margin_ms {s['align_margin_ms']} outside [0, 200]")
    if 'focus_dur' in s and not (1.0 <= s['focus_dur'] <= FOCUS_DUR_MAX):
        raise ValueError(f"focus_dur {s['focus_dur']} outside [1, {FOCUS_DUR_MAX}]")


# ---------- sets ----------
def gate_set():
    g = json.loads((HERE / 'gate_sentences.json').read_text())['sentences']
    R = json.loads((HERE / 'gate_rates.json').read_text())['rates']
    return [make_item(s['id'], s['text'], s['b1'], s['b2'], s['focus'] - 1, R[s['id']]) for s in g]


def dev_set():
    """L3 test sentences (already scored in Lite) as development data: breaks at thirds, focus as
    given, rates drawn with a dev-only seed (not the registered one)."""
    S = json.loads((ROOT / 'phase5_voice' / 'l3' / 'test_sentences.json').read_text())
    rng = np.random.default_rng(1)
    out = []
    for s in S:
        n = len(s['text'].split())
        b1, b2 = int(round(n / 3)), int(round(2 * n / 3))
        out.append(make_item(s['id'], s['text'], b1, b2, s['focus_index'],
                             [float(x) for x in rng.permutation(RATES)]))
    return out


def calib_set():
    return json.loads((ROOT / 'phase5_voice' / 'l3' / 'gate0_fresh_sentences.json').read_text())['calibration']


def make_item(sid, text, b1, b2, focus0, rates):
    """b1, b2: 1-indexed word after which the break falls; focus0: 0-indexed word."""
    words = text.split()
    n = len(words)
    if not (b1 >= 1 and b2 > b1 and n > b2):
        raise ValueError(f'{sid}: bad breaks {b1}, {b2} for {n} words')
    if sorted(rates) != sorted(RATES):
        raise ValueError(f'{sid}: rates {rates} are not a permutation of {RATES}')
    if not 0 <= focus0 < n:
        raise ValueError(f'{sid}: focus {focus0}')
    bounds = [0, b1, b2, n]
    phrases = [{'start': bounds[j], 'end': bounds[j + 1], 'rate': float(rates[j]),
                'pause_target_ms': [PAUSE_B1_MS, PAUSE_B2_MS, 0.0][j]} for j in range(3)]
    return {'id': sid, 'text': text, 'words': words, 'focus': focus0, 'phrases': phrases}


def word_factors(item, focus_dur):
    """Per-word duration factor = (1 / phrase rate) x (focus_dur on the focus word)."""
    if not 1.0 <= focus_dur <= FOCUS_DUR_MAX:
        raise ValueError(f'focus_dur {focus_dur}')
    f = []
    for p in item['phrases']:
        for k in range(p['start'], p['end']):
            v = (1.0 / p['rate']) * (focus_dur if k == item['focus'] else 1.0)
            if not DUR_CAP[0] <= v <= DUR_CAP[1]:
                raise ValueError(f'duration factor {v} outside {DUR_CAP}')
            f.append(v)
    return f


# ---------- pitch / energy curves ----------
def ramp_curve(T, a, b, value, ramp=2):
    """Per-frame curve: `value` on frames [a, b) with `ramp`-frame linear ramps inside the span."""
    c = np.zeros(T)
    if b <= a:
        return c
    k = np.arange(a, b)
    w = np.minimum(np.minimum(k - a + 1, b - k) / float(ramp), 1.0)
    c[a:b] = value * w
    return c


def st_total(focus_curve_st, global_st=0.0):
    """Registered pitch cap (1c, 8d): focus plus utterance-level shift, summed, clipped to +/-3 st."""
    return np.clip(np.asarray(focus_curve_st, float) + float(global_st), -ST_CAP, ST_CAP)


OTHER_ST_RANGE = (-3.0, 0.0)
OTHER_N_RANGE = (-2.0, 0.0)


def other_n_curve(T, a, b, other_n, ramp=2):
    """other_n on every frame outside the focus span [a, b), ramping back to 0 inside it."""
    if not OTHER_N_RANGE[0] <= other_n <= OTHER_N_RANGE[1]:
        raise ValueError(f'non-focus N offset {other_n} outside {OTHER_N_RANGE}')
    return np.full(T, float(other_n)) - ramp_curve(T, a, b, other_n, ramp)


def n_curve(T, a, b, n_off, ramp=2):
    if not N_CAP[0] <= n_off <= N_CAP[1]:
        raise ValueError(f'N offset {n_off} outside {N_CAP}')
    return ramp_curve(T, a, b, n_off, ramp)


# ---------- pauses ----------
def load_calib(renderer):
    return json.loads((HERE / f'calibration_{renderer}.json').read_text())


def inserted_for(target_ms, calib):
    """1d item 3 with this renderer's F1 calibration: target - aligner bias (linear interpolation,
    constant beyond the ends), floor 50 ms."""
    if target_ms <= 0:
        return 0.0
    Ls = sorted(int(k) for k in calib['lengths'])
    bias = np.interp(target_ms, Ls, [calib['lengths'][str(L)]['aligner_bias_ms'] for L in Ls])
    return float(max(FLOOR_MS, target_ms - bias))


# ---------- chunk joining ----------
def frames_db(x, sr, ms=10.0):
    w = int(round(ms / 1000 * sr))
    n = max(1, len(x) // w)
    fr = x[:n * w].reshape(n, w).astype(np.float64)
    return 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12), w


def trim_edges(x, spans, sr, trim_db, fade_ms):
    """Trim leading/trailing 10 ms frames <= (median dB of frames inside word spans) - trim_db,
    then linear fades of fade_ms. spans in samples. Returns audio and spans shifted/clipped."""
    db, w = frames_db(x, sr)
    c = (np.arange(len(db)) + 0.5) * w
    inw = np.zeros(len(db), bool)
    for s, e in spans:
        inw |= (c >= s) & (c < e)
    if not inw.any():
        raise ValueError('no frame inside any word span')
    thr = np.median(db[inw]) - trim_db
    loud = np.where(db > thr)[0]
    a = int(loud[0] * w)
    b = min(len(x), int((loud[-1] + 1) * w))
    y = x[a:b].astype(np.float32).copy()
    f = min(int(round(fade_ms / 1000 * sr)), len(y) // 2)
    if f > 0:
        y[:f] *= np.linspace(0, 1, f, dtype=np.float32)
        y[len(y) - f:] *= np.linspace(1, 0, f, dtype=np.float32)
    return y, [(max(0, s - a), min(len(y), e - a)) for s, e in spans]


def join(chunks, pauses_ms, sr):
    """chunks: list of float32 arrays; pauses_ms: silence after each chunk (exact zeros)."""
    if len(pauses_ms) != len(chunks):
        raise ValueError('one pause per chunk (0 after the last)')
    out = []
    for c, p in zip(chunks, pauses_ms):
        out.append(np.asarray(c, np.float32))
        n = int(round(p / 1000 * sr))
        if n:
            out.append(np.zeros(n, np.float32))
    return np.concatenate(out)
