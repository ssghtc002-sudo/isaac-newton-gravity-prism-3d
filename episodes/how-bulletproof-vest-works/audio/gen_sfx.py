"""
gen_sfx.py — 3-Layer Procedural Cinema Foley Engine for `how-bulletproof-vest-works`
("How a Bulletproof Vest Works", 36.0 s @ 60 fps = 2160 frames).

Generates:
    episodes/how-bulletproof-vest-works/audio/output/sfx_stem.wav
        - 48000 Hz, Stereo (2ch), PCM_16, exact 36.000 s (1,728,000 samples)
        - Clean bright-studio room tone bed (-39 dB RMS)
        - 3-layer Foley (Sub 40-80 Hz, Mid 200 Hz-2 kHz, High 4-12 kHz) synced ±1f to
          `vest_contract.EV` via `vest_contract.ev_s()`:
            * Glock trigger click (`trigger_pull`, f=38)
            * Sharp 9mm gunshot crack + low punch (`gunshot`, f=41)
            * Metallic slide rack & battery lock (`slide_max_back` f=46, `slide_return` f=54)
            * High-pitched brass shell spin/clink (`shell_eject_start`..`shell_eject_end`)
            * Clean low-pass slow-mo bullet air spin whoosh (`beat2_bullet_hit` -> `vest_chest_hit`)
            * Direct vest chest hit thump + metallic spark snap (`vest_chest_hit`, f=305)
            * Smooth mechanical 3D layer separation slide (`layers_split_start`..`layers_split_full`)
              + subtle crisp tech-click label pops (`labels_appear`, f=415) + precision settle (`610..layers_settle_impact`)
            * 3 distinct progressive fabric/Kevlar tear rips (`hit_l1`, `hit_l2`, `hit_l3`)
            * Heavy metallic copper squash impact (`hit_l4_mushroom_start`..`mushroom_peak`)
            * Taut Kevlar rope-net stretch groan (`hit_l5_net_start`..`net_stretch_peak`)
            * Deep cushioned foam thump + final dead stop (`foam_cushion_peak`, `bullet_dead_stop`)
            * Vest blunt chest thud (`defender_punch`), subtle glove reach rustle (`slug_reach_start`),
              metallic pinch pluck (`slug_pluck`, f=1735), and heroic flick whoosh + metallic zip (`slug_flick`, f=1875)
"""
from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np
from scipy import signal

try:
    import soundfile as sf  # type: ignore[import-not-found]
except ImportError:
    sf = None

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import vest_contract as C  # noqa: E402
from vest_contract import DURATION_S, EV, FPS, ev_s  # noqa: E402

SR: int = 48000
CHANNELS: int = 2
TOTAL_SAMPLES: int = int(round(float(DURATION_S) * SR))

OUTPUT_DIR = AUDIO_DIR / "output"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"

_RNG_SEED = 20260909


# ==============================================================================
# DSP & I/O UTILITIES (Zero-RuntimeWarning Safe)
# ==============================================================================

def frame_s(frame: float) -> float:
    """Convert 1-indexed timeline frame number to exact seconds matching `ev_s()`."""
    return (float(frame) - 1.0) / float(FPS)


def safe_pow(arr: np.ndarray, exp: float) -> np.ndarray:
    """Apply fractional power safely without negative-base RuntimeWarnings."""
    return np.power(np.maximum(0.0, arr), exp)


def pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Constant-power stereo panner (-1.0 left .. +1.0 right)."""
    p = float(np.clip(pan, -1.0, 1.0))
    angle = (p + 1.0) * (math.pi * 0.25)
    left = mono * math.cos(angle)
    right = mono * math.sin(angle)
    return np.stack([left, right], axis=-1).astype(np.float32)


def pan_dynamic(mono: np.ndarray, pan_curve: np.ndarray) -> np.ndarray:
    """Time-varying constant-power stereo panner."""
    p = np.clip(pan_curve, -1.0, 1.0).astype(np.float64)
    angle = (p + 1.0) * (math.pi * 0.25)
    left = mono * np.cos(angle)
    right = mono * np.sin(angle)
    return np.stack([left, right], axis=-1).astype(np.float32)


def butter_sos(
    audio: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    """Apply numerically stable Butterworth SOS filter along axis=0."""
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        lo = float(np.clip(cutoff[0] / nyq, 1e-4, 0.990))
        hi = float(np.clip(cutoff[1] / nyq, lo + 1e-4, 0.995))
        wn: float | list[float] = [lo, hi]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.995))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, audio, axis=0).astype(np.float32)


def add_event(bus: np.ndarray, event: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    """Mix mono or stereo event into the stereo bus at exact start_s (seconds)."""
    if event.size == 0 or gain == 0.0:
        return
    if event.ndim == 1:
        ev = pan_stereo(event, 0.0)
    else:
        ev = event.astype(np.float32, copy=False)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(ev) <= 0:
        return
    src0 = max(0, -idx)
    dst0 = max(0, idx)
    n = min(len(ev) - src0, len(bus) - dst0)
    if n > 0:
        bus[dst0 : dst0 + n] += (ev[src0 : src0 + n] * float(gain)).astype(np.float32)


def make_env(n: int, attack_s: float, release_s: float, curve: float = 1.0) -> np.ndarray:
    """Smooth attack/release envelope clamped >= 0."""
    env = np.ones(n, dtype=np.float64)
    na = min(n, max(1, int(round(attack_s * SR))))
    nr = min(n, max(1, int(round(release_s * SR))))
    if na > 1:
        ramp_a = np.linspace(0.0, 1.0, na, dtype=np.float64)
        env[:na] *= safe_pow(ramp_a, curve)
    if nr > 1:
        ramp_r = np.linspace(1.0, 0.0, nr, dtype=np.float64)
        env[-nr:] *= safe_pow(ramp_r, curve)
    return np.maximum(0.0, env)


def swept_sine(f0: float, f1: float, dur_s: float, curve: float = 1.0) -> np.ndarray:
    """Phase-continuous exponential/curved frequency sweep."""
    n = max(2, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    shaped = safe_pow(u, curve)
    freq = f0 + (f1 - f0) * shaped
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    return np.sin(phase)


def soft_sat(x: np.ndarray, drive: float = 1.4) -> np.ndarray:
    """Warm analog soft saturation."""
    return (np.tanh(x * drive) / math.tanh(drive)).astype(np.float32)


def write_wav_pcm16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    """Write `(N, 2)` float32 array to 48 kHz Stereo PCM_16 WAV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -1.0, 1.0).astype(np.float32)
    if sf is not None:
        sf.write(str(path), clipped, sr, subtype="PCM_16")
        return
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ==============================================================================
# 1. STUDIO ROOM TONE BED
# ==============================================================================

def synth_studio_room_tone(rng: np.random.Generator) -> np.ndarray:
    """Clean, bright modern soundstage air bed (~-39 dB RMS, zero harsh hiss)."""
    n = TOTAL_SAMPLES
    left = rng.standard_normal(n).astype(np.float64)
    right = rng.standard_normal(n).astype(np.float64)
    common = rng.standard_normal(n).astype(np.float64)

    # Gentle stereo air correlation
    st = np.stack([0.65 * common + 0.35 * left, 0.65 * common + 0.35 * right], axis=-1)
    # Warm pink-like studio HVAC/air contour (55 Hz - 1100 Hz)
    st = butter_sos(st, "band", (55.0, 1100.0), order=2)
    st_lo = butter_sos(st, "low", 260.0, order=2)
    bed = 0.72 * st_lo + 0.28 * st

    # Ultra-subtle breathing drift so room tone sounds alive
    t = np.arange(n, dtype=np.float64) / SR
    drift = 0.90 + 0.10 * np.sin(2.0 * math.pi * 0.11 * t)
    bed *= drift[:, None]

    # Normalize cleanly to -39 dB RMS (~0.0112 linear)
    rms = float(np.sqrt(np.mean(bed.astype(np.float64) ** 2)))
    target_rms = 10.0 ** (-39.0 / 20.0)
    if rms > 1e-9:
        bed = bed * (target_rms / rms)
    return bed.astype(np.float32)


# ==============================================================================
# 2. GLOCK TRIGGER CLICK, 9MM GUNSHOT, SLIDE RACK & BRASS SHELL EJECT
# ==============================================================================

def synth_glock_trigger_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp 3-layer polymer/steel Glock trigger & striker release click."""
    dur = 0.055
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Sub/Low mechanical housing tap (125 Hz)
    sub = np.sin(2.0 * math.pi * 125.0 * t) * np.exp(-t / 0.008) * 0.22

    # Mid polymer trigger bar snap (900 - 2200 Hz)
    noise_m = butter_sos(rng.standard_normal(n), "band", (900.0, 2400.0), order=3)
    mid = noise_m * np.exp(-t / 0.0045) * 0.75

    # High crisp striker-pin metallic tick (4.5 - 10.5 kHz) with tiny pre-click
    noise_h = butter_sos(rng.standard_normal(n), "band", (4500.0, 10800.0), order=3)
    pre_env = np.exp(-t / 0.0018)
    main_t = np.maximum(0.0, t - 0.007)
    main_env = np.where(t >= 0.007, np.exp(-main_t / 0.0028), 0.0)
    ping = (
        np.sin(2.0 * math.pi * 5850.0 * main_t) * 0.45
        + np.sin(2.0 * math.pi * 8720.0 * main_t) * 0.30
    ) * main_env
    high = (noise_h * (0.42 * pre_env + 0.95 * main_env) + ping) * 0.78

    mono = soft_sat((sub + mid + high) * 1.15, drive=1.5)
    mono *= make_env(n, 0.0004, 0.012)
    return pan_stereo(mono, pan=-0.28)


def synth_gunshot_9mm(rng: np.random.Generator) -> np.ndarray:
    """Sharp 3-layer 9mm Parabellum gunshot crack + tight low muzzle punch + clean studio tail."""
    dur = 0.78
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Layer 1 — Sub punch (45-95 Hz tight blast impulse)
    sub_sweep = swept_sine(122.0, 44.0, dur, curve=0.35) * np.exp(-t / 0.068)
    sub_noise = butter_sos(rng.standard_normal(n), "band", (42.0, 115.0), order=3)
    sub = (0.72 * sub_sweep + 0.55 * sub_noise * np.exp(-t / 0.055)) * 1.15

    # Layer 2 — Mid explosive propellant body (240 Hz - 2.4 kHz) + crisp studio slap
    raw_m = rng.standard_normal(n)
    mid_core = butter_sos(raw_m, "band", (260.0, 2400.0), order=3) * np.exp(-t / 0.032)
    mid_tail = butter_sos(raw_m, "band", (320.0, 1700.0), order=2) * np.exp(-t / 0.145) * 0.32
    mid = 1.05 * mid_core + mid_tail

    # Layer 3 — High supersonic muzzle crack transient (4.2 - 12.5 kHz)
    raw_h = rng.standard_normal(n)
    crack = butter_sos(raw_h, "band", (4200.0, 12800.0), order=3) * np.exp(-t / 0.0085) * 1.35
    sizzle = butter_sos(raw_h, "band", (3200.0, 9500.0), order=2) * np.exp(-t / 0.065) * 0.34
    high = crack + sizzle

    # Tight clean soundstage early reflections (14 ms & 31 ms — dry studio, zero muddy hall)
    core = soft_sat((sub + mid + high) * 1.35, drive=2.2)
    stereo = pan_stereo(core, pan=-0.24)
    refl_l = butter_sos(core, "band", (220.0, 3400.0), order=2)
    refl_r = butter_sos(rng.standard_normal(n) * np.exp(-t / 0.11), "band", (300.0, 2600.0), order=2) * 0.22
    d1 = int(round(0.014 * SR))
    d2 = int(round(0.031 * SR))
    if d1 < n:
        stereo[d1:, 0] += refl_l[:-d1] * 0.18
        stereo[d1:, 1] += refl_l[:-d1] * 0.24
    if d2 < n:
        stereo[d2:, 0] += refl_l[:-d2] * 0.11
        stereo[d2:, 1] += (refl_l[:-d2] * 0.14 + refl_r[:-d2] * 0.16)

    stereo *= make_env(n, 0.0003, 0.12)[:, None]
    return stereo.astype(np.float32)


def synth_slide_rack(rng: np.random.Generator, is_return: bool = False) -> np.ndarray:
    """Crisp metallic Glock steel slide recoil stop (`is_return=False`) or battery lock (`True`)."""
    dur = 0.13 if not is_return else 0.10
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Rail metal friction scrape
    rail = butter_sos(rng.standard_normal(n), "band", (1800.0, 6800.0), order=3)
    rail_env = make_env(n, 0.006, dur * 0.72) * np.exp(-t / 0.038)

    # Resonant hardened-steel impact modes
    if not is_return:
        modes = [(2480.0, 0.018, 0.48), (4720.0, 0.014, 0.42), (7650.0, 0.010, 0.30)]
        sub_f = 155.0
    else:
        modes = [(3120.0, 0.014, 0.50), (5840.0, 0.011, 0.38), (8910.0, 0.008, 0.26)]
        sub_f = 190.0

    steel = np.zeros(n, dtype=np.float64)
    for freq, tau, amp in modes:
        steel += amp * np.sin(2.0 * math.pi * freq * t) * np.exp(-t / tau)

    # Low frame thump + crisp transient click
    sub = np.sin(2.0 * math.pi * sub_f * t) * np.exp(-t / 0.014) * 0.35
    clack = butter_sos(rng.standard_normal(n), "band", (1100.0, 5200.0), order=2) * np.exp(-t / 0.009) * 0.62

    mono = soft_sat((sub + clack + 0.55 * rail * rail_env + 0.78 * steel) * 1.1, drive=1.5)
    mono *= make_env(n, 0.0005, 0.025)
    return pan_stereo(mono, pan=-0.26)


def synth_brass_shell_eject(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """High-pitched 9mm brass casing extractor ping + slow-mo tumbling shimmer + delicate clink."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR

    # Hollow 9mm brass cylinder ringing partials (bright, delicate, unmistakable)
    f_modes = [(5380.0, 0.55), (7920.0, 0.40), (10850.0, 0.25), (13400.0, 0.14)]

    # Initial crisp extractor ping at t=0
    ping = np.zeros(n, dtype=np.float64)
    for f, a in f_modes:
        ping += a * np.sin(2.0 * math.pi * f * t) * np.exp(-t / 0.065)
    ping_click = butter_sos(rng.standard_normal(n), "band", (5500.0, 12500.0), order=3) * np.exp(-t / 0.004) * 0.45

    # Slow-mo spinning air shimmer (tumbles fast first 0.45s, then slows down per contract!)
    spin_rate = np.where(t < 0.45, 22.0, 5.2)
    spin_phase = 2.0 * math.pi * np.cumsum(spin_rate) / SR
    flutter = 0.55 + 0.45 * np.sin(spin_phase)
    shimmer_env = make_env(n, 0.02, dur_s * 0.48) * np.exp(-t / 1.15)
    shimmer = np.zeros(n, dtype=np.float64)
    for f, a in f_modes[:3]:
        # Subtle Doppler pitch wobble from spinning brass cylinder
        wobble_phase = 2.0 * math.pi * np.cumsum(f + 24.0 * np.sin(spin_phase)) / SR
        shimmer += a * 0.22 * np.sin(wobble_phase)
    shimmer *= flutter * shimmer_env

    # Delicate studio floor double-clink near tail of shell ejection
    clink = np.zeros(n, dtype=np.float64)
    for hit_t, amp in ((max(0.15, dur_s - 0.52), 0.52), (max(0.25, dur_s - 0.34), 0.30)):
        dt = np.maximum(0.0, t - hit_t)
        mask = (t >= hit_t).astype(np.float64)
        for f, a in f_modes:
            clink += mask * amp * a * np.sin(2.0 * math.pi * (f * 1.03) * dt) * np.exp(-dt / 0.048)

    mono = (0.72 * ping + 0.40 * ping_click + 0.50 * shimmer + 0.65 * clink).astype(np.float64)
    pan_curve = np.linspace(-0.32, -0.58, n, dtype=np.float64)
    return pan_dynamic(mono * make_env(n, 0.001, 0.08), pan_curve)


# ==============================================================================
# 3. BEAT 2 — CLEAN LOW-PASS SLOW-MO BULLET AIR SPIN WHOOSH (f=271..510)
# ==============================================================================

def synth_slowmo_bullet_whoosh(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Clean, silky low-passed slow-mo spinning 9mm bullet air-cut whoosh (zero harsh sci-fi)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(dur_s, 1e-6)

    # Smooth bell envelope peaking smoothly past center as bullet approaches lens
    bell = safe_pow(np.sin(math.pi * np.clip(u, 0.0, 1.0)), 1.35)

    # Sub air-displacement swell (50 - 165 Hz)
    sub_air = butter_sos(rng.standard_normal(n), "band", (48.0, 165.0), order=3)
    sub_tone = swept_sine(76.0, 56.0, dur_s, curve=1.2) * 0.24
    sub = (0.85 * sub_air + sub_tone) * bell

    # Mid silky low-passed aerodynamic slipstream + rifling spin modulation (13 -> 11 Hz AM)
    mid_raw = butter_sos(rng.standard_normal(n), "band", (175.0, 640.0), order=3)
    spin_hz = 14.5 - 3.5 * u
    spin_mod = 0.78 + 0.22 * np.sin(2.0 * math.pi * np.cumsum(spin_hz) / SR)
    # Soft copper-in-air Doppler hum (strictly warm low-mid, low-passed)
    hum = (
        0.18 * swept_sine(340.0, 255.0, dur_s, curve=1.1)
        + 0.09 * swept_sine(510.0, 382.0, dur_s, curve=1.1)
    )
    mid = (0.72 * mid_raw * spin_mod + hum * spin_mod) * bell

    # Delicate silky air-edge whisper (900 - 2200 Hz, strictly low-passed & subtle)
    air_hi = butter_sos(rng.standard_normal(n), "band", (850.0, 2100.0), order=2) * spin_mod * bell * 0.22

    mono = butter_sos((0.72 * sub + 0.85 * mid + air_hi), "low", 1950.0, order=2)
    mono = soft_sat(mono * 1.15, drive=1.2) * make_env(n, 0.28, 0.35)
    pan_curve = np.linspace(-0.55, 0.48, n, dtype=np.float64)
    return pan_dynamic(mono, pan_curve)


# ==============================================================================
# 4. BEAT 3 — SMOOTH MECHANICAL 3D LAYER SEPARATION SLIDE
# ==============================================================================

def synth_layers_separation(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Clean tactile 6-layer 3D vest fan-out glide across stereo field + soft fabric sheen."""
    n = max(4, int(round((dur_s + 0.35) * SR)))
    stereo = np.zeros((n, 2), dtype=np.float32)

    # 6 staggered micro-slides matching the 6 separated vest layers fanning left -> right
    n_layers = 6
    for i in range(n_layers):
        t0 = (i / float(n_layers)) * (dur_s * 0.42)
        seg_dur = dur_s * 0.58 + 0.18
        ns = max(4, int(round(seg_dur * SR)))
        ts = np.arange(ns, dtype=np.float64) / SR
        us = ts / max(seg_dur, 1e-6)

        env = safe_pow(np.sin(math.pi * np.clip(us, 0.0, 1.0)), 1.5)
        # Soft precision air-rail glide + crisp woven fabric brush
        f_lo = 260.0 + i * 55.0
        f_hi = 1150.0 + i * 240.0
        glide = butter_sos(rng.standard_normal(ns), "band", (f_lo, f_hi), order=3) * env * 0.48
        sheen = butter_sos(rng.standard_normal(ns), "band", (3800.0, 8600.0), order=2) * env * 0.16
        # Warm subtle low-mid mechanical body
        body = swept_sine(110.0 + i * 16.0, 165.0 + i * 22.0, seg_dur, curve=0.8) * env * 0.14

        # Soft tactile settle detent near the end of each layer's slide
        detent_t = seg_dur * 0.80
        dt = np.maximum(0.0, ts - detent_t)
        mask = (ts >= detent_t).astype(np.float64)
        detent = mask * (
            np.sin(2.0 * math.pi * (820.0 + i * 145.0) * dt) * np.exp(-dt / 0.016) * 0.22
            + butter_sos(rng.standard_normal(ns), "band", (1800.0, 4800.0), order=2) * np.exp(-dt / 0.008) * 0.18
        )

        pan_val = -0.52 + (i / 5.0) * 1.04
        ev = pan_stereo((glide + sheen + body + detent).astype(np.float32), pan=pan_val)
        add_event(stereo, ev, t0, gain=0.68)

    stereo *= make_env(n, 0.04, 0.14)[:, None]
    return stereo


def synth_layers_settle(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Subtle clean lock-in slide as the 6 layers settle to 0.72 cutaway spacing before impact."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(dur_s, 1e-6)
    env = safe_pow(np.sin(math.pi * np.clip(u, 0.0, 1.0)), 1.4)

    air = butter_sos(rng.standard_normal(n), "band", (220.0, 1400.0), order=3) * env * 0.38
    lock_t = dur_s * 0.82
    dt = np.maximum(0.0, t - lock_t)
    mask = (t >= lock_t).astype(np.float64)
    lock = mask * (
        np.sin(2.0 * math.pi * 195.0 * dt) * np.exp(-dt / 0.025) * 0.34
        + np.sin(2.0 * math.pi * 1240.0 * dt) * np.exp(-dt / 0.012) * 0.20
    )
    mono = (air + lock) * make_env(n, 0.03, 0.06)
    return pan_stereo(mono.astype(np.float32), pan=0.0)


# ==============================================================================
# 5. BEAT 4 — 3 PROGRESSIVE FABRIC/KEVLAR TEARS & COPPER SQUASH IMPACT
# ==============================================================================

def synth_layer_tear(
    rng: np.random.Generator,
    layer_idx: int,
    dur_s: float,
    pan: float,
) -> np.ndarray:
    """
    3 distinct progressive ballistic fabric/Kevlar tear rips:
      - layer_idx=1 (L1 Outer Nylon): crisp sharp puncture + fast woven rip
      - layer_idx=2 (L2 Kevlar 1): tougher aramid strand-snapping rip + heavier deceleration
      - layer_idx=3 (L3 Kevlar 2): dense fiber shred + initial metallic copper nose bite
    """
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(dur_s, 1e-6)

    # Layer 1 (Sub): Progressive heavier deceleration punch (68 -> 58 -> 50 Hz)
    sub_f0 = {1: 96.0, 2: 84.0, 3: 74.0}[layer_idx]
    sub_f1 = {1: 58.0, 2: 50.0, 3: 43.0}[layer_idx]
    sub_amp = {1: 0.56, 2: 0.72, 3: 0.88}[layer_idx]
    sub = swept_sine(sub_f0, sub_f1, dur_s, curve=0.45) * np.exp(-t / (0.06 + 0.025 * layer_idx)) * sub_amp

    # Layer 2 (Mid): Granular fiber-tearing burst train (staggered strand snaps)
    rip_env = make_env(n, 0.008, dur_s * 0.38) * np.exp(-t / (dur_s * 0.62))
    n_strands = {1: 14, 2: 20, 3: 26}[layer_idx]
    strand_impulses = np.zeros(n, dtype=np.float64)
    for k in range(n_strands):
        # Strands snap densely near puncture then trail off as bullet clears layer
        tk = (k / float(n_strands)) ** 1.25 * (dur_s * 0.76) + rng.uniform(0.0, 0.012)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(rng.uniform(0.006, 0.018) * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_snap = rng.uniform(520.0 + layer_idx * 140.0, 2100.0 + layer_idx * 350.0)
            burst = (
                rng.standard_normal(wlen) * 0.65
                + np.sin(2.0 * math.pi * f_snap * tw) * 0.35
            ) * np.exp(-tw / rng.uniform(0.003, 0.009))
            strand_impulses[ik : ik + wlen] += burst * rng.uniform(0.45, 1.0)

    mid_band = {1: (620.0, 2800.0), 2: (460.0, 2400.0), 3: (340.0, 2100.0)}[layer_idx]
    mid_base = butter_sos(rng.standard_normal(n), "band", mid_band, order=3) * rip_env * 0.58
    mid_strands = butter_sos(strand_impulses, "band", (380.0, 3600.0), order=2) * 0.92
    mid = mid_base + mid_strands

    # Layer 3 (High): Crisp nylon zzz-rip vs taut Kevlar fray vs copper edge scrape
    hi_band = {1: (4400.0, 11800.0), 2: (3800.0, 10800.0), 3: (3200.0, 9800.0)}[layer_idx]
    hi_mod = 0.65 + 0.35 * np.sin(2.0 * math.pi * (38.0 - 8.0 * layer_idx) * t)
    high = butter_sos(rng.standard_normal(n), "band", hi_band, order=3) * rip_env * hi_mod * 0.62

    # Extra copper-nose friction bite on Layer 3 as bullet begins flattening
    copper_bite = np.zeros(n, dtype=np.float64)
    if layer_idx == 3:
        bite_env = safe_pow(np.sin(math.pi * np.clip(u, 0.0, 1.0)), 1.6)
        copper_bite = (
            swept_sine(2450.0, 1620.0, dur_s, curve=0.9) * 0.18
            + swept_sine(3680.0, 2510.0, dur_s, curve=0.9) * 0.11
        ) * bite_env

    mono = soft_sat((sub + mid + high + copper_bite) * 1.18, drive=1.55)
    mono *= make_env(n, 0.002, 0.06)
    return pan_stereo(mono, pan=pan)


def synth_copper_squash_impact(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    Hero climax Foley (`hit_l4_mushroom_start`..`mushroom_peak`):
    Heavy metallic copper mushrooming impact + ductile metal compression groan inside the BGM mute!
    """
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(dur_s, 1e-6)

    # Layer 1 — Heavy Sub kinetic slam (42 - 82 Hz)
    sub_hit = swept_sine(112.0, 42.0, dur_s, curve=0.22) * np.exp(-t / 0.16) * 1.15
    sub_body = butter_sos(rng.standard_normal(n), "band", (38.0, 92.0), order=3) * np.exp(-t / 0.12) * 0.72
    sub = sub_hit + sub_body

    # Layer 2 — Malleable copper-jacket squash + heavy downward modal bend (240 Hz - 1.9 kHz)
    # Copper is dense & ductile — pitch bends downward as nose flattens wide into Kevlar
    squash_env = make_env(n, 0.003, dur_s * 0.30) * np.exp(-t / (dur_s * 0.58))
    cu_m1 = swept_sine(780.0, 390.0, dur_s, curve=0.65) * 0.42
    cu_m2 = swept_sine(1340.0, 740.0, dur_s, curve=0.72) * 0.28
    cu_m3 = swept_sine(2080.0, 1210.0, dur_s, curve=0.78) * 0.16
    metal_body = soft_sat((cu_m1 + cu_m2 + cu_m3) * squash_env * 1.45, drive=1.9)

    crunch_raw = butter_sos(rng.standard_normal(n), "band", (280.0, 1850.0), order=3)
    crunch_env = np.exp(-t / 0.055) * 0.90 + safe_pow(np.sin(math.pi * np.clip(u, 0.0, 1.0)), 1.5) * 0.35
    mid = 0.78 * metal_body + 0.72 * crunch_raw * crunch_env

    # Layer 3 — High copper flare crackle + hyper-taut Kevlar grip snap (4.0 - 11.5 kHz)
    snap = butter_sos(rng.standard_normal(n), "band", (4200.0, 11500.0), order=3) * np.exp(-t / 0.018) * 0.92
    # Ductile metal yield micro-crackles across flattening window
    crackle = np.zeros(n, dtype=np.float64)
    for k in range(24):
        tk = (k / 24.0) * (dur_s * 0.80) + rng.uniform(0.0, 0.015)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.007 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            crackle[ik : ik + wlen] += (
                np.sin(2.0 * math.pi * rng.uniform(3400.0, 7800.0) * tw) * np.exp(-tw / 0.0025)
                * rng.uniform(0.25, 0.65)
            )
    high = snap + crackle * 0.55

    center = soft_sat((sub + mid + high) * 1.15, drive=1.7)
    # Subtle stereo width on crunch & high flare while sub stays dead-center
    w_l = butter_sos(rng.standard_normal(n), "band", (900.0, 6200.0), order=2) * np.exp(-t / 0.08) * 0.16
    w_r = butter_sos(rng.standard_normal(n), "band", (900.0, 6200.0), order=2) * np.exp(-t / 0.08) * 0.16
    stereo = np.stack([center + w_l, center + w_r], axis=-1).astype(np.float32)
    stereo *= make_env(n, 0.001, 0.12)[:, None]
    return stereo


# ==============================================================================
# 6. BEAT 5 — KEVLAR ROPE-NET STRETCH GROAN, FOAM THUMP & DEAD STOP
# ==============================================================================

def synth_kevlar_net_stretch(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    Taut braided Kevlar rope-net stretch groan (`hit_l5_net_start`..`net_stretch_peak`):
    Pitch-rising stick-slip braided cord tension + spreading stereo fiber load.
    """
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(dur_s, 1e-6)

    # Smooth rising tension envelope peaking near net_stretch_peak
    tension_env = safe_pow(np.clip(u / 0.88, 0.0, 1.0), 0.75) * make_env(n, 0.04, 0.24)

    # Layer 1 — Low sub-bass load swell (44 -> 66 Hz rising tension)
    sub = (
        swept_sine(44.0, 66.0, dur_s, curve=1.15) * 0.52
        + butter_sos(rng.standard_normal(n), "band", (42.0, 88.0), order=3) * 0.38
    ) * tension_env

    # Layer 2 — Braided rope stick-slip creak & taut cord resonant groan (175 -> 740 Hz)
    # Organic stick-slip pulse modulation (slowing slightly at peak stretch)
    slip_rate = 26.0 - 11.0 * u
    slip_phase = 2.0 * math.pi * np.cumsum(slip_rate) / SR
    stick_slip = 0.55 + 0.45 * safe_pow(0.5 + 0.5 * np.sin(slip_phase), 2.2)

    groan = (
        swept_sine(175.0, 325.0, dur_s, curve=1.25) * 0.40
        + swept_sine(355.0, 665.0, dur_s, curve=1.25) * 0.26
        + swept_sine(540.0, 960.0, dur_s, curve=1.30) * 0.14
    ) * stick_slip * tension_env

    cord_noise = butter_sos(rng.standard_normal(n), "band", (340.0, 1850.0), order=3) * stick_slip * tension_env * 0.42
    mid = soft_sat((groan + cord_noise) * 1.2, drive=1.45)

    # Layer 3 — Spreading high-tension aramid fiber twangs across wide stereo field
    hi_l = butter_sos(rng.standard_normal(n), "band", (3400.0, 8600.0), order=3) * stick_slip * tension_env * 0.24
    hi_r = butter_sos(rng.standard_normal(n), "band", (3400.0, 8600.0), order=3) * stick_slip * tension_env * 0.24

    # Individual taut yarn ping/creak accents widening outward L & R to sell "spreading the energy"
    spread_l = np.zeros(n, dtype=np.float64)
    spread_r = np.zeros(n, dtype=np.float64)
    for k in range(18):
        tk = 0.12 + (k / 18.0) * (dur_s * 0.80)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.045 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_twang = 480.0 + k * 42.0 + rng.uniform(-20.0, 20.0)
            twang = np.sin(2.0 * math.pi * f_twang * tw) * np.exp(-tw / 0.015) * 0.18
            if k % 2 == 0:
                spread_l[ik : ik + wlen] += twang
            else:
                spread_r[ik : ik + wlen] += twang

    left = (0.82 * sub + 0.78 * mid + hi_l + spread_l).astype(np.float32)
    right = (0.82 * sub + 0.78 * mid + hi_r + spread_r).astype(np.float32)
    return np.stack([left, right], axis=-1)


def synth_foam_cushion_thump(rng: np.random.Generator) -> np.ndarray:
    """Deep damped trauma-foam cushion compression *whoomp-thump* (`foam_cushion_peak`)."""
    dur = 0.52
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Sub warm cushioned pillowy thump (38 - 82 Hz)
    sub = swept_sine(84.0, 39.0, dur, curve=0.45) * np.exp(-t / 0.135) * 1.05
    # Damped closed-cell foam squish body (150 - 460 Hz)
    mid = butter_sos(rng.standard_normal(n), "band", (145.0, 480.0), order=3) * np.exp(-t / 0.095) * 0.52
    # Soft compressed-air puff (650 - 2100 Hz)
    puff = butter_sos(rng.standard_normal(n), "band", (650.0, 2100.0), order=2) * make_env(n, 0.015, 0.28) * np.exp(-t / 0.12) * 0.22

    mono = soft_sat((sub + mid + puff) * 1.12, drive=1.35) * make_env(n, 0.008, 0.14)
    return pan_stereo(mono, pan=0.04)


def synth_bullet_dead_stop(rng: np.random.Generator) -> np.ndarray:
    """Clean elastic micro-rebound *tuck* + complete kinetic dead-stop settle (`bullet_dead_stop`)."""
    dur = 0.34
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Short damped sub-knock signaling final zero velocity
    knock = swept_sine(72.0, 48.0, dur, curve=0.5) * np.exp(-t / 0.048) * 0.62
    # Subtle Kevlar fabric settle + damped copper rest tap
    tap = (
        np.sin(2.0 * math.pi * 310.0 * t) * np.exp(-t / 0.022) * 0.25
        + butter_sos(rng.standard_normal(n), "band", (500.0, 2400.0), order=2) * np.exp(-t / 0.042) * 0.28
    )
    # Soft high fiber relaxation sigh
    relax = butter_sos(rng.standard_normal(n), "band", (2400.0, 6200.0), order=2) * make_env(n, 0.02, 0.18) * np.exp(-t / 0.11) * 0.12

    mono = (knock + tap + relax) * make_env(n, 0.004, 0.09)
    return pan_stereo(mono.astype(np.float32), pan=0.0)


# ==============================================================================
# 7. BEAT 6 — VEST BLUNT CHEST THUD & RELIEVED CLOTH SETTLE
# ==============================================================================

def synth_vest_blunt_thud(rng: np.random.Generator) -> np.ndarray:
    """Punchy real-time 1.0x blunt chest impact against ballistic vest (`defender_punch`)."""
    dur = 0.48
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Layer 1 — Heavy blunt chest punch sub (42 - 78 Hz)
    sub = (
        swept_sine(104.0, 42.0, dur, curve=0.28) * np.exp(-t / 0.095) * 1.10
        + butter_sos(rng.standard_normal(n), "band", (40.0, 95.0), order=3) * np.exp(-t / 0.075) * 0.65
    )

    # Layer 2 — Heavy ballistic nylon vest slap + torso knock (180 - 720 Hz)
    mid = butter_sos(rng.standard_normal(n), "band", (175.0, 740.0), order=3) * np.exp(-t / 0.042) * 0.88

    # Layer 3 — Crisp outer jacket cloth snap & step-back fabric rustle (2.2 - 7.5 kHz)
    cloth_hit = butter_sos(rng.standard_normal(n), "band", (2200.0, 7800.0), order=2) * np.exp(-t / 0.026) * 0.42
    rustle_t = np.maximum(0.0, t - 0.09)
    rustle_mask = (t >= 0.09).astype(np.float64)
    rustle = (
        butter_sos(rng.standard_normal(n), "band", (900.0, 4800.0), order=2)
        * rustle_mask * np.exp(-rustle_t / 0.14) * 0.24
    )

    mono = soft_sat((sub + mid + cloth_hit + rustle) * 1.15, drive=1.6) * make_env(n, 0.001, 0.10)
    return pan_stereo(mono, pan=0.14)


def synth_vest_chest_hit_spark(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 2B direct vest chest impact (`EV["vest_chest_hit"]`, f=305):
    Punchy 3-layer ballistic Kevlar thump + dense nylon smack + hot metallic spark snap bursts!
    """
    dur = 0.56
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Layer 1 — Tight sub-bass kinetic impact thump (44 - 118 Hz)
    sub_hit = swept_sine(118.0, 44.0, dur, curve=0.25) * np.exp(-t / 0.088) * 1.12
    sub_body = butter_sos(rng.standard_normal(n), "band", (40.0, 102.0), order=3) * np.exp(-t / 0.068) * 0.70
    sub = sub_hit + sub_body

    # Layer 2 — Ballistic nylon/Kevlar weave slap + dense copper bullet compression bite (220 Hz - 2.4 kHz)
    slap = butter_sos(rng.standard_normal(n), "band", (220.0, 1950.0), order=3) * np.exp(-t / 0.036) * 0.96
    copper_thock = (
        swept_sine(1180.0, 520.0, dur, curve=0.55) * np.exp(-t / 0.024) * 0.34
        + swept_sine(2150.0, 1060.0, dur, curve=0.60) * np.exp(-t / 0.016) * 0.22
    )
    mid = slap + copper_thock

    # Layer 3 — Sharp metallic spark snap + micro spark sizzle zings (3.8 - 12.5 kHz)
    spark_crack = butter_sos(rng.standard_normal(n), "band", (4200.0, 12400.0), order=3) * np.exp(-t / 0.012) * 1.18
    spark_ping = (
        np.sin(2.0 * math.pi * 6420.0 * t) * np.exp(-t / 0.014) * 0.34
        + np.sin(2.0 * math.pi * 9280.0 * t) * np.exp(-t / 0.009) * 0.26
    )
    sparks_l = np.zeros(n, dtype=np.float64)
    sparks_r = np.zeros(n, dtype=np.float64)
    for k in range(10):
        tk = 0.008 + k * 0.022 + rng.uniform(0.0, 0.012)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(rng.uniform(0.008, 0.020) * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_z = rng.uniform(4800.0, 10600.0)
            zing = (
                (0.55 * np.sin(2.0 * math.pi * f_z * tw) + 0.45 * rng.standard_normal(wlen))
                * np.exp(-tw / rng.uniform(0.003, 0.007))
                * rng.uniform(0.28, 0.62)
            )
            if k % 2 == 0:
                sparks_l[ik : ik + wlen] += zing
            else:
                sparks_r[ik : ik + wlen] += zing

    core = soft_sat((sub + mid + spark_crack + spark_ping) * 1.18, drive=1.75) * make_env(n, 0.0004, 0.11)
    stereo = pan_stereo(core, pan=0.14)
    stereo[:, 0] += butter_sos(sparks_l, "band", (3800.0, 12500.0), order=2) * 0.48
    stereo[:, 1] += butter_sos(sparks_r, "band", (3800.0, 12500.0), order=2) * 0.48
    return stereo.astype(np.float32)


def synth_label_tech_pops(rng: np.random.Generator, n_labels: int = 4) -> np.ndarray:
    """
    Beat 3 subtle crisp tech-click pops as the 4 3D callout labels appear (`EV["labels_appear"]`):
    Staggered left -> right precision micro-clicks (clean modern science UI polish, never harsh).
    """
    spacing_s = 0.105
    tail_s = 0.18
    dur = spacing_s * max(1, n_labels - 1) + tail_s
    n = max(4, int(round(dur * SR)))
    stereo = np.zeros((n, 2), dtype=np.float32)

    # Ascending clean D-major-friendly subtle precision tones (D6, F#6, A6, D7 feel, softly damped)
    base_freqs = (1174.66, 1479.98, 1760.00, 2349.32)
    for i in range(n_labels):
        t0 = i * spacing_s
        seg_dur = 0.095
        ns = int(round(seg_dur * SR))
        ts = np.arange(ns, dtype=np.float64) / SR
        f0 = base_freqs[i % len(base_freqs)]

        # Soft tactile low-mid pop body + crisp precision micro-tick + silky damped ping
        pop_body = swept_sine(310.0 + i * 35.0, 520.0 + i * 50.0, seg_dur, curve=0.5) * np.exp(-ts / 0.0075) * 0.32
        tick = butter_sos(rng.standard_normal(ns), "band", (3800.0, 9600.0), order=3) * np.exp(-ts / 0.0024) * 0.46
        ping = (
            np.sin(2.0 * math.pi * f0 * ts) * np.exp(-ts / 0.022) * 0.34
            + np.sin(2.0 * math.pi * (f0 * 2.0) * ts) * np.exp(-ts / 0.009) * 0.12
        )
        mono = (pop_body + tick + ping) * make_env(ns, 0.0005, 0.024)
        pan_val = -0.44 + (i / max(1, n_labels - 1)) * 0.88
        add_event(stereo, pan_stereo(mono.astype(np.float32), pan=pan_val), t0, gain=0.82)

    return stereo


def synth_slug_pluck(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 6B metallic pinch pluck (`EV["slug_pluck"]`, f=1735):
    Tactile leather-glove pinch + ballistic-fabric unhook pop + bright flattened-copper metallic tink!
    """
    dur = 0.28
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Layer 1 — Soft damped vest-fabric release pop (145 -> 86 Hz)
    pop = swept_sine(148.0, 86.0, dur, curve=0.45) * np.exp(-t / 0.018) * 0.42

    # Layer 2 — Tactical glove grip pinch + Kevlar weave unhook tug (480 Hz - 2.9 kHz)
    grip = butter_sos(rng.standard_normal(n), "band", (480.0, 2900.0), order=3) * np.exp(-t / 0.022) * 0.68
    tug_t = np.maximum(0.0, t - 0.018)
    tug_mask = (t >= 0.018).astype(np.float64)
    unhook = butter_sos(rng.standard_normal(n), "band", (1400.0, 5200.0), order=3) * tug_mask * np.exp(-tug_t / 0.011) * 0.72

    # Layer 3 — Ductile flattened-copper slug metallic *tink-pluck* partials (3.1 - 10.2 kHz)
    cu_t = np.maximum(0.0, t - 0.016)
    cu_mask = (t >= 0.016).astype(np.float64)
    copper_tink = cu_mask * (
        np.sin(2.0 * math.pi * 3140.0 * cu_t) * np.exp(-cu_t / 0.036) * 0.46
        + np.sin(2.0 * math.pi * 5290.0 * cu_t) * np.exp(-cu_t / 0.024) * 0.34
        + np.sin(2.0 * math.pi * 7860.0 * cu_t) * np.exp(-cu_t / 0.014) * 0.20
    )
    click = butter_sos(rng.standard_normal(n), "band", (4800.0, 11200.0), order=3) * cu_mask * np.exp(-cu_t / 0.0035) * 0.52

    mono = soft_sat((pop + grip + unhook + copper_tink + click) * 1.15, drive=1.45) * make_env(n, 0.001, 0.045)
    return pan_stereo(mono, pan=0.16)


def synth_slug_flick_zip(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 6C heroic flick whoosh + metallic copper zip (`EV["slug_flick"]`, f=1875):
    Crisp thumb/finger flick snap + brisk right-to-left air whoosh + spinning copper Doppler zip!
    """
    dur = 0.62
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur

    # Layer 1 — Snappy wrist-flick air punch (58 - 142 Hz)
    sub = swept_sine(142.0, 56.0, dur, curve=0.35) * np.exp(-t / 0.055) * 0.56

    # Layer 2 — Brisk heroic wrist-flick air whoosh sweeping cleanly right -> left
    whoosh_env = safe_pow(np.sin(math.pi * np.clip(u / 0.72, 0.0, 1.0)), 1.45) * (u <= 0.72)
    whoosh = butter_sos(rng.standard_normal(n), "band", (320.0, 2900.0), order=3) * whoosh_env * 0.78
    flick_snap = butter_sos(rng.standard_normal(n), "band", (1600.0, 6800.0), order=3) * np.exp(-t / 0.008) * 0.72

    # Layer 3 — Crisp metallic coin-flick ping + rapid spinning copper Doppler zip out of frame
    ping = (
        np.sin(2.0 * math.pi * 4320.0 * t) * np.exp(-t / 0.032) * 0.44
        + np.sin(2.0 * math.pi * 6840.0 * t) * np.exp(-t / 0.020) * 0.30
    )
    spin_mod = 0.62 + 0.38 * np.sin(2.0 * math.pi * (28.0 - 8.0 * u) * t)
    zip_env = make_env(n, 0.006, 0.24) * np.exp(-t / 0.22)
    metal_zip = (
        swept_sine(4180.0, 2150.0, dur, curve=0.75) * 0.28
        + swept_sine(6240.0, 3280.0, dur, curve=0.75) * 0.16
        + butter_sos(rng.standard_normal(n), "band", (3600.0, 10800.0), order=2) * 0.26
    ) * spin_mod * zip_env

    mono = soft_sat((sub + whoosh + flick_snap + ping + metal_zip) * 1.15, drive=1.45) * make_env(n, 0.0006, 0.08)
    # Pan right-to-left matching `heroic_slug_throw_offset_at` (dx = -1.65 * dt toward viewer left)
    pan_curve = np.linspace(0.24, -0.82, n, dtype=np.float64)
    return pan_dynamic(mono, pan_curve)


def synth_relieved_cloth_settle(rng: np.random.Generator) -> np.ndarray:
    """Subtle organic vest/glove cloth shift as officer steadies and reaches for the slug."""
    dur = 0.65
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur
    env = safe_pow(np.sin(math.pi * np.clip(u, 0.0, 1.0)), 1.5)

    cloth = butter_sos(rng.standard_normal(n), "band", (550.0, 3200.0), order=2) * env * 0.16
    air = butter_sos(rng.standard_normal(n), "band", (900.0, 2600.0), order=2) * safe_pow(np.sin(math.pi * np.clip((u - 0.18) / 0.72, 0.0, 1.0)), 1.6) * 0.11
    return pan_stereo((cloth + air).astype(np.float32), pan=0.10)


def synth_transition_whoosh(rng: np.random.Generator, dur_s: float = 0.34, pan_from: float = -0.35, pan_to: float = 0.35) -> np.ndarray:
    """Light, silky camera-cut air whoosh (non-distracting modern science-video polish)."""
    n = max(4, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    env = safe_pow(np.sin(math.pi * u), 1.6)
    air = butter_sos(rng.standard_normal(n), "band", (220.0, 1650.0), order=2) * env * 0.30
    return pan_dynamic(air, np.linspace(pan_from, pan_to, n, dtype=np.float64))


# ==============================================================================
# MASTER SFX ASSEMBLY
# ==============================================================================

def build_sfx_stem(out_path: Path | None = None) -> Path:
    """Synthesize and write exact `DURATION_S` (36.000 s) 48 kHz stereo `sfx_stem.wav` synced ±1f to `EV`."""
    target = Path(out_path) if out_path is not None else SFX_STEM_PATH
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # 0. Continuous clean studio room tone bed
    bus += synth_studio_room_tone(rng)

    # 1. Beat 1 — Glock trigger click, 9mm gunshot crack + punch, slide rack, brass shell spin/clink
    add_event(bus, synth_glock_trigger_click(rng), ev_s("trigger_pull"), gain=0.62)
    add_event(bus, synth_gunshot_9mm(rng), ev_s("gunshot"), gain=0.95)
    add_event(bus, synth_slide_rack(rng, is_return=False), ev_s("slide_max_back"), gain=0.58)
    add_event(bus, synth_slide_rack(rng, is_return=True), ev_s("slide_return"), gain=0.44)

    shell_dur = max(0.6, ev_s("shell_eject_end") - ev_s("shell_eject_start"))
    add_event(bus, synth_brass_shell_eject(rng, shell_dur), ev_s("shell_eject_start"), gain=0.56)

    # 2. Beat 2 — Slow-mo bullet spin whoosh -> DIRECT vest chest hit thump + metallic spark snap
    b2_f0 = C.BEATS["beat2_bullet_hit"][0]
    b2_start = frame_s(b2_f0)
    b2_hit_s = ev_s("vest_chest_hit")
    b2_whoosh_dur = max(0.6, b2_hit_s - b2_start + 0.08)
    add_event(bus, synth_transition_whoosh(rng, 0.28, -0.35, 0.30), b2_start - 0.10, gain=0.30)
    add_event(bus, synth_slowmo_bullet_whoosh(rng, b2_whoosh_dur), b2_start, gain=0.66)
    add_event(bus, synth_vest_chest_hit_spark(rng), b2_hit_s, gain=0.96)

    # 3. Beat 3 — Smooth 6-layer separation slide + crisp 3D label tech-click pops + settle before impact
    b3_f0 = C.BEATS["beat3_layers_labels"][0]
    add_event(bus, synth_transition_whoosh(rng, 0.30, 0.30, -0.30), frame_s(b3_f0) - 0.08, gain=0.28)
    split_dur = max(0.4, ev_s("layers_split_full") - ev_s("layers_split_start"))
    add_event(bus, synth_layers_separation(rng, split_dur), ev_s("layers_split_start"), gain=0.72)

    n_labels = max(1, len(getattr(C, "LAYER_LABEL_SPECS", (1, 2, 3, 4))))
    add_event(bus, synth_label_tech_pops(rng, n_labels=n_labels), ev_s("labels_appear"), gain=0.46)

    settle_start = frame_s(610)
    settle_dur = max(0.25, ev_s("layers_settle_impact") - settle_start + 0.08)
    add_event(bus, synth_layers_settle(rng, settle_dur), settle_start, gain=0.48)

    # 4. Beat 4 — 3 distinct progressive fabric/Kevlar tear rips (hit_l1, hit_l2, hit_l3)
    d_l1 = max(0.45, ev_s("exit_l1") - ev_s("hit_l1") + 0.12)
    d_l2 = max(0.55, ev_s("exit_l2") - ev_s("hit_l2") + 0.14)
    d_l3 = max(0.65, ev_s("exit_l3") - ev_s("hit_l3") + 0.16)
    add_event(bus, synth_layer_tear(rng, 1, d_l1, pan=-0.22), ev_s("hit_l1"), gain=0.76)
    add_event(bus, synth_layer_tear(rng, 2, d_l2, pan=-0.06), ev_s("hit_l2"), gain=0.84)
    add_event(bus, synth_layer_tear(rng, 3, d_l3, pan=0.08), ev_s("hit_l3"), gain=0.92)

    # 5. Beat 4C — Heavy metallic copper squash impact (hit_l4_mushroom_start..mushroom_peak)
    mush_dur = max(0.85, ev_s("mushroom_peak") - ev_s("hit_l4_mushroom_start") + 0.20)
    add_event(bus, synth_copper_squash_impact(rng, mush_dur), ev_s("hit_l4_mushroom_start"), gain=1.00)

    # 6. Beat 5 — Taut Kevlar rope-net stretch groan (hit_l5_net_start..net_stretch_peak)
    net_dur = max(1.0, ev_s("net_stretch_peak") - ev_s("hit_l5_net_start") + 0.30)
    add_event(bus, synth_kevlar_net_stretch(rng, net_dur), ev_s("hit_l5_net_start"), gain=0.82)

    # 7. Beat 5B — Deep cushioned foam thump + final dead stop (foam_cushion_peak, bullet_dead_stop)
    add_event(bus, synth_foam_cushion_thump(rng), ev_s("foam_cushion_peak"), gain=0.90)
    add_event(bus, synth_bullet_dead_stop(rng), ev_s("bullet_dead_stop"), gain=0.72)

    # 8. Beat 6 — Vest blunt chest thud, reach cloth rustle, metallic slug pluck & heroic flick zip
    b6_f0 = C.BEATS["beat6_hero_throw"][0]
    add_event(bus, synth_transition_whoosh(rng, 0.26, -0.25, 0.25), frame_s(b6_f0) - 0.10, gain=0.28)
    add_event(bus, synth_vest_blunt_thud(rng), ev_s("defender_punch"), gain=0.96)
    if "slug_reach_start" in EV:
        add_event(bus, synth_relieved_cloth_settle(rng), ev_s("slug_reach_start"), gain=0.38)
    add_event(bus, synth_slug_pluck(rng), ev_s("slug_pluck"), gain=0.78)
    add_event(bus, synth_slug_flick_zip(rng), ev_s("slug_flick"), gain=0.86)

    # Safety 26 Hz high-pass rumble guard + clean peak ceiling (0.86) + 12ms micro-edges
    bus = butter_sos(bus, "high", 26.0, order=2)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.86:
        bus *= 0.86 / peak
    edge = int(round(0.012 * SR))
    bus[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    bus[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]

    write_wav_pcm16(target, bus, sr=SR)
    print(
        f"[SFX] Wrote {target} ({TOTAL_SAMPLES} samples, {DURATION_S:.2f}s @ {SR}Hz, "
        f"peak={float(np.max(np.abs(bus))):.3f})"
    )
    return target


build_sfx = build_sfx_stem


def main() -> int:
    build_sfx_stem()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
