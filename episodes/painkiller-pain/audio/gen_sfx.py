"""
gen_sfx.py — V14 Top-Quality Stereo 3-Layer Hollywood Foley SFX Engine for Episode #7
("How a Painkiller 'Knows' Where Your Pain Is", 30.0 s @ 60 fps = 1800 frames).

Strictly obeys AGENTS.md V14 Section 6:
  - Every major physical action stacks 3 frequency bands:
      (1) Sub-bass punch (`40-80 Hz`)
      (2) Mid physical body / crack / thud (`200 Hz-2 kHz`)
      (3) High metallic / glass / spark / effervescent transient (`4-12 kHz`)
  - Continuous evolving Ambience Bed (Evening Living Room -> Organic Arterial Rush ->
    Bioluminescent Cellular Hum -> Tranquil Evening Room) so pauses never sound dead.
  - Frame-accurate (±1f / 16 ms) Foley hits including:
      * f=14:   Metallic aluminum blister-foil pop & plastic snap
      * f=88:   Borosilicate water glass lift & meniscus swirl
      * f=112:  Intimate swallow gulp & solid oak table glass set-down
      * f=186:  Translucent X-ray throat dive whoosh & crystalline shimmer
      * f=315:  Gelatin capsule pop & stereo effervescent golden burst
      * f=415..880: 72 BPM muffled arterial heartbeat + 8 stereo Doppler RBC whip-bys + golden chimes
      * f=640..920: Rising COX-2 volcanic throb + stereo electric pain-lightning arcs
      * f=920..1052: 0.08x slow-motion time-dilation drop & magnetic pull riser
      * f=1068: 4-COMPONENT SIGNATURE VAULT-LOCK SLAM (dead-center inside the 320 ms BGM silence drop!):
                52 Hz sub-drop + 460 Hz bolt-catch + 2.4 kHz hydraulic seal + 6.8 kHz golden tuning-fork chime
      * f=1255: Sapphire nociceptor nerve power-down harmonic glide
      * f=1565: Warm relieved exhale & calm acoustic swell
      * Directional air-whooshes on every camera cut!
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

import painkiller_contract as C  # noqa: E402

OUTPUT_DIR = AUDIO_DIR / "output"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))

RNG = np.random.default_rng(7072026)


def _f2s(frame: float) -> float:
    return (float(frame) - 1.0) / float(C.FPS)


def _butter(x: np.ndarray, btype: str, cutoff: float | tuple[float, float], order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.995)) for c in cutoff]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.995))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, x.astype(np.float64), axis=0).astype(np.float32)


def _pan_const_power(mono: np.ndarray, pan: float) -> np.ndarray:
    p = float(np.clip(pan, -1.0, 1.0))
    ang = (p + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(ang), mono * math.sin(ang)], axis=-1).astype(np.float32)


def _pan_sweep(mono: np.ndarray, pan0: float, pan1: float) -> np.ndarray:
    p = np.linspace(float(np.clip(pan0, -1.0, 1.0)), float(np.clip(pan1, -1.0, 1.0)), len(mono), dtype=np.float32)
    ang = (p + 1.0) * (math.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=-1).astype(np.float32)


def _add(bus: np.ndarray, ev: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    if ev.ndim == 1:
        ev = _pan_const_power(ev, 0.0)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(ev) <= 0:
        return
    s0 = max(0, -idx)
    d0 = max(0, idx)
    n = min(len(ev) - s0, len(bus) - d0)
    if n > 0:
        bus[d0 : d0 + n] += ev[s0 : s0 + n] * float(gain)


def _env_ad(n: int, att_s: float, dec_pow: float = 2.2) -> np.ndarray:
    t = np.linspace(0.0, 1.0, max(2, n), dtype=np.float32)
    an = max(1, int(round(att_s * SR)))
    env = (1.0 - t) ** dec_pow
    if an < n:
        env[:an] *= np.linspace(0.0, 1.0, an, dtype=np.float32)
    return env.astype(np.float32)


def synth_ambience_bed() -> np.ndarray:
    """Continuous stereo room-to-artery-to-cellular ambience bed so silence never sounds sterile."""
    t = np.arange(TOTAL_SAMPLES, dtype=np.float32) / float(SR)
    nL = RNG.standard_normal(TOTAL_SAMPLES).astype(np.float32)
    nR = RNG.standard_normal(TOTAL_SAMPLES).astype(np.float32)
    raw_st = np.stack([nL, nR], axis=-1)

    # 1. Warm Evening Living Room Tone (Beats 1 & 6): soft low air + subtle warm room resonance
    room = _butter(raw_st, "band", (90.0, 720.0), order=2) * 0.015
    room += _butter(raw_st, "low", 140.0, order=2) * 0.010

    # 2. Organic Arterial Bloodstream Bed (Beat 2: 4.60s..9.80s): lush deep rushing fluid turbulence
    artery_fluid = _butter(raw_st, "band", (75.0, 1150.0), order=3) * 0.072
    artery_shimmer = _butter(raw_st, "band", (2200.0, 5600.0), order=2) * 0.012
    pulse_mod = 0.72 + 0.28 * np.sin(2.0 * math.pi * 1.20 * t)
    artery = (artery_fluid + artery_shimmer) * pulse_mod[:, None]

    # 3. Bioluminescent Molecular Arena Bed (Beats 3-5: 9.80s..25.60s): deep cellular hum + gentle air
    cell_hum = np.stack([
        np.sin(2.0 * math.pi * 58.0 * t) * 0.028 + np.sin(2.0 * math.pi * 116.5 * t) * 0.011,
        np.sin(2.0 * math.pi * 58.3 * t + 0.4) * 0.028 + np.sin(2.0 * math.pi * 116.0 * t) * 0.011,
    ], axis=-1).astype(np.float32)
    cell_air = _butter(raw_st, "band", (180.0, 1600.0), order=2) * 0.024
    cellular = cell_hum + cell_air

    # Smooth zone crossfade masks
    def _band_mask(t0: float, t1: float, fade: float = 0.35) -> np.ndarray:
        m_in = np.clip((t - (t0 - fade * 0.5)) / max(1e-3, fade), 0.0, 1.0)
        m_out = np.clip(((t1 + fade * 0.5) - t) / max(1e-3, fade), 0.0, 1.0)
        m = np.minimum(m_in, m_out)
        return (m * m * (3.0 - 2.0 * m)).astype(np.float32)

    m_room = np.maximum(_band_mask(-0.5, 4.65, 0.30), _band_mask(25.55, 30.5, 0.40))
    m_art = _band_mask(4.55, 9.85, 0.32)
    m_cell = _band_mask(9.75, 25.65, 0.35)

    bed = room * m_room[:, None] + artery * m_art[:, None] + cellular * m_cell[:, None]

    # Carve clean subtle breathing space inside the 320 ms climax silence window right before f=1068
    sil_drop = np.where((t >= 17.53) & (t <= 17.78), 0.14, 1.0).astype(np.float32)
    sil_drop = _butter(sil_drop, "low", 18.0, order=2)
    return (bed * np.clip(sil_drop, 0.14, 1.0)[:, None]).astype(np.float32)


def synth_whoosh(dur_s: float = 0.34, pan0: float = -0.65, pan1: float = 0.65, pitch_hi: float = 2400.0) -> np.ndarray:
    """Silky directional camera cut air-whoosh (3-band sculpted)."""
    n = int(round(dur_s * SR))
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.sin(math.pi * t) ** 1.65
    noise = RNG.standard_normal(n).astype(np.float32)
    low = _butter(noise, "band", (55.0, 180.0), order=2) * 0.52
    mid = _butter(noise, "band", (260.0, 1150.0), order=2) * 0.45
    hi = _butter(noise, "band", (1800.0, min(9000.0, pitch_hi * 2.2)), order=2) * 0.24
    # Doppler tonal sweep
    freq = 160.0 + (pitch_hi * 0.22) * np.sin(math.pi * t)
    phase = np.cumsum(2.0 * math.pi * freq / SR)
    tone = np.sin(phase).astype(np.float32) * 0.12
    mono = (low + mid + hi + tone) * env
    return _pan_sweep(mono, pan0, pan1)


def synth_blister_foil_pop() -> np.ndarray:
    """f=14: 3-layer metallic aluminum foil puncture + crisp blister pop."""
    n = int(round(0.28 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    noise = RNG.standard_normal(n).astype(np.float32)
    # Low thumb pop (65 Hz)
    low = np.sin(2.0 * math.pi * (82.0 * np.exp(-18.0 * t) + 46.0) * t) * np.exp(-26.0 * t) * 0.42
    # Mid plastic cavity snap (420-1600 Hz)
    mid = _butter(noise, "band", (380.0, 1750.0), order=3) * np.exp(-32.0 * t) * 0.72
    # High crisp aluminum foil tear/crinkle (4.5-11.5 kHz) with double crinkle micro-peaks
    crinkle_env = np.exp(-24.0 * t) + 0.55 * np.exp(-48.0 * np.abs(t - 0.048))
    hi = _butter(noise, "band", (4400.0, 11500.0), order=3) * crinkle_env * 0.85
    mono = (low + mid + hi) * _env_ad(n, 0.002, 1.3)
    return _pan_const_power(mono, -0.22)


def synth_water_glass_lift() -> np.ndarray:
    """f=88: Borosilicate tumbler lift + crystalline ring + water swirl."""
    n = int(round(0.46 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    noise = RNG.standard_normal(n).astype(np.float32)
    low = _butter(noise, "band", (60.0, 190.0), order=2) * np.exp(-12.0 * t) * 0.26
    swirl = _butter(noise, "band", (420.0, 2100.0), order=3) * (np.sin(math.pi * np.clip(t / 0.46, 0, 1)) ** 1.4) * 0.34
    ring = (
        np.sin(2.0 * math.pi * 2460.0 * t) * np.exp(-11.0 * t) * 0.14
        + np.sin(2.0 * math.pi * 4940.0 * t) * np.exp(-19.0 * t) * 0.08
    )
    return _pan_sweep((low + swirl + ring).astype(np.float32), +0.34, +0.08)


def synth_swallow_and_glass_set() -> np.ndarray:
    """f=112: Intimate warm swallow gulp + crisp borosilicate set-down on oak table."""
    n = int(round(0.55 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    # Warm intimate swallow formant glide (135 Hz -> 90 Hz -> 165 Hz)
    f_gulp = 135.0 - 45.0 * np.sin(math.pi * np.clip(t / 0.22, 0.0, 1.0))
    gulp = np.sin(np.cumsum(2.0 * math.pi * f_gulp / SR)) * np.exp(-10.5 * t) * 0.48
    gulp_mid = _butter(RNG.standard_normal(n).astype(np.float32), "band", (320.0, 1100.0), order=3) * np.exp(-16.0 * t) * 0.24
    # Oak table glass tap at +0.26s
    t_tap = np.maximum(0.0, t - 0.26)
    mask = (t >= 0.26).astype(np.float32)
    tap_lo = np.sin(2.0 * math.pi * 68.0 * t_tap) * np.exp(-28.0 * t_tap) * 0.55 * mask
    tap_mid = np.sin(2.0 * math.pi * 390.0 * t_tap) * np.exp(-36.0 * t_tap) * 0.36 * mask
    tap_hi = np.sin(2.0 * math.pi * 2680.0 * t_tap) * np.exp(-30.0 * t_tap) * 0.22 * mask
    mono = (gulp + gulp_mid + tap_lo + tap_mid + tap_hi).astype(np.float32)
    return _pan_sweep(mono, 0.0, +0.28)


def synth_xray_dive() -> np.ndarray:
    """f=186: High-tech translucent X-ray scan shimmer + accelerating throat dive."""
    n = int(round(0.95 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = t / 0.95
    noise = RNG.standard_normal(n).astype(np.float32)
    sub = np.sin(np.cumsum(2.0 * math.pi * (95.0 - 42.0 * u) / SR)) * (np.sin(math.pi * u) ** 1.1) * 0.44
    air = _butter(noise, "band", (220.0, 1800.0), order=3) * (np.sin(math.pi * u) ** 1.3) * 0.36
    shimmer = (
        np.sin(np.cumsum(2.0 * math.pi * (1400.0 + 2400.0 * u) / SR)) * 0.14
        + np.sin(np.cumsum(2.0 * math.pi * (2810.0 + 3600.0 * u) / SR)) * 0.08
    ) * (np.sin(math.pi * u) ** 1.5)
    return _pan_sweep((sub + air + shimmer).astype(np.float32), -0.25, +0.25)


def synth_capsule_dissolve_burst() -> np.ndarray:
    """f=315: 3-layer gelatin capsule rupture + wide stereo golden effervescent molecule explosion!"""
    n = int(round(1.35 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    nL = RNG.standard_normal(n).astype(np.float32)
    nR = RNG.standard_normal(n).astype(np.float32)
    # 1. Sub-bass rupture thump (56 Hz)
    sub = np.sin(2.0 * math.pi * (92.0 * np.exp(-16.0 * t) + 48.0) * t) * np.exp(-9.5 * t) * 0.65
    # 2. Mid wet gelatin split + fluid swell (240-1400 Hz)
    mid_L = _butter(nL, "band", (240.0, 1400.0), order=3) * np.exp(-6.2 * t) * 0.50
    mid_R = _butter(nR, "band", (260.0, 1450.0), order=3) * np.exp(-6.2 * t) * 0.50
    # 3. High sparkling golden fizz & crystalline micro-chimes (4.2-11.5 kHz)
    fizz_env = (1.0 - np.exp(-45.0 * t)) * np.exp(-2.8 * t)
    hi_L = _butter(nL, "band", (4200.0, 11800.0), order=3) * fizz_env * 0.62
    hi_R = _butter(nR, "band", (4400.0, 11800.0), order=3) * fizz_env * 0.62
    chimes = (
        np.sin(2.0 * math.pi * 2349.3 * t) * np.exp(-4.2 * t) * 0.16
        + np.sin(2.0 * math.pi * 3520.0 * t) * np.exp(-5.0 * t) * 0.11
        + np.sin(2.0 * math.pi * 5274.0 * t) * np.exp(-6.5 * t) * 0.08
    )
    st = np.stack([sub + mid_L + hi_L + chimes, sub + mid_R + hi_R + chimes * 0.94], axis=-1).astype(np.float32)
    return st


def synth_heartbeat_lub_dub() -> np.ndarray:
    """Deep muffled organic arterial heartbeat (lub @ 0.00s + dub @ 0.24s)."""
    n = int(round(0.62 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    lub = np.sin(2.0 * math.pi * (68.0 * np.exp(-12.0 * t) + 42.0) * t) * np.exp(-13.5 * t) * 0.58
    t2 = np.maximum(0.0, t - 0.24)
    m2 = (t >= 0.24).astype(np.float32)
    dub = np.sin(2.0 * math.pi * (82.0 * np.exp(-15.0 * t2) + 50.0) * t2) * np.exp(-16.0 * t2) * 0.42 * m2
    # Warm arterial wall thud
    wall = _butter(RNG.standard_normal(n).astype(np.float32), "band", (90.0, 260.0), order=2)
    wall *= (np.exp(-15.0 * t) * 0.24 + np.exp(-18.0 * t2) * 0.18 * m2)
    return _pan_const_power((lub + dub + wall).astype(np.float32), 0.0)


def synth_doppler_rbc_whip(pan0: float, pan1: float, pitch_scale: float = 1.0) -> np.ndarray:
    """Stereo Doppler red-blood-cell / golden-molecule whip-past."""
    dur = 0.26
    n = int(round(dur * SR))
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.sin(math.pi * t) ** 1.5
    noise = RNG.standard_normal(n).astype(np.float32)
    body = _butter(noise, "band", (160.0 * pitch_scale, 1300.0 * pitch_scale), order=2) * 0.42
    # Descending Doppler pitch drop across the whip peak
    f_dop = (620.0 * (1.28 - 0.56 * t)) * pitch_scale
    tone = np.sin(np.cumsum(2.0 * math.pi * f_dop / SR)).astype(np.float32) * 0.16
    sparkle = np.sin(2.0 * math.pi * (4200.0 * pitch_scale) * (t * dur)) * (env ** 2) * 0.07
    return _pan_sweep(((body + tone + sparkle) * env).astype(np.float32), pan0, pan1)


def synth_pain_arc_zap(pan: float, freq_scale: float = 1.0) -> np.ndarray:
    """Crisp electric nociceptor pain-lightning micro-arc (3-band)."""
    n = int(round(0.22 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    noise = RNG.standard_normal(n).astype(np.float32)
    # Jagged electric modulation
    buzz = np.sign(np.sin(2.0 * math.pi * (145.0 * freq_scale) * t)) * 0.5 + 0.5
    sub = np.sin(2.0 * math.pi * 72.0 * t) * np.exp(-22.0 * t) * 0.28
    mid = _butter(noise, "band", (650.0 * freq_scale, 2800.0 * freq_scale), order=3) * buzz * np.exp(-15.0 * t) * 0.55
    hi = _butter(noise, "band", (4500.0, 11200.0), order=3) * (0.4 + 0.6 * buzz) * np.exp(-19.0 * t) * 0.72
    return _pan_const_power((sub + mid + hi).astype(np.float32), pan)


def synth_slowmo_magnetic_riser(dur_s: float = 2.20) -> np.ndarray:
    """f=920..1052: Dramatic 0.08x slow-motion time-dilation sub-drop + inward magnetic tension swell."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = t / dur_s
    # Initial slow-mo time-warp drop
    drop_f = 135.0 * np.exp(-4.5 * t) + 46.0
    drop = np.sin(np.cumsum(2.0 * math.pi * drop_f / SR)) * np.exp(-1.9 * t) * 0.52
    # Rising magnetic pull resonance peaking right before silence drop
    pull_env = (u ** 1.8) * np.clip((1.0 - u) * 28.0, 0.0, 1.0)
    f_pull = 180.0 + 980.0 * (u ** 2.2)
    pull_L = np.sin(np.cumsum(2.0 * math.pi * f_pull / SR)) * pull_env * 0.24
    pull_R = np.sin(np.cumsum(2.0 * math.pi * (f_pull * 1.007) / SR)) * pull_env * 0.24
    air = _butter(RNG.standard_normal(n).astype(np.float32), "band", (450.0, 4600.0), order=2) * pull_env * 0.30
    return np.stack([drop + pull_L + air, drop + pull_R + air], axis=-1).astype(np.float32)


def synth_climax_vault_lock_slam() -> np.ndarray:
    """
    f=1068 (17.78s): 4-COMPONENT SIGNATURE VAULT-LOCK SLAM (dead-center inside the 320 ms BGM silence drop!).
      1. 52 Hz seismic sub-bass impact drop (40-80 Hz)
      2. 460 Hz precision machined mechanical bolt-catch thud (200 Hz-2 kHz)
      3. 2.4 kHz pressurized hydraulic molecular seal hiss-click
      4. 6.8 kHz shimmering golden tuning-fork harmonic chime
    """
    n = int(round(1.15 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    nL = RNG.standard_normal(n).astype(np.float32)
    nR = RNG.standard_normal(n).astype(np.float32)

    # 1. 52 Hz seismic sub-bass drop (pitch drops fast 108 Hz -> 52 Hz -> 42 Hz)
    f_sub = 52.0 + 56.0 * np.exp(-32.0 * t) - 10.0 * np.clip(t / 0.55, 0.0, 1.0)
    sub = np.sin(np.cumsum(2.0 * math.pi * f_sub / SR)) * np.exp(-5.4 * t) * 1.15
    sub = np.tanh(sub * 1.25).astype(np.float32) * 0.92

    # 2. 460 Hz mechanical bolt-catch double-transient (primary latch + +22ms lock-pin seat!)
    t_pin = np.maximum(0.0, t - 0.022)
    m_pin = (t >= 0.022).astype(np.float32)
    bolt1 = (
        np.sin(2.0 * math.pi * 460.0 * t) * np.exp(-34.0 * t) * 0.65
        + np.sin(2.0 * math.pi * 890.0 * t) * np.exp(-48.0 * t) * 0.42
        + _butter(nL, "band", (260.0, 1850.0), order=3) * np.exp(-42.0 * t) * 0.78
    )
    bolt2 = (
        np.sin(2.0 * math.pi * 620.0 * t_pin) * np.exp(-44.0 * t_pin) * 0.52 * m_pin
        + _butter(nR, "band", (420.0, 2200.0), order=3) * np.exp(-55.0 * t_pin) * 0.55 * m_pin
    )

    # 3. 2.4 kHz pressurized hydraulic molecular seal click + stereo pressure release
    seal_L = _butter(nL, "band", (2000.0, 4600.0), order=3) * np.exp(-14.5 * t) * 0.54
    seal_R = _butter(nR, "band", (2150.0, 4800.0), order=3) * np.exp(-14.5 * t) * 0.54
    seal_ring = np.sin(2.0 * math.pi * 2400.0 * t) * np.exp(-19.0 * t) * 0.34

    # 4. 6.8 kHz golden tuning-fork harmonic chime (D-major radiant overtones confirming chemical lock!)
    chime_L = (
        np.sin(2.0 * math.pi * 6800.0 * t) * np.exp(-4.6 * t) * 0.24
        + np.sin(2.0 * math.pi * 3400.0 * t) * np.exp(-3.5 * t) * 0.20
        + np.sin(2.0 * math.pi * 1760.0 * t) * np.exp(-2.8 * t) * 0.14
    )
    chime_R = (
        np.sin(2.0 * math.pi * 6818.0 * t + 0.3) * np.exp(-4.6 * t) * 0.24
        + np.sin(2.0 * math.pi * 3408.0 * t + 0.2) * np.exp(-3.5 * t) * 0.20
        + np.sin(2.0 * math.pi * 1764.0 * t) * np.exp(-2.8 * t) * 0.14
    )

    L = sub + bolt1 + bolt2 * 0.72 + seal_L + seal_ring + chime_L
    R = sub + bolt1 * 0.82 + bolt2 + seal_R + seal_ring + chime_R
    st = np.stack([L, R], axis=-1).astype(np.float32)
    # 1 ms ultra-crisp transient ramp (zero click, maximum slam!)
    att = max(1, int(round(0.001 * SR)))
    st[:att] *= np.linspace(0.0, 1.0, att, dtype=np.float32)[:, None]
    return np.tanh(st * 0.88).astype(np.float32)


def synth_nerve_power_down() -> np.ndarray:
    """f=1255: Smooth sapphire nociceptor de-energize glide into peaceful silence."""
    dur = 1.45
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = t / dur
    env = (1.0 - np.exp(-22.0 * t)) * ((1.0 - u) ** 1.45)
    f_gl = 1680.0 * np.exp(-2.35 * u) + 115.0
    gL = np.sin(np.cumsum(2.0 * math.pi * f_gl / SR)) * env * 0.32
    gR = np.sin(np.cumsum(2.0 * math.pi * (f_gl * 1.006) / SR)) * env * 0.32
    sub = np.sin(np.cumsum(2.0 * math.pi * (95.0 - 40.0 * u) / SR)) * env * 0.30
    shimmer = _butter(RNG.standard_normal(n).astype(np.float32), "band", (2200.0, 6800.0), order=2) * (env ** 1.8) * 0.16
    return np.stack([gL + sub + shimmer, gR + sub + shimmer * 0.9], axis=-1).astype(np.float32)


def synth_relief_exhale() -> np.ndarray:
    """f=1565: Soft organic human relieved sigh / airy golden-hour exhale."""
    dur = 0.88
    n = int(round(dur * SR))
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = (np.sin(math.pi * t) ** 1.3) * (1.0 - 0.35 * t)
    noise = RNG.standard_normal(n).astype(np.float32)
    breath_lo = _butter(noise, "band", (280.0, 820.0), order=3) * 0.32
    breath_hi = _butter(noise, "band", (1300.0, 3400.0), order=2) * 0.22
    warmth = np.sin(2.0 * math.pi * 293.66 * (t * dur)) * (env ** 1.6) * 0.08
    return _pan_const_power(((breath_lo + breath_hi + warmth) * env).astype(np.float32), 0.0)


def build_sfx_stem() -> np.ndarray:
    bus = synth_ambience_bed()

    # ── Beat 1: Stage A Physical Hero Foley ──
    _add(bus, synth_blister_foil_pop(), _f2s(C.EV["blister_foil_pop"]), gain=0.88)
    _add(bus, synth_water_glass_lift(), _f2s(C.EV["water_glass_lift"]), gain=0.80)
    _add(bus, synth_swallow_and_glass_set(), _f2s(C.EV["pill_swallow"]), gain=0.92)
    _add(bus, synth_xray_dive(), _f2s(C.EV["xray_throat_dive"]), gain=0.88)

    # ── Beat 2: Stage B Capsule Dissolve & Arterial Highway ──
    _add(bus, synth_capsule_dissolve_burst(), _f2s(C.EV["capsule_dissolve_burst"]), gain=0.95)
    # 72 BPM arterial heartbeats across Beats 2 & 3 (5.0s..14.6s)
    hb = synth_heartbeat_lub_dub()
    hb_t = 4.95
    while hb_t < 14.55:
        _add(bus, hb, hb_t, gain=0.58 if hb_t < 9.8 else 0.44)
        hb_t += 0.8333  # 72 BPM exact
    # 8 stereo Doppler RBC & golden molecule whip-bys across arterial highway
    whip_specs = [
        (430, -0.78, +0.72, 1.05),
        (465, +0.74, -0.68, 0.92),
        (502, -0.65, +0.80, 1.18),
        (536, +0.82, -0.58, 0.86),
        (566, -0.72, +0.75, 1.12),
        (612, +0.66, -0.70, 1.00),
        (710, -0.60, +0.62, 1.24),
        (825, +0.64, -0.64, 0.95),
    ]
    for wf, p0, p1, ps in whip_specs:
        _add(bus, synth_doppler_rbc_whip(p0, p1, ps), _f2s(wf), gain=0.52)

    # ── Beat 3: COX-2 Inflammatory Alarm & Nociceptor Pain-Lightning Arcs ──
    zap_specs = [
        (640, -0.45, 0.95),
        (688, +0.42, 1.12),
        (736, -0.30, 1.04),
        (780, +0.50, 1.22),
        (822, -0.52, 1.15),
        (858, +0.28, 1.30),
        (888, -0.18, 1.25),
        (955, +0.35, 0.90),
    ]
    for zf, zp, zfs in zap_specs:
        _add(bus, synth_pain_arc_zap(zp, zfs), _f2s(zf), gain=0.58)

    # ── Beat 4: 0.08x Magnetic Riser + 4-Component Signature Vault-Lock Slam (`f=1068`)! ──
    _add(bus, synth_slowmo_magnetic_riser(dur_s=2.18), _f2s(C.EV["slowmo_lock_approach"]), gain=0.82)
    _add(bus, synth_climax_vault_lock_slam(), _f2s(C.EV["lock_and_key_slam"]), gain=1.18)

    # ── Beat 5 & Beat 6: Nerve Power-Down & Warm Relieved Exhale ──
    _add(bus, synth_nerve_power_down(), _f2s(C.EV["nerve_power_down"]), gain=0.85)
    _add(bus, synth_relief_exhale(), _f2s(C.EV["relief_exhale"]), gain=0.76)

    # ── Silky Directional Air-Whooshes on Every Camera Cut ──
    cut_whooshes = [
        (95, -0.35, +0.35, 1900.0, 0.34),
        (276, -0.70, +0.70, 2600.0, 0.56),
        (410, +0.62, -0.62, 2400.0, 0.44),
        (588, -0.68, +0.68, 2800.0, 0.54),
        (900, +0.55, -0.55, 2200.0, 0.48),
        (1248, -0.60, +0.60, 2100.0, 0.46),
        (1536, +0.50, -0.50, 1800.0, 0.44),
    ]
    for cf, p0, p1, ph, gn in cut_whooshes:
        _add(bus, synth_whoosh(0.30, p0, p1, ph), _f2s(cf) - 0.12, gain=gn)

    # Soft safety ceiling & clean edge fades
    peak = float(np.max(np.abs(bus)))
    if peak > 0.92:
        bus *= 0.92 / peak
    micro = int(round(0.008 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    return bus.astype(np.float32)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = build_sfx_stem()
    sf.write(str(SFX_STEM_PATH), stem, SR, subtype="PCM_16")
    with wave.open(str(SFX_STEM_PATH), "rb") as wf:
        assert wf.getframerate() == SR and wf.getnchannels() == CHANNELS and wf.getnframes() == TOTAL_SAMPLES
    print(f"[SFX] Verified {SFX_STEM_PATH.name}: {SR} Hz 2ch PCM_16, {DURATION_S:.3f}s (3-layer Foley + f=1068 4-part vault-lock slam)")


if __name__ == "__main__":
    main()
