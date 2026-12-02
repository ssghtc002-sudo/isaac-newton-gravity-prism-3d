"""
gen_bgm.py — 3-Act Dynamic Score Composer for `bulletproof-jacket-v17`
("How 1 Inch of Armor Stops an AK-47 Bullet", 38.0 s @ 60 fps = 2280 frames).

Generates:
    episodes/bulletproof-jacket-v17/audio/output/bgm_stem.wav
    - 48000 Hz, Stereo, PCM_16, exact 38.000 s (1,824,000 samples)
    - Key: F minor | Tempo: 112 BPM (modern dark-cinema tactical electronic score)
    - Synced frame-accurately to `bpj_contract.BEATS` and `bpj_contract.EV`:
        * Act 1 (0.00-5.00s, Beat 1): Deep pulsing F1/C2 sub-ostinato + tight ticking
          tactical hi-hat percussion driving instant Frame-1 curiosity.
        * Act 2 (5.00-19.70s, Beats 2 & 3): Rising low brass/synth-pad tension
          (Fm -> Db -> Eb -> C7sus4), arpeggiated metallic plucks synced to ceramic
          shatter (8.30s) & golden Kevlar tension (12.80-19.70s), building into a
          dramatic pre-climax riser (18.50-19.70s).
        * CLIMAX HARD MUTE (EV["bgm_silence_start"]=1183 -> EV["bgm_resume"]=1204,
          exact 350 ms 19.717s..20.067s): Smooth 12 ms raised-cosine micro-fade into
          TRUE 0.0 DIGITAL SILENCE across both stereo channels so only the sledgehammer
          chest punch & LUB-DUB heartbeat ring out!
        * Act 3 (20.07-34.00s, Beats 4 & 5): Deep warm resolving pulse for trauma-foam
          protection (20.07-26.80s), shifting into a sharp, mysterious plucked bass
          groove for the Kitchen Knife twist (26.80-34.00s).
        * Act 4 (34.00-38.00s, Beat 6): Confident heroic brass-synth swell resolving
          cleanly back into the F minor tonic for a clickless seamless 38.0s -> 0.0s loop.
    - Baked-in gentle vocal-pocket EQ dip (~-3.0 dB across 300-3200 Hz) for narration clarity.
    - Warm analog soft saturation, zero harsh clipping (peak normalized to 0.80).
"""
from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import bpj_contract as C  # noqa: E402

# ── Core Audio & Musical Grid Constants ──
SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)                 # 38.000 s
TOTAL_SAMPLES = int(round(DURATION_S * SR))      # 1,824,000 samples

BPM = 112.0
BEAT_S = 60.0 / BPM                              # 0.5357142857 s
EIGHTH_S = BEAT_S * 0.5                          # 0.2678571429 s
SIXTEENTH_S = BEAT_S * 0.25                      # 0.1339285714 s
BAR_S = BEAT_S * 4.0                             # 2.1428571429 s

# Climax Hard Mute (exact 350 ms digital silence: frames 1183..1204 -> 19.717s..20.067s)
SILENCE_START_S = C.EV["bgm_silence_start"] / float(C.FPS)  # 19.716667 s
SILENCE_END_S = C.EV["bgm_resume"] / float(C.FPS)           # 20.066667 s
SILENCE_FADE_S = 0.012                                      # 12 ms smooth micro-fade

# Clickless seamless loop edge fade (12 ms cosine micro-edges)
EDGE_FADE_S = 0.012

OUTPUT_PATH = AUDIO_DIR / "output" / "bgm_stem.wav"

# Deterministic RNG for hi-hats, risers, and subtle analog micro-humanization
_RNG_SEED = 170112


# ── Timing & Pitch Helpers ──

def beat_span(beat_key: str) -> tuple[float, float]:
    """Return (start_s, end_s) for beat_key from bpj_contract.BEATS."""
    f0, f1 = C.BEATS[beat_key]
    return ((f0 - 1) / float(C.FPS), f1 / float(C.FPS))


def ev_s(event_key: str) -> float:
    """Return exact event timestamp in seconds from bpj_contract.EV."""
    return C.EV[event_key] / float(C.FPS)


def midi_to_hz(midi: float) -> float:
    """Convert MIDI note number to frequency in Hz (A4 = 69 -> 440 Hz)."""
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


# F minor MIDI pitch reference constants
F1, G1, AB1, BB1 = 29, 31, 32, 34
C2, DB2, EB2 = 36, 37, 39
F2, G2, AB2, BB2 = 41, 43, 44, 46
C3, DB3, EB3 = 48, 49, 51
F3, G3, AB3, BB3 = 53, 55, 56, 58
C4, DB4, EB4 = 60, 61, 63
F4, G4, AB4, BB4 = 65, 67, 68, 70
C5, DB5, EB5, F5 = 72, 73, 75, 77


# ── Stereo Mixing & Filtering Utilities ──

def pan_stereo(mono: np.ndarray, pan: float) -> np.ndarray:
    """Constant-power stereo panner (-1.0 left .. +1.0 right)."""
    p = float(np.clip(pan, -1.0, 1.0))
    angle = (p + 1.0) * (math.pi * 0.25)
    left = mono * math.cos(angle)
    right = mono * math.sin(angle)
    return np.stack([left, right], axis=-1).astype(np.float32)


def add_event(bus: np.ndarray, event: np.ndarray, start_s: float) -> None:
    """Add a mono or stereo event into the stereo bus at start_s (seconds)."""
    if event.size == 0:
        return
    if event.ndim == 1:
        event = pan_stereo(event, 0.0)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(event) <= 0:
        return
    src_start = max(0, -idx)
    dst_start = max(0, idx)
    copy_len = min(len(event) - src_start, len(bus) - dst_start)
    if copy_len > 0:
        bus[dst_start : dst_start + copy_len] += event[src_start : src_start + copy_len]


def butter_sos(
    audio: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    """Apply stable Butterworth SOS filter along axis=0."""
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.995)) for c in cutoff]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.995))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, audio.astype(np.float64), axis=0).astype(np.float32)


def peaking_eq_coeffs(freq: float, q: float, gain_db: float) -> tuple[np.ndarray, np.ndarray]:
    """Compute RBJ peaking EQ biquad filter coefficients."""
    a_lin = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / SR
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    norm = 1.0 + alpha / a_lin
    b = np.array([1.0 + alpha * a_lin, -2.0 * cw, 1.0 - alpha * a_lin], dtype=np.float64) / norm
    a = np.array([1.0, (-2.0 * cw) / norm, (1.0 - alpha / a_lin) / norm], dtype=np.float64) / 1.0
    return b, a


def apply_peaking_eq(audio: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    """Apply RBJ peaking EQ biquad filter along axis=0."""
    b, a = peaking_eq_coeffs(freq, q, gain_db)
    return signal.lfilter(b, a, audio.astype(np.float64), axis=0).astype(np.float32)


def vocal_pocket_filters() -> list[tuple[float, float, float]]:
    """
    Dual-band smooth vocal-pocket EQ centered across 300-3200 Hz (~-3.0 dB peak dip)
    preserving deep sub warmth (<160 Hz) and crisp tactical top-end (>5 kHz).
    """
    return [
        (600.0, 0.78, -2.58),
        (1950.0, 0.78, -2.58),
    ]


def apply_vocal_pocket_eq(audio: np.ndarray) -> np.ndarray:
    """Apply gentle -3 dB vocal-pocket dip across 300-3200 Hz."""
    out = audio
    for freq, q, gain_db in vocal_pocket_filters():
        out = apply_peaking_eq(out, freq, q, gain_db)
    return out


def measure_vocal_pocket_peak_cut_db() -> float:
    """Measure exact combined vocal-pocket peak attenuation (dB) across 300-3200 Hz."""
    freqs = np.geomspace(300.0, 3200.0, 512)
    w = 2.0 * math.pi * freqs / SR
    mag_db = np.zeros_like(freqs)
    for freq, q, gain_db in vocal_pocket_filters():
        b, a = peaking_eq_coeffs(freq, q, gain_db)
        _, h = signal.freqz(b, a, worN=w)
        mag_db += 20.0 * np.log10(np.maximum(np.abs(h), 1e-12))
    return float(np.min(mag_db))


def raised_cosine_env(n: int, atk_s: float, rel_s: float) -> np.ndarray:
    """Smooth raised-cosine attack/release envelope of length n."""
    env = np.ones(n, dtype=np.float32)
    n_atk = min(n, max(1, int(round(atk_s * SR))))
    n_rel = min(n, max(1, int(round(rel_s * SR))))
    if n_atk > 1:
        u = np.linspace(0.0, 1.0, n_atk, dtype=np.float32)
        env[:n_atk] *= 0.5 * (1.0 - np.cos(math.pi * u))
    if n_rel > 1:
        u = np.linspace(0.0, 1.0, n_rel, dtype=np.float32)
        env[-n_rel:] *= 0.5 * (1.0 + np.cos(math.pi * u))
    return env


def bandlimited_saw(t: np.ndarray, freq: float, max_harmonics: int = 16, phase: float = 0.0) -> np.ndarray:
    """Warm band-limited sawtooth via additive harmonics (zero aliasing)."""
    nyq_limit = int((0.42 * SR) / max(freq, 1.0))
    n_h = max(1, min(max_harmonics, nyq_limit))
    sig = np.zeros_like(t, dtype=np.float64)
    w = 2.0 * math.pi * freq
    for k in range(1, n_h + 1):
        # Gentle analog high-harmonic roll-off for silky dark-cinema tone
        roll = 1.0 / (k * (1.0 + 0.025 * k * k))
        sig += roll * np.sin(k * w * t + phase * k)
    return (sig * (2.0 / math.pi)).astype(np.float32)


def time_varying_lp(
    audio: np.ndarray,
    cutoffs: tuple[float, float, float],
    brightness_curve: np.ndarray,
) -> np.ndarray:
    """
    Smooth, artifact-free analog filter sweep by crossfading three Butterworth
    low-pass bands according to `brightness_curve in [0, 1]`.
    """
    b0 = butter_sos(audio, "lowpass", cutoffs[0], order=3)
    b1 = butter_sos(audio, "lowpass", cutoffs[1], order=3)
    b2 = butter_sos(audio, "lowpass", cutoffs[2], order=3)
    c = np.clip(brightness_curve, 0.0, 1.0).astype(np.float32)
    if audio.ndim == 2:
        c = c[:, None]
    w_lo = np.clip(1.0 - 2.0 * c, 0.0, 1.0)
    w_hi = np.clip(2.0 * c - 1.0, 0.0, 1.0)
    w_mid = 1.0 - w_lo - w_hi
    return (b0 * w_lo + b1 * w_mid + b2 * w_hi).astype(np.float32)


# ── Bespoke Tactical Dark-Cinema Instruments ──

def synth_sub_ostinato_note(
    midi: float,
    dur_s: float,
    amp: float,
    grit: float = 0.30,
    cutoff_hz: float = 240.0,
) -> np.ndarray:
    """Deep mono-centered analog sub-ostinato pulse (clean sine sub + warm filtered saw)."""
    n = max(16, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    f0 = midi_to_hz(midi)

    # Pure deep sine foundation + subtle octave-up analog saw grit
    sub_sine = np.sin(2.0 * math.pi * f0 * t)
    saw_layer = bandlimited_saw(t, f0, max_harmonics=10) * grit
    saw_layer += bandlimited_saw(t, f0 * 2.0, max_harmonics=6, phase=0.7) * (grit * 0.45)

    # Punchy envelope with tight attack and exponential decay
    atk_n = max(8, int(round(0.006 * SR)))
    env = np.exp(-t / max(dur_s * 0.62, 0.045))
    env[:atk_n] *= np.linspace(0.0, 1.0, atk_n)
    tail_n = min(n // 4, int(round(0.015 * SR)))
    if tail_n > 1:
        env[-tail_n:] *= np.linspace(1.0, 0.0, tail_n)

    # Filter the saw harmonics more tightly than the pure sub
    bright_env = np.exp(-t / max(dur_s * 0.25, 0.025))
    saw_filt = time_varying_lp(saw_layer.astype(np.float32), (cutoff_hz * 0.55, cutoff_hz, cutoff_hz * 2.1), bright_env)
    mono = ((sub_sine * 0.78 + saw_filt * 0.52) * env * amp).astype(np.float32)
    return pan_stereo(mono, 0.0)


def synth_plucked_bass_note(
    midi: float,
    dur_s: float,
    amp: float,
    pan: float = 0.0,
    bite: float = 0.65,
) -> np.ndarray:
    """Sharp, mysterious Moog-style resonant plucked bass for Act 3B Kitchen Knife twist."""
    n = max(16, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    f0 = midi_to_hz(midi)

    # Slight pitch-envelope transient snap (+1.5% falling in 12 ms) for crisp pluck attack
    pitch_mod = 1.0 + 0.015 * np.exp(-t / 0.010)
    phase = 2.0 * math.pi * f0 * np.cumsum(pitch_mod) / SR

    core = np.sin(phase) * 0.65 + np.sin(2.0 * phase) * 0.28 + np.sin(3.0 * phase) * 0.14
    saw_body = bandlimited_saw(t, f0, max_harmonics=14) * (0.48 + 0.35 * bite)
    raw = (core + saw_body).astype(np.float32)

    # Plucky filter decay curve
    filt_env = np.exp(-t / 0.065)
    shaped = time_varying_lp(raw, (180.0, 620.0, 1750.0), filt_env)

    # Crisp amplitude decay
    amp_env = np.exp(-t / max(dur_s * 0.52, 0.055))
    atk_n = max(4, int(round(0.003 * SR)))
    amp_env[:atk_n] *= np.linspace(0.0, 1.0, atk_n)
    rel_n = min(n // 5, int(round(0.012 * SR)))
    if rel_n > 1:
        amp_env[-rel_n:] *= np.linspace(1.0, 0.0, rel_n)

    mono = (shaped * amp_env * amp).astype(np.float32)
    return pan_stereo(mono, pan)


def synth_tactical_hat(
    rng: np.random.Generator,
    amp: float,
    decay_s: float = 0.026,
    pan: float = 0.0,
    metallic: float = 0.55,
) -> np.ndarray:
    """Tight clockwork tactical hi-hat tick (FM metallic partials + high-passed noise)."""
    dur_s = max(0.035, decay_s * 4.5)
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    noise = rng.standard_normal(n).astype(np.float32)
    # Inharmonic metallic FM cluster (classic tactical precision tick)
    fm = (
        np.sin(2.0 * math.pi * 6120.0 * t + 1.8 * np.sin(2.0 * math.pi * 4370.0 * t))
        + 0.7 * np.sin(2.0 * math.pi * 8840.0 * t + 1.2 * np.sin(2.0 * math.pi * 5190.0 * t))
    ).astype(np.float32)

    raw = noise * (1.0 - 0.35 * metallic) + fm * (0.42 * metallic)
    hp = butter_sos(raw, "bandpass", (6200.0, 14800.0), order=2)

    env = np.exp(-t / decay_s).astype(np.float32)
    atk_n = max(2, int(round(0.0008 * SR)))
    env[:atk_n] *= np.linspace(0.0, 1.0, atk_n, dtype=np.float32)
    return pan_stereo(hp * env * amp, pan)


def synth_tactical_rim(rng: np.random.Generator, amp: float, pan: float = 0.12) -> np.ndarray:
    """Dry muted tactical mechanical rim-click accent."""
    dur_s = 0.055
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    click = (
        np.sin(2.0 * math.pi * 1640.0 * t) * np.exp(-t / 0.0045)
        + 0.55 * np.sin(2.0 * math.pi * 890.0 * t) * np.exp(-t / 0.011)
        + 0.25 * butter_sos(rng.standard_normal(n).astype(np.float32), "bandpass", (1800.0, 4800.0), 2)
        * np.exp(-t / 0.008)
    )
    return pan_stereo((click * amp).astype(np.float32), pan)


def synth_cinema_kick(amp: float, punch_hz: float = 118.0, sub_hz: float = 43.65) -> np.ndarray:
    """Warm, punchy F1-tuned dark-cinema electronic kick (zero mud, clean chest thump)."""
    dur_s = 0.32
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    freq_env = sub_hz + (punch_hz - sub_hz) * np.exp(-t / 0.022)
    phase = 2.0 * math.pi * np.cumsum(freq_env) / SR
    body = np.sin(phase) * np.exp(-t / 0.105)
    # Soft beater transient
    transient = np.sin(2.0 * math.pi * 920.0 * t) * np.exp(-t / 0.004) * 0.14
    mono = np.tanh((body + transient) * 1.25) * amp
    atk_n = max(2, int(round(0.0015 * SR)))
    mono[:atk_n] *= np.linspace(0.0, 1.0, atk_n)
    return pan_stereo(mono.astype(np.float32), 0.0)


def synth_brass_pad_chord(
    midis: list[float],
    dur_s: float,
    amp: float,
    atk_s: float = 0.32,
    rel_s: float = 0.40,
    bright_start: float = 0.18,
    bright_end: float = 0.72,
    cutoffs: tuple[float, float, float] = (280.0, 720.0, 1850.0),
    width: float = 0.65,
) -> np.ndarray:
    """
    Rich 5-voice detuned dark-cinema low brass / analog synth pad chord
    with smooth filter sweep from `bright_start` to `bright_end`.
    """
    n = max(32, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    detune_cents = (-11.0, -4.5, 0.0, 4.5, 11.0)
    pans = (-width, -0.45 * width, 0.0, 0.45 * width, width)
    norm = 1.0 / max(1.0, math.sqrt(len(midis) * len(detune_cents)))

    for idx_m, m in enumerate(midis):
        f_base = midi_to_hz(m)
        # Subtle slow brass vibrato on upper voices
        vib_depth = 0.0022 if m >= 48 else 0.0008
        vib = 1.0 + vib_depth * np.sin(2.0 * math.pi * (4.6 + 0.3 * idx_m) * t)
        for v_i, (dc, pan) in enumerate(zip(detune_cents, pans)):
            f_v = f_base * (2.0 ** (dc / 1200.0))
            ph = 0.73 * (idx_m + 1) + 1.17 * v_i
            saw = bandlimited_saw(t * vib, f_v, max_harmonics=14, phase=ph)
            # Keep sub-octave notes centered to protect mono low-end solidity
            eff_pan = pan * (0.20 if m < 41 else 1.0)
            ang = (eff_pan + 1.0) * (math.pi * 0.25)
            left += saw * math.cos(ang) * norm
            right += saw * math.sin(ang) * norm

    stereo = np.stack([left, right], axis=-1).astype(np.float32)
    # Smooth filter sweep
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    bright_curve = bright_start + (bright_end - bright_start) * (u * u * (3.0 - 2.0 * u))
    shaped = time_varying_lp(stereo, cutoffs, bright_curve)
    env = raised_cosine_env(n, atk_s, rel_s)
    return (shaped * env[:, None] * amp).astype(np.float32)


def synth_metallic_pluck(
    midi: float,
    dur_s: float,
    amp: float,
    pan: float = 0.0,
    shimmer: float = 0.50,
) -> np.ndarray:
    """
    Crystalline dark-metallic tuned pluck for ceramic shatter & golden Kevlar tension.
    Uses tuned fundamental + octave + inharmonic glassy-metallic overtone with crisp decay.
    """
    n = max(16, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    f0 = midi_to_hz(midi)

    # Fundamental + harmonic octave + crystalline ceramic/Kevlar partial (2.756x) + high ping
    p1 = np.sin(2.0 * math.pi * f0 * t) * np.exp(-t / (dur_s * 0.42))
    p2 = 0.44 * np.sin(2.0 * math.pi * (f0 * 2.0) * t + 0.3) * np.exp(-t / (dur_s * 0.26))
    p3 = (0.28 * shimmer) * np.sin(2.0 * math.pi * (f0 * 2.756) * t + 1.1) * np.exp(-t / (dur_s * 0.14))
    p4 = (0.16 * shimmer) * np.sin(2.0 * math.pi * (f0 * 4.02) * t + 2.0) * np.exp(-t / (dur_s * 0.08))

    # Micro strike transient
    strike = np.sin(2.0 * math.pi * (f0 * 5.4) * t) * np.exp(-t / 0.004) * (0.15 * shimmer)
    sig = (p1 + p2 + p3 + p4 + strike).astype(np.float32)

    atk_n = max(3, int(round(0.0018 * SR)))
    sig[:atk_n] *= np.linspace(0.0, 1.0, atk_n, dtype=np.float32)
    rel_n = min(n // 5, int(round(0.015 * SR)))
    if rel_n > 1:
        sig[-rel_n:] *= np.linspace(1.0, 0.0, rel_n, dtype=np.float32)

    return pan_stereo(sig * amp, pan)


def synth_preclimax_riser(
    rng: np.random.Generator,
    dur_s: float,
    amp: float,
) -> np.ndarray:
    """
    Dramatic pre-climax riser (18.50-19.70s): upward detuned saw sweep (F3 -> C5)
    + rising resonant bandpass air + accelerating 32nd-note tension pulse into hard silence.
    """
    n = max(32, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(dur_s, 1e-6)

    # Accelerating exponential pitch glide F3 -> C5 (174.6 Hz -> 523.3 Hz)
    f_start = midi_to_hz(F3)
    f_end = midi_to_hz(C5)
    f_curve = f_start * ((f_end / f_start) ** (u ** 1.45))
    phase_l = 2.0 * math.pi * np.cumsum(f_curve * 0.996) / SR
    phase_r = 2.0 * math.pi * np.cumsum(f_curve * 1.004) / SR

    saw_l = (np.sin(phase_l) + 0.48 * np.sin(2.0 * phase_l) + 0.25 * np.sin(3.0 * phase_l)) * 0.55
    saw_r = (np.sin(phase_r) + 0.48 * np.sin(2.0 * phase_r) + 0.25 * np.sin(3.0 * phase_r)) * 0.55

    # Sweeping noise air layer
    noise_l = rng.standard_normal(n).astype(np.float32)
    noise_r = rng.standard_normal(n).astype(np.float32)
    noise_st = np.stack([noise_l, noise_r], axis=-1)
    noise_hp = butter_sos(noise_st, "highpass", 420.0, order=2)
    noise_sw = time_varying_lp(noise_hp, (680.0, 2100.0, 5600.0), (u ** 1.3).astype(np.float32))

    # Accelerating subtle amplitude flutter (8 Hz -> 22 Hz)
    pulse_phase = 2.0 * math.pi * np.cumsum(8.0 + 14.0 * (u ** 1.6)) / SR
    pulse_mod = 0.72 + 0.28 * np.sin(pulse_phase)

    swell_env = (u ** 1.55) * pulse_mod
    # Tight 6ms release just before climax cut
    rel_n = min(n // 8, int(round(0.006 * SR)))
    if rel_n > 1:
        swell_env[-rel_n:] *= np.linspace(1.0, 0.0, rel_n)

    out_l = (saw_l * 0.68 + noise_sw[:, 0] * 0.38) * swell_env * amp
    out_r = (saw_r * 0.68 + noise_sw[:, 1] * 0.38) * swell_env * amp
    return np.stack([out_l, out_r], axis=-1).astype(np.float32)


def synth_blade_tension_drone(dur_s: float, amp: float) -> np.ndarray:
    """Eerie razor-thin high metallic minor-second shimmer for the Kitchen Knife twist."""
    n = max(32, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(dur_s, 1e-6)

    # C5 + Db5 (minor-second metallic dissonance softly bowing upward)
    f1 = midi_to_hz(C5) * (1.0 + 0.003 * np.sin(2.0 * math.pi * 2.1 * t))
    f2 = midi_to_hz(DB5) * (1.0 - 0.003 * np.sin(2.0 * math.pi * 1.7 * t))
    ph1 = 2.0 * math.pi * np.cumsum(f1) / SR
    ph2 = 2.0 * math.pi * np.cumsum(f2) / SR

    s1 = np.sin(ph1) + 0.22 * np.sin(2.0 * ph1)
    s2 = np.sin(ph2) + 0.22 * np.sin(2.0 * ph2)
    env = raised_cosine_env(n, atk_s=0.45, rel_s=0.35) * (0.45 + 0.55 * u)

    left = (s1 * 0.72 + s2 * 0.28) * env * amp
    right = (s1 * 0.28 + s2 * 0.72) * env * amp
    stereo = np.stack([left, right], axis=-1).astype(np.float32)
    return butter_sos(stereo, "bandpass", (420.0, 2800.0), order=2)


# ── Stereo Spatial Ambience & Mastering Chain ──

def apply_velvet_ambience(bus: np.ndarray, wet: float = 0.14) -> np.ndarray:
    """
    Clean diffused stereo multi-tap ambience (high-passed >240 Hz, low-passed <5.2 kHz)
    to glue pads & plucks in wide cinema space without muddying the mono sub-bass.
    """
    src = butter_sos(bus, "bandpass", (240.0, 5200.0), order=2)
    wet_buf = np.zeros_like(bus, dtype=np.float32)

    # Prime-millisecond diffused tap network with stereo ping-pong crossfeed
    taps = [
        (0.019, 0.34, False),
        (0.031, 0.28, True),
        (0.047, 0.23, False),
        (0.073, 0.18, True),
        (0.107, 0.13, False),
        (0.149, 0.09, True),
    ]
    n = len(bus)
    for delay_s, gain, swap_lr in taps:
        d = int(round(delay_s * SR))
        if d >= n:
            continue
        if swap_lr:
            wet_buf[d:, 0] += src[: n - d, 1] * gain
            wet_buf[d:, 1] += src[: n - d, 0] * gain
        else:
            wet_buf[d:, 0] += src[: n - d, 0] * gain
            wet_buf[d:, 1] += src[: n - d, 1] * gain

    return (bus + wet_buf * wet).astype(np.float32)


def apply_warm_analog_saturation(bus: np.ndarray, drive: float = 1.18) -> np.ndarray:
    """
    Warm analog console saturation: soft cubic/tanh clipping with tiny even-harmonic
    warmth (DC-blocked) for musical density and zero harsh digital clipping.
    """
    x = bus.astype(np.float64) * drive
    # Subtle asymmetric tape warmth + symmetric tanh limiting
    sat = np.tanh(x + 0.035 * (x * x)) - 0.035 * np.mean(x * x, axis=0, keepdims=True)
    return (sat / math.tanh(drive)).astype(np.float32)


def enforce_climax_hard_mute(
    bus: np.ndarray,
    silence_start_s: float,
    silence_end_s: float,
    fade_s: float = SILENCE_FADE_S,
) -> None:
    """
    Apply smooth 12 ms raised-cosine micro-fade directly into TRUE 0.0 DIGITAL SILENCE
    across [silence_start_s .. silence_end_s] (exact 350 ms, both L and R channels),
    followed by a smooth 12 ms raised-cosine micro-fade back in after silence_end_s.
    Must be called AFTER all IIR EQ, reverb, and saturation so zero filter ringing leaks!
    """
    n = len(bus)
    i0 = int(round(silence_start_s * SR))
    i1 = int(round(silence_end_s * SR))
    fn = max(1, int(round(fade_s * SR)))

    # 12 ms raised-cosine fade-out immediately before i0
    f0 = max(0, i0 - fn)
    if i0 > f0:
        u = np.linspace(0.0, 1.0, i0 - f0, dtype=np.float32)
        bus[f0:i0] *= (0.5 * (1.0 + np.cos(math.pi * u)))[:, None]

    # TRUE 0.0 DIGITAL SILENCE across exact 350 ms window
    bus[i0:i1] = 0.0

    # 12 ms raised-cosine fade-in immediately after i1
    f1 = min(n, i1 + fn)
    if f1 > i1:
        u = np.linspace(0.0, 1.0, f1 - i1, dtype=np.float32)
        bus[i1:f1] *= (0.5 * (1.0 - np.cos(math.pi * u)))[:, None]


def apply_clickless_loop_edges(bus: np.ndarray, fade_s: float = EDGE_FADE_S) -> None:
    """Apply smooth 12 ms cosine micro-fades at exact 0.0s & 38.0s boundaries for clickless looping."""
    fn = min(len(bus) // 4, max(1, int(round(fade_s * SR))))
    u = np.linspace(0.0, 1.0, fn, dtype=np.float32)
    bus[:fn] *= (0.5 * (1.0 - np.cos(math.pi * u)))[:, None]
    bus[-fn:] *= (0.5 * (1.0 + np.cos(math.pi * u)))[:, None]


# ── Act Composers (Strict Sync to `bpj_contract.BEATS` & `bpj_contract.EV`) ──

def compose_act1_hook(bus: np.ndarray, rng: np.random.Generator) -> None:
    """
    Act 1 (0.00-5.00s, Beat 1): Deep pulsing F1/C2 sub-ostinato + tight ticking
    tactical hi-hat percussion driving instant Frame-1 curiosity.
    """
    t0, t1 = beat_span("beat1")  # 0.00 .. 5.00 s

    # 1. Deep pulsing F1 / C2 sub-ostinato on 8th-note tactical grid
    ostinato_pattern = [F1, F1, C2, F1, F1, F1, C2, EB2]
    step = 0
    t = t0
    while t < t1 - 0.05:
        note = ostinato_pattern[step % len(ostinato_pattern)]
        accent = 1.08 if (step % 4 == 0) else (0.94 if (step % 2 == 0) else 0.78)
        dur = min(EIGHTH_S * 0.92, t1 - t)
        add_event(
            bus,
            synth_sub_ostinato_note(note, dur, amp=0.34 * accent, grit=0.28, cutoff_hz=230.0),
            t,
        )
        t += EIGHTH_S
        step += 1

    # 2. Tight ticking tactical 16th-note hi-hat percussion + subtle rim clicks
    tick = 0
    t = t0
    while t < t1 - 0.02:
        sub = tick % 16
        if sub % 4 == 0:
            amp, dec = 0.145, 0.024
        elif sub % 2 == 0:
            amp, dec = 0.088, 0.018
        else:
            amp, dec = 0.052, 0.013
        pan = -0.26 if (tick % 2 == 0) else 0.26
        add_event(bus, synth_tactical_hat(rng, amp=amp, decay_s=dec, pan=pan, metallic=0.62), t)

        # Crisp tactical rim accent on beat 2 & 4
        if sub in (4, 12):
            add_event(bus, synth_tactical_rim(rng, amp=0.095, pan=0.18 if sub == 4 else -0.18), t)
        t += SIXTEENTH_S
        tick += 1

    # 3. Low brooding Fm atmospheric pad swell leading into Beat 2 cutaway
    add_event(
        bus,
        synth_brass_pad_chord(
            [F2, C3, AB3],
            dur_s=4.95,
            amp=0.145,
            atk_s=0.65,
            rel_s=0.35,
            bright_start=0.08,
            bright_end=0.34,
            cutoffs=(220.0, 520.0, 1200.0),
            width=0.55,
        ),
        t0,
    )

    # 4. Subtle low kick anchor on Frame 1 downbeat & peephole reveal (3.53s)
    add_event(bus, synth_cinema_kick(amp=0.24), t0 + 0.004)
    add_event(bus, synth_cinema_kick(amp=0.20), ev_s("peephole_open"))


def compose_act2_tension(bus: np.ndarray, rng: np.random.Generator) -> None:
    """
    Act 2 (5.00-19.70s, Beats 2 & 3):
      - Rising low brass/synth-pad tension (Fm -> Db -> Eb -> C7sus4, 2 escalating cycles)
      - Arpeggiated metallic plucks synced to ceramic shatter (8.30s) & golden Kevlar (12.80-19.70s)
      - Dramatic pre-climax riser (18.50-19.70s) slamming cleanly into the 350ms hard mute.
    """
    t_b2_0, t_b2_1 = beat_span("beat2")  # 5.00 .. 12.50 s
    t_b3_0, t_b3_1 = beat_span("beat3")  # 12.50 .. 19.70 s
    t_shatter = ev_s("ceramic_shatter")  # 8.30 s
    t_kevlar = ev_s("kevlar_impact")     # 12.80 s
    t_riser = ev_s("spin_zero_stop")     # 18.50 s

    # 1. Rising Low Brass / Synth-Pad Progression: Fm -> Db -> Eb -> C7sus4 (2 cycles)
    chords = [
        # Cycle 1 (Beat 2: Ceramic Sacrifice, 5.00 - 12.50s)
        (5.00, 2.00, [F2, C3, F3, AB3],       0.18, 0.20, 0.34),
        (6.90, 2.00, [DB2, AB2, DB3, F3],     0.21, 0.28, 0.48),  # swells through ceramic shatter 8.30s
        (8.80, 2.00, [EB2, BB2, EB3, G3],     0.22, 0.36, 0.56),  # bullet flattening tension
        (10.70, 1.90, [C2, G2, BB2, F3, C4],  0.24, 0.42, 0.64),  # C7sus4 suspended push
        # Cycle 2 (Beat 3: 30-Ply Golden Kevlar Catcher's Mitt, 12.50 - 19.70s)
        (12.50, 1.95, [F2, C3, F3, AB3, C4],  0.26, 0.48, 0.66),  # heavier Kevlar impact brass
        (14.35, 1.95, [DB2, AB2, F3, AB3, DB4], 0.28, 0.54, 0.74),  # shockwaves racing sideways
        (16.20, 1.85, [EB2, BB2, G3, BB3, EB4], 0.30, 0.60, 0.84),  # catcher's mitt drag
        (17.95, 1.75, [C2, G2, BB2, F3, G3, C4], 0.33, 0.68, 0.98),  # maximal C7sus4 climax tension!
    ]
    for c_start, c_dur, notes, amp, b0, b1 in chords:
        eff_dur = min(c_dur, t_b3_1 - c_start)
        if eff_dur <= 0.1:
            continue
        add_event(
            bus,
            synth_brass_pad_chord(
                notes,
                dur_s=eff_dur,
                amp=amp,
                atk_s=0.22,
                rel_s=0.18 if (c_start + eff_dur >= t_b3_1 - 0.05) else 0.32,
                bright_start=b0,
                bright_end=b1,
                cutoffs=(280.0, 760.0, 1950.0),
                width=0.72,
            ),
            c_start,
        )

    # Helper to pick harmonic bass root for any time t in Act 2
    def act2_root_at(ts: float) -> tuple[float, float]:
        if ts < 6.90:
            return F1, C2
        if ts < 8.80:
            return DB2 - 12, AB1
        if ts < 10.70:
            return EB2 - 12, BB1
        if ts < 12.50:
            return C2, G1 + 12
        if ts < 14.35:
            return F1, C2
        if ts < 16.20:
            return DB2 - 12, AB1
        if ts < 17.95:
            return EB2 - 12, BB1
        return C2, G2

    # 2. Driving Sub-Ostinato (8th notes in Beat 2 -> tightening 16th-note pulse in Beat 3)
    t = t_b2_0
    step = 0
    while t < t_b3_1 - 0.02:
        root, fifth = act2_root_at(t)
        in_b3 = t >= t_b3_0
        dt = SIXTEENTH_S if in_b3 else EIGHTH_S
        note = fifth if (step % 4 == 2) else root
        # Avoid sub below 34 Hz by keeping Db1/Eb1 warm (shift to Db2/Eb2 when too low)
        if note < 28:
            note += 12
        accent = 1.12 if (step % 4 == 0) else 0.80
        amp = (0.31 if in_b3 else 0.34) * accent
        grit = 0.44 if in_b3 else 0.34
        cutoff = 340.0 if in_b3 else 270.0
        add_event(
            bus,
            synth_sub_ostinato_note(note, min(dt * 0.90, t_b3_1 - t), amp=amp, grit=grit, cutoff_hz=cutoff),
            t,
        )
        t += dt
        step += 1

    # 3. Escalating Tactical Percussion (16th hats + low cinema kicks + pre-climax 32nd hats)
    t = t_b2_0
    tick = 0
    while t < t_b3_1 - 0.02:
        sub = tick % 16
        in_b3 = t >= t_b3_0
        energy = 1.0 + 0.35 * ((t - t_b2_0) / (t_b3_1 - t_b2_0))
        if sub % 4 == 0:
            amp, dec = 0.135 * energy, 0.025
        elif sub % 2 == 0:
            amp, dec = 0.082 * energy, 0.018
        else:
            amp, dec = 0.050 * energy, 0.013
        pan = -0.34 if (tick % 2 == 0) else 0.34
        add_event(bus, synth_tactical_hat(rng, amp=amp, decay_s=dec, pan=pan, metallic=0.68), t)

        # Low driving cinema kick on beat 1 & 3 (and every beat in late Beat 3)
        if sub == 0 or (in_b3 and sub == 8) or (t >= 16.20 and sub in (4, 12)):
            add_event(bus, synth_cinema_kick(amp=0.26 * (1.12 if in_b3 else 0.95)), t)
        if sub in (4, 12):
            add_event(bus, synth_tactical_rim(rng, amp=0.105 * energy, pan=-0.22 if sub == 4 else 0.22), t)

        # Accelerating 32nd-note hi-hat subdivision into the pre-climax riser (17.8-19.65s)
        if t >= 17.80 and (t + SIXTEENTH_S * 0.5) < t_b3_1 - 0.02:
            add_event(
                bus,
                synth_tactical_hat(rng, amp=0.068 * energy, decay_s=0.011, pan=-pan, metallic=0.78),
                t + SIXTEENTH_S * 0.5,
            )

        t += SIXTEENTH_S
        tick += 1

    # 4. Arpeggiated Metallic Plucks — Synced to Ceramic Shatter (8.30s .. 12.40s)
    ceramic_arps = {
        "Db": [DB4, F4, AB4, C5, AB4, F4, EB4, DB4],
        "Eb": [EB4, G4, BB4, EB5, BB4, G4, F4, EB4],
        "C7": [C4, F4, G4, BB4, C5, BB4, G4, F4],
    }
    t = t_shatter
    step = 0
    while t < t_b2_1 - 0.08:
        if t < 8.80:
            seq = ceramic_arps["Db"]
        elif t < 10.70:
            seq = ceramic_arps["Eb"]
        else:
            seq = ceramic_arps["C7"]
        note = seq[step % len(seq)]
        # Initial ceramic shatter cascade hit is extra crisp and sparkling
        burst = 1.28 if step < 4 else 1.0
        pan = math.sin(step * 0.95) * 0.48
        add_event(
            bus,
            synth_metallic_pluck(note, dur_s=0.26, amp=0.135 * burst, pan=pan, shimmer=0.78),
            t,
        )
        t += SIXTEENTH_S
        step += 1

    # 5. Interlaced Arpeggiated Metallic Plucks — Golden Kevlar Tension (12.80s .. 19.66s)
    kevlar_arps = {
        "Fm": [F3, C4, AB4, G4, F4, C4, BB3, AB3],
        "Db": [DB4, AB4, F4, C5, AB4, F4, EB4, DB4],
        "Eb": [EB4, BB4, G4, EB5, BB4, G4, F4, EB4],
        "C7": [C4, G4, F4, BB4, C5, G4, F4, C5],
    }
    t = t_kevlar
    step = 0
    while t < t_b3_1 - 0.04:
        if t < 14.35:
            seq = kevlar_arps["Fm"]
        elif t < 16.20:
            seq = kevlar_arps["Db"]
        elif t < 17.95:
            seq = kevlar_arps["Eb"]
        else:
            seq = kevlar_arps["C7"]
        note = seq[step % len(seq)]
        prog = (t - t_kevlar) / max(t_b3_1 - t_kevlar, 1.0)
        amp = (0.125 + 0.055 * prog) * (1.12 if (step % 4 == 0) else 0.88)
        pan = -0.45 if (step % 2 == 0) else 0.45
        add_event(
            bus,
            synth_metallic_pluck(note, dur_s=0.22, amp=amp, pan=pan, shimmer=0.62 + 0.30 * prog),
            t,
        )
        t += SIXTEENTH_S
        step += 1

    # 6. Dramatic Pre-Climax Riser (18.50s .. 19.70s) right into the 350ms hard mute!
    riser_dur = max(0.20, SILENCE_START_S - t_riser)
    add_event(bus, synth_preclimax_riser(rng, dur_s=riser_dur, amp=0.34), t_riser)


def compose_act3_trauma_and_knife(bus: np.ndarray, rng: np.random.Generator) -> None:
    """
    Act 3 (20.07-34.00s, Beats 4 & 5):
      - Act 3A (20.07-26.80s, Beat 4): Deep warm resolving pulse for trauma-foam protection.
      - Act 3B (26.80-34.00s, Beat 5): Sharp, mysterious plucked bass groove for the
        Kitchen Knife twist (soft Kevlar catches 9mm at 28.08s, knife slips through 30.92-32.92s).
    """
    t4_start = SILENCE_END_S             # 20.067 s (resumes smoothly out of 350ms silence)
    _, t4_end = beat_span("beat4")       # 26.80 s
    t5_start, t5_end = beat_span("beat5")  # 26.80 .. 34.00 s

    # ── ACT 3A: Deep Warm Resolving Pulse (20.07 - 26.80s) ──
    warm_chords = [
        (t4_start, 1.85, [F2, C3, G3, AB3],        0.21, 0.14, 0.28),  # Fm9 warm breath
        (21.80,    1.75, [AB2, EB3, G3, C4],       0.20, 0.18, 0.32),  # AbMaj7 protective lift
        (23.45,    1.85, [DB2, AB2, F3, C4],       0.22, 0.22, 0.40),  # DbMaj7 foam disperses shock
        (25.20,    1.62, [EB2, BB2, F3, G3],       0.19, 0.20, 0.16),  # Eb6 easing into twist
    ]
    for c_start, c_dur, notes, amp, b0, b1 in warm_chords:
        add_event(
            bus,
            synth_brass_pad_chord(
                notes,
                dur_s=min(c_dur, t4_end - c_start),
                amp=amp,
                atk_s=0.36,
                rel_s=0.38,
                bright_start=b0,
                bright_end=b1,
                cutoffs=(220.0, 560.0, 1280.0),
                width=0.68,
            ),
            c_start,
        )

    # Warm heartbeat-aligned resolving bass pulse (steady quarter-note warm sub sway)
    t = t4_start + 0.02
    beat_idx = 0
    while t < t4_end - 0.10:
        if t < 21.80:
            root = F1
        elif t < 23.45:
            root = AB1
        elif t < 25.20:
            root = DB2
        else:
            root = EB2
        dur = min(BEAT_S * 0.88, t4_end - t)
        add_event(
            bus,
            synth_sub_ostinato_note(root, dur, amp=0.30, grit=0.18, cutoff_hz=195.0),
            t,
        )
        # Soft muffled low heartbeat kick on alternate pulses
        if beat_idx % 2 == 0:
            add_event(bus, synth_cinema_kick(amp=0.19, punch_hz=88.0), t)
        # Soft controlled off-beat hi-hat keeping momentum alive
        if t + EIGHTH_S < t4_end - 0.05:
            add_event(
                bus,
                synth_tactical_hat(rng, amp=0.055, decay_s=0.018, pan=-0.20 if (beat_idx % 2 == 0) else 0.20, metallic=0.45),
                t + EIGHTH_S,
            )
        t += BEAT_S
        beat_idx += 1

    # Gentle airy cyan dispersion chimes right on foam_disperse_peak (24.42s)
    t_foam = ev_s("foam_disperse_peak")
    for k, note in enumerate([F4, G4, C5, AB4]):
        add_event(
            bus,
            synth_metallic_pluck(note, dur_s=0.55, amp=0.095, pan=-0.36 + 0.24 * k, shimmer=0.42),
            t_foam + k * EIGHTH_S,
        )

    # ── ACT 3B: Sharp, Mysterious Plucked Bass Groove (26.80 - 34.00s, Kitchen Knife Twist) ──
    # Syncopated 16-step dark-mysterious bass pattern in F minor (None = rest for groove pocket!)
    groove_16: list[tuple[float | None, float]] = [
        (F2,  1.00), (None, 0.0), (F2,  0.76), (AB2, 0.88),
        (None, 0.0), (G2,  0.86), (F2,  0.82), (None, 0.0),
        (C2,  0.96), (None, 0.0), (EB2, 0.84), (None, 0.0),
        (DB2, 0.92), (C2,  0.80), (None, 0.0), (EB2, 0.72),
    ]
    t = t5_start
    step = 0
    t_knife_cut = ev_s("knife_cut")  # 30.22 s
    while t < t5_end - 0.03:
        sub = step % 16
        note, vel = groove_16[sub]
        in_knife = t >= t_knife_cut
        if note is not None:
            # Slightly sharper bite once the kitchen knife enters
            bite = 0.82 if in_knife else 0.62
            dur = min(SIXTEENTH_S * 1.45, t5_end - t)
            pan = -0.10 if (sub % 4 == 0) else 0.10
            add_event(
                bus,
                synth_plucked_bass_note(note, dur, amp=0.35 * vel, pan=pan, bite=bite),
                t,
            )
            # Subtle deep sub-reinforcement on downbeat F2 / C2
            if sub in (0, 8):
                add_event(
                    bus,
                    synth_sub_ostinato_note(note - 12 if note >= 41 else note, EIGHTH_S * 0.85, amp=0.20, grit=0.12, cutoff_hz=150.0),
                    t,
                )

        # Stealthy dry tactical hi-hat & rim pocket
        if sub in (0, 2, 4, 6, 8, 10, 12, 14):
            h_amp = 0.095 if (sub % 4 == 0) else 0.052
            add_event(
                bus,
                synth_tactical_hat(rng, amp=h_amp, decay_s=0.015, pan=0.30 if (sub % 4 == 0) else -0.30, metallic=0.70),
                t,
            )
        if sub in (4, 11, 14):
            add_event(bus, synth_tactical_rim(rng, amp=0.092, pan=-0.24 if sub == 4 else 0.24), t)
        if sub in (0, 10):
            add_event(bus, synth_cinema_kick(amp=0.22, punch_hz=105.0), t)

        t += SIXTEENTH_S
        step += 1

    # Sync accent on 9mm soft-Kevlar catch (28.08s)
    add_event(bus, synth_metallic_pluck(C4, dur_s=0.35, amp=0.13, pan=-0.25, shimmer=0.65), ev_s("pistol_9mm_hit"))
    add_event(bus, synth_metallic_pluck(F4, dur_s=0.40, amp=0.11, pan=0.25, shimmer=0.60), ev_s("pistol_9mm_hit") + 0.09)

    # Eerie metallic blade tension drone as the Chef Knife parts golden yarns (30.22 - 33.92s)
    blade_dur = max(0.5, (t5_end - 0.08) - t_knife_cut)
    add_event(bus, synth_blade_tension_drone(dur_s=blade_dur, amp=0.145), t_knife_cut)

    # Subtle high metallic needle plucks synced to knife threading (30.92 - 33.60s)
    t_part = ev_s("knife_part_threads")
    knife_notes = [DB5, C5, AB4, G4, F4, G4, AB4, C5]
    for k in range(8):
        tk = t_part + k * EIGHTH_S
        if tk < t5_end - 0.15:
            add_event(
                bus,
                synth_metallic_pluck(knife_notes[k], dur_s=0.32, amp=0.092, pan=-0.42 + 0.12 * k, shimmer=0.85),
                tk,
            )


def compose_act4_heroic_loop(bus: np.ndarray, rng: np.random.Generator) -> None:
    """
    Act 4 (34.00-38.00s, Beat 6): Confident badass heroic brass-synth swell
    (DbMaj7 -> Eb(add9) -> Fm tonic) resolving cleanly back into the F minor tonic
    ostinato for a clickless seamless 38.0s -> 0.0s loop!
    """
    t6_start, t6_end = beat_span("beat6")  # 34.00 .. 38.00 s
    t_whip = ev_s("loop_whip_start")       # 37.10 s

    # 1. Heroic Brass-Synth Swell: DbMaj7 -> Eb(add9) -> Fm tonic resolution
    heroic_chords = [
        (34.00, 1.15, [DB2, AB2, F3, AB3, C4],        0.27, 0.42, 0.72),  # DbMaj7 confident lift
        (35.05, 1.20, [EB2, BB2, G3, BB3, F4],        0.30, 0.56, 0.86),  # Eb(add9) slug-pluck swagger
        (36.15, 1.85, [F1, C2, F2, C3, G3, AB3, C4],  0.32, 0.84, 0.22),  # Fm tonic resolving smoothly into loop!
    ]
    for c_start, c_dur, notes, amp, b0, b1 in heroic_chords:
        eff_dur = min(c_dur, t6_end - c_start)
        add_event(
            bus,
            synth_brass_pad_chord(
                notes,
                dur_s=eff_dur,
                amp=amp,
                atk_s=0.16,
                rel_s=0.18 if (c_start + eff_dur >= t6_end - 0.05) else 0.26,
                bright_start=b0,
                bright_end=b1,
                cutoffs=(240.0, 740.0, 2050.0),
                width=0.76,
            ),
            c_start,
        )

    # 2. Driving Confident Bass Ostinato resolving cleanly into Frame-1 F1/C2 tonic timbre
    t = t6_start
    step = 0
    while t < t6_end - 0.04:
        if t < 35.05:
            note = DB2
        elif t < 36.15:
            note = EB2
        else:
            # Exact F1 / C2 ostinato motif returning home for seamless 38.0s -> 0.0s loop
            note = C2 if (step % 4 == 2) else F1
        # Taper amplitude subtly on final whip-pan (37.45-38.00s) to match Frame-1 entrance energy
        tail_taper = 1.0 if t < 37.35 else max(0.76, 1.0 - 0.24 * ((t - 37.35) / 0.65))
        dur = min(EIGHTH_S * 0.92, t6_end - t)
        add_event(
            bus,
            synth_sub_ostinato_note(note, dur, amp=0.35 * tail_taper, grit=0.32, cutoff_hz=245.0),
            t,
        )
        t += EIGHTH_S
        step += 1

    # 3. Bold Heroic Kick + Tactical Hi-Hat Groove folding cleanly back into Frame-1 ticks
    t = t6_start
    tick = 0
    while t < t6_end - 0.02:
        sub = tick % 16
        if sub % 4 == 0:
            amp, dec = 0.145, 0.024
        elif sub % 2 == 0:
            amp, dec = 0.085, 0.018
        else:
            amp, dec = 0.050, 0.013
        pan = -0.26 if (tick % 2 == 0) else 0.26
        add_event(bus, synth_tactical_hat(rng, amp=amp, decay_s=dec, pan=pan, metallic=0.62), t)

        if sub in (0, 6, 8) and t < t_whip + 0.10:
            add_event(bus, synth_cinema_kick(amp=0.28), t)
        if sub in (4, 12) and t < t_whip + 0.25:
            add_event(bus, synth_tactical_rim(rng, amp=0.11, pan=0.20 if sub == 4 else -0.20), t)

        t += SIXTEENTH_S
        tick += 1

    # 4. Crisp heroic metallic shimmer accents on slug_pluck (35.25s) & slug_flick (36.50s)
    add_event(bus, synth_metallic_pluck(F4, dur_s=0.40, amp=0.125, pan=-0.28, shimmer=0.65), ev_s("slug_pluck"))
    add_event(bus, synth_metallic_pluck(C5, dur_s=0.45, amp=0.130, pan=0.28, shimmer=0.72), ev_s("slug_flick"))


# ── Master Composition & Verification Pipeline ──

def compose_bgm() -> np.ndarray:
    """Synthesize complete 38.000 s (1,824,000 samples) 48 kHz stereo dark-cinema tactical score."""
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # Compose all 4 narrative musical acts
    compose_act1_hook(bus, rng)
    compose_act2_tension(bus, rng)
    compose_act3_trauma_and_knife(bus, rng)
    compose_act4_heroic_loop(bus, rng)

    # Clean sub-rumble high-pass (28 Hz) & warm cinema top-end roll-off (17.5 kHz)
    bus = butter_sos(bus, "highpass", 28.0, order=2)
    bus = butter_sos(bus, "lowpass", 17500.0, order=2)

    # Stereo diffused ambience (high-passed >240 Hz, applied BEFORE hard mute!)
    bus = apply_velvet_ambience(bus, wet=0.14)

    # Baked-in gentle vocal-pocket EQ dip (~-3.0 dB across 300-3200 Hz)
    bus = apply_vocal_pocket_eq(bus)

    # Warm analog saturation + strict headroom peak normalization (0.80, zero clipping)
    bus = apply_warm_analog_saturation(bus, drive=1.18)
    peak = float(np.max(np.abs(bus)))
    if peak > 1e-6:
        bus *= 0.80 / peak

    # CLIMAX HARD MUTE: smooth 12 ms micro-fade -> TRUE 0.0 DIGITAL SILENCE (350 ms)
    # Applied AFTER all IIR filters, ambience, and saturation so ZERO ringing leaks in!
    enforce_climax_hard_mute(bus, SILENCE_START_S, SILENCE_END_S, fade_s=SILENCE_FADE_S)

    # Clickless seamless 38.0s -> 0.0s loop micro-edges (12 ms raised cosine)
    apply_clickless_loop_edges(bus, fade_s=EDGE_FADE_S)

    return np.clip(bus, -0.95, 0.95).astype(np.float32)


def verify_stem(path: Path, audio: np.ndarray) -> None:
    """Verify exact 48 kHz stereo PCM_16 38.000 s WAV specs, vocal-pocket EQ, and 350 ms digital silence."""
    info = sf.info(str(path))
    assert info.samplerate == SR, f"Expected SR={SR}, got {info.samplerate}"
    assert info.channels == CHANNELS, f"Expected {CHANNELS} channels, got {info.channels}"
    assert info.frames == TOTAL_SAMPLES, f"Expected {TOTAL_SAMPLES} samples, got {info.frames}"
    assert info.subtype == "PCM_16", f"Expected PCM_16, got {info.subtype}"
    assert abs(info.duration - DURATION_S) < 1e-6, f"Expected {DURATION_S}s, got {info.duration}"

    with wave.open(str(path), "rb") as wf:
        assert wf.getframerate() == SR
        assert wf.getnchannels() == CHANNELS
        assert wf.getnframes() == TOTAL_SAMPLES
        assert wf.getsampwidth() == 2, f"Expected 16-bit PCM_16, got {wf.getsampwidth() * 8}-bit"

    peak = float(np.max(np.abs(audio)))
    rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
    assert 0.03 < rms < 0.55, f"Unexpected BGM RMS: {rms:.5f}"
    assert peak <= 0.82, f"Peak exceeded 0.82 safe ceiling: {peak:.5f}"

    # Verify baked-in vocal-pocket dip (~-3.0 dB across 300-3200 Hz)
    eq_cut_db = measure_vocal_pocket_peak_cut_db()
    assert -3.4 <= eq_cut_db <= -2.6, f"Vocal-pocket EQ peak cut out of spec: {eq_cut_db:.2f} dB"

    # Verify TRUE 0.0 DIGITAL SILENCE across exact 350 ms climax window (1183..1204)
    i0 = int(round(SILENCE_START_S * SR))
    i1 = int(round(SILENCE_END_S * SR))
    sil_dur_ms = (i1 - i0) * 1000.0 / SR
    sil_peak = float(np.max(np.abs(audio[i0:i1])))
    assert abs(sil_dur_ms - 350.0) < 0.1, f"Expected 350ms silence, got {sil_dur_ms:.2f}ms"
    assert sil_peak == 0.0, f"Climax mute window is not TRUE 0.0 digital silence: peak={sil_peak}"

    # Verify clickless loop boundaries
    head_peak = float(np.max(np.abs(audio[:4])))
    tail_peak = float(np.max(np.abs(audio[-4:])))
    assert head_peak < 1e-4, f"Start edge not clickless: {head_peak:.6f}"
    assert tail_peak < 1e-4, f"End edge not clickless: {tail_peak:.6f}"

    print(
        f"[BGM] Wrote {path.name}: {info.samplerate} Hz, {info.channels}ch, {info.subtype}, "
        f"{info.frames} samples ({info.duration:.3f}s), peak={peak:.4f}, rms={rms:.4f}, "
        f"vocal_pocket_cut={eq_cut_db:.2f} dB, climax_mute={sil_dur_ms:.1f}ms (peak={sil_peak:.1f})"
    )
    for b_key in C.BEATS:
        s0, s1 = beat_span(b_key)
        seg = audio[int(round(s0 * SR)) : int(round(s1 * SR))]
        seg_rms = float(np.sqrt(np.mean(seg.astype(np.float64) ** 2)))
        seg_pk = float(np.max(np.abs(seg)))
        print(f"  {b_key:8s} ({s0:5.2f}-{s1:5.2f}s): rms={seg_rms:.4f}, peak={seg_pk:.4f}")


def build_bgm_stem() -> Path:
    """Synthesize, write, and verify `audio/output/bgm_stem.wav`, returning its Path."""
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    audio = compose_bgm()
    sf.write(str(OUTPUT_PATH), audio, SR, subtype="PCM_16")
    verify_stem(OUTPUT_PATH, audio)
    return OUTPUT_PATH


def main() -> None:
    build_bgm_stem()


if __name__ == "__main__":
    main()
