"""Where to cut a song that has no replay data (no YouTube "Most replayed" peak).

This is not viral evidence and is labelled as such (timestamp_method
"structural_section"). It picks the first full statement of the song's main
repeated section: the stretch whose harmony (chroma) recurs most strongly
elsewhere in the track, which is usually the main theme or chorus that
listeners recognise. Only windows at the song's typical loudness count, so a
quiet intro is never picked, and the start snaps to the nearest section
boundary. A track with no section that stands out (uniform ambient) gets the
first full-level stretch after its intro, and the detail says so. Loudness alone
never picks the cut.
"""
import subprocess

RATE = 11025
HOP = RATE // 4          # 0.25 s frames
N_FFT = 4096
SMOOTH = 8               # 2 s chroma smoothing
MAX_SECONDS = 360
REPEAT_PROMINENCE = .08  # repeat score above the track's typical self-similarity


def _decode(path):
    import numpy as np
    pcm = subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file", "-i", str(path),
         "-t", str(MAX_SECONDS), "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1"],
        timeout=120)
    return np.frombuffer(pcm, dtype="<f4")


def features(samples):
    """Smoothed, unit-length chroma and frame RMS. numpy only (no Numba)."""
    import numpy as np
    frames = 1 + (len(samples) - N_FFT) // HOP
    if frames < 8:
        return np.zeros((0, 12)), np.zeros(0)
    index = np.arange(N_FFT)[None, :] + HOP * np.arange(frames)[:, None]
    chunk = samples[index] * np.hanning(N_FFT)[None, :]
    rms = np.sqrt(np.mean(samples[index] ** 2, axis=1))
    spectrum = np.abs(np.fft.rfft(chunk, axis=1))
    freqs = np.fft.rfftfreq(N_FFT, 1 / RATE)
    band = (freqs >= 55) & (freqs <= 4000)
    pitch = np.round(12 * np.log2(freqs[band] / 440)).astype(int) % 12
    chroma = np.zeros((frames, 12))
    for pc in range(12):
        chroma[:, pc] = np.log1p(spectrum[:, band][:, pitch == pc]).sum(axis=1)
    kernel = np.ones(SMOOTH) / SMOOTH
    chroma = np.stack([np.convolve(chroma[:, i], kernel, mode="same") for i in range(12)], axis=1)
    chroma -= chroma.mean(axis=1, keepdims=True)  # key-agnostic contrast between pitch classes
    norm = np.linalg.norm(chroma, axis=1, keepdims=True)
    return np.divide(chroma, norm, out=np.zeros_like(chroma), where=norm > 1e-9), rms


def repeat_scores(chroma, window):
    """score[t] = best mean similarity between frames t..t+window and any non-overlapping
    window elsewhere in the track (earlier or later)."""
    import numpy as np
    n = len(chroma)
    sim = chroma @ chroma.T
    score = np.full(n, -1.0)
    for lag in range(window, n - window + 1):
        diag = np.diagonal(sim, offset=lag)
        csum = np.concatenate([[0], np.cumsum(diag)])
        run = (csum[window:] - csum[:-window]) / window  # windows starting at i, matched at i+lag
        starts = np.arange(len(run))
        np.maximum.at(score, starts, run)            # repeated later
        np.maximum.at(score, starts + lag, run)      # repeated earlier
    return score, sim


def structural_cut(path, reel_seconds=20, *, samples=None):
    """Return {"start_seconds", "detail", "repeat_score"} or None when the audio is unusable."""
    import numpy as np
    samples = _decode(path) if samples is None else samples
    chroma, rms = features(samples)
    window = int(reel_seconds * RATE / HOP)
    if len(chroma) < 2 * window or not np.any(rms > 1e-4):
        return None
    windowed = np.convolve(rms, np.ones(window) / window, mode="valid")  # mean loudness from t
    level = .8 * np.median(rms[rms > 1e-4])
    second = np.convolve(rms, np.ones(4) / 4, mode="full")[3:3 + len(windowed)]  # first second from t
    candidates = np.where((windowed >= level) & (second >= level))[0]
    if not len(candidates):
        return None
    score, sim = repeat_scores(chroma, window)
    baseline = float(np.median(sim[~np.eye(len(sim), dtype=bool)]))
    best = float(score[candidates].max())
    if best - baseline >= REPEAT_PROMINENCE:
        # First full statement: walk back from the earliest near-best window to where
        # that statement begins.
        good = set(candidates[score[candidates] >= best - .01].tolist())
        t = min(good)
        while t - 1 in good:
            t -= 1
        detail = "main repeated section, first full statement"
    else:
        t = int(candidates[0])
        detail = "no section stands out (uniform track); first full-level stretch after the intro"
    # Snap to a clear entrance (loudness rising by half or more within a second) up to 2 s away.
    log = np.log(np.convolve(rms, np.ones(2) / 2, mode="same") + 1e-6)
    rise = np.full(len(log), -np.inf)
    rise[4:-4] = log[8:] - log[:-8]
    lo, hi = max(0, t - 8), min(len(windowed) - 1, t + 8)
    best_rise = lo + int(np.argmax(rise[lo:hi + 1]))
    if rise[best_rise] >= np.log(1.5) and best_rise in set(candidates.tolist()) | {t}:
        t = best_rise
    return {"start_seconds": round(t * HOP / RATE, 2), "detail": detail,
            "repeat_score": round(best - baseline, 3)}
