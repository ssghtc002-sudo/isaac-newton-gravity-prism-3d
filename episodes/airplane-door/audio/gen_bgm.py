"""
gen_bgm.py — V14 Bespoke 3-Act Aviation Thriller Score for Episode #17
("What Happens If You Pull an Airplane Exit Door Mid-Flight?", 60 fps, 30.0 s).

Unique Episode #17 Aviation Thriller Sonic Palette (Zero Recycled Grooves):
  - Key & Tempo: D minor (Dorian thriller) @ 128 BPM (exact 16 bars / 64 beats in 30.000 s!)
  - Act 1 (0.00s–10.00s, Beats 1–2):
      Minimalist muted ticking-clock 16th hi-hat / woodblock aviation tension pulse +
      deep warm D1/D2 sub-drone (36.71 Hz + 73.42 Hz) + dark Dorian cello/string ostinato.
  - Act 2 (10.00s–21.25s, Beats 3–4 + Beat 5A):
      Escalating orchestral brass & string swells + driving taiko/tom accents locked to the
      5-SUV formation (11.20s–12.60s) + urgent pitch-rising 16th Dorian tension arpeggio
      during the Beat 4 controversy re-hook (15.00s–20.00s) + huge taut riser peaking at 21.24s.
  - MANDATORY V14 CLIMAX SILENCE DROP (21.25s–21.62s, 370 ms TOTAL MUTE):
      Smooth 18 ms cosine cut to exact 0.000 digital silence across EV["bgm_silence_start"]
      to EV["bgm_resume"] so the 180-deg latch snap + door-pop Foley hits 10x harder!
  - Act 3 (21.62s–30.00s, Beats 5B–6):
      Massive D power-chord impact downbeat at 21.62s + urgent soaring high strings during
      the 170-mph hurricane (21.62s–25.50s), transitioning at 25.50s into a relieved major-lift
      resolution swell (D -> F -> C -> Dm9 open cadence) looping seamlessly back into 0.00s.
  - Vocal-Pocket EQ Carve:
      Gentle -3.2 dB dip across 250–3500 Hz so the narrator's voice cuts through cleanly.
"""
from __future__ import annotations

import json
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

import airplane_contract as C  # noqa: E402

TIMELINE_PATH = EPISODE_ROOT / "config" / "timeline.json"
OUTPUT_DIR = AUDIO_DIR / "output"
BGM_STEM_PATH = OUTPUT_DIR / "bgm_stem.wav"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))

BPM = 128.0
BEAT_S = 60.0 / BPM          # 0.46875 s  (64 beats = 30.000 s exact)
EIGHTH_S = BEAT_S * 0.5      # 0.234375 s
SIXTEENTH_S = BEAT_S * 0.25  # 0.1171875 s
BAR_S = BEAT_S * 4.0         # 1.875 s    (16 bars = 30.000 s exact)


# ── Core DSP Utilities ────────────────────────────────────────────────────────

def _midi_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _butter_filter(
    sig: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, (tuple, list)):
        wn = [float(np.clip(c / nyq, 1e-4, 0.99)) for c in cutoff]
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
    """Mix mono or stereo event into stereo bus at exact sample offset."""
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


def _studio_reverb(st: np.ndarray, wet: float = 0.16) -> np.ndarray:
    """Warm scoring-stage stereo diffusion reverb using prime-length comb + allpass taps."""
    n = len(st)
    # Prime tap delays (ms) tuned for cinematic scoring stage without metallic ringing
    taps_l = [(23, 0.36), (41, 0.28), (67, 0.22), (103, 0.17), (149, 0.12), (211, 0.08), (283, 0.05)]
    taps_r = [(29, 0.35), (47, 0.27), (73, 0.21), (109, 0.16), (157, 0.11), (223, 0.08), (293, 0.05)]
    rev = np.zeros_like(st, dtype=np.float32)
    mono_cross = 0.5 * (st[:, 0] + st[:, 1])
    for ms, g in taps_l:
        d = int(round(ms * 0.001 * SR))
        if d < n:
            rev[d:, 0] += (st[:-d, 0] * 0.7 + mono_cross[:-d] * 0.3) * g
    for ms, g in taps_r:
        d = int(round(ms * 0.001 * SR))
        if d < n:
            rev[d:, 1] += (st[:-d, 1] * 0.7 + mono_cross[:-d] * 0.3) * g
    # Warm hall air absorption
    rev = _butter_filter(rev, "band", (140.0, 3800.0), order=2)
    return (st + rev * float(wet)).astype(np.float32)


# ── Bespoke Aviation Thriller Instrument Synthesizers ─────────────────────────

def _synth_clock_tick(rng: np.random.Generator, is_wood: bool, accent: float) -> np.ndarray:
    """Zimmer-style cockpit chronometer 16th-note pulse: muted woodblock + crisp metallic tick."""
    dur = 0.055 if is_wood else 0.042
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    if is_wood:
        # Tight damped cockpit woodblock / relay click
        f1 = 1080.0 + float(rng.uniform(-18.0, 18.0))
        f2 = 2290.0 + float(rng.uniform(-30.0, 30.0))
        env = np.clip(t / 0.0012, 0.0, 1.0) * np.exp(-95.0 * t)
        body = np.sin(2.0 * math.pi * f1 * t) * 0.68 + np.sin(2.0 * math.pi * f2 * t) * 0.32
        click = rng.standard_normal(n).astype(np.float32) * np.exp(-260.0 * t) * 0.25
        y = (body * env + click) * accent
    else:
        # Ultra-tight muted metallic hi-hat / altimeter tick
        noise = rng.standard_normal(n).astype(np.float32)
        env = np.clip(t / 0.0008, 0.0, 1.0) * np.exp(-125.0 * t)
        y = _butter_filter(noise * env, "band", (5800.0, 11200.0), order=2) * (accent * 0.85)
    return y.astype(np.float32)


def _synth_dark_cello_ostinato(midi: float, dur_s: float, intensity: float = 0.6) -> np.ndarray:
    """Rich bowed dark cello/contrabass spiccato voice with wooden body resonance."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    att = np.clip(t / 0.016, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.045, 0.0, 1.0)
    decay = np.exp(-4.8 * t)
    env = att * rel * (0.45 + 0.55 * decay)

    # Ensemble pair slightly detuned for realistic string section width
    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    for det_cents, pan_l, pan_r in ((-5.5, 0.72, 0.38), (0.0, 0.55, 0.55), (+6.0, 0.38, 0.72)):
        f = f0 * (2.0 ** (det_cents / 1200.0))
        vib = 0.0022 * np.sin(2.0 * math.pi * 5.1 * t) * np.clip(t / 0.12, 0.0, 1.0)
        ph = 2.0 * math.pi * f * (t + vib / (2.0 * math.pi * 5.1))
        # Band-limited bowed sawtooth harmonics (warm & dark)
        voice = (
            np.sin(ph) * 0.52
            + np.sin(2.0 * ph) * 0.31
            + np.sin(3.0 * ph) * 0.19
            + np.sin(4.0 * ph) * 0.11 * (0.6 + 0.4 * intensity)
            + np.sin(5.0 * ph) * 0.07 * intensity
            + np.sin(6.0 * ph) * 0.04 * intensity
        )
        out_l += voice * pan_l
        out_r += voice * pan_r

    st = np.stack([out_l, out_r], axis=-1) * env[:, None] * 0.38
    cutoff = 950.0 + 1150.0 * float(np.clip(intensity, 0.0, 1.0))
    st = _butter_filter(st, "low", cutoff, order=2)
    return st.astype(np.float32)


def _synth_taiko_hit(rng: np.random.Generator, pitch_hz: float = 52.0, hard: bool = False) -> np.ndarray:
    """Cinematic aviation-thriller Taiko / floor-tom hit with punchy membrane pitch drop."""
    dur = 0.62 if hard else 0.44
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)

    # Membrane pitch drop: starts 2.2x pitch -> settles cleanly to pitch_hz
    f_inst = pitch_hz * (1.0 + (1.35 if hard else 0.95) * np.exp(-34.0 * t))
    phase = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
    body = np.sin(phase).astype(np.float32) * np.exp(-(4.8 if hard else 6.8) * t)

    # Wooden shell overtone
    shell = np.sin(2.0 * math.pi * (pitch_hz * 2.42) * t) * np.exp(-15.5 * t) * 0.34

    # Stick-on-skin transient
    stick = rng.standard_normal(n).astype(np.float32) * np.exp(-65.0 * t)
    stick = _butter_filter(stick, "band", (260.0, 2600.0), order=2) * (0.48 if hard else 0.28)

    att = np.clip(t / 0.0025, 0.0, 1.0)
    y = np.tanh((body * 0.95 + shell + stick) * (1.35 if hard else 1.05)) * att
    return y.astype(np.float32)


def _synth_tension_arp(midi: float, dur_s: float = 0.20, brightness: float = 0.5) -> np.ndarray:
    """Urgent hybrid pizzicato-string / aviation-pulse 16th arpeggio note."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    env = np.clip(t / 0.003, 0.0, 1.0) * np.exp(-11.5 * t)
    y = (
        np.sin(2.0 * math.pi * f0 * t) * 0.58
        + np.sin(2.0 * math.pi * (2.0 * f0) * t) * (0.28 * (0.6 + 0.5 * brightness))
        + np.sin(2.0 * math.pi * (3.0 * f0) * t) * (0.16 * brightness)
        + np.sin(2.0 * math.pi * (4.0 * f0) * t) * (0.09 * brightness)
    ) * env
    return _butter_filter(y, "low", 1400.0 + 2800.0 * brightness, order=2).astype(np.float32)


def _synth_orchestral_chord(
    midis: list[float],
    dur_s: float,
    attack_s: float = 0.45,
    release_s: float = 0.55,
    brass_mix: float = 0.45,
    high_sheen: float = 0.35,
    swell_curve: bool = False,
) -> np.ndarray:
    """Wide-stereo Hans Zimmer hybrid brass + lush orchestral string swell."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)

    att = np.clip(t / max(0.015, attack_s), 0.0, 1.0) ** 1.35
    rel = np.clip((dur_s - t) / max(0.02, release_s), 0.0, 1.0) ** 1.2
    if swell_curve:
        # Builds steadily toward end of chord for dramatic crescendo
        u = np.clip(t / max(0.01, dur_s), 0.0, 1.0)
        env = att * rel * (0.42 + 0.72 * (u ** 1.4))
    else:
        env = att * rel

    # Dynamic brightness modulation (brass opens on crescendo)
    dyn_bright = np.clip(t / max(0.05, dur_s * 0.75), 0.0, 1.0) if swell_curve else att

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    inv_cnt = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f0 = _midi_hz(m)
        # Spread notes gracefully across stereo stage (lows centered, highs wider)
        spread = 0.14 if m < 52 else (0.34 if m < 64 else 0.52)
        pan_base = (-spread if (idx % 2 == 0) else spread)
        # 3 detuned ensemble voices per note
        for det, pan_off in ((-7.5, -0.18), (0.0, 0.0), (+7.5, +0.18)):
            f = f0 * (2.0 ** (det / 1200.0))
            vib_rate = 4.9 + 0.22 * (idx % 3)
            vib_depth = (0.0028 if m >= 62 else 0.0014) * np.clip(t / 0.30, 0.0, 1.0)
            ph = 2.0 * math.pi * f * t + (f * vib_depth / vib_rate) * np.sin(2.0 * math.pi * vib_rate * t)

            # Warm bowed strings + rich orchestral brass upper harmonics
            h1 = np.sin(ph) * 0.56
            h2 = np.sin(2.0 * ph) * (0.28 + 0.10 * brass_mix)
            h3 = np.sin(3.0 * ph) * (0.14 + 0.14 * brass_mix * dyn_bright)
            h4 = np.sin(4.0 * ph) * (0.07 + 0.10 * brass_mix * dyn_bright)
            h5 = np.sin(5.0 * ph) * (0.04 + 0.07 * high_sheen * dyn_bright)
            h6 = np.sin(6.0 * ph) * (0.03 * high_sheen * dyn_bright)
            voice = (h1 + h2 + h3 + h4 + h5 + h6) * (0.33 * inv_cnt)

            ang = (float(np.clip(pan_base + pan_off, -0.85, 0.85)) + 1.0) * (math.pi / 4.0)
            out_l += voice * math.cos(ang)
            out_r += voice * math.sin(ang)

    st = np.stack([out_l, out_r], axis=-1) * env[:, None]
    lp_hz = 2200.0 + 3000.0 * float(np.clip(high_sheen + 0.4 * brass_mix, 0.0, 1.0))
    st = _butter_filter(st, "low", lp_hz, order=2)
    return st.astype(np.float32)


def _synth_soaring_violin_line(notes: list[tuple[float, float, float]]) -> np.ndarray:
    """Urgent, expressive high-string lead line for Beat 5B hurricane chaos & Beat 6 lift."""
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    for start_s, dur_s, midi in notes:
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        f0 = _midi_hz(midi)
        att = np.clip(t / 0.09, 0.0, 1.0)
        rel = np.clip((dur_s - t) / 0.14, 0.0, 1.0)
        env = att * rel

        l_acc = np.zeros(n, dtype=np.float32)
        r_acc = np.zeros(n, dtype=np.float32)
        for det, pl, pr in ((-8.0, 0.78, 0.34), (-2.0, 0.62, 0.56), (+3.5, 0.52, 0.66), (+9.0, 0.34, 0.78)):
            f = f0 * (2.0 ** (det / 1200.0))
            vib = 0.0042 * np.clip(t / 0.18, 0.0, 1.0) * np.sin(2.0 * math.pi * 5.6 * t)
            ph = 2.0 * math.pi * f * t + (f * vib / 5.6)
            v = (
                np.sin(ph) * 0.52
                + np.sin(2.0 * ph) * 0.28
                + np.sin(3.0 * ph) * 0.14
                + np.sin(4.0 * ph) * 0.07
                + np.sin(5.0 * ph) * 0.035
            )
            l_acc += v * pl
            r_acc += v * pr
        st = np.stack([l_acc, r_acc], axis=-1) * env[:, None] * 0.22
        st = _butter_filter(st, "band", (360.0, 5200.0), order=2)
        _add_stereo(bus, st, start_s, gain=1.0)
    return bus


def _synth_taut_riser(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Huge Hans Zimmer tension riser (gliding strings + filtered turbine air + pitch surge)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / max(0.01, dur_s), 0.0, 1.0)

    # Exponential tension ramp peaking hard at the final 10 ms
    ramp = (u ** 2.35) * np.clip((dur_s - t) / 0.012, 0.0, 1.0)

    # Dual rising orchestral string glissandi (D3 -> D5 and A3 -> A5)
    f1 = _midi_hz(50.0) * (2.0 ** (2.0 * (u ** 1.35)))
    f2 = _midi_hz(57.0) * (2.0 ** (2.0 * (u ** 1.35)))
    ph1 = 2.0 * math.pi * np.cumsum(f1, dtype=np.float64) / float(SR)
    ph2 = 2.0 * math.pi * np.cumsum(f2, dtype=np.float64) / float(SR)
    gliss_l = (
        np.sin(ph1) * 0.45 + np.sin(2.0 * ph1) * 0.22
        + np.sin(ph2 * 1.003) * 0.35 + np.sin(2.0 * ph2 * 1.003) * 0.16
    ).astype(np.float32)
    gliss_r = (
        np.sin(ph1 * 0.997) * 0.45 + np.sin(2.0 * ph1 * 0.997) * 0.22
        + np.sin(ph2) * 0.35 + np.sin(2.0 * ph2) * 0.16
    ).astype(np.float32)

    # Swept bandpass jet-air noise swell (segmented 4-band crossfade for smooth sweep)
    nz_l = rng.standard_normal(n).astype(np.float32)
    nz_r = rng.standard_normal(n).astype(np.float32)
    nz_lo = _butter_filter(np.stack([nz_l, nz_r], axis=-1), "band", (220.0, 900.0), order=2)
    nz_mid = _butter_filter(np.stack([nz_l, nz_r], axis=-1), "band", (800.0, 2600.0), order=2)
    nz_hi = _butter_filter(np.stack([nz_l, nz_r], axis=-1), "band", (2200.0, 6800.0), order=2)
    w_lo = np.clip(1.0 - u * 1.5, 0.0, 1.0)
    w_mid = np.sin(math.pi * np.clip(u, 0.0, 1.0))
    w_hi = np.clip((u - 0.35) / 0.65, 0.0, 1.0) ** 1.5
    nz_sweep = nz_lo * w_lo[:, None] * 0.32 + nz_mid * w_mid[:, None] * 0.42 + nz_hi * w_hi[:, None] * 0.55

    # Sub-bass rising tension rumble (D1 -> A1)
    f_sub = 36.708 * (1.0 + 0.5 * (u ** 1.8))
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub, dtype=np.float64) / float(SR)
    sub = np.sin(ph_sub).astype(np.float32) * 0.45

    st = np.stack([gliss_l * 0.42 + sub, gliss_r * 0.42 + sub], axis=-1) + nz_sweep * 0.48
    st *= ramp[:, None]
    return st.astype(np.float32)


def _synth_climax_power_impact(rng: np.random.Generator) -> np.ndarray:
    """Titanic D power-chord brass + sub boom downbeat right at 21.62s resume!"""
    dur = 2.40
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)

    # Sub drop boom (73.4 Hz -> 36.7 Hz D1)
    f_sub = 36.708 * (1.0 + 1.0 * np.exp(-16.0 * t))
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub, dtype=np.float64) / float(SR)
    sub = np.sin(ph_sub).astype(np.float32) * np.exp(-1.55 * t) * 0.85

    # Huge D power brass blast (D2, A2, D3, A3, D4)
    chord = _synth_orchestral_chord(
        [38.0, 45.0, 50.0, 57.0, 62.0],
        dur_s=dur,
        attack_s=0.022,
        release_s=1.10,
        brass_mix=0.92,
        high_sheen=0.58,
        swell_curve=False,
    )

    # Wide cinematic crash shimmer
    cym = rng.standard_normal((n, 2)).astype(np.float32)
    cym = _butter_filter(cym, "band", (3400.0, 11500.0), order=2)
    cym *= (np.clip(t / 0.008, 0.0, 1.0) * np.exp(-2.1 * t))[:, None] * 0.24

    st = chord * 0.92 + np.stack([sub, sub], axis=-1) + cym
    return np.tanh(st * 1.12).astype(np.float32)


# ── Full 3-Act Aviation Thriller Arrangement ──────────────────────────────────

def build_bgm_stem(silence_window: tuple[float, float]) -> np.ndarray:
    """Compose the full 30.000 s stereo 48 kHz V14 aviation thriller score."""
    rng = np.random.default_rng(170737)  # Deterministic Episode #17 seed
    sil_start, sil_end = float(silence_window[0]), float(silence_window[1])

    t_all = np.arange(TOTAL_SAMPLES, dtype=np.float64) / float(SR)

    # Separate sub-bass (dry, dead-center) and orchestral/percussion (wet scoring reverb)
    sub_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    orch_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    perc_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # ── LAYER 1: Deep Warm D1/D2 Sub-Drone (36.71 Hz + 73.42 Hz) ─────────────
    # Continuous phase-locked drone across Acts 1–2, lifting dynamically in Act 3,
    # settling back to exact D1/D2 at 30.00s for a seamless loop into 0.00s!
    d1_hz = _midi_hz(26.0)  # 36.708 Hz
    d2_hz = _midi_hz(38.0)  # 73.416 Hz
    a2_hz = _midi_hz(45.0)  # 110.000 Hz

    # Dynamic bass envelope across 30s
    drone_env = np.full(TOTAL_SAMPLES, 0.28, dtype=np.float32)
    # Slow breathing LFO (exact integer cycles over 30s for seamless loop: 6 cycles = 0.20 Hz)
    breath = (0.88 + 0.12 * np.sin(2.0 * math.pi * 0.20 * t_all)).astype(np.float32)
    # Escalate through Beat 2 -> Beat 3 -> Beat 4
    m_b2 = (t_all >= 5.0) & (t_all < 10.0)
    drone_env[m_b2] = np.linspace(0.28, 0.36, int(np.sum(m_b2)), dtype=np.float32)
    m_b3 = (t_all >= 10.0) & (t_all < 15.0)
    drone_env[m_b3] = np.linspace(0.36, 0.44, int(np.sum(m_b3)), dtype=np.float32)
    m_b4 = (t_all >= 15.0) & (t_all < 21.25)
    drone_env[m_b4] = np.linspace(0.44, 0.54, int(np.sum(m_b4)), dtype=np.float32)
    m_b5 = (t_all >= 21.62) & (t_all < 25.5)
    drone_env[m_b5] = 0.46
    # Act 3 resolution bass changes root smoothly (D -> F -> C -> Dm9), so attenuate pedal drone gently
    m_b6 = t_all >= 25.5
    drone_env[m_b6] = np.linspace(0.34, 0.28, int(np.sum(m_b6)), dtype=np.float32)

    sub_wave = (
        np.sin(2.0 * math.pi * d1_hz * t_all) * 0.62
        + np.sin(2.0 * math.pi * d2_hz * t_all) * 0.34
        + np.sin(2.0 * math.pi * a2_hz * t_all) * 0.09
    ).astype(np.float32) * drone_env * breath
    sub_bus[:, 0] += sub_wave
    sub_bus[:, 1] += sub_wave

    # ── LAYER 2: Minimalist Muted Ticking-Clock 16th Aviation Tension Pulse ──
    # Active in Act 1 (0.0–10.0s), intensifying in Act 2 (10.0–21.15s), driving in Beat 5B,
    # and softly re-entering in the final 1.2s (28.8–30.0s) for seamless loop handoff!
    n_sixteenths = int(round(DURATION_S / SIXTEENTH_S))  # 256 exact 16th notes!
    for step in range(n_sixteenths):
        t_step = step * SIXTEENTH_S
        if 21.20 <= t_step < 21.62:
            continue
        # Mute clock during warm major resolution swell (25.5–28.875s), gently return at 28.875s
        if 25.50 <= t_step < 28.875:
            continue

        pos_in_beat = step % 4
        groove = (1.00, 0.38, 0.66, 0.44)[pos_in_beat]
        is_wood = (pos_in_beat in (0, 2))
        pan = -0.22 if (step % 2 == 0) else +0.22

        if t_step < 5.0:
            gain = 0.16 * groove
        elif t_step < 10.0:
            gain = 0.21 * groove
        elif t_step < 15.0:
            gain = 0.26 * groove
        elif t_step < 21.20:
            # Escalates into urgent double-time energy
            u = (t_step - 15.0) / 6.20
            gain = (0.28 + 0.14 * u) * groove
        elif t_step < 25.50:
            gain = 0.28 * groove
        else:
            # Seamless loop re-entry ramp (28.875s -> 30.0s)
            u = (t_step - 28.875) / 1.125
            gain = (0.04 + 0.12 * u) * groove

        tick = _synth_clock_tick(rng, is_wood=is_wood, accent=groove)
        _add_stereo(perc_bus, tick, t_step, pan=pan, gain=gain)

    # ── LAYER 3: Act 1 & Act 2 Dark Dorian Cello / Low-String Ostinato ───────
    # 1-bar (8 eighth-note) Dorian tension motif: D3, D3, F3, E3, D3, A2, C3, B2
    ostinato_bar_a = [50.0, 50.0, 53.0, 52.0, 50.0, 45.0, 48.0, 47.0]  # Natural 6th B2 = Dorian!
    ostinato_bar_b = [50.0, 50.0, 53.0, 55.0, 57.0, 55.0, 53.0, 52.0]  # Rising tension turnaround
    n_eighths = int(round(DURATION_S / EIGHTH_S))  # 128 exact 8th notes

    for idx in range(n_eighths):
        t_note = idx * EIGHTH_S
        if t_note >= 21.15:
            break
        bar_idx = idx // 8
        step_in_bar = idx % 8
        pattern = ostinato_bar_a if (bar_idx % 2 == 0) else ostinato_bar_b
        midi = pattern[step_in_bar]

        if t_note < 5.0:
            # Beat 1: Subtle dark cello pulse entering at 0.47s (handle grab)
            if t_note < 0.45:
                continue
            intensity = 0.32
            gain = 0.24 if (step_in_bar % 2 == 0) else 0.15
        elif t_note < 10.0:
            # Beat 2: X-ray cutaway — fuller dark cello curiosity
            intensity = 0.48
            gain = 0.34 if (step_in_bar % 2 == 0) else 0.22
        elif t_note < 15.0:
            # Beat 3: 8.2 PSI / 5-SUV pressure build — urgent heavier bow
            intensity = 0.72
            gain = 0.42 if (step_in_bar % 2 == 0) else 0.28
        else:
            # Beat 4 + 5A: Descending jet tension — fierce driving cello
            intensity = 0.90
            gain = 0.48 if (step_in_bar % 2 == 0) else 0.34

        cello = _synth_dark_cello_ostinato(midi, dur_s=EIGHTH_S * 0.94, intensity=intensity)
        _add_stereo(orch_bus, cello, t_note, gain=gain)
        # Double an octave lower on downbeats in Beat 2–4 for Zimmer weight
        if t_note >= 5.0 and step_in_bar in (0, 4):
            bass_c = _synth_dark_cello_ostinato(midi - 12.0, dur_s=BEAT_S * 0.92, intensity=intensity * 0.7)
            _add_stereo(orch_bus, bass_c, t_note, gain=gain * 0.55)

    # ── LAYER 4: Act 1 Dark Atmospheric String Pad (Beats 1–2) ───────────────
    pad_b1 = _synth_orchestral_chord(
        [50.0, 57.0, 62.0], dur_s=5.10, attack_s=0.65, release_s=0.60,
        brass_mix=0.12, high_sheen=0.18, swell_curve=False,
    )
    _add_stereo(orch_bus, pad_b1, 0.10, gain=0.18)

    # Beat 2 X-ray Dorian mystery swell (Dm add9 -> Dm6 with Dorian B4)
    pad_b2a = _synth_orchestral_chord(
        [50.0, 57.0, 64.0, 65.0], dur_s=2.70, attack_s=0.45, release_s=0.50,
        brass_mix=0.22, high_sheen=0.28, swell_curve=True,
    )
    _add_stereo(orch_bus, pad_b2a, 5.00, gain=0.24)
    pad_b2b = _synth_orchestral_chord(
        [50.0, 57.0, 59.0, 65.0], dur_s=2.65, attack_s=0.40, release_s=0.50,
        brass_mix=0.30, high_sheen=0.32, swell_curve=True,
    )
    _add_stereo(orch_bus, pad_b2b, 7.50, gain=0.28)

    # ── LAYER 5: Act 2 Escalating Orchestral Brass & String Swells (10–21.2s) ─
    act2_swells = [
        # (start_s, dur_s, midis, brass_mix, gain)
        (10.00, 2.55, [38.0, 50.0, 57.0, 65.0, 69.0], 0.55, 0.36),        # Dm (8.2 PSI surge)
        (12.40, 2.70, [46.0, 50.0, 57.0, 62.0, 65.0], 0.66, 0.42),        # Bbmaj7/D (5 SUVs locked)
        (15.00, 2.55, [38.0, 50.0, 55.0, 59.0, 62.0], 0.62, 0.40),        # G/D (Dorian IV twist!)
        (17.40, 2.40, [41.0, 53.0, 57.0, 60.0, 69.0], 0.72, 0.46),        # F (descent pressure drop)
        (19.60, 1.64, [45.0, 52.0, 57.0, 62.0, 67.0, 73.0], 0.85, 0.54),  # A7sus4 -> A7 climax tension!
    ]
    for st_s, dur_s, midis, bmix, gn in act2_swells:
        sw = _synth_orchestral_chord(
            midis, dur_s=dur_s, attack_s=0.38, release_s=0.22,
            brass_mix=bmix, high_sheen=0.42, swell_curve=True,
        )
        _add_stereo(orch_bus, sw, st_s, gain=gn)

    # ── LAYER 6: Act 2 Driving Taiko / Tom Rhythmic Accents + 5-SUV Locks ────
    # 1) Frame-accurate 5-SUV formation lock accents (`11.20s .. 12.60s`)
    for suv_idx, (_x, _y, _z, lock_f) in enumerate(C.SUV_FORMATIONS):
        t_lock = float(lock_f) / float(C.FPS)
        # Pitch steps slightly downward with each heavier SUV stacking on!
        p_hz = 64.0 - suv_idx * 3.2
        hit = _synth_taiko_hit(rng, pitch_hz=p_hz, hard=True)
        pan_suv = -0.35 + suv_idx * 0.175
        _add_stereo(perc_bus, hit, t_lock, pan=pan_suv, gain=0.46 + 0.04 * suv_idx)
        # Paired low brass stab on each SUV lock
        stab = _synth_orchestral_chord(
            [38.0, 50.0, 57.0], dur_s=0.34, attack_s=0.015, release_s=0.20,
            brass_mix=0.88, high_sheen=0.25, swell_curve=False,
        )
        _add_stereo(orch_bus, stab, t_lock, gain=0.24 + 0.02 * suv_idx)

    # 2) Driving Act 2 rhythmic tom/taiko pattern (10.0s .. 21.10s)
    for beat_idx in range(int(round(10.0 / BEAT_S)), int(round(21.15 / BEAT_S))):
        t_b = beat_idx * BEAT_S
        in_bar = beat_idx % 4
        if in_bar == 0:
            _add_stereo(perc_bus, _synth_taiko_hit(rng, 48.0, hard=True), t_b, pan=0.0, gain=0.38)
        elif in_bar == 2:
            _add_stereo(perc_bus, _synth_taiko_hit(rng, 58.0, hard=False), t_b, pan=-0.18, gain=0.26)
        elif in_bar == 3:
            # Syncopated off-beat propulsion tom
            _add_stereo(perc_bus, _synth_taiko_hit(rng, 68.0, hard=False), t_b + EIGHTH_S, pan=+0.24, gain=0.24)

    # Accelerating pre-climax tom/snare urgency roll (20.10s .. 21.22s)
    t_roll = 20.10
    step_roll = SIXTEENTH_S
    while t_roll < 21.22:
        u = (t_roll - 20.10) / 1.12
        pitch_r = 72.0 + 48.0 * u
        hit_r = _synth_taiko_hit(rng, pitch_hz=pitch_r, hard=(u > 0.65))
        pan_r = -0.25 if (int(t_roll * 20) % 2 == 0) else 0.25
        _add_stereo(perc_bus, hit_r, t_roll, pan=pan_r, gain=0.16 + 0.34 * (u ** 1.5))
        step_roll = SIXTEENTH_S * (1.0 - 0.52 * u)  # Tightens from 16ths -> 32nds
        t_roll += max(0.052, step_roll)

    # ── LAYER 7: Beat 4 Pitch-Rising Tension Arpeggio (15.00s – 20.00s) ──────
    # Climbs steadily across Dorian inversions as the plane descends from 35,000 ft to 700 ft
    arp_stages = [
        (15.00, 16.50, [62.0, 65.0, 69.0, 71.0]),  # D4 F4 A4 B4 (Dorian!)
        (16.50, 17.85, [64.0, 67.0, 71.0, 74.0]),  # E4 G4 B4 D5
        (17.85, 19.00, [65.0, 69.0, 72.0, 76.0]),  # F4 A4 C5 E5
        (19.00, 20.40, [69.0, 72.0, 74.0, 77.0]),  # A4 C5 D5 F5 (urgent peak climb)
    ]
    for s0, s1, notes_arp in arp_stages:
        t_a = s0
        k = 0
        while t_a < s1:
            u_all = float(np.clip((t_a - 15.0) / 5.4, 0.0, 1.0))
            m_note = notes_arp[k % len(notes_arp)]
            arp_ev = _synth_tension_arp(m_note, dur_s=0.19, brightness=0.35 + 0.60 * u_all)
            pan_a = math.sin(k * 1.15) * 0.38
            _add_stereo(orch_bus, arp_ev, t_a, pan=pan_a, gain=0.22 + 0.14 * u_all)
            t_a += SIXTEENTH_S
            k += 1

    # ── LAYER 8: Huge Taut Cinematic Riser Peaking at 21.24s (19.15s–21.24s) ─
    riser_start = 19.15
    riser_dur = max(0.20, (sil_start - 0.01) - riser_start)  # Peaks cleanly at 21.24s
    riser = _synth_taut_riser(rng, dur_s=riser_dur)
    _add_stereo(orch_bus, riser, riser_start, gain=0.62)

    # ── LAYER 9: Act 3 Massive Impact Downbeat & Hurricane Strings (21.62–25.5s) ─
    # Titanic D power chord boom right at 21.62s resume!
    impact = _synth_climax_power_impact(rng)
    _add_stereo(orch_bus, impact, sil_end, gain=0.66)
    _add_stereo(perc_bus, _synth_taiko_hit(rng, 42.0, hard=True), sil_end, pan=0.0, gain=0.58)

    # Urgent driving hurricane percussion & low strings during Beat 5B (21.62–25.5s)
    t_h = sil_end + EIGHTH_S
    h_idx = 0
    hurr_bass_notes = [50.0, 50.0, 53.0, 52.0, 50.0, 57.0, 55.0, 53.0]
    while t_h < 25.45:
        c_h = _synth_dark_cello_ostinato(
            hurr_bass_notes[h_idx % len(hurr_bass_notes)],
            dur_s=EIGHTH_S * 0.95,
            intensity=0.95,
        )
        _add_stereo(orch_bus, c_h, t_h, gain=0.44)
        if h_idx % 2 == 0:
            _add_stereo(perc_bus, _synth_taiko_hit(rng, 52.0 if (h_idx % 4 == 0) else 66.0, hard=(h_idx % 4 == 0)),
                        t_h, pan=(-0.20 if h_idx % 4 == 0 else 0.20), gain=0.34)
        t_h += EIGHTH_S
        h_idx += 1

    # Urgent soaring high strings during 170-mph hurricane (21.62s–25.50s)
    hurricane_pad = _synth_orchestral_chord(
        [38.0, 50.0, 57.0, 62.0, 69.0, 74.0],
        dur_s=3.95,
        attack_s=0.14,
        release_s=0.45,
        brass_mix=0.65,
        high_sheen=0.82,
        swell_curve=False,
    )
    _add_stereo(orch_bus, hurricane_pad, sil_end + 0.04, gain=0.42)

    soaring_lead = _synth_soaring_violin_line([
        # Beat 5B urgent hurricane flight line (D5 -> F5 -> E5 -> G5 -> A5 -> F5)
        (21.64, 0.75, 74.0),  # D5
        (22.34, 0.65, 77.0),  # F5
        (22.94, 0.65, 76.0),  # E5
        (23.54, 0.72, 79.0),  # G5
        (24.20, 0.75, 81.0),  # A5 (peak soaring urgency!)
        (24.90, 0.68, 77.0),  # F5 -> resolves into D major F#5 at 25.50s!
        # Beat 6 relieved major-lift melody (F#5 -> A5 -> G5 -> E5 -> D5)
        (25.50, 1.22, 78.0),  # F#5 (radiant D major lift!)
        (26.62, 1.20, 81.0),  # A5  (over F major!)
        (27.75, 1.18, 79.0),  # G5  (over C major!)
        (28.88, 1.08, 76.0),  # E5  (floating 9th over Dm9 open loop cadence!)
    ])
    orch_bus += soaring_lead * 0.78

    # ── LAYER 10: Beat 6 Relieved Major-Lift Resolution Swell (25.50–30.00s) ─
    # D major -> F major -> C major -> Dm9 open cadence looping cleanly back into 0.00s!
    resolution_chords = [
        # (start_s, dur_s, midis, brass_mix, sheen, gain)
        (25.500, 1.32, [38.0, 45.0, 50.0, 54.0, 57.0, 62.0, 66.0], 0.48, 0.75, 0.44),  # D major
        (26.625, 1.32, [41.0, 48.0, 53.0, 57.0, 60.0, 65.0, 69.0], 0.46, 0.78, 0.45),  # F major
        (27.750, 1.32, [36.0, 43.0, 48.0, 52.0, 55.0, 62.0, 67.0], 0.38, 0.72, 0.42),  # Cadd9
        (28.875, 1.125, [38.0, 45.0, 50.0, 53.0, 57.0, 60.0, 64.0], 0.24, 0.48, 0.34), # Dm9 open loop!
    ]
    for st_s, dur_s, midis, bmix, shn, gn in resolution_chords:
        ch = _synth_orchestral_chord(
            midis, dur_s=dur_s, attack_s=0.22, release_s=0.34,
            brass_mix=bmix, high_sheen=shn, swell_curve=False,
        )
        _add_stereo(orch_bus, ch, st_s, gain=gn)

    # Warm bass root support under Beat 6 major lift (F1, C2, D1)
    for st_s, dur_s, root_m in ((25.500, 1.15, 26.0), (26.625, 1.15, 29.0), (27.750, 1.15, 36.0), (28.875, 1.12, 26.0)):
        n_r = int(round(dur_s * SR))
        tr = np.arange(n_r, dtype=np.float32) / float(SR)
        fr = _midi_hz(root_m)
        er = np.clip(tr / 0.14, 0.0, 1.0) * np.clip((dur_s - tr) / 0.18, 0.0, 1.0)
        br = (np.sin(2.0 * math.pi * fr * tr) * 0.68 + np.sin(2.0 * math.pi * (2.0 * fr) * tr) * 0.32) * er
        _add_stereo(sub_bus, br, st_s, pan=0.0, gain=0.22)

    # Soft resolved bass drum pulse at 25.50s (safe landing moment)
    _add_stereo(perc_bus, _synth_taiko_hit(rng, 46.0, hard=False), 25.50, pan=0.0, gain=0.34)

    # ── Bus Cohesion, Scoring Reverb & Vocal-Pocket EQ Carve ─────────────────
    # Apply warm scoring-stage reverb ONLY to orchestral & percussion buses (sub stays tight/dry)
    orch_wet = _studio_reverb(orch_bus, wet=0.18)
    perc_wet = _studio_reverb(perc_bus, wet=0.11)
    bus = (sub_bus + orch_wet + perc_wet).astype(np.float32)

    # Preserve full 36.7 Hz D1 sub-drone while cleaning sub-26 Hz rumble
    bus = _butter_filter(bus, "high", 26.0, order=2)

    # Gentle -3.2 dB vocal-pocket EQ carve across 250–3500 Hz (Narrator clarity!)
    bus = _peaking_eq(bus, freq=1150.0, q=0.65, gain_db=-3.2)

    # Gentle high-air warmth polish (>13 kHz roll-off so cymbals/ticks stay silky)
    bus = _butter_filter(bus, "low", 14500.0, order=2)

    # ── MANDATORY V14 CLIMAX SILENCE DROP (21.25s–21.62s, 370 ms TOTAL MUTE) ─
    # Applied POST-reverb and POST-EQ so ZERO reverb/filter tail leaks into silence!
    t_f32 = t_all.astype(np.float32)
    mute_mask = np.ones(TOTAL_SAMPLES, dtype=np.float32)
    fade_out_s = 0.018  # Smooth 18 ms cut ending right at 21.25s
    fade_in_s = 0.012   # Snappy 12 ms click-free attack starting right at 21.62s

    # Exact digital 0.000 silence inside [sil_start, sil_end]
    in_drop = (t_f32 >= sil_start) & (t_f32 <= sil_end)
    mute_mask[in_drop] = 0.0

    pre_m = (t_f32 >= sil_start - fade_out_s) & (t_f32 < sil_start)
    if np.any(pre_m):
        u = (t_f32[pre_m] - (sil_start - fade_out_s)) / fade_out_s
        mute_mask[pre_m] = 0.5 * (1.0 + np.cos(math.pi * u))

    post_m = (t_f32 > sil_end) & (t_f32 <= sil_end + fade_in_s)
    if np.any(post_m):
        u = (t_f32[post_m] - sil_end) / fade_in_s
        mute_mask[post_m] = 0.5 * (1.0 - np.cos(math.pi * u))

    bus *= mute_mask[:, None]

    # ── Clean Headroom Normalization & Seamless Loop Micro-Fades ─────────────
    rms = float(np.sqrt(np.mean(bus.astype(np.float64) ** 2) + 1e-12))
    bus *= 0.19 / max(1e-5, rms)

    peak = float(np.max(np.abs(bus)))
    if peak > 0.86:
        bus *= 0.86 / peak

    # Re-enforce exact 0.000 inside silence drop after scaling (floating-point safety)
    bus[in_drop, :] = 0.0

    # Micro loop boundary fades (12 ms) to guarantee zero click on 30.0s -> 0.0s wrap
    micro = int(round(0.012 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]

    return bus.astype(np.float32)


def generate_bgm(output_path: Path | str | None = None) -> Path:
    """Generate and verify the 48 kHz stereo 30.000 s aviation thriller BGM stem."""
    tl = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    default_win = [
        float(C.EV["bgm_silence_start"]) / float(C.FPS),
        float(C.EV["bgm_resume"]) / float(C.FPS),
    ]
    sil_win = tl.get("audio", {}).get("bgm_silence_drop_s", default_win)
    sil_start, sil_end = float(sil_win[0]), float(sil_win[1])

    out_path = Path(output_path) if output_path is not None else BGM_STEM_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)

    stem = build_bgm_stem((sil_start, sil_end))

    # Strict DSP integrity assertions
    assert stem.shape == (TOTAL_SAMPLES, CHANNELS), f"Unexpected shape: {stem.shape}"
    assert np.all(np.isfinite(stem)), "BGM stem contains NaN or Inf!"

    s0 = int(round(21.28 * SR))
    s1 = int(round(21.58 * SR))
    drop_peak = float(np.max(np.abs(stem[s0:s1])))
    assert drop_peak < 1e-5, f"BGM climax silence drop failed (21.28s..21.58s peak={drop_peak})"

    sf.write(str(out_path), stem, SR, subtype="PCM_16")

    # Verify written WAV header & quantized silence floor
    with wave.open(str(out_path), "rb") as wf:
        assert wf.getframerate() == SR, f"Sample rate mismatch: {wf.getframerate()}"
        assert wf.getnchannels() == CHANNELS, f"Channel mismatch: {wf.getnchannels()}"
        assert wf.getnframes() == TOTAL_SAMPLES, f"Sample count mismatch: {wf.getnframes()}"

    readback, sr_rb = sf.read(str(out_path), dtype="float32")
    assert sr_rb == SR and readback.shape == (TOTAL_SAMPLES, CHANNELS)
    assert np.all(np.isfinite(readback)), "Written WAV contains NaN or Inf!"
    rb_drop_peak = float(np.max(np.abs(readback[s0:s1])))
    assert rb_drop_peak < 1e-5, f"Written WAV silence drop failed: peak={rb_drop_peak}"

    rms_db = 20.0 * math.log10(max(1e-9, float(np.sqrt(np.mean(readback.astype(np.float64) ** 2)))))
    peak_db = 20.0 * math.log10(max(1e-9, float(np.max(np.abs(readback)))))
    print(
        f"[BGM] Verified {out_path.name}: {SR} Hz {CHANNELS}ch PCM_16, "
        f"{TOTAL_SAMPLES:,} samples ({DURATION_S:.3f} s), "
        f"RMS={rms_db:.2f} dBFS, Peak={peak_db:.2f} dBFS, "
        f"SilenceDrop({sil_start:.2f}s..{sil_end:.2f}s) max_abs={rb_drop_peak:.8f}"
    )
    return out_path


def main() -> None:
    generate_bgm()


if __name__ == "__main__":
    main()
