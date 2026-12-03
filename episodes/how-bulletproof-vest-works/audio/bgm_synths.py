"""
bgm_synths.py — Musical Constants, Zero-Warning DSP Primitives & 124 BPM Instrument
Synthesizers for `how-bulletproof-vest-works` ("How a Bulletproof Vest Works").

Provides:
    - Core audio & tempo constants (`SR`, `CHANNELS`, `BPM`, `BEAT_S`, `EIGHTH_S`,
      `SIXTEENTH_S`, `BAR_S`, D-Major MIDI pitch constants)
    - Zero-RuntimeWarning DSP utilities (`midi_to_hz`, `safe_pow`, `pan_stereo`,
      `add_event`, `butter_sos`, `make_env`)
    - Instrument synthesizers (`synth_marimba_pluck`, `synth_clean_bass`,
      `synth_felt_pad_chord`, `synth_heroic_brass_warm_swell`, `synth_soft_kick`,
      `synth_rim_snap`, `synth_shaker_tick`, `synth_bright_riser`)
"""
from __future__ import annotations

import math

import numpy as np
from scipy import signal

SR: int = 48000
CHANNELS: int = 2

BPM: float = 124.0
BEAT_S: float = 60.0 / BPM
EIGHTH_S: float = BEAT_S * 0.5
SIXTEENTH_S: float = BEAT_S * 0.25
BAR_S: float = BEAT_S * 4.0

# D Major MIDI pitch constants (bright, confident science-action tonality)
D2, E2, FS2, G2, A2, B2, CS3 = 38, 40, 42, 43, 45, 47, 49
D3, E3, FS3, G3, A3, B3, CS4 = 50, 52, 54, 55, 57, 59, 61
D4, E4, FS4, G4, A4, B4, CS5 = 62, 64, 66, 67, 69, 71, 73
D5, E5, FS5, G5, A5, B5 = 74, 76, 78, 79, 81, 83


# ==============================================================================
# DSP & MIXING UTILITIES (Zero-RuntimeWarning Safe)
# ==============================================================================

def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((float(midi) - 69.0) / 12.0))


def safe_pow(arr: np.ndarray, exp: float) -> np.ndarray:
    return np.power(np.maximum(0.0, arr), exp)


def pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    p = float(np.clip(pan, -1.0, 1.0))
    angle = (p + 1.0) * (math.pi * 0.25)
    return np.stack([mono * math.cos(angle), mono * math.sin(angle)], axis=-1).astype(np.float32)


def add_event(bus: np.ndarray, event: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    if event.size == 0 or gain == 0.0:
        return
    ev = pan_stereo(event, 0.0) if event.ndim == 1 else event.astype(np.float32, copy=False)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(ev) <= 0:
        return
    src0 = max(0, -idx)
    dst0 = max(0, idx)
    n = min(len(ev) - src0, len(bus) - dst0)
    if n > 0:
        bus[dst0 : dst0 + n] += (ev[src0 : src0 + n] * float(gain)).astype(np.float32)


def butter_sos(
    audio: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        lo = float(np.clip(cutoff[0] / nyq, 1e-4, 0.990))
        hi = float(np.clip(cutoff[1] / nyq, lo + 1e-4, 0.995))
        wn: float | list[float] = [lo, hi]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.995))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, audio, axis=0).astype(np.float32)


def make_env(n: int, attack_s: float, release_s: float) -> np.ndarray:
    env = np.ones(n, dtype=np.float64)
    na = min(n, max(1, int(round(attack_s * SR))))
    nr = min(n, max(1, int(round(release_s * SR))))
    if na > 1:
        env[:na] *= 0.5 - 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, na, dtype=np.float64))
    if nr > 1:
        env[-nr:] *= 0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, nr, dtype=np.float64))
    return np.maximum(0.0, env)


# ==============================================================================
# INSTRUMENT SYNTHESIZERS (Punchy 124 BPM Modern Science-Action Underscore)
# ==============================================================================

def synth_marimba_pluck(midi: float, dur_s: float = 0.32, bright: float = 0.55, pan: float = 0.0) -> np.ndarray:
    """Warm woody marimba/kalimba science pluck with crisp mallet transient."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi)

    env1 = np.exp(-t / max(0.038, dur_s * 0.34))
    env2 = np.exp(-t / max(0.014, dur_s * 0.11))
    env3 = np.exp(-t / max(0.009, dur_s * 0.06))

    sig = (
        1.00 * np.sin(2.0 * math.pi * f * t) * env1
        + (0.22 + 0.18 * bright) * np.sin(2.0 * math.pi * (f * 2.0) * t) * env2
        + (0.09 + 0.13 * bright) * np.sin(2.0 * math.pi * (f * 4.0) * t) * env3
    )
    mallet = np.sin(2.0 * math.pi * (f * 3.0) * t) * np.exp(-t / 0.0038) * (0.16 + 0.11 * bright)
    mono = (sig + mallet) * make_env(n, 0.0022, 0.018)
    return pan_stereo(mono.astype(np.float32), pan=pan)


def synth_clean_bass(midi: float, dur_s: float = 0.26, punch: float = 0.60) -> np.ndarray:
    """Tight, buoyant palm-muted modern synth bass tuned for 124 BPM momentum."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi)

    env = np.exp(-t / max(0.055, dur_s * 0.54))
    h2_env = np.exp(-t / max(0.028, dur_s * 0.24))
    sig = (
        1.00 * np.sin(2.0 * math.pi * f * t) * env
        + (0.36 + 0.20 * punch) * np.sin(2.0 * math.pi * (f * 2.0) * t) * h2_env
        + 0.12 * np.sin(2.0 * math.pi * (f * 3.0) * t) * np.exp(-t / 0.042)
    )
    mono = butter_sos(sig, "low", 480.0 + 260.0 * punch, order=2)
    mono = np.tanh(mono * 1.22) * make_env(n, 0.004, 0.022)
    return pan_stereo(mono.astype(np.float32), pan=0.0)


def synth_felt_pad_chord(
    midis: tuple[int, ...],
    dur_s: float,
    attack_s: float = 0.30,
    release_s: float = 0.40,
    warmth_hz: float = 1750.0,
) -> np.ndarray:
    """Silky, wide stereo modern felt-synth pad chord (uplifting & confident)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    env = make_env(n, attack_s, release_s)

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    scale = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f = midi_to_hz(m)
        f_l = f * (2.0 ** (-0.038 / 12.0))
        f_r = f * (2.0 ** (+0.038 / 12.0))
        wl = (
            0.76 * np.sin(2.0 * math.pi * f_l * t)
            + 0.18 * np.sin(2.0 * math.pi * (2.0 * f_l) * t + 0.4 * idx)
            + 0.06 * np.sin(2.0 * math.pi * (3.0 * f_l) * t)
        )
        wr = (
            0.76 * np.sin(2.0 * math.pi * f_r * t + 0.25)
            + 0.18 * np.sin(2.0 * math.pi * (2.0 * f_r) * t + 0.9 * idx)
            + 0.06 * np.sin(2.0 * math.pi * (3.0 * f_r) * t)
        )
        left += wl * scale
        right += wr * scale

    lfo = 0.92 + 0.08 * np.sin(2.0 * math.pi * 0.62 * t)
    st = np.stack([left * env * lfo, right * env * lfo], axis=-1).astype(np.float32)
    return butter_sos(st, "low", warmth_hz, order=2)


def synth_heroic_brass_warm_swell(
    midis: tuple[int, ...],
    dur_s: float,
) -> np.ndarray:
    """Warm, confident cinema poly-synth / French-horn harmonic swell (`slug_flick` -> 29.95s)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    env = make_env(n, min(0.62, dur_s * 0.22), min(0.52, dur_s * 0.18))
    shimmer_lfo = 0.93 + 0.07 * np.sin(2.0 * math.pi * 0.48 * t)

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    scale = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f = midi_to_hz(m)
        f_l = f * (2.0 ** (-0.045 / 12.0))
        f_r = f * (2.0 ** (+0.045 / 12.0))
        bloom = 0.65 + 0.35 * np.sin(math.pi * np.clip(u * 0.85 + 0.10, 0.0, 1.0))
        wl = (
            0.70 * np.sin(2.0 * math.pi * f_l * t)
            + 0.24 * bloom * np.sin(2.0 * math.pi * (2.0 * f_l) * t + 0.3 * idx)
            + 0.11 * bloom * np.sin(2.0 * math.pi * (3.0 * f_l) * t + 0.7 * idx)
            + 0.05 * bloom * np.sin(2.0 * math.pi * (4.0 * f_l) * t)
        )
        wr = (
            0.70 * np.sin(2.0 * math.pi * f_r * t + 0.20)
            + 0.24 * bloom * np.sin(2.0 * math.pi * (2.0 * f_r) * t + 0.8 * idx)
            + 0.11 * bloom * np.sin(2.0 * math.pi * (3.0 * f_r) * t + 1.2 * idx)
            + 0.05 * bloom * np.sin(2.0 * math.pi * (4.0 * f_r) * t)
        )
        left += wl * scale
        right += wr * scale

    st = np.stack([left * env * shimmer_lfo, right * env * shimmer_lfo], axis=-1).astype(np.float32)
    return butter_sos(st, "low", 2450.0, order=2)


def synth_soft_kick(weight: float = 0.80) -> np.ndarray:
    """Tight, punchy 124 BPM pop-science kick pulse (zero boomy mud)."""
    dur = 0.13
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur
    freq = 134.0 * np.exp(-t / 0.017) + 50.0
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * np.exp(-t / 0.048) * weight
    click = np.sin(2.0 * math.pi * 1750.0 * t) * np.exp(-t / 0.0024) * 0.18
    mono = np.tanh((body + click) * 1.30) * make_env(n, 0.001, 0.014) * (1.0 - 0.1 * u)
    return pan_stereo(mono.astype(np.float32), pan=0.0)


def synth_rim_snap(rng: np.random.Generator, pan: float = 0.14) -> np.ndarray:
    """Crisp modern rim-click / snap accent on backbeats."""
    dur = 0.060
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    wood = (
        np.sin(2.0 * math.pi * 960.0 * t) * np.exp(-t / 0.010) * 0.46
        + np.sin(2.0 * math.pi * 1940.0 * t) * np.exp(-t / 0.0075) * 0.32
    )
    snap = butter_sos(rng.standard_normal(n), "band", (2000.0, 6600.0), order=3) * np.exp(-t / 0.011) * 0.58
    mono = (wood + snap) * make_env(n, 0.0005, 0.011)
    return pan_stereo(mono.astype(np.float32), pan=pan)


def synth_shaker_tick(rng: np.random.Generator, accent: bool = False, pan: float = -0.22) -> np.ndarray:
    """Silky airy 16th-note shaker pulse driving 124 BPM forward curiosity."""
    dur = 0.038 if accent else 0.025
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    noise = butter_sos(rng.standard_normal(n), "band", (6000.0, 13500.0), order=3)
    env = np.exp(-t / (0.013 if accent else 0.0075)) * make_env(n, 0.0018, 0.005)
    amp = 0.25 if accent else 0.13
    return pan_stereo((noise * env * amp).astype(np.float32), pan=pan)


def synth_bright_riser(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Clean upward D-major harmonic tension swell cutting off cleanly right at `SILENCE_START_S`."""
    n = max(4, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    env = safe_pow(u, 2.1) * make_env(n, 0.04, 0.012)

    f1 = 293.66 * (1.0 + 1.0 * safe_pow(u, 1.45))
    f2 = 440.00 * (1.0 + 1.0 * safe_pow(u, 1.45))
    p1 = 2.0 * math.pi * np.cumsum(f1) / SR
    p2 = 2.0 * math.pi * np.cumsum(f2) / SR
    tones = (0.36 * np.sin(p1) + 0.26 * np.sin(p2)) * env

    air_l = butter_sos(rng.standard_normal(n), "band", (1500.0, 7200.0), order=2) * env * 0.28
    air_r = butter_sos(rng.standard_normal(n), "band", (1650.0, 7600.0), order=2) * env * 0.28
    return np.stack([(tones + air_l).astype(np.float32), (tones + air_r).astype(np.float32)], axis=-1)
