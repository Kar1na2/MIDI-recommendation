"""F3 (D11): what the Qwen3 style prompt changed, measured as prompted minus unprompted Qwen3 audio
of the same sentence. Utterance-level deltas: log speech rate, median F0 (st), log F0-range ratio, level (dB) and
the long-term spectrum shape (third-octave bands, dB, mean-removed)."""
import numpy as np

BANDS = [125 * 2 ** (k / 3) for k in range(0, 19)]   # 125 Hz .. 8 kHz


def describe(x, sr, span):
    """x mono; span = (first word start, last word end) in seconds from the forced alignment."""
    import parselmouth
    x = np.asarray(x, np.float64)
    y = x[int(span[0] * sr):int(span[1] * sr)]
    if len(y) < sr // 4:
        raise ValueError('speech span shorter than 250 ms')
    f = parselmouth.Sound(y, sr).to_pitch_ac(time_step=0.01, pitch_floor=65, pitch_ceiling=500).selected_array['frequency']
    v = f[f > 0]
    if len(v) < 10:
        raise ValueError('fewer than 10 voiced frames')
    st = 12 * np.log2(v / 100)
    w, h = int(0.02 * sr), int(0.01 * sr)
    fr = np.lib.stride_tricks.sliding_window_view(y, w)[::h]
    db = 10 * np.log10((fr ** 2).mean(1) + 1e-12)
    loud = db > np.percentile(db, 95) - 30
    n = 2048
    S = np.zeros(n // 2 + 1)
    for a in range(0, len(y) - n, n // 2):
        S += np.abs(np.fft.rfft(y[a:a + n] * np.hanning(n))) ** 2
    q = np.fft.rfftfreq(n, 1 / sr)
    b = np.array([10 * np.log10(S[(q >= c / 2 ** (1 / 6)) & (q < c * 2 ** (1 / 6))].mean() + 1e-12) for c in BANDS])
    return {'dur_s': float(span[1] - span[0]), 'f0_med_st': float(np.median(st)),
            'f0_range_st': float(np.percentile(st, 90) - np.percentile(st, 10)),
            'level_db': float(np.median(db[loud])), 'ltas_db': [float(z) for z in b]}


def delta(prompted, plain):
    l = np.array(prompted['ltas_db']) - np.array(plain['ltas_db'])
    return {'log_rate': float(np.log(plain['dur_s'] / prompted['dur_s'])),
            'f0_st': prompted['f0_med_st'] - plain['f0_med_st'],
            'log_range': float(np.log(prompted['f0_range_st'] / plain['f0_range_st'])),
            'level_db': prompted['level_db'] - plain['level_db'], 'eq_db': [float(z) for z in l - l.mean()]}


def eq(x, sr, gains_db, scale=1.0, cap=12.0):
    """Zero-phase EQ from third-octave gains (dB), capped, level (RMS) preserved."""
    X = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / sr)
    g = np.interp(np.log2(np.maximum(q, 20)), np.log2(BANDS), np.clip(np.array(gains_db) * scale, -cap, cap))
    y = np.fft.irfft(X * 10 ** (g / 20), len(x))
    return (y * np.sqrt((np.asarray(x, float) ** 2).mean() / ((y ** 2).mean() + 1e-20))).astype(np.float32)
