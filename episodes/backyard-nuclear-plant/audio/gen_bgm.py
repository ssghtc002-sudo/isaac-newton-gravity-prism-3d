"""
gen_bgm.py — Bespoke 3-Act Science Explainer BGM Composer for Episode:
"How a Hole in Your Yard Becomes a Nuclear Power Plant" (15.0 s @ 60 fps, 900 frames).

Generates:
    episodes/backyard-nuclear-plant/audio/output/bgm_stem.wav
    - 48000 Hz, Stereo, PCM_16, exact 15.000 s (720,000 samples)
    - Key & Tempo: D minor -> F major @ 120 BPM (0.500 s/beat, 0.125 s/16th, 2.000 s/bar)
    - Style: Clean, modern Kurzgesagt / ZackDFilms electronic-cinematic science groove:
      * Beat 1A-1B (0.00-3.25s): Curious plucky muted synth bass pulse + crisp hi-hat/tick
        rhythm + nimble mallet-pluck motif synced to control rod drop & turbine spin-up.
      * Beat 1C (3.25-4.40s): Rising tension snare roll & filter-opening synth swell
        building into the pipe burst and concrete containment dome drop.
      * MANDATORY Climax BGM Mute (EV["bgm_silence_start"] = 4.400s .. EV["bgm_resume"] = 4.733s,
        333 ms exact digital 0.000 silence) so the 4-ft concrete dome slam hits with maximum punch.
      * Post-Slam Bridge (4.733-5.75s): Deep sub-impact + warm Dm(add9) transition into the pool.
      * Beat 2 (5.75-8.75s): Shimmering airy electric-blue 16th arpeggio + warm sub pad
        matching the Cherenkov spent-fuel glow.
      * Beat 3-4 (8.75-15.00s): Energetic uplifting F major progression (cooling tower rise,
        garden gnome & pellet macro, power surge to town) swelling to a clean resolved finale
        chord at 14.50s with a silky tail fade to 15.00s.
    - Vocal-pocket EQ carve (250-3500 Hz) so narration sits cleanly in front of the score.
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

import nuclear_contract as C  # noqa: E402

OUTPUT_DIR = AUDIO_DIR / "output"
BGM_STEM_PATH = OUTPUT_DIR / "bgm_stem.wav"

SR: int = 48000
CHANNELS: int = 2
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))

BPM: float = 120.0
BEAT_S: float = 60.0 / BPM          # 0.500 s
EIGHTH_S: float = BEAT_S * 0.5      # 0.250 s
SIXTEENTH_S: float = BEAT_S * 0.25  # 0.125 s
BAR_S: float = BEAT_S * 4.0         # 2.000 s


# ── Core DSP Helpers ──────────────────────────────────────────────────────────

def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _midi_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _butter(
    sig: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, (tuple, list)):
        wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.99)) for c in cutoff]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.99))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, sig.astype(np.float64), axis=0).astype(np.float32)


def _peaking_eq(st: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    a_lin = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / SR
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    norm = 1.0 + alpha / a_lin
    b = np.array([1.0 + alpha * a_lin, -2.0 * cw, 1.0 - alpha * a_lin], dtype=np.float64) / norm
    a = np.array([1.0, (-2.0 * cw) / norm, (1.0 - alpha / a_lin) / norm], dtype=np.float64)
    return signal.lfilter(b, a, st.astype(np.float64), axis=0).astype(np.float32)


def _add_stereo(
    bus: np.ndarray,
    ev: np.ndarray,
    start_s: float,
    pan: float = 0.0,
    gain: float = 1.0,
) -> None:
    """Mix mono or stereo buffer into stereo bus at exact sample offset."""
    if ev.size == 0:
        return
    if ev.ndim == 1:
        ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi / 4.0)
        ev_st = np.stack([ev * math.cos(ang), ev * math.sin(ang)], axis=-1).astype(np.float32)
    else:
        ev_st = ev.astype(np.float32, copy=False)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(ev_st) <= 0:
        return
    s0 = max(0, -idx)
    d0 = max(0, idx)
    n = min(len(ev_st) - s0, len(bus) - d0)
    if n > 0:
        bus[d0 : d0 + n] += ev_st[s0 : s0 + n] * float(gain)


def _space_reverb(st: np.ndarray, wet: float = 0.20) -> np.ndarray:
    """Clean stereo studio diffusion reverb (prime tap network, airy band-limited tail)."""
    n = len(st)
    taps_l = [(19, 0.34), (37, 0.27), (61, 0.21), (97, 0.16), (139, 0.12), (199, 0.08), (271, 0.05)]
    taps_r = [(23, 0.33), (43, 0.26), (67, 0.21), (103, 0.15), (149, 0.11), (211, 0.08), (283, 0.05)]
    rev = np.zeros_like(st, dtype=np.float32)
    mid = 0.5 * (st[:, 0] + st[:, 1])
    for ms, g in taps_l:
        d = int(round(ms * 0.001 * SR))
        if d < n:
            rev[d:, 0] += (st[:-d, 0] * 0.68 + mid[:-d] * 0.32) * g
    for ms, g in taps_r:
        d = int(round(ms * 0.001 * SR))
        if d < n:
            rev[d:, 1] += (st[:-d, 1] * 0.68 + mid[:-d] * 0.32) * g
    rev = _butter(rev, "band", (220.0, 6200.0), order=2)
    return (st + rev * float(wet)).astype(np.float32)


def _band_limited_saw(freq: float | np.ndarray, t: np.ndarray, max_h: int = 12, rolloff: float = 1.05) -> np.ndarray:
    """Warm band-limited additive sawtooth safely below Nyquist."""
    f_ref = float(np.max(freq)) if isinstance(freq, np.ndarray) else float(freq)
    if f_ref <= 1.0:
        return np.zeros(len(t), dtype=np.float32)
    n_h = max(1, min(max_h, int(0.42 * SR / f_ref)))
    if isinstance(freq, np.ndarray):
        ph = 2.0 * math.pi * np.cumsum(freq.astype(np.float64)) / float(SR)
    else:
        ph = 2.0 * math.pi * float(freq) * t.astype(np.float64)
    acc = np.zeros(len(t), dtype=np.float64)
    for k in range(1, n_h + 1):
        acc += (1.0 / (k ** rolloff)) * np.sin(k * ph)
    return (acc * 0.55).astype(np.float32)


# ── Kurzgesagt / ZackDFilms Electronic-Cinematic Instruments ──────────────────

def _synth_muted_bass_pluck(
    midi: float,
    dur_s: float = 0.24,
    brightness: float = 0.45,
) -> np.ndarray:
    """Curious plucky muted electronic synth bass (round sub + snappy damped filter envelope)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)

    # Subtle transient pitch punch (analogue Moog-style pluck)
    f_inst = f0 * (1.0 + 0.045 * np.exp(-55.0 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst.astype(np.float64)) / float(SR)

    sub = np.sin(ph).astype(np.float32) * 0.65
    harm = (
        np.sin(2.0 * ph).astype(np.float32) * 0.34
        + np.sin(3.0 * ph).astype(np.float32) * (0.20 * brightness)
        + np.sin(4.0 * ph).astype(np.float32) * (0.11 * brightness)
        + np.sin(5.0 * ph).astype(np.float32) * (0.06 * brightness)
    ) * np.exp(-16.0 * t)

    # Snappy pluck envelope
    att = np.clip(t / 0.0035, 0.0, 1.0)
    dec = np.exp(-9.5 * t)
    rel = np.clip((dur_s - t) / 0.020, 0.0, 1.0)
    y = (sub + harm) * att * dec * rel
    y = _butter(y, "low", 340.0 + 520.0 * brightness, order=2)
    return np.tanh(y * 1.15).astype(np.float32)


def _synth_curious_mallet(
    midi: float,
    dur_s: float = 0.22,
    brightness: float = 0.55,
) -> np.ndarray:
    """Clean Kurzgesagt wooden-glass science-explainer pluck (FM-style soft mallet)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    mod_env = np.exp(-32.0 * t) * (1.2 * brightness)
    mod = np.sin(2.0 * math.pi * (f0 * 2.0) * t) * mod_env
    carrier = np.sin(2.0 * math.pi * f0 * t + mod) * 0.72
    overtone = np.sin(2.0 * math.pi * (f0 * 3.004) * t) * np.exp(-26.0 * t) * (0.22 * brightness)
    env = np.clip(t / 0.0025, 0.0, 1.0) * np.exp(-11.0 * t) * np.clip((dur_s - t) / 0.018, 0.0, 1.0)
    y = (carrier + overtone) * env
    return _butter(y, "low", 2400.0 + 2200.0 * brightness, order=2).astype(np.float32)


def _synth_hihat_tick(
    rng: np.random.Generator,
    is_accent: bool = False,
    open_amt: float = 0.0,
) -> np.ndarray:
    """Crisp electronic hi-hat & precision science tick (sits cleanly above vocal pocket)."""
    dur = 0.045 + 0.085 * float(np.clip(open_amt, 0.0, 1.0))
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    nz = rng.standard_normal(n).astype(np.float32)
    hat = _butter(nz, "band", (6200.0, 13800.0), order=2)
    decay = (45.0 if open_amt > 0.2 else 115.0) * (0.85 if is_accent else 1.15)
    env = np.clip(t / 0.0008, 0.0, 1.0) * np.exp(-decay * t) * np.clip((dur - t) / 0.006, 0.0, 1.0)

    # Subtle woody rim click on accented ticks
    if is_accent:
        click_f = 2380.0 + float(rng.uniform(-25.0, 25.0))
        click = np.sin(2.0 * math.pi * click_f * t) * np.exp(-140.0 * t) * 0.28
    else:
        click = 0.0
    return (hat * env * (1.0 if is_accent else 0.72) + click).astype(np.float32)


def _synth_soft_kick(pitch_hz: float = 54.0, punch: float = 1.0) -> np.ndarray:
    """Tight modern electronic kick drum (punchy transient + clean D-tuned low end)."""
    dur = 0.30
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f_inst = pitch_hz * (1.0 + 2.4 * np.exp(-44.0 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst.astype(np.float64)) / float(SR)
    body = np.sin(ph).astype(np.float32) * np.exp(-11.5 * t)
    click = np.sin(2.0 * math.pi * 1650.0 * t) * np.exp(-220.0 * t) * 0.18 * punch
    env = np.clip(t / 0.0018, 0.0, 1.0) * np.clip((dur - t) / 0.02, 0.0, 1.0)
    return np.tanh((body + click) * (1.05 + 0.15 * punch)).astype(np.float32) * env


def _synth_tension_snare(rng: np.random.Generator, pitch_hz: float = 195.0, tightness: float = 0.5) -> np.ndarray:
    """Tight electronic-cinematic buildup snare for Beat 1C riser."""
    dur = 0.14
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f_inst = pitch_hz * (1.0 + 0.55 * np.exp(-65.0 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst.astype(np.float64)) / float(SR)
    tone = np.sin(ph).astype(np.float32) * np.exp(-(34.0 + 18.0 * tightness) * t) * 0.52
    wires = _butter(rng.standard_normal(n).astype(np.float32), "band", (1400.0 + 1800.0 * tightness, 9500.0), order=2)
    wires *= np.exp(-(24.0 + 20.0 * tightness) * t) * 0.72
    env = np.clip(t / 0.0012, 0.0, 1.0) * np.clip((dur - t) / 0.01, 0.0, 1.0)
    return np.tanh((tone + wires) * 1.15).astype(np.float32) * env


def _synth_riser_swell(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Beat 1C rising synth chord + swept air riser peaking right before 4.40s dome mute."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / max(0.01, dur_s), 0.0, 1.0)

    # Rising pitch glide + A7sus4 tension harmonics
    f_base = _midi_hz(57.0) * (1.0 + 0.50 * (u ** 1.6))  # A3 -> E4 glide
    f_fifth = _midi_hz(64.0) * (1.0 + 0.50 * (u ** 1.6))
    s_l = _band_limited_saw(f_base * 1.003, t, max_h=8, rolloff=1.1) * 0.45 + _band_limited_saw(f_fifth * 0.997, t, max_h=8, rolloff=1.1) * 0.35
    s_r = _band_limited_saw(f_base * 0.997, t, max_h=8, rolloff=1.1) * 0.45 + _band_limited_saw(f_fifth * 1.003, t, max_h=8, rolloff=1.1) * 0.35

    # Progressive low-pass filter opening (crossfade dark -> bright)
    st_synth = np.stack([s_l, s_r], axis=-1)
    dark = _butter(st_synth, "low", 900.0, order=2)
    bright = _butter(st_synth, "low", 4600.0, order=2)
    st_synth = dark * (1.0 - u[:, None]) + bright * (u[:, None] ** 1.2)

    # Airy white-noise upward sweep
    nz = np.stack([rng.standard_normal(n), rng.standard_normal(n)], axis=-1).astype(np.float32)
    nz_lo = _butter(nz, "band", (400.0, 1600.0), order=2)
    nz_hi = _butter(nz, "band", (1800.0, 7800.0), order=2)
    nz_sw = nz_lo * (1.0 - u[:, None]) * 0.28 + nz_hi * (u[:, None] ** 1.6) * 0.52

    ramp = (0.14 + 0.86 * (u ** 2.1)) * np.clip(t / 0.05, 0.0, 1.0) * np.clip((dur_s - t) / 0.010, 0.0, 1.0)
    return ((st_synth * 0.52 + nz_sw * 0.42) * ramp[:, None]).astype(np.float32)


def _synth_cherenkov_arp(midi: float, dur_s: float = 0.32, shimmer: float = 0.75) -> np.ndarray:
    """Shimmering airy electric-blue Cherenkov crystal arpeggio note."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)

    # Pure glassy sine + shimmering harmonic bell partials
    fm = np.sin(2.0 * math.pi * (f0 * 2.0) * t) * np.exp(-22.0 * t) * (0.55 * shimmer)
    y = (
        np.sin(2.0 * math.pi * f0 * t + fm) * 0.58
        + np.sin(2.0 * math.pi * (f0 * 2.002) * t) * np.exp(-7.5 * t) * (0.26 * shimmer)
        + np.sin(2.0 * math.pi * (f0 * 3.005) * t) * np.exp(-13.0 * t) * (0.14 * shimmer)
        + np.sin(2.0 * math.pi * (f0 * 4.0) * t) * np.exp(-19.0 * t) * (0.08 * shimmer)
    )
    att = np.clip(t / 0.004, 0.0, 1.0)
    dec = np.exp(-5.4 * t)
    rel = np.clip((dur_s - t) / 0.045, 0.0, 1.0)
    y = y * att * dec * rel
    return _butter(y, "high", 260.0, order=2).astype(np.float32)


def _synth_warm_pad_chord(
    midis: list[float],
    dur_s: float,
    attack_s: float = 0.35,
    release_s: float = 0.45,
    cutoff_hz: float = 2400.0,
    detune_cents: float = 7.5,
    swell: bool = False,
) -> np.ndarray:
    """Lush wide-stereo modern electronic-cinematic supersaw/sine pad chord."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)

    att = np.clip(t / max(0.015, attack_s), 0.0, 1.0) ** 1.25
    rel = np.clip((dur_s - t) / max(0.02, release_s), 0.0, 1.0) ** 1.15
    if swell:
        u = np.clip(t / max(0.01, dur_s), 0.0, 1.0)
        env = att * rel * (0.48 + 0.65 * (u ** 1.3))
    else:
        env = att * rel

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    scale = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f0 = _midi_hz(m)
        spread = 0.16 if m < 52 else (0.38 if m < 65 else 0.56)
        pan_base = -spread if (idx % 2 == 0) else spread
        for det, pan_off in ((-detune_cents, -0.16), (0.0, 0.0), (+detune_cents, +0.16)):
            f = f0 * (2.0 ** (det / 1200.0))
            vib = 0.0018 * np.sin(2.0 * math.pi * (3.8 + 0.3 * (idx % 3)) * t)
            ph = 2.0 * math.pi * f * (t + vib / (2.0 * math.pi * 4.0))
            v = (
                np.sin(ph) * 0.58
                + np.sin(2.0 * ph) * 0.24
                + np.sin(3.0 * ph) * 0.12
                + np.sin(4.0 * ph) * 0.06
                + np.sin(5.0 * ph) * 0.03
            ) * (0.34 * scale)
            ang = (float(np.clip(pan_base + pan_off, -0.88, 0.88)) + 1.0) * (math.pi / 4.0)
            out_l += v * math.cos(ang)
            out_r += v * math.sin(ang)

    st = np.stack([out_l, out_r], axis=-1) * env[:, None]
    return _butter(st, "low", cutoff_hz, order=2).astype(np.float32)


def _synth_sub_pad(midi: float, dur_s: float, attack_s: float = 0.22, release_s: float = 0.30) -> np.ndarray:
    """Clean dead-center warm sub-bass pad (fundamental + gentle 2nd harmonic)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    env = np.clip(t / max(0.01, attack_s), 0.0, 1.0) * np.clip((dur_s - t) / max(0.015, release_s), 0.0, 1.0)
    y = (np.sin(2.0 * math.pi * f0 * t) * 0.72 + np.sin(2.0 * math.pi * (2.0 * f0) * t) * 0.28) * env
    return _butter(y, "low", 210.0, order=2).astype(np.float32)


def _synth_sub_impact(pitch_hz: float = 36.708, dur_s: float = 0.95) -> np.ndarray:
    """Deep sub-bass impact drop for post-dome-slam BGM resume at 4.733s."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f_inst = pitch_hz * (1.0 + 1.25 * np.exp(-22.0 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst.astype(np.float64)) / float(SR)
    y = (np.sin(ph).astype(np.float32) * 0.80 + np.sin(2.0 * ph).astype(np.float32) * 0.22 * np.exp(-5.0 * t))
    env = np.clip(t / 0.004, 0.0, 1.0) * np.exp(-2.3 * t) * np.clip((dur_s - t) / 0.08, 0.0, 1.0)
    return np.tanh(y * env * 1.15).astype(np.float32)


def _synth_uplifting_lead(midi: float, dur_s: float = 0.36, bright: float = 0.72) -> np.ndarray:
    """Bright, friendly Kurzgesagt lead synth pluck for Beat 3-4 uplifting payoff."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    s1 = _band_limited_saw(f0 * 0.997, t, max_h=10, rolloff=1.15)
    s2 = _band_limited_saw(f0 * 1.003, t, max_h=10, rolloff=1.15)
    pure = np.sin(2.0 * math.pi * f0 * t).astype(np.float32)
    att = np.clip(t / 0.008, 0.0, 1.0)
    dec = 0.35 + 0.65 * np.exp(-6.5 * t)
    rel = np.clip((dur_s - t) / 0.055, 0.0, 1.0)
    env = att * dec * rel
    st = np.stack([(pure * 0.48 + s1 * 0.52) * env, (pure * 0.48 + s2 * 0.52) * env], axis=-1)
    return _butter(st, "low", 1800.0 + 2600.0 * bright, order=2).astype(np.float32)


def _synth_sparkle_chime(midi: float, dur_s: float = 0.75) -> np.ndarray:
    """Airy crystalline ping for Cherenkov peak, pellet glint, and town power-on."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    y = (
        np.sin(2.0 * math.pi * f0 * t) * 0.62
        + np.sin(2.0 * math.pi * (2.0 * f0) * t) * np.exp(-5.0 * t) * 0.25
        + np.sin(2.0 * math.pi * (3.0 * f0) * t) * np.exp(-9.0 * t) * 0.13
    )
    env = np.clip(t / 0.005, 0.0, 1.0) * np.exp(-3.6 * t) * np.clip((dur_s - t) / 0.06, 0.0, 1.0)
    return (y * env).astype(np.float32)


# ── Full 3-Act Composition (0.00s - 15.00s) ───────────────────────────────────

def compose_bgm_array() -> tuple[np.ndarray, float, float]:
    """Compose the full 15.000 s stereo 48 kHz 3-Act nuclear science explainer BGM."""
    rng = np.random.default_rng(20260235)  # Deterministic episode seed

    sil_start = _ev_s("bgm_silence_start")  # f=264 -> 4.4000 s
    sil_end = _ev_s("bgm_resume")           # f=284 -> 4.7333 s

    # Separate buses so sub-bass stays crisp & dead-center while synths/perc get stereo air
    sub_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    synth_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    perc_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # ── ACT 1A-1B (0.00s - 3.25s): Curious Plucky Muted Bass + Crisp Hi-Hat/Tick ──
    # 120 BPM 16th-note syncopated D minor curiosity groove
    # Bass pattern (1 bar = 16 sixteenths): D2 (38), F2 (41), G2 (43), A2 (45), C3 (48)
    bass_groove_1 = [
        (0, 38.0, 0.28, 0.55), (3, 38.0, 0.18, 0.42), (6, 41.0, 0.22, 0.48),
        (8, 38.0, 0.26, 0.52), (10, 45.0, 0.20, 0.46), (12, 43.0, 0.24, 0.50),
        (14, 41.0, 0.19, 0.44),
    ]
    bass_groove_2 = [
        (0, 38.0, 0.28, 0.62), (3, 50.0, 0.18, 0.56), (6, 46.0, 0.24, 0.55),
        (8, 46.0, 0.26, 0.58), (10, 48.0, 0.20, 0.58), (12, 45.0, 0.24, 0.56),
        (14, 48.0, 0.19, 0.52),
    ]
    # Curious Kurzgesagt upper mallet motif (D4=62, F4=65, G4=67, A4=69, C5=72)
    mallet_seq = [62.0, 65.0, 69.0, 65.0, 67.0, 69.0, 72.0, 69.0]

    for bar in range(2):
        bar_t0 = bar * BAR_S
        pat = bass_groove_1 if bar == 0 else bass_groove_2
        for step, midi, dur, br in pat:
            t_ev = bar_t0 + step * SIXTEENTH_S
            if t_ev >= 3.24:
                continue
            pluck = _synth_muted_bass_pluck(midi, dur_s=dur, brightness=br)
            _add_stereo(sub_bus, pluck, t_ev, pan=0.0, gain=0.52 if step in (0, 8) else 0.40)

    # Crisp 16th hi-hat/tick rhythm + soft pulse kick across Beat 1A-1B (0.00-3.25s)
    for step in range(int(round(3.25 / SIXTEENTH_S))):
        t_st = step * SIXTEENTH_S
        pos = step % 4
        groove_w = (1.00, 0.40, 0.72, 0.46)[pos]
        is_acc = pos in (0, 2)
        pan_h = -0.26 if (step % 2 == 0) else +0.26
        open_h = 0.35 if (step % 8 == 6) else 0.0
        hat = _synth_hihat_tick(rng, is_accent=is_acc, open_amt=open_h)
        _add_stereo(perc_bus, hat, t_st, pan=pan_h, gain=(0.24 if t_st < 1.50 else 0.30) * groove_w)

        # Light muted kick on quarter notes after rod drop starts (0.25s+)
        if step % 4 == 0 and t_st < 3.20:
            _add_stereo(sub_bus, _synth_soft_kick(54.0, punch=0.72), t_st, pan=0.0, gain=0.34 if t_st < 1.50 else 0.42)

        # Playful curious mallet plucks on 8th notes
        if step % 2 == 0 and t_st >= 0.20:
            m_idx = (step // 2) % len(mallet_seq)
            m_note = mallet_seq[m_idx] + (12.0 if (t_st >= 1.75 and m_idx % 4 == 3) else 0.0)
            pan_m = -0.32 if (m_idx % 2 == 0) else +0.32
            mal = _synth_curious_mallet(m_note, dur_s=0.20, brightness=0.50 if t_st < 1.50 else 0.68)
            _add_stereo(synth_bus, mal, t_st, pan=pan_m, gain=0.22 if t_st < 1.50 else 0.27)

    # Subtle warm pad bed under Beat 1A-1B (Dm9 -> Bbmaj7/D)
    _add_stereo(
        synth_bus,
        _synth_warm_pad_chord([50.0, 57.0, 62.0, 65.0], dur_s=1.70, attack_s=0.28, release_s=0.32, cutoff_hz=1550.0),
        0.02,
        gain=0.18,
    )
    _add_stereo(
        synth_bus,
        _synth_warm_pad_chord([46.0, 53.0, 57.0, 62.0, 65.0], dur_s=1.80, attack_s=0.22, release_s=0.28, cutoff_hz=1950.0),
        1.50,
        gain=0.23,
    )
    # Subtle chime accent right when control rods lock into glowing core (1.133s) & turbine spins up (1.75s)
    _add_stereo(synth_bus, _synth_sparkle_chime(74.0, dur_s=0.55), _ev_s("rod_lock"), pan=0.18, gain=0.14)
    _add_stereo(synth_bus, _synth_sparkle_chime(81.0, dur_s=0.55), _ev_s("turbine_spin_up"), pan=-0.22, gain=0.15)

    # ── ACT 1C (3.25s - 4.40s): Rising Tension Snare & Synth Swell -> Dome Drop ──
    # Driving low pulsing bass pushing upward (G2 -> A2)
    for k, t_b in enumerate(np.arange(3.25, sil_start - 0.04, SIXTEENTH_S)):
        u = float(np.clip((t_b - 3.25) / (sil_start - 3.25), 0.0, 1.0))
        b_midi = 43.0 if u < 0.45 else 45.0
        if k % 2 == 0:
            _add_stereo(sub_bus, _synth_muted_bass_pluck(b_midi, dur_s=0.18, brightness=0.55 + 0.40 * u), float(t_b), pan=0.0, gain=0.40 + 0.16 * u)
        # Tightening crisp hi-hat urgency
        hat = _synth_hihat_tick(rng, is_accent=(k % 2 == 0), open_amt=0.12 * u)
        _add_stereo(perc_bus, hat, float(t_b), pan=(-0.22 if k % 2 == 0 else +0.22), gain=0.24 + 0.16 * u)

    # Accelerating rising tension snare roll (16ths -> 32nds peaking right at 4.38s)
    t_sn = 3.25
    sn_idx = 0
    while t_sn < sil_start - 0.025:
        u = float(np.clip((t_sn - 3.25) / (sil_start - 3.25), 0.0, 1.0))
        sn_pitch = 175.0 + 135.0 * (u ** 1.3)
        sn = _synth_tension_snare(rng, pitch_hz=sn_pitch, tightness=0.35 + 0.65 * u)
        pan_sn = -0.18 if (sn_idx % 2 == 0) else +0.18
        _add_stereo(perc_bus, sn, t_sn, pan=pan_sn, gain=0.18 + 0.42 * (u ** 1.45))
        step_sn = SIXTEENTH_S * (1.0 - 0.56 * u)  # Accelerates smoothly into 32nds
        t_sn += max(0.052, step_sn)
        sn_idx += 1

    # Rising synth tension chord (Gm7 -> A7sus4) + swept riser peaking at 4.39s
    riser_dur = max(0.20, (sil_start - 0.008) - 3.25)
    _add_stereo(
        synth_bus,
        _synth_warm_pad_chord([43.0, 50.0, 55.0, 58.0, 65.0], dur_s=0.62, attack_s=0.14, release_s=0.14, cutoff_hz=2600.0, swell=True),
        3.25,
        gain=0.30,
    )
    _add_stereo(
        synth_bus,
        _synth_warm_pad_chord([45.0, 52.0, 57.0, 62.0, 67.0, 73.0], dur_s=max(0.20, sil_start - 3.78), attack_s=0.12, release_s=0.05, cutoff_hz=4200.0, swell=True),
        3.78,
        gain=0.38,
    )
    _add_stereo(synth_bus, _synth_riser_swell(rng, dur_s=riser_dur), 3.25, gain=0.58)

    # ── MANDATORY CLIMAX BGM MUTE: 4.400s .. 4.733s (333 ms TOTAL SILENCE) ────
    # Enforced post-reverb and post-EQ below; resume cleanly at sil_end = 4.733s!

    # ── POST-SLAM BRIDGE (4.733s - 5.75s): Punchy Resume -> Pool Transition ───
    _add_stereo(sub_bus, _synth_sub_impact(36.708, dur_s=1.02), sil_end, pan=0.0, gain=0.64)
    _add_stereo(sub_bus, _synth_soft_kick(52.0, punch=1.15), sil_end, pan=0.0, gain=0.52)
    _add_stereo(
        synth_bus,
        _synth_warm_pad_chord([38.0, 50.0, 57.0, 62.0, 64.0, 65.0], dur_s=1.12, attack_s=0.025, release_s=0.28, cutoff_hz=3000.0),
        sil_end,
        gain=0.38,
    )
    # Soft rhythmic pickup into Beat 2 Cherenkov drop
    for t_pick, m_pick in ((5.00, 38.0), (5.25, 45.0), (5.50, 41.0)):
        _add_stereo(sub_bus, _synth_muted_bass_pluck(m_pick, dur_s=0.22, brightness=0.45), t_pick, pan=0.0, gain=0.36)
        _add_stereo(perc_bus, _synth_hihat_tick(rng, is_accent=(t_pick == 5.50)), t_pick, pan=0.20, gain=0.22)

    # ── ACT 2 / BEAT 2 (5.75s - 8.75s): Shimmering Airy Electric-Blue Cherenkov ──
    # Harmonic progression: Dm9 (5.75-6.50) -> Bbmaj7 (6.50-7.25) -> Fmaj7 (7.25-8.00) -> C6/9 (8.00-8.75)
    cherenkov_chords = [
        (5.75, 0.85, 38.0, [50.0, 57.0, 64.0, 65.0, 69.0], [62.0, 69.0, 74.0, 76.0, 77.0, 81.0]),  # Dm9
        (6.50, 0.85, 34.0, [46.0, 53.0, 57.0, 62.0, 69.0], [65.0, 69.0, 74.0, 77.0, 81.0, 74.0]),  # Bbmaj7
        (7.25, 0.85, 41.0, [53.0, 60.0, 64.0, 69.0, 72.0], [69.0, 72.0, 76.0, 81.0, 84.0, 76.0]),  # Fmaj7
        (8.00, 0.82, 36.0, [48.0, 55.0, 62.0, 64.0, 69.0], [67.0, 72.0, 76.0, 79.0, 84.0, 86.0]),  # C6/9 lift -> F!
    ]
    for st_c, dur_c, sub_m, pad_notes, arp_notes in cherenkov_chords:
        # Warm sub pad underneath
        _add_stereo(sub_bus, _synth_sub_pad(sub_m, dur_s=dur_c, attack_s=0.14, release_s=0.22), st_c, pan=0.0, gain=0.46)
        # Lush airy electric-blue shimmer pad
        pad = _synth_warm_pad_chord(pad_notes, dur_s=dur_c + 0.08, attack_s=0.18, release_s=0.28, cutoff_hz=3600.0, detune_cents=9.0)
        _add_stereo(synth_bus, pad, st_c, gain=0.30)

        # Shimmering 16th-note crystalline arpeggio panning smoothly across stereo field
        n_steps = int(round(0.75 / SIXTEENTH_S))  # 6 sixteenths per 0.75s chord
        for k in range(n_steps):
            t_a = st_c + k * SIXTEENTH_S
            if t_a >= 8.74:
                break
            m_arp = arp_notes[k % len(arp_notes)]
            pan_a = math.sin((k + st_c * 2.0) * 1.15) * 0.52
            arp_ev = _synth_cherenkov_arp(m_arp, dur_s=0.34, shimmer=0.80)
            _add_stereo(synth_bus, arp_ev, t_a, pan=pan_a, gain=0.24 if k % 2 == 0 else 0.19)

    # Gentle aquatic pulse kick & airy off-beat ticks during Beat 2
    for step in range(int(round(3.00 / EIGHTH_S))):
        t_st = 5.75 + step * EIGHTH_S
        if step % 2 == 0:
            _add_stereo(sub_bus, _synth_soft_kick(50.0, punch=0.55), t_st, pan=0.0, gain=0.28)
        else:
            _add_stereo(perc_bus, _synth_hihat_tick(rng, is_accent=False, open_amt=0.18), t_st, pan=(-0.30 if step % 4 == 1 else +0.30), gain=0.17)

    # Electric-blue Cherenkov event glints (splash glow 7.00s & peak 7.75s)
    _add_stereo(synth_bus, _synth_sparkle_chime(84.0, dur_s=0.85), _ev_s("pool_splash_glow"), pan=-0.28, gain=0.16)
    _add_stereo(synth_bus, _synth_sparkle_chime(88.0, dur_s=0.95), _ev_s("cherenkov_peak"), pan=+0.28, gain=0.18)

    # ── ACT 3 / BEATS 3-4 (8.75s - 15.00s): Energetic Uplifting F Major Payoff ──
    # Bright modern Kurzgesagt progression:
    #   8.75-9.75:  Fmaj9 (cooling tower rises)
    #   9.75-10.75: C/E   (tower locks + clean steam plume)
    #   10.75-11.75: Dm9  (garden gnome + glowing pellet macro)
    #   11.75-12.75: Bbmaj7 (fence & power grid prep)
    #   12.75-13.63: C(add9) (power pulse streaks across wires!)
    #   13.63-15.00: Fmaj9 grand resolved finale chord (town lights up -> peak swell at 14.50s -> fade 15.00s)
    act3_chords = [
        (8.75,  1.08, 41.0, [53.0, 60.0, 64.0, 67.0, 69.0], 0.34, False),  # Fmaj9
        (9.75,  1.08, 40.0, [52.0, 55.0, 60.0, 64.0, 67.0], 0.35, False),  # C/E
        (10.75, 1.08, 38.0, [50.0, 57.0, 60.0, 64.0, 69.0], 0.34, False),  # Dm9
        (11.75, 1.08, 34.0, [46.0, 53.0, 57.0, 62.0, 65.0], 0.37, True),   # Bbmaj7
        (12.75, 0.96, 36.0, [48.0, 55.0, 60.0, 62.0, 67.0, 72.0], 0.42, True),  # C(add9) surge!
    ]
    for st_c, dur_c, sub_m, ch_notes, gn, is_sw in act3_chords:
        _add_stereo(sub_bus, _synth_sub_pad(sub_m, dur_s=dur_c, attack_s=0.10, release_s=0.20), st_c, pan=0.0, gain=0.44)
        _add_stereo(
            synth_bus,
            _synth_warm_pad_chord(ch_notes, dur_s=dur_c + 0.08, attack_s=0.14, release_s=0.26, cutoff_hz=3800.0, swell=is_sw),
            st_c,
            gain=gn,
        )

    # Energetic uplifting driving rhythm + bass groove (8.75s - 13.75s)
    bass_act3_roots = [
        (8.75, 41.0), (9.75, 40.0), (10.75, 38.0), (11.75, 34.0), (12.75, 36.0), (13.633, 41.0),
    ]

    def _root_at(t_q: float) -> float:
        r = 41.0
        for t_r, m_r in bass_act3_roots:
            if t_q >= t_r - 1e-4:
                r = m_r
        return r

    step_idx = 0
    t_cur = 8.75
    while t_cur < 14.25:
        pos = step_idx % 4
        # Taper drums out cleanly once the final resolved chord blooms (13.75s..14.25s)
        taper = 1.0 if t_cur < 13.63 else float(np.clip((14.25 - t_cur) / 0.62, 0.0, 1.0))

        # Energetic four-on-the-floor electronic kick on quarter beats
        if pos == 0 and t_cur < 13.80:
            _add_stereo(sub_bus, _synth_soft_kick(54.0, punch=0.95), t_cur, pan=0.0, gain=0.46 * taper)
        # Crisp electronic snare/clap accent on beats 2 & 4
        if step_idx % 8 == 4 and t_cur < 13.60:
            _add_stereo(perc_bus, _synth_tension_snare(rng, pitch_hz=210.0, tightness=0.72), t_cur, pan=0.0, gain=0.22 * taper)

        # Driving upbeat 16th hi-hats
        if t_cur < 14.00:
            g_h = (0.95, 0.42, 0.78, 0.48)[pos]
            open_h = 0.42 if (step_idx % 4 == 2) else 0.0
            _add_stereo(
                perc_bus,
                _synth_hihat_tick(rng, is_accent=(pos in (0, 2)), open_amt=open_h),
                t_cur,
                pan=(-0.28 if step_idx % 2 == 0 else +0.28),
                gain=0.28 * g_h * taper,
            )

        # Bouncy octave electronic bassline on syncopated 8ths/16ths
        if pos in (0, 2, 3) and t_cur < 13.65:
            root_m = _root_at(t_cur)
            m_b = root_m + (12.0 if pos == 2 else 0.0)
            _add_stereo(
                sub_bus,
                _synth_muted_bass_pluck(m_b, dur_s=0.20, brightness=0.68),
                t_cur,
                pan=0.0,
                gain=(0.44 if pos == 0 else 0.30) * taper,
            )

        t_cur += SIXTEENTH_S
        step_idx += 1

    # Uplifting Kurzgesagt melody & sparkling counter-arp across Beats 3-4 (8.75s - 14.25s)
    melody_notes = [
        # B3A Cooling tower rises (F major bright climb)
        (8.75, 0.34, 72.0), (9.00, 0.24, 74.0), (9.25, 0.34, 77.0), (9.50, 0.24, 76.0),
        (9.75, 0.46, 79.0), (10.25, 0.40, 76.0),
        # B3B Gnome & uranium pellet playful sparkle
        (10.75, 0.32, 74.0), (11.00, 0.24, 77.0), (11.25, 0.34, 81.0), (11.50, 0.24, 79.0),
        (11.75, 0.44, 77.0), (12.25, 0.44, 74.0),
        # B4 Power pulse surge -> town lights up on soaring high F5/A5!
        (12.75, 0.30, 76.0), (13.00, 0.24, 79.0), (13.25, 0.32, 81.0), (13.50, 0.22, 84.0),
        (13.633, 1.15, 81.0),  # Soaring A5 resolved third over Fmaj9 finale!
    ]
    for t_m, d_m, midi_m in melody_notes:
        _add_stereo(synth_bus, _synth_uplifting_lead(midi_m, dur_s=d_m, bright=0.76), t_m, pan=0.14, gain=0.25)

    # Event-locked celebratory glints (tower lock, pellet glint, power pulse, town lights on)
    _add_stereo(synth_bus, _synth_sparkle_chime(84.0, dur_s=0.65), _ev_s("tower_lock"), pan=-0.25, gain=0.15)
    _add_stereo(synth_bus, _synth_sparkle_chime(89.0, dur_s=0.65), _ev_s("pellet_glint"), pan=+0.28, gain=0.17)
    _add_stereo(synth_bus, _synth_sparkle_chime(84.0, dur_s=0.65), _ev_s("power_pulse_launch"), pan=-0.22, gain=0.16)

    # ── FINALE RESOLVED CHORD (13.633s -> swell peak 14.50s -> smooth tail fade 15.00s) ──
    t_fin = _ev_s("town_power_on")  # f=818 -> 13.6333 s
    dur_fin = DURATION_S - t_fin    # 1.3667 s
    _add_stereo(sub_bus, _synth_sub_impact(43.654, dur_s=1.30), t_fin, pan=0.0, gain=0.52)  # F1 warm bloom
    _add_stereo(sub_bus, _synth_sub_pad(41.0, dur_s=dur_fin, attack_s=0.12, release_s=0.48), t_fin, pan=0.0, gain=0.45)

    # Lush resolved Fmaj9 chord swelling into 14.50s and tapering cleanly to 15.00s
    fin_chord = _synth_warm_pad_chord(
        [41.0, 48.0, 53.0, 57.0, 60.0, 64.0, 67.0, 72.0, 77.0],
        dur_s=dur_fin,
        attack_s=0.12,
        release_s=0.50,
        cutoff_hz=4800.0,
        detune_cents=8.5,
        swell=True,
    )
    _add_stereo(synth_bus, fin_chord, t_fin, gain=0.48)

    # Sparkling town-power-on major arpeggio flourish (13.633s..14.30s)
    for k, m_sp in enumerate([72.0, 77.0, 81.0, 84.0, 89.0]):
        _add_stereo(
            synth_bus,
            _synth_cherenkov_arp(m_sp, dur_s=0.72, shimmer=0.85),
            t_fin + k * 0.095,
            pan=-0.42 + k * 0.21,
            gain=0.22,
        )

    # ── Bus Cohesion, Stereo Space Reverb & Vocal-Pocket EQ Carve ─────────────
    synth_wet = _space_reverb(synth_bus, wet=0.22)
    perc_wet = _space_reverb(perc_bus, wet=0.09)
    bus = (sub_bus + synth_wet + perc_wet).astype(np.float32)

    # Clean subsonic high-pass (preserve 36.7 Hz D1 & 43.6 Hz F1) + airy top polish
    bus = _butter(bus, "high", 28.0, order=2)
    bus = _butter(bus, "low", 15500.0, order=2)

    # Vocal-pocket EQ carve across 250-3500 Hz (-3.0 dB smooth dip for narrator clarity)
    bus = _peaking_eq(bus, freq=1150.0, q=0.68, gain_db=-3.0)

    # ── MANDATORY CLIMAX BGM MUTE (4.400s .. 4.733s, 333 ms EXACT SILENCE) ───
    # Applied POST-reverb and POST-EQ so ZERO tail leaks into the concrete dome slam!
    t_all = np.arange(TOTAL_SAMPLES, dtype=np.float32) / float(SR)
    mute_mask = np.ones(TOTAL_SAMPLES, dtype=np.float32)
    fade_out_s = 0.015  # Smooth 15 ms cosine fade-out finishing at sil_start (4.400s)
    fade_in_s = 0.012   # Snappy 12 ms click-free resume starting at sil_end (4.733s)

    in_silence = (t_all >= sil_start) & (t_all <= sil_end)
    mute_mask[in_silence] = 0.0

    pre_mask = (t_all >= sil_start - fade_out_s) & (t_all < sil_start)
    if np.any(pre_mask):
        u = (t_all[pre_mask] - (sil_start - fade_out_s)) / fade_out_s
        mute_mask[pre_mask] = 0.5 * (1.0 + np.cos(math.pi * u))

    post_mask = (t_all > sil_end) & (t_all <= sil_end + fade_in_s)
    if np.any(post_mask):
        u = (t_all[post_mask] - sil_end) / fade_in_s
        mute_mask[post_mask] = 0.5 * (1.0 - np.cos(math.pi * u))

    bus *= mute_mask[:, None]

    # ── Smooth Finale Tail Fade (14.50s -> 15.00s) & Start Anti-Click Fade ───
    tail_start_s = 14.50
    tail_mask = t_all >= tail_start_s
    if np.any(tail_mask):
        u_tail = np.clip((t_all[tail_mask] - tail_start_s) / (DURATION_S - tail_start_s), 0.0, 1.0)
        bus[tail_mask] *= (0.5 * (1.0 + np.cos(math.pi * u_tail)))[:, None]

    fade_in_n = int(round(0.015 * SR))
    u_in = np.linspace(0.0, 1.0, fade_in_n, dtype=np.float32)
    bus[:fade_in_n] *= (0.5 * (1.0 - np.cos(math.pi * u_in)))[:, None]

    # ── Clean Headroom Normalization & Digital Zero Enforcement ──────────────
    rms = float(np.sqrt(np.mean(bus.astype(np.float64) ** 2) + 1e-12))
    bus *= 0.19 / max(1e-5, rms)

    bus = np.tanh(bus * 1.04).astype(np.float32)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.85:
        bus *= 0.85 / peak

    # Re-enforce exact 0.000 inside climax silence window and exact endpoints
    bus[in_silence, :] = 0.0
    bus[0, :] = 0.0
    bus[-1, :] = 0.0

    return bus.astype(np.float32), sil_start, sil_end


def build_bgm(output_path: Path | str | None = None) -> Path:
    """Build, verify, and write the 48 kHz stereo 15.0 s BGM stem to audio/output/bgm_stem.wav."""
    out_path = Path(output_path) if output_path is not None else BGM_STEM_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)

    stem, sil_start, sil_end = compose_bgm_array()

    # Strict DSP & silence-window assertions
    assert stem.shape == (TOTAL_SAMPLES, CHANNELS), f"Unexpected shape: {stem.shape}"
    assert np.all(np.isfinite(stem)), "BGM stem contains NaN or Inf!"

    i0 = int(round((sil_start + 0.005) * SR))
    i1 = int(round((sil_end - 0.005) * SR))
    drop_peak = float(np.max(np.abs(stem[i0:i1])))
    assert drop_peak == 0.0, f"Climax BGM mute window not silent: peak={drop_peak}"

    sf.write(str(out_path), stem, SR, subtype="PCM_16")

    # Verify written WAV header & quantized readback
    with wave.open(str(out_path), "rb") as wf:
        assert wf.getframerate() == SR, f"Sample rate mismatch: {wf.getframerate()}"
        assert wf.getnchannels() == CHANNELS, f"Channel mismatch: {wf.getnchannels()}"
        assert wf.getnframes() == TOTAL_SAMPLES, f"Frame count mismatch: {wf.getnframes()}"
        assert wf.getsampwidth() == 2, f"Expected 16-bit PCM, got {wf.getsampwidth() * 8}-bit"

    readback, sr_rb = sf.read(str(out_path), dtype="float32")
    assert sr_rb == SR and readback.shape == (TOTAL_SAMPLES, CHANNELS)
    assert np.all(np.isfinite(readback)), "Written WAV contains NaN or Inf!"
    rb_drop_peak = float(np.max(np.abs(readback[i0:i1])))
    assert rb_drop_peak < 1e-5, f"Written WAV climax mute failed: peak={rb_drop_peak}"

    rms_db = 20.0 * math.log10(max(1e-9, float(np.sqrt(np.mean(readback.astype(np.float64) ** 2)))))
    peak_db = 20.0 * math.log10(max(1e-9, float(np.max(np.abs(readback)))))
    print(
        f"[gen_bgm] Wrote {out_path} ({DURATION_S:.2f}s, {SR}Hz stereo, "
        f"RMS={rms_db:.1f} dBFS, peak={peak_db:.1f} dBFS, "
        f"climax mute={sil_start:.3f}s..{sil_end:.3f}s [{(sil_end - sil_start)*1000:.0f} ms], "
        f"mute_peak={rb_drop_peak:.6f})"
    )
    return out_path


if __name__ == "__main__":
    build_bgm()
