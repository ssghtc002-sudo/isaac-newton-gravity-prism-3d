"""
gen_sfx.py — V14 Top-Quality Stereo 3-Layer Hollywood Foley SFX Engine for Episode #17
("What Happens If You Pull an Airplane Exit Door Mid-Flight?", 30.0 s @ 60 fps = 1800 frames).

Strictly obeys AGENTS.md V14 Section 6:
  - Every major physical event stacks 3 distinct frequency bands:
      (1) Sub-bass punch (`40–80 Hz`)
      (2) Mid physical body / crunch / metallic groan (`200 Hz–2 kHz`)
      (3) High metallic / wind / glass / spark transient (`4–12 kHz`)
  - Continuous Pressurized Cabin Ambience / Room Tone Bed (`0.0–30.0s`) with real
    Boeing/Airbus turbine harmonics (`78 Hz + 156 Hz`) and filtered pink pack-air hiss
    that pitches smoothly downward during Beat 4 descent (`15.0–20.0s`) so pauses
    never sound dead.
  - Frame-accurate (±1f / 16 ms) Foley events synced to `airplane_contract.EV`:
      * Beat 1 (`0.0–5.0s`): Seatbelt chime (`0.08s`), `lightning_1` (`0.30s`),
        `handle_grab` (`0.47s`), `handle_yank_1` (`1.10s`), `lightning_2` (`2.40s`),
        `handle_yank_2` (`3.53s`)
      * Beat 2 (`5.0–10.0s`): `xray_sweep_start` (`5.13s`) + 12 cascading titanium stop pings
      * Beat 3 (`10.0–15.0s`): `pressure_surge` (`10.20s`), `truck_lock_1..3`
        (`11.13s, 11.77s, 12.40s`) — 3 MASSIVE heavy stainless-steel Cybertruck slam-locks
        (42 Hz sub impact + cold-rolled armor clang + futuristic EV motor hum whine)
      * Beat 4 (`15.0–20.0s`): `rehook_whoosh` (`15.10s`), `truck_shatter` (`16.53s`) heavy
        metallic + crystalline shatter burst, `outflow_hiss` (`18.50s`)
      * Beat 5 CLIMAX PANIC ERUPTION (`20.0–25.5s`) inside BGM silence drop (`21.25–21.62s`):
        `handle_unlock_snap` (`21.40s`) razor-sharp 180° ratchet + deadbolt CLACK,
        `door_pop_open` (`21.60s`) MASSIVE 3-layer pneumatic unseal BOOM erupting into
        intense stereo swirling wind-shear roars, dramatic overhead-bin metallic rattling,
        violently whipping oxygen-mask/curtain snaps, and urgent triple-chime cabin
        depressurization alarm peaking right at `panic_closeup` (`22.93s`)!
      * Beat 6 (`25.5–30.0s`): `slide_deploy_pop` (`25.75s`) pneumatic slide canister hiss,
        wind settling into runway approach ambience, and `loop_whip_start` (`29.42s`)
        seamless loop whip-whoosh!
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

import airplane_contract as C  # noqa: E402

OUTPUT_DIR = AUDIO_DIR / "output"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))

RNG = np.random.default_rng(17072026)


# ── Core DSP & Spatial Utilities ─────────────────────────────────────────────

def _f2s(frame: float) -> float:
    """Convert contract frame index to exact timeline second (`frame / FPS`)."""
    return float(frame) / float(C.FPS)


def _butter(
    x: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 3,
) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.995)) for c in cutoff]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.995))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, x.astype(np.float64), axis=0).astype(np.float32)


def _pink_noise(n: int, channels: int = 2) -> np.ndarray:
    """Generate smooth 1/f pink noise via spectral shaping (exact length `n`)."""
    white = RNG.standard_normal((n, channels)).astype(np.float64)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = np.ones_like(freqs)
    nz = freqs > 0.0
    scale[nz] = 1.0 / np.sqrt(freqs[nz])
    scale[0] = 0.0
    spec = np.fft.rfft(white, axis=0) * scale[:, None]
    pink = np.fft.irfft(spec, n=n, axis=0)
    rms = np.sqrt(np.mean(pink ** 2, axis=0) + 1e-12)
    return (pink / rms).astype(np.float32)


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


def _smoothstep_arr(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    u = np.clip((x - e0) / max(1e-6, e1 - e0), 0.0, 1.0)
    return (u * u * (3.0 - 2.0 * u)).astype(np.float32)


def _soft_sat(x: np.ndarray, drive: float = 1.15) -> np.ndarray:
    return (np.tanh(x * drive) / math.tanh(drive)).astype(np.float32)


# ── 1. Continuous Pressurized Cabin Ambience / Room Tone Bed ─────────────────

def synth_cabin_ambience_bed() -> np.ndarray:
    """
    Continuous 30.0s pressurized Boeing/Airbus turbine cabin bed:
      - `78 Hz + 156 Hz` (+ subtle `234 Hz`) stereo turbine harmonics that glide
        smoothly downward (`78 -> 64 Hz`) during Beat 4 descent (`15.0–20.0s`).
      - Filtered pink air-conditioning pack hiss + soft low airframe rumble.
      - Subtle breather dip right inside the Beat 5 BGM silence window (`21.25–21.58s`)
        so the mechanical unlock snap & pneumatic BOOM hit with 10x visceral contrast!
      - Smooth transition into low-altitude runway approach ambience in Beat 6.
    """
    t = np.arange(TOTAL_SAMPLES, dtype=np.float64) / float(SR)
    t32 = t.astype(np.float32)

    # Smooth descent pitch curve aligned with Beat 4 (15.0–20.0s)
    desc_u = _smoothstep_arr(15.0, 20.0, t32).astype(np.float64)
    # Slight throttle flare near runway approach in late Beat 6 (27.5–30.0s)
    f0_base = 78.0 - 14.0 * desc_u + 2.5 * _smoothstep_arr(27.5, 29.8, t32).astype(np.float64)
    # Gentle aerodynamic micro-flutter (±0.25 Hz) for realism
    f0_L = f0_base + 0.18 * np.sin(2.0 * math.pi * 0.23 * t)
    f0_R = f0_base + 0.24 * np.cos(2.0 * math.pi * 0.19 * t + 0.7)

    ph1_L = np.cumsum(2.0 * math.pi * f0_L / SR)
    ph1_R = np.cumsum(2.0 * math.pi * f0_R / SR)
    ph2_L = np.cumsum(2.0 * math.pi * (2.0 * f0_L + 0.35) / SR)
    ph2_R = np.cumsum(2.0 * math.pi * (2.0 * f0_R - 0.30) / SR)
    ph3_L = np.cumsum(2.0 * math.pi * (3.0 * f0_L) / SR)
    ph3_R = np.cumsum(2.0 * math.pi * (3.0 * f0_R) / SR)

    # Turbine harmonics: warm, unobtrusive pressurized fuselage resonance
    turb_L = 0.036 * np.sin(ph1_L) + 0.017 * np.sin(ph2_L) + 0.005 * np.sin(ph3_L)
    turb_R = 0.036 * np.sin(ph1_R) + 0.017 * np.sin(ph2_R) + 0.005 * np.sin(ph3_R)
    turbine = np.stack([turb_L, turb_R], axis=-1).astype(np.float32)

    # Pink noise air-conditioning pack hiss + fuselage airflow
    pink = _pink_noise(TOTAL_SAMPLES, channels=2)
    fuselage_rumble = _butter(pink, "band", (42.0, 145.0), order=2) * 0.032
    pack_mid = _butter(pink, "band", (260.0, 1450.0), order=2) * 0.022
    pack_air = _butter(pink, "band", (1600.0, 5200.0), order=2) * 0.011

    # During X-ray cutaway (Beat 2-3), gently cool/focus the cabin pack hiss so holographic cues shine
    xray_duck = 1.0 - 0.28 * _smoothstep_arr(5.0, 5.6, t32) * (1.0 - _smoothstep_arr(14.8, 15.4, t32))
    # During descent (Beat 4), cabin air pack lightens slightly as ΔP drops from 8.2 -> 0.1 PSI
    pack_pressure_mod = (1.0 - 0.32 * desc_u.astype(np.float32)) * xray_duck
    # Runway approach exterior air warmth after door pop settles (25.8–30.0s)
    approach_air = _butter(pink, "band", (110.0, 880.0), order=2) * 0.024 * _smoothstep_arr(25.6, 27.4, t32)[:, None]

    bed = (
        turbine * (0.95 - 0.18 * desc_u.astype(np.float32))[:, None]
        + fuselage_rumble * (1.0 - 0.20 * desc_u.astype(np.float32))[:, None]
        + (pack_mid + pack_air) * pack_pressure_mod[:, None]
        + approach_air
    )

    # Subtle dip inside the Beat 5 climax BGM silence drop (21.25–21.58s) for razor-sharp contrast
    sil_env = np.where((t32 >= 21.24) & (t32 <= 21.58), 0.22, 1.0).astype(np.float32)
    sil_env = np.clip(_butter(sil_env, "low", 22.0, order=2), 0.22, 1.0)
    return (bed * sil_env[:, None]).astype(np.float32)


# ── 2. Beat 1 Events: Seatbelt Chime, Storm Thunder, Handle Grab & Yanks ─────

def synth_seatbelt_chime() -> np.ndarray:
    """`0.08s`: Authentic commercial aircraft cabin seatbelt 'ding' chime."""
    dur = 0.72
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    # Classic clean Airbus/Boeing single high chime (~880 Hz A5 + bell overtones)
    f0 = 880.0
    bell = (
        0.58 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-5.4 * t)
        + 0.24 * np.sin(2.0 * math.pi * (f0 * 2.001) * t) * np.exp(-9.2 * t)
        + 0.11 * np.sin(2.0 * math.pi * (f0 * 3.004) * t) * np.exp(-15.5 * t)
        + 0.06 * np.sin(2.0 * math.pi * (f0 * 4.72) * t) * np.exp(-26.0 * t)
    )
    # Soft piezo striker transient (4-8 kHz)
    striker = _butter(RNG.standard_normal(n).astype(np.float32), "band", (3800.0, 8200.0), order=2) * np.exp(-95.0 * t) * 0.14
    mono = (bell + striker) * _env_ad(n, 0.0025, 1.1)
    return _pan_const_power(mono, +0.18)


def synth_storm_thunder(heavy: bool = True, pan: float = -0.45) -> np.ndarray:
    """
    `0.30s` / `2.40s`: 3-layer stereo storm lightning crack + muffled fuselage sub-bass rumble.
      1. Sub-bass (`38–78 Hz`): Pressurized fuselage booming thunder roll
      2. Mid body (`180–1100 Hz`): Crackling muffled sky thunderclap through aluminum hull
      3. High transient (`4.2–10.8 kHz`): Sharp double-pulse electrostatic lightning snap
    """
    dur = 1.65 if heavy else 1.35
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    nL = RNG.standard_normal(n).astype(np.float32)
    nR = RNG.standard_normal(n).astype(np.float32)
    st = np.stack([nL, nR], axis=-1)

    # Double-pulse lightning flash sync (0.0s & +0.18s)
    crack_env = np.exp(-34.0 * t) + 0.52 * np.exp(-44.0 * np.abs(t - 0.18))
    hi_crack = _butter(st, "band", (4200.0, 10800.0), order=3) * crack_env[:, None] * 0.58

    # Mid thunderclap filtered as heard inside pressurized cabin
    mid_env = (np.exp(-4.2 * t) * (1.0 - np.exp(-55.0 * t)) + 0.45 * np.exp(-6.5 * np.maximum(0.0, t - 0.18)))
    mid_body = _butter(st, "band", (185.0, 980.0), order=3) * mid_env[:, None] * 0.54

    # Sub-bass hull rumble (38-78 Hz) with rolling modulation
    roll_mod = 0.72 + 0.28 * np.sin(2.0 * math.pi * 5.2 * t + 0.4)
    sub_env = (1.0 - np.exp(-24.0 * t)) * np.exp(-2.1 * t) * roll_mod
    sub_noise = _butter(st, "band", (38.0, 78.0), order=3) * sub_env[:, None] * 0.88
    sub_tone = np.sin(2.0 * math.pi * (62.0 * np.exp(-2.8 * t) + 39.0) * t) * np.exp(-3.4 * t) * 0.34
    sub_layer = sub_noise + _pan_const_power(sub_tone, pan * 0.5)

    # Stereo balance favoring port-side storm porthole (-X)
    ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi / 4.0)
    wL = 0.55 + 0.45 * math.cos(ang) * math.sqrt(2.0)
    wR = 0.55 + 0.45 * math.sin(ang) * math.sqrt(2.0)
    out = (sub_layer + mid_body + hi_crack) * np.array([wL, wR], dtype=np.float32)[None, :]
    return (out * _env_ad(n, 0.004, 1.2)[:, None]).astype(np.float32)


def synth_handle_grab() -> np.ndarray:
    """`0.47s`: Crisp 3-layer metallic crimson exit handle latch grip click."""
    n = int(round(0.22 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    noise = RNG.standard_normal(n).astype(np.float32)

    # 1. Sub-bass palm contact thump (65 Hz)
    low = np.sin(2.0 * math.pi * (86.0 * np.exp(-22.0 * t) + 52.0) * t) * np.exp(-28.0 * t) * 0.34
    # 2. Mid hollow aluminum grip clack (350-1650 Hz) + double finger settle
    mid_env = np.exp(-42.0 * t) + 0.48 * np.exp(-58.0 * np.abs(t - 0.036))
    mid = _butter(noise, "band", (340.0, 1750.0), order=3) * mid_env * 0.62
    # 3. High metallic latch micro-click (4.5-10.2 kHz)
    hi_env = np.exp(-68.0 * t) + 0.55 * np.exp(-75.0 * np.abs(t - 0.036))
    hi = _butter(noise, "band", (4500.0, 10200.0), order=3) * hi_env * 0.72
    ping = np.sin(2.0 * math.pi * 4850.0 * t) * np.exp(-52.0 * t) * 0.16

    mono = (low + mid + hi + ping) * _env_ad(n, 0.0015, 1.2)
    return _pan_const_power(mono, -0.26)


def synth_handle_yank(intensity: float = 1.0, pan: float = -0.28) -> np.ndarray:
    """
    `1.10s` & `3.53s`: 3-layer heavy aluminum handle clank + taut steel stop strain groan + metallic rattle!
      1. Sub-bass (`46–78 Hz`): Door frame structural thud under full body-weight pull
      2. Mid body (`220–1950 Hz`): Aluminum handle clank + trembling steel stop strain groan
      3. High transient (`4.2–11.5 kHz`): Sharp latch-pin metallic chatter & rattle
    """
    dur = 0.78 if intensity > 1.05 else 0.64
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    noise = RNG.standard_normal(n).astype(np.float32)

    # 1. Sub-bass structural thud (frame resists full body yank)
    f_sub = 76.0 * np.exp(-14.0 * t) + 46.0
    sub = np.sin(np.cumsum(2.0 * math.pi * f_sub / SR)).astype(np.float32) * np.exp(-11.5 * t) * 0.68
    # Secondary tug rebound thump at +0.16s
    t_reb = np.maximum(0.0, t - 0.16)
    sub_reb = np.sin(2.0 * math.pi * 54.0 * t_reb) * np.exp(-18.0 * t_reb) * (t >= 0.16) * 0.38
    low = (sub + sub_reb) * intensity

    # 2. Mid aluminum clank + taut steel stop strain groan (FM-modulated metallic stress creak)
    clank_env = np.exp(-26.0 * t) + 0.58 * np.exp(-32.0 * np.abs(t - 0.155))
    clank_mid = _butter(noise, "band", (260.0, 1850.0), order=3) * clank_env * 0.66
    # Metallic modal resonances of solid billet aluminum lever
    al_ring = (
        0.24 * np.sin(2.0 * math.pi * 435.0 * t) * np.exp(-15.0 * t)
        + 0.18 * np.sin(2.0 * math.pi * 920.0 * t) * np.exp(-19.0 * t)
    )
    # Taut steel stop strain groan (vibrating under 20,000 lbs pressure!)
    groan_env = np.maximum(0.0, np.sin(math.pi * np.clip(t / (dur * 0.85), 0.0, 1.0))) ** 1.4
    trem = 1.0 + 0.35 * np.sin(2.0 * math.pi * (16.5 * intensity) * t)
    groan_freq = (290.0 + 48.0 * intensity) + 18.0 * np.sin(2.0 * math.pi * 11.0 * t)
    groan_ph = np.cumsum(2.0 * math.pi * groan_freq / SR)
    groan = (
        0.24 * np.sin(groan_ph + 1.8 * np.sin(2.3 * groan_ph))
        + 0.14 * np.sin(2.02 * groan_ph)
    ).astype(np.float32) * groan_env * trem
    groan = _butter(groan, "band", (220.0, 1900.0), order=2)
    mid = (clank_mid + al_ring + groan) * intensity

    # 3. High metallic latch rattle & sharp transient (4.2-11.5 kHz)
    rattle_hits = np.zeros(n, dtype=np.float32)
    for dt, amp in ((0.0, 1.0), (0.042, 0.52), (0.095, 0.44), (0.155, 0.72), (0.215, 0.36), (0.290, 0.25)):
        if dt < dur:
            rattle_hits += amp * np.exp(-72.0 * np.abs(t - dt))
    hi_rattle = _butter(noise, "band", (4200.0, 11400.0), order=3) * rattle_hits * 0.74
    hi_ping = (
        0.18 * np.sin(2.0 * math.pi * 4620.0 * t) * np.exp(-28.0 * t)
        + 0.13 * np.sin(2.0 * math.pi * 6840.0 * t) * np.exp(-36.0 * t)
    )
    hi = (hi_rattle + hi_ping) * intensity

    mono = _soft_sat((low + mid + hi) * _env_ad(n, 0.002, 1.15), drive=1.18)
    return _pan_const_power(mono, pan)


# ── 3. Beat 2 Events: Holographic X-Ray Scan Sweep + 12 Titanium Stop Pings ──

def synth_xray_sweep_and_stops() -> np.ndarray:
    """
    `5.13s`: Sleek 3-layer holographic X-ray fuselage sweep + cascading resonant
    titanium pings as all 12 perimeter wedge stops highlight!
    """
    dur = 2.15
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    noise = RNG.standard_normal(n).astype(np.float32)

    # 1. Sub-bass warm holographic energy swell (48-76 Hz)
    sub_env = np.maximum(0.0, np.sin(math.pi * np.clip(t / 1.35, 0.0, 1.0))) ** 1.4
    sub_freq = 50.0 + 24.0 * np.maximum(0.0, np.sin(math.pi * np.clip(t / 1.35, 0.0, 1.0)))
    sub = np.sin(np.cumsum(2.0 * math.pi * sub_freq / SR)).astype(np.float32) * sub_env * 0.44

    # 2. Mid sweeping holographic glass/CT-scan resonant filter wash (300 Hz -> 2.4 kHz)
    scan_u = np.clip(t / 1.10, 0.0, 1.0)
    scan_env = np.maximum(0.0, np.sin(math.pi * scan_u)) ** 1.3
    scan_f = 340.0 * (2200.0 / 340.0) ** scan_u
    scan_ph = np.cumsum(2.0 * math.pi * scan_f / SR)
    scan_tone = (
        0.24 * np.sin(scan_ph)
        + 0.12 * np.sin(1.5 * scan_ph)
        + 0.08 * np.sin(2.0 * scan_ph)
    ).astype(np.float32) * scan_env
    scan_air = _butter(noise, "band", (450.0, 2100.0), order=2) * scan_env * 0.28
    mid = _pan_sweep(scan_tone + scan_air, -0.72, +0.72)

    # 3. High crystalline holographic shimmer (4.2-10.5 kHz)
    hi_air = _butter(noise, "band", (4400.0, 10400.0), order=3) * scan_env * 0.26
    hi_shimmer = _pan_sweep(hi_air, -0.65, +0.65)

    out = _pan_const_power(sub, 0.0) + mid + hi_shimmer

    # Crisp resonant titanium stop pings (12 perimeter stops lighting up rapidly across 0.48s..1.42s)
    for i in range(12):
        dt = 0.46 + i * 0.072
        pan_i = -0.52 if (i % 2 == 0) else +0.52
        f_ti = 2750.0 * (1.035 ** i)
        pn = int(round(0.32 * SR))
        pt = np.arange(pn, dtype=np.float32) / float(SR)
        # Inharmonic titanium bar modes + sharp high click
        ping = (
            0.30 * np.sin(2.0 * math.pi * f_ti * pt) * np.exp(-16.0 * pt)
            + 0.16 * np.sin(2.0 * math.pi * (f_ti * 1.498) * pt) * np.exp(-22.0 * pt)
            + 0.10 * np.sin(2.0 * math.pi * (f_ti * 2.756) * pt) * np.exp(-30.0 * pt)
        )
        click = _butter(RNG.standard_normal(pn).astype(np.float32), "band", (5000.0, 11200.0), order=2) * np.exp(-85.0 * pt) * 0.18
        _add(out, _pan_const_power((ping + click) * _env_ad(pn, 0.001, 1.1), pan_i), dt, gain=0.48 + 0.03 * i)

    return out.astype(np.float32)


# ── 4. Beat 3 Events: 8.2 PSI Pressure Surge + 3 MASSIVE Cybertruck Slam-Locks ─

def synth_pressure_surge() -> np.ndarray:
    """`10.20s`: Rising 3-layer pressurized pneumatic surge (8.2 PSI air flooding against door)."""
    dur = 1.15
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / dur, 0.0, 1.0)
    env = (u ** 1.35) * ((1.0 - np.clip((u - 0.78) / 0.22, 0.0, 1.0)) ** 1.5)
    noise = RNG.standard_normal(n).astype(np.float32)

    # 1. Sub pressure swell (42 -> 76 Hz)
    f_sub = 42.0 + 34.0 * u
    sub = np.sin(np.cumsum(2.0 * math.pi * f_sub / SR)).astype(np.float32) * env * 0.56
    # 2. Mid pressurized airflow body (240-1850 Hz)
    mid = _butter(noise, "band", (240.0, 1850.0), order=3) * env * 0.52
    # 3. High pneumatic hiss shimmer (4.2-10.0 kHz)
    hi = _butter(noise, "band", (4200.0, 10000.0), order=3) * env * 0.36

    return _pan_const_power((sub + mid + hi) * _env_ad(n, 0.02, 1.0), -0.15)


def synth_cybertruck_slam_lock(idx: int, pan: float) -> np.ndarray:
    """
    `11.13s, 11.77s, 12.40s` (`truck_lock_1..3`): 3 MASSIVE heavy stainless-steel
    Cybertruck slam-locks (3 x 6,843 lbs = 20,529 lbs pinning the plug door!).
      1. Sub-bass (`42 Hz` impact): Massive pitch-dropping 42 Hz armored chassis slam + sub-air punch
      2. Mid body (`190 Hz–2.1 kHz`): Heavy cold-rolled 30X stainless-steel armor plate clang & hydraulic lock crunch
      3. High transient + EV whine (`2.0–11.8 kHz`): Razor stainless bolt snap + futuristic tri-motor electric hum whine
    """
    scale = 0.94 + 0.13 * idx  # Escalates strongly from Cybertruck #1 -> #3 (20,529 lbs locked!)
    dur = 0.74 if idx < 2 else 1.08
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    t64 = t.astype(np.float64)
    nL = RNG.standard_normal(n).astype(np.float32)
    nR = RNG.standard_normal(n).astype(np.float32)
    st_noise = np.stack([nL, nR], axis=-1)

    # 1. MASSIVE 42 Hz Sub-Bass Armored Impact (36-88 Hz)
    f_start = 86.0 + idx * 5.0
    f_floor = 42.0 - idx * 0.8
    f_sub = (f_start - f_floor) * np.exp(-22.0 * t64) + f_floor
    sub_drop = np.sin(np.cumsum(2.0 * math.pi * f_sub / SR)).astype(np.float32) * np.exp(-(7.6 - idx * 1.1) * t) * 0.96
    # Locked 42 Hz chest-thump fundamental + low airframe recoil
    sub_42 = np.sin(2.0 * math.pi * 42.0 * t) * np.exp(-(6.8 - idx * 0.9) * t) * 0.62
    sub_air = _butter(st_noise, "band", (36.0, 84.0), order=3) * np.exp(-10.5 * t)[:, None] * 0.54
    sub_layer = _pan_const_power(sub_drop + sub_42, pan * 0.35) + sub_air

    # 2. Heavy Cold-Rolled Stainless-Steel Armor Clang (190 Hz - 2.1 kHz)
    # Inharmonic heavy steel plate modal partials + brief impact FM metallic bite
    f_plate = 214.0 * (0.955 ** idx)
    ph_base = 2.0 * math.pi * f_plate * t64
    fm_bite = 1.65 * np.exp(-38.0 * t64) * np.sin(2.73 * ph_base)
    steel_clang = (
        0.34 * np.sin(ph_base + fm_bite) * np.exp(-11.5 * t64)
        + 0.28 * np.sin(1.592 * ph_base + 0.8 * fm_bite) * np.exp(-14.5 * t64)
        + 0.22 * np.sin(2.384 * ph_base) * np.exp(-18.5 * t64)
        + 0.16 * np.sin(3.418 * ph_base) * np.exp(-23.0 * t64)
        + 0.11 * np.sin(4.785 * ph_base) * np.exp(-29.0 * t64)
    ).astype(np.float32)

    # Heavy hydraulic steel-on-steel impact crunch + suspension settle hit (+0.052s)
    t_settle = np.maximum(0.0, t - 0.052)
    crunch_env = np.exp(-20.0 * t) + 0.44 * np.exp(-32.0 * t_settle) * (t >= 0.052)
    steel_crunch = _butter(nL, "band", (195.0, 1950.0), order=3) * crunch_env * 0.84

    # Monumental resonant stainless hull gong on 3rd Cybertruck (all 20,529 lbs pinned!)
    if idx == 2:
        hull_gong = (
            0.28 * np.sin(2.0 * math.pi * 136.0 * t) * np.exp(-3.6 * t)
            + 0.18 * np.sin(2.0 * math.pi * 278.0 * t) * np.exp(-5.4 * t)
            + 0.11 * np.sin(2.0 * math.pi * 424.0 * t) * np.exp(-7.2 * t)
        ).astype(np.float32)
        steel_clang = steel_clang + hull_gong

    mid_layer = _pan_const_power(steel_clang + steel_crunch, pan)

    # 3. High Stainless Latch Transient + Futuristic Electric-Motor Hum Whine (2.0 - 11.8 kHz)
    hi_snap = _butter(st_noise, "band", (4200.0, 11800.0), order=3) * np.exp(-44.0 * t)[:, None] * 0.78
    hi_edge = _pan_const_power(
        (
            0.22 * np.sin(2.0 * math.pi * (5180.0 * (1.04 ** idx)) * t) * np.exp(-26.0 * t)
            + 0.15 * np.sin(2.0 * math.pi * (7840.0 * (1.03 ** idx)) * t) * np.exp(-34.0 * t)
        ).astype(np.float32),
        pan,
    )

    # Futuristic tri-motor EV regenerative park-lock inverter whine (wide stereo shimmer!)
    # Sweeps briskly down from high-torque spin into a taut electric stator hold hum
    ev_env = (1.0 - np.exp(-42.0 * t)) * np.exp(-(3.4 if idx < 2 else 2.2) * t)
    ev_f_base = (2280.0 * (1.07 ** idx)) * (0.64 + 0.36 * np.exp(-10.5 * t64))
    torque_ripple = 1.0 + 0.16 * np.sin(2.0 * math.pi * 42.0 * t64)
    ph_ev_L = np.cumsum(2.0 * math.pi * (ev_f_base - 9.0) / SR)
    ph_ev_R = np.cumsum(2.0 * math.pi * (ev_f_base + 9.0) / SR)
    ev_L = (
        0.20 * np.sin(ph_ev_L)
        + 0.13 * np.sin(2.002 * ph_ev_L)
        + 0.07 * np.sin(3.14 * ph_ev_L)
        + 0.09 * np.sin(0.5 * ph_ev_L)
    ).astype(np.float32) * ev_env * torque_ripple.astype(np.float32)
    ev_R = (
        0.20 * np.sin(ph_ev_R)
        + 0.13 * np.sin(2.002 * ph_ev_R)
        + 0.07 * np.sin(3.14 * ph_ev_R)
        + 0.09 * np.sin(0.5 * ph_ev_R)
    ).astype(np.float32) * ev_env * torque_ripple.astype(np.float32)
    ev_stereo = _butter(np.stack([ev_L, ev_R], axis=-1), "band", (680.0, 9600.0), order=2) * 0.72
    # Subtle pan bias toward the truck's stereo slot while keeping EV whine wide
    ang = (float(np.clip(pan * 0.55, -1.0, 1.0)) + 1.0) * (math.pi / 4.0)
    ev_stereo *= np.array([math.cos(ang) * math.sqrt(2.0), math.sin(ang) * math.sqrt(2.0)], dtype=np.float32)[None, :]

    combined = (sub_layer + mid_layer + hi_snap + hi_edge + ev_stereo) * _env_ad(n, 0.0012, 1.08)[:, None] * scale
    return _soft_sat(combined, drive=1.24).astype(np.float32)


# ── 5. Beat 4 Events: Re-Hook Cloud Dive Whoosh, Cybertruck Shatter, Outflow Hiss ─

def synth_whoosh(
    dur_s: float = 0.36,
    pan0: float = -0.75,
    pan1: float = +0.75,
    pitch_start: float = 2200.0,
    pitch_end: float = 420.0,
    sub_weight: float = 0.50,
) -> np.ndarray:
    """3-band sculpted stereo whip-pan / cloud-dive air whoosh."""
    n = int(round(dur_s * SR))
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(math.pi * t)) ** 1.55
    noise = RNG.standard_normal(n).astype(np.float32)

    low = _butter(noise, "band", (46.0, 140.0), order=2) * sub_weight
    mid = _butter(noise, "band", (240.0, 1450.0), order=2) * 0.56
    hi = _butter(noise, "band", (3600.0, 9600.0), order=2) * 0.34

    # Sweeping Doppler air core
    freq = pitch_start * ((pitch_end / max(40.0, pitch_start)) ** t)
    tone = np.sin(np.cumsum(2.0 * math.pi * freq / SR)).astype(np.float32) * 0.14

    mono = (low + mid + hi + tone) * env
    return _pan_sweep(mono, pan0, pan1)


def synth_cybertruck_shatter() -> np.ndarray:
    """
    `16.53s` (`truck_shatter`, placed with `-0.14s` pre-suction offset so explosive
    shatter hits DEAD-ON `16.533s` / f=992!):
    Heavy stainless-steel metallic + crystalline shatter burst as all 3 Cybertrucks dissolve!
      1. Sub-bass (`38–80 Hz`): Pre-suck tension -> massive pressure-collapse sub drop
      2. Mid body (`200 Hz–2.1 kHz`): Heavy stainless-steel armor tear, cascading metallic
         plate clanks, and downward EV motor power-down whine
      3. High transient (`4.2–12.0 kHz`): Explosive crystalline glass/hologram shatter crack
         scattering 14 stereo shards across the entire soundstage!
    """
    pre_s = 0.14
    post_s = 1.32
    dur = pre_s + post_s
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    t_rel = t - pre_s
    tp = np.maximum(0.0, t_rel)
    m_post = (t_rel >= 0.0).astype(np.float32)
    nL = RNG.standard_normal(n).astype(np.float32)
    nR = RNG.standard_normal(n).astype(np.float32)
    st = np.stack([nL, nR], axis=-1)

    # Brief pre-shatter magnetic/pressure implosion suck-in (-0.14s -> 0.0s)
    pre_u = np.clip(t / pre_s, 0.0, 1.0)
    pre_env = (pre_u ** 2.4) * (t_rel < 0.0)
    sub_pre = np.sin(2.0 * math.pi * (44.0 + 36.0 * pre_u) * t) * pre_env * 0.42
    mid_pre = _butter(nL, "band", (320.0, 2200.0), order=3) * pre_env * 0.48

    # 1. Sub-bass heavy collapse thump right at t_rel = 0.0 (`16.53s`)
    f_drop = 80.0 * np.exp(-11.0 * tp.astype(np.float64)) + 39.0
    sub_drop = np.sin(np.cumsum(2.0 * math.pi * f_drop / SR)).astype(np.float32) * np.exp(-5.8 * tp) * m_post * 0.88
    sub_rumble = _butter(st, "band", (38.0, 82.0), order=3) * np.exp(-5.0 * tp)[:, None] * m_post[:, None] * 0.56
    low = _pan_const_power(sub_pre + sub_drop, 0.0) + sub_rumble

    # 2. Heavy Stainless-Steel Armor Fracture Burst + EV Power-Down Whine (200-2100 Hz)
    armor_tear = _butter(st, "band", (210.0, 2050.0), order=3) * np.exp(-10.5 * tp)[:, None] * m_post[:, None] * 0.92
    # Downward-pitching EV tri-motor power-down whine as the 3 Cybertrucks lose lock
    ev_down_f = 2450.0 * np.exp(-3.4 * tp.astype(np.float64)) + 340.0
    ev_down_ph = np.cumsum(2.0 * math.pi * ev_down_f / SR)
    ev_down = (
        0.19 * np.sin(ev_down_ph) + 0.11 * np.sin(1.995 * ev_down_ph)
    ).astype(np.float32) * np.exp(-3.8 * tp) * m_post
    mid = armor_tear + _pan_sweep(mid_pre + ev_down, -0.58, +0.58)

    # 3. Initial explosive crystalline + steel-sheet shatter crack at exact t_rel = 0.0 (`16.53s`)
    hi_burst = _butter(st, "band", (4200.0, 12000.0), order=3) * (
        np.exp(-26.0 * tp) * 1.05 + np.exp(-7.5 * tp) * 0.44
    )[:, None] * m_post[:, None]

    out = low + mid + hi_burst

    # Cascading heavy stainless-steel plate clanks panning wide across stereo field
    metal_offsets = (0.015, 0.075, 0.145, 0.230, 0.335, 0.455, 0.590, 0.740, 0.895)
    for j, dt in enumerate(metal_offsets):
        mn = int(round(0.38 * SR))
        mt = np.arange(mn, dtype=np.float32) / float(SR)
        m_noise = RNG.standard_normal(mn).astype(np.float32)
        f_m = 360.0 + (j * 185.0) % 1050.0
        clank = (
            0.28 * np.sin(2.0 * math.pi * f_m * mt) * np.exp(-13.0 * mt)
            + 0.21 * np.sin(2.0 * math.pi * (f_m * 1.63) * mt) * np.exp(-17.5 * mt)
            + 0.14 * np.sin(2.0 * math.pi * (f_m * 2.71) * mt) * np.exp(-24.0 * mt)
            + _butter(m_noise, "band", (420.0, 2600.0), order=3) * np.exp(-34.0 * mt) * 0.46
        )
        pan_j = float(np.clip(-0.76 + (j % 4) * 0.51 + (0.06 if j % 2 else -0.06), -0.84, 0.84))
        _add(out, _pan_const_power(clank * _env_ad(mn, 0.001, 1.15), pan_j), pre_s + dt, gain=0.60 * (0.91 ** j))

    # Dense high cascading crystalline + thin-steel shatter shards (4.4-12.0 kHz)
    shard_offsets = (0.000, 0.035, 0.080, 0.130, 0.185, 0.245, 0.315, 0.390, 0.475, 0.565, 0.665, 0.775, 0.890, 1.010)
    for k, dt in enumerate(shard_offsets):
        sn = int(round(0.34 * SR))
        st_arr = np.arange(sn, dtype=np.float32) / float(SR)
        s_noise = RNG.standard_normal(sn).astype(np.float32)
        f_glass = 4550.0 + (k * 590.0) % 5400.0
        tinkle = (
            0.24 * np.sin(2.0 * math.pi * f_glass * st_arr) * np.exp(-17.0 * st_arr)
            + 0.17 * np.sin(2.0 * math.pi * (f_glass * 1.39) * st_arr) * np.exp(-23.0 * st_arr)
            + 0.10 * np.sin(2.0 * math.pi * (f_glass * 2.11) * st_arr) * np.exp(-32.0 * st_arr)
            + _butter(s_noise, "band", (4800.0, 12000.0), order=3) * np.exp(-40.0 * st_arr) * 0.58
        )
        pan_k = float(np.clip(-0.84 + (k % 5) * 0.42 + (0.07 if k % 2 else -0.07), -0.88, 0.88))
        _add(out, _pan_const_power(tinkle * _env_ad(sn, 0.0008, 1.15), pan_k), pre_s + dt, gain=0.66 * (0.93 ** k))

    return _soft_sat(out, drive=1.18).astype(np.float32)


def synth_outflow_valve_hiss() -> np.ndarray:
    """
    `18.50s`: Realistic aircraft cabin outflow valve hiss equalizing ΔP down to `0.1 PSI`.
      1. Sub-bass valve actuator thump (`58 Hz`)
      2. Mid duct airflow resonance (`320–1600 Hz`)
      3. High pressurized air hiss (`3.5–10.5 kHz`) smoothly tapering as cabin equalizes
    """
    dur = 2.05
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    nL = RNG.standard_normal(n).astype(np.float32)
    nR = RNG.standard_normal(n).astype(np.float32)
    st = np.stack([nL, nR], axis=-1)

    # Initial metallic outflow valve servo click + actuator thump
    valve_sub = np.sin(2.0 * math.pi * 64.0 * t) * np.exp(-28.0 * t) * 0.28
    valve_click = _butter(nL, "band", (2200.0, 6800.0), order=3) * np.exp(-65.0 * t) * 0.34

    # Smooth pressure equalization curve (strong hiss -> gentle trickle as ΔP approaches 0.1 PSI)
    hiss_env = np.maximum(0.0, (1.0 - np.exp(-16.0 * t)) * np.exp(-1.35 * t) * (1.0 - _smoothstep_arr(1.65, 2.05, t)))
    mid_duct = _butter(st, "band", (340.0, 1650.0), order=3) * hiss_env[:, None] * 0.26
    hi_hiss = _butter(st, "band", (3200.0, 9600.0), order=3) * (hiss_env ** 1.15)[:, None] * 0.42
    # High-pitched valve whistle fading downward slightly
    whistle_f = 3900.0 - 950.0 * (t / dur)
    whistle = np.sin(np.cumsum(2.0 * math.pi * whistle_f / SR)).astype(np.float32) * (hiss_env ** 1.4) * 0.045

    out = mid_duct + hi_hiss + _pan_const_power(valve_sub + valve_click + whistle, -0.35)
    return out.astype(np.float32)


# ── 6. Beat 5 CLIMAX: Handle Unlock Snap, Massive Door Unseal BOOM, 170-mph Hurricane! ─

def synth_handle_unlock_snap() -> np.ndarray:
    """
    `21.40s` (dead-center inside the 21.25–21.62s BGM silence drop!):
    Razor-sharp 3-layer mechanical 180° handle ratchet + heavy forged bolt unlatch CLACK!
    Starts with rapid ratchet teeth (`-0.09s..0.0s`) snapping into the deadbolt release at `0.0s` (`21.40s`).
    """
    pre_s = 0.095
    post_s = 0.34
    dur = pre_s + post_s
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    t_rel = t - pre_s
    noise = RNG.standard_normal(n).astype(np.float32)

    out = np.zeros((n, 2), dtype=np.float32)

    # Rapid crisp 180° ratchet teeth clicks leading right into the unlatch clack
    for k, dt in enumerate((0.000, 0.022, 0.044, 0.064, 0.080)):
        cn = int(round(0.032 * SR))
        ct = np.arange(cn, dtype=np.float32) / float(SR)
        c_noise = RNG.standard_normal(cn).astype(np.float32)
        c_mid = _butter(c_noise, "band", (650.0, 2200.0), order=3) * np.exp(-115.0 * ct) * 0.48
        c_hi = _butter(c_noise, "band", (4800.0, 11800.0), order=3) * np.exp(-130.0 * ct) * 0.72
        c_ring = np.sin(2.0 * math.pi * (3400.0 + k * 280.0) * ct) * np.exp(-90.0 * ct) * 0.22
        _add(out, _pan_const_power((c_mid + c_hi + c_ring) * (0.72 + 0.07 * k), -0.22), dt, gain=0.88)

    # Heavy deadbolt unlatch CLACK at t_rel = 0.0 (`21.40s`)
    m = t_rel >= 0.0
    tp = np.maximum(0.0, t_rel)
    # 1. Sub-bass forged lever thunk (55-82 Hz)
    sub = np.sin(np.cumsum(2.0 * math.pi * (84.0 * np.exp(-26.0 * tp) + 52.0) / SR)).astype(np.float32) * np.exp(-22.0 * tp) * m * 0.76
    # 2. Mid heavy steel bolt release CLACK (320-1950 Hz) + twin latch resonance
    mid_crack = _butter(noise, "band", (320.0, 1950.0), order=3) * np.exp(-42.0 * tp) * m * 0.92
    bolt_modes = (
        0.34 * np.sin(2.0 * math.pi * 680.0 * tp) * np.exp(-28.0 * tp)
        + 0.26 * np.sin(2.0 * math.pi * 1420.0 * tp) * np.exp(-36.0 * tp)
    ) * m
    # 3. High razor-sharp titanium shear / spring release ping (4.5-12.0 kHz)
    hi_snap = _butter(noise, "band", (4500.0, 12000.0), order=3) * np.exp(-56.0 * tp) * m * 0.98
    hi_ring = (
        0.26 * np.sin(2.0 * math.pi * 5450.0 * tp) * np.exp(-32.0 * tp)
        + 0.18 * np.sin(2.0 * math.pi * 8120.0 * tp) * np.exp(-44.0 * tp)
    ) * m

    clack = _soft_sat(sub + mid_crack + bolt_modes + hi_snap + hi_ring, drive=1.28)
    out += _pan_const_power(clack, -0.20)
    return out.astype(np.float32)


def synth_door_pop_open_boom() -> np.ndarray:
    """
    `21.60s`: MASSIVE CLIMAX 3-layer pneumatic unseal BOOM!
      1. Sub-bass shockwave (`45 Hz` fundamental sweeping `74 -> 38 Hz`): Huge chest-thump unseal
      2. Mid hollow fuselage thump (`180–1650 Hz`) + rubber gasket tear + outward hinge swing slam (+0.48s)
      3. High explosive pressurized air-burst transient (`4.0–12.0 kHz`)
    """
    dur = 1.65
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    nL = RNG.standard_normal(n).astype(np.float32)
    nR = RNG.standard_normal(n).astype(np.float32)
    st = np.stack([nL, nR], axis=-1)

    # 1. MASSIVE 45 Hz sub-bass pneumatic shockwave
    f_sub = 74.0 * np.exp(-16.0 * t) + 41.0
    sub_core = np.sin(np.cumsum(2.0 * math.pi * f_sub / SR)).astype(np.float32) * np.exp(-4.8 * t) * 1.18
    sub_punch = np.sin(2.0 * math.pi * 45.0 * t) * np.exp(-7.5 * t) * 0.72
    sub_rumble = _butter(st, "band", (38.0, 82.0), order=3) * np.exp(-3.4 * t)[:, None] * 0.78
    sub_layer = _pan_const_power(sub_core + sub_punch, 0.0) + sub_rumble

    # 2. Mid hollow fuselage cavity thump + rubber seal tear (180-1750 Hz)
    mid_boom = _butter(st, "band", (175.0, 1150.0), order=3) * np.exp(-7.2 * t)[:, None] * 0.96
    fuselage_cavity = (
        0.38 * np.sin(2.0 * math.pi * 168.0 * t) * np.exp(-9.5 * t)
        + 0.24 * np.sin(2.0 * math.pi * 315.0 * t) * np.exp(-14.0 * t)
    )
    # Rubber gasket rip transient (0.0..0.14s)
    gasket_rip = _butter(nL, "band", (650.0, 2100.0), order=3) * np.exp(-19.0 * t) * 0.68
    mid_layer = mid_boom + _pan_const_power(fuselage_cavity + gasket_rip, -0.25)

    # 3. High explosive air-burst & pressurized seal crack transient (4.0-12.0 kHz)
    hi_burst = _butter(st, "band", (4000.0, 12000.0), order=3) * (
        np.exp(-24.0 * t) * 1.05 + np.exp(-5.5 * t) * 0.42
    )[:, None]
    hi_metal = _pan_const_power(
        np.sin(2.0 * math.pi * 4920.0 * t) * np.exp(-26.0 * t) * 0.24
        + np.sin(2.0 * math.pi * 7350.0 * t) * np.exp(-34.0 * t) * 0.16,
        -0.30,
    )
    hi_layer = hi_burst + hi_metal

    out = _soft_sat((sub_layer + mid_layer + hi_layer) * _env_ad(n, 0.0015, 1.05)[:, None], drive=1.25)

    # Secondary outward hinge gust-lock slam at +0.52s as door swings wide open to 84°!
    hn = int(round(0.45 * SR))
    ht = np.arange(hn, dtype=np.float32) / float(SR)
    h_noise = RNG.standard_normal(hn).astype(np.float32)
    h_sub = np.sin(2.0 * math.pi * (68.0 * np.exp(-18.0 * ht) + 46.0) * ht) * np.exp(-12.0 * ht) * 0.56
    h_mid = _butter(h_noise, "band", (260.0, 1800.0), order=3) * np.exp(-24.0 * ht) * 0.64
    h_hi = _butter(h_noise, "band", (4200.0, 10800.0), order=3) * np.exp(-42.0 * ht) * 0.58
    _add(out, _pan_const_power((h_sub + h_mid + h_hi) * _env_ad(hn, 0.002, 1.1), -0.62), 0.52, gain=0.72)

    return out.astype(np.float32)


def synth_hurricane_windstorm() -> np.ndarray:
    """
    `21.60–28.60s`: BEAT 5 CLIMAX PANIC ERUPTION (`21.60–25.50s` peak -> `28.60s` settle)!
    Anchored to `door_pop_open` (`21.60s`) and peaking dead-on `panic_closeup` (`22.93s`, `rel = 1.333s`):
      1. Intense stereo swirling wind-shear roars (42–98 Hz fuselage buffeting + quadrature
         L/R vortex turbulence + sweeping Doppler wind-shear roars peaking at `22.93s`)
      2. Dramatic overhead-bin metallic rattling (stereo L/R rattling aluminum overhead
         compartments + violent latch-pop clatters)
      3. Violently whipping oxygen-mask / curtain snaps (PSU oxygen-mask panel drop-pops +
         razor whip-cracks & rubber hose / divider curtain lashes + fluttering safety cards)
      4. Urgent triple-chime cabin depressurization alarm (`HI-LO-HI` 3-strike aviation
         warning bursts peaking right on `panic_closeup = 22.93s`!)
    """
    dur = 7.00  # 21.60s -> 28.60s
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    t64 = t.astype(np.float64)
    panic_rel = _f2s(C.EV["panic_closeup"]) - _f2s(C.EV["door_pop_open"])  # exact 1.3333 s

    # Master intensity envelope: explosive ramp -> roaring panic peak at 22.93s -> runway settle
    attack = _smoothstep_arr(0.00, 0.42, t)
    panic_swell = 1.0 + 0.34 * np.exp(-0.5 * ((t - panic_rel) / 0.85) ** 2).astype(np.float32)
    sustain_to_settle = 1.0 - 0.88 * _smoothstep_arr(4.15, 6.85, t)
    tail_fade = 1.0 - _smoothstep_arr(6.40, 7.00, t)
    master_env = attack * panic_swell * sustain_to_settle * tail_fade

    pink = _pink_noise(n, channels=2)
    white = RNG.standard_normal((n, 2)).astype(np.float32)

    # 1. Sub-bass 170-mph airframe buffeting (40-98 Hz) with violent panic shear LFO
    buffet_lfo = 0.64 + 0.36 * np.sin(2.0 * math.pi * 2.55 * t) + 0.20 * np.sin(2.0 * math.pi * 5.6 * t + 0.8)
    sub_wind = _butter(pink, "band", (40.0, 98.0), order=3) * buffet_lfo[:, None] * 0.48

    # 2. Intense Stereo Swirling Wind-Shear Vortex (counter-rotating quadrature L/R turbulence!)
    gust_L1 = 0.50 + 0.50 * np.sin(2.0 * math.pi * 0.92 * t + 0.2)
    gust_R1 = 0.50 + 0.50 * np.sin(2.0 * math.pi * 0.92 * t + 0.2 + 0.55 * math.pi)
    gust_L2 = 0.48 + 0.52 * np.sin(2.0 * math.pi * 1.68 * t + 1.0)
    gust_R2 = 0.48 + 0.52 * np.sin(2.0 * math.pi * 1.44 * t + 3.2)

    mid_lo = _butter(pink, "band", (170.0, 780.0), order=3) * np.stack([gust_L1, gust_R1], axis=-1) * 0.52
    mid_hi = _butter(white, "band", (780.0, 2850.0), order=3) * np.stack([gust_L2, gust_R2], axis=-1) * 0.28

    # 3. High screaming doorway slipstream wind howl (3.6-11.2 kHz)
    hi_gust = 0.52 + 0.48 * np.sin(2.0 * math.pi * 2.05 * t + 0.6)
    hi_wind = _butter(white, "band", (3600.0, 11200.0), order=3) * hi_gust[:, None] * 0.21
    # Pitch-whipping turbulent doorway vortex howl
    whistle_f = 780.0 + 260.0 * np.sin(2.0 * math.pi * 1.05 * t64) + 95.0 * np.sin(2.0 * math.pi * 2.35 * t64)
    whistle_ph = np.cumsum(2.0 * math.pi * whistle_f / SR)
    whistle = np.sin(whistle_ph).astype(np.float32) * (0.048 * gust_L2)

    out = (sub_wind + mid_lo + mid_hi + hi_wind + _pan_sweep(whistle, -0.68, +0.52)) * master_env[:, None]

    # 3B. Sweeping Stereo Wind-Shear Roars (3 fierce Doppler vortex surges, #2 peaking dead-on panic_closeup!)
    shear_specs = (
        (0.32, 1.05, -0.88, +0.86, 1850.0, 460.0, 0.68),
        (panic_rel - 0.59, 1.18, +0.92, -0.90, 2450.0, 380.0, 0.98),  # Exact sine peak dead-on 22.933s!
        (2.42, 1.10, -0.86, +0.88, 2100.0, 440.0, 0.74),
    )
    for t0_s, s_dur, p0, p1, f_hi, f_lo, s_gain in shear_specs:
        sn = int(round(s_dur * SR))
        st_u = np.linspace(0.0, 1.0, sn, dtype=np.float32)
        s_env = (np.maximum(0.0, np.sin(math.pi * st_u)) ** 1.45).astype(np.float32)
        s_noise = RNG.standard_normal(sn).astype(np.float32)
        s_sub = _butter(s_noise, "band", (44.0, 130.0), order=2) * 0.48
        s_mid = _butter(s_noise, "band", (220.0, 1650.0), order=3) * 0.56
        s_hi = _butter(s_noise, "band", (2800.0, 9200.0), order=3) * 0.36
        s_freq = f_hi * ((f_lo / max(80.0, f_hi)) ** st_u.astype(np.float64))
        s_howl = np.sin(np.cumsum(2.0 * math.pi * s_freq / SR)).astype(np.float32) * 0.14
        _add(out, _pan_sweep((s_sub + s_mid + s_hi + s_howl) * s_env, p0, p1), t0_s, gain=s_gain)

    # 4. Dramatic Overhead-Bin Metallic Rattling (21.85s..25.40s -> rel 0.25s..3.80s, fiercest at panic_closeup!)
    bin_t = 0.24
    bin_idx = 0
    while bin_t < 3.75:
        panic_boost = 1.0 + 0.55 * math.exp(-0.5 * ((bin_t - panic_rel) / 0.75) ** 2)
        bn = int(round(0.095 * SR))
        bt = np.arange(bn, dtype=np.float32) / float(SR)
        b_noise = RNG.standard_normal(bn).astype(np.float32)
        # Hollow aluminum overhead bin resonance + rattling steel latch bar
        f_bin = 390.0 + float(RNG.uniform(0.0, 340.0))
        bin_mid = (
            0.24 * np.sin(2.0 * math.pi * f_bin * bt) * np.exp(-38.0 * bt)
            + 0.17 * np.sin(2.0 * math.pi * (f_bin * 2.18) * bt) * np.exp(-52.0 * bt)
            + _butter(b_noise, "band", (340.0, 1850.0), order=3) * np.exp(-46.0 * bt) * 0.52
        )
        # Double micro-chatter inside latch mechanism (+0.024s bounce)
        t_b2 = np.maximum(0.0, bt - 0.024)
        chatter_env = np.exp(-68.0 * bt) + 0.62 * np.exp(-82.0 * t_b2) * (bt >= 0.024)
        bin_hi = _butter(b_noise, "band", (3200.0, 10600.0), order=3) * chatter_env * 0.64
        pan_bin = float(RNG.uniform(-0.78, -0.28) if (bin_idx % 2 == 0) else RNG.uniform(0.28, 0.78))
        fade_end = 1.0 - max(0.0, (bin_t - 2.95) / 0.85)
        _add(out, _pan_const_power((bin_mid + bin_hi) * _env_ad(bn, 0.001, 1.15), pan_bin), bin_t, gain=0.34 * panic_boost * fade_end)
        # Denser rattling right around panic_closeup (22.93s)
        step = float(RNG.uniform(0.052, 0.088)) if abs(bin_t - panic_rel) < 0.95 else float(RNG.uniform(0.095, 0.145))
        bin_t += step
        bin_idx += 1

    # 3 Heavy Overhead-Bin Latch-Pop Slams (#2 crashing dead-on panic_closeup = 22.933s!)
    for pop_dt, pop_pan, pop_gain in (
        (0.68, -0.62, 0.64),
        (panic_rel + 0.003, +0.66, 0.92),
        (2.14, -0.58, 0.68),
    ):
        pn = int(round(0.26 * SR))
        pt = np.arange(pn, dtype=np.float32) / float(SR)
        p_noise = RNG.standard_normal(pn).astype(np.float32)
        p_sub = np.sin(2.0 * math.pi * (88.0 * np.exp(-24.0 * pt) + 52.0) * pt) * np.exp(-20.0 * pt) * 0.44
        p_mid = _butter(p_noise, "band", (260.0, 1950.0), order=3) * np.exp(-28.0 * pt) * 0.78
        p_ring = (
            0.26 * np.sin(2.0 * math.pi * 610.0 * pt) * np.exp(-24.0 * pt)
            + 0.19 * np.sin(2.0 * math.pi * 1380.0 * pt) * np.exp(-32.0 * pt)
        )
        p_hi = _butter(p_noise, "band", (4200.0, 11400.0), order=3) * np.exp(-52.0 * pt) * 0.84
        _add(out, _pan_const_power((p_sub + p_mid + p_ring + p_hi) * _env_ad(pn, 0.001, 1.15), pop_pan), pop_dt, gain=pop_gain)

    # 5. Violently Whipping Oxygen-Mask / Curtain Snaps (PSU panel pops + whipping hose/fabric cracks!)
    # 5A. Overhead PSU Oxygen-Mask Compartment Drop-Door Pops (`22.06s, 22.24s, 22.46s`)
    for psu_dt, psu_pan in ((0.46, -0.44), (0.64, +0.48), (0.86, -0.22)):
        on = int(round(0.18 * SR))
        ot = np.arange(on, dtype=np.float32) / float(SR)
        o_noise = RNG.standard_normal(on).astype(np.float32)
        # Sharp plastic/metal spring-latch release + hollow overhead drop click
        o_pop = (
            _butter(o_noise, "band", (420.0, 2400.0), order=3) * np.exp(-42.0 * ot) * 0.64
            + _butter(o_noise, "band", (4400.0, 11200.0), order=3) * np.exp(-64.0 * ot) * 0.78
            + 0.22 * np.sin(2.0 * math.pi * 2450.0 * ot) * np.exp(-36.0 * ot)
        )
        _add(out, _pan_const_power(o_pop * _env_ad(on, 0.0008, 1.15), psu_pan), psu_dt, gain=0.62)

    # 5B. Violent Whipping Curtain & Oxygen-Mask Hose Cracks (peaking across 22.6s..24.4s, with a snap dead-on 22.933s!)
    whip_times = (
        0.52, 0.76, 0.96, 1.14, panic_rel - 0.020, 1.44, 1.58, 1.74, 1.92, 2.12, 2.34, 2.58, 2.84, 3.14, 3.44
    )
    for w_idx, wt0 in enumerate(whip_times):
        panic_w = 1.0 + 0.58 * math.exp(-0.5 * ((wt0 - panic_rel) / 0.65) ** 2)
        wn = int(round(0.125 * SR))
        wt = np.arange(wn, dtype=np.float32) / float(SR)
        w_noise = RNG.standard_normal(wn).astype(np.float32)
        # Fast aerodynamic whip-crack: brief swoosh into razor-sharp fabric/hose snap at t=0.022s
        t_crack = wt - 0.022
        m_c = (t_crack >= 0.0).astype(np.float32)
        tc = np.maximum(0.0, t_crack)
        pre_lash = _butter(w_noise, "band", (480.0, 2800.0), order=2) * np.exp(-55.0 * np.abs(wt - 0.014)) * 0.42
        # Heavy taut divider-curtain billow thwap (240-1250 Hz) + elastic oxygen-hose slap
        thwap = _butter(w_noise, "band", (240.0, 1250.0), order=3) * np.exp(-36.0 * tc) * m_c * 0.78
        # Razor whip-crack transient (2.4-10.8 kHz)
        crack = _butter(w_noise, "band", (2400.0, 10800.0), order=3) * np.exp(-82.0 * tc) * m_c * 0.94
        # Rubber mask bounce tick (+0.036s after crack)
        t_tick = np.maximum(0.0, tc - 0.036)
        rubber_tick = _butter(w_noise, "band", (1100.0, 4200.0), order=3) * np.exp(-95.0 * t_tick) * (tc >= 0.036) * 0.42
        pan0_w = -0.78 if (w_idx % 2 == 0) else +0.78
        pan1_w = +0.52 if (w_idx % 2 == 0) else -0.52
        fade_w = 1.0 - max(0.0, (wt0 - 2.95) / 0.85)
        _add(
            out,
            _pan_sweep((pre_lash + thwap + crack + rubber_tick) * _env_ad(wn, 0.001, 1.15), pan0_w, pan1_w),
            wt0,
            gain=0.44 * panic_w * fade_w,
        )

    # 5C. Fluttering paper / safety-card flaps whipping through cabin (0.30s..4.15s)
    flap_times = np.arange(0.30, 4.15, 0.090)
    for ft in flap_times:
        jitter = float(RNG.uniform(-0.020, 0.020))
        t_start = max(0.24, float(ft) + jitter)
        fn = int(round(0.062 * SR))
        ft_arr = np.arange(fn, dtype=np.float32) / float(SR)
        f_noise = RNG.standard_normal(fn).astype(np.float32)
        flap = (
            _butter(f_noise, "band", (450.0, 1950.0), order=3) * np.exp(-54.0 * ft_arr) * 0.40
            + _butter(f_noise, "band", (2200.0, 6200.0), order=3) * np.exp(-78.0 * ft_arr) * 0.48
        )
        pan_f = float(RNG.uniform(-0.80, +0.80))
        fade_k = 1.0 - max(0.0, (t_start - 3.1) / 1.1)
        _add(out, _pan_const_power(flap * _env_ad(fn, 0.001, 1.2), pan_f), t_start, gain=0.34 * fade_k)

    # 6. Urgent TRIPLE-CHIME Cabin Depressurization Alarm (peaking DEAD-ON panic_closeup = 22.93s!)
    # Authentic rapid 3-strike aviation Master Caution / Cabin Altitude warning (`HI - LO - HI`)
    alarm_bursts = (
        (0.50, 0.78, +0.22),            # 22.10s — Alarm erupts immediately after door blast
        (panic_rel, 1.22, 0.00),        # 22.93s — DEAD-ON panic_closeup! Peak urgency & presence!
        (panic_rel + 0.86, 0.98, -0.22),  # 23.79s — Sustained panic urgency
        (panic_rel + 1.72, 0.76, +0.24),  # 24.65s — Final urgent triple-chime before Beat 6
    )
    triple_pattern = (
        (0.000, 1568.0),  # G6 — piercing cabin-altitude alert high chime
        (0.145, 1175.0),  # D6 — contrasting urgent aviation warning chime
        (0.290, 1568.0),  # G6 — urgent triple completion strike
    )
    for burst_t, burst_gain, burst_pan in alarm_bursts:
        for strike_idx, (dt_s, f_chime) in enumerate(triple_pattern):
            cn = int(round(0.135 * SR))
            ct = np.arange(cn, dtype=np.float32) / float(SR)
            c_noise = RNG.standard_normal(cn).astype(np.float32)
            # Piercing aviation electronic piezo-chime (fundamental + 2nd + crisp 3rd harmonic + striker)
            chime = (
                0.70 * np.sin(2.0 * math.pi * f_chime * ct) * np.exp(-6.2 * ct)
                + 0.22 * np.sin(2.0 * math.pi * (2.002 * f_chime) * ct) * np.exp(-11.0 * ct)
                + 0.14 * np.sin(2.0 * math.pi * (3.005 * f_chime) * ct) * np.exp(-16.0 * ct)
                + _butter(c_noise, "band", (3800.0, 9200.0), order=2) * np.exp(-95.0 * ct) * 0.14
            )
            gate = np.ones(cn, dtype=np.float32)
            att = int(round(0.003 * SR))
            rel = int(round(0.014 * SR))
            gate[:att] = np.linspace(0.0, 1.0, att, dtype=np.float32)
            gate[-rel:] = np.linspace(1.0, 0.0, rel, dtype=np.float32)
            # Subtle stereo spread on peak panic_closeup burst so alarm surrounds the passenger!
            s_pan = burst_pan + ((-0.18, 0.0, +0.18)[strike_idx] if burst_pan == 0.0 else 0.0)
            _add(out, _pan_const_power(chime * gate, s_pan), burst_t + dt_s, gain=0.195 * burst_gain)

    return _soft_sat(out, drive=1.16).astype(np.float32)


# ── 7. Beat 6 Events: Emergency Slide Deploy Pop + Seamless Loop Whoosh ──────

def synth_slide_deploy_pop() -> np.ndarray:
    """
    `25.75s`: 3-layer emergency evacuation slide canister pop & pneumatic aspirator hiss!
      1. Sub-bass compressed-gas bottle thump (`48–80 Hz`)
      2. Mid yellow-nylon raft unfold snap (`240–1600 Hz`)
      3. High CO2/N2 aspirator canister hiss (`3.8–11.2 kHz`, sustained `1.25s`)
    """
    dur = 1.45
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    nL = RNG.standard_normal(n).astype(np.float32)
    nR = RNG.standard_normal(n).astype(np.float32)
    st = np.stack([nL, nR], axis=-1)

    # 1. Sub compressed-gas pop (52-82 Hz)
    sub = np.sin(np.cumsum(2.0 * math.pi * (80.0 * np.exp(-20.0 * t) + 48.0) / SR)).astype(np.float32) * np.exp(-12.5 * t) * 0.62
    # 2. Mid canister burst + nylon fabric unfurl slap (240-1650 Hz)
    mid_pop = _butter(st, "band", (240.0, 1650.0), order=3) * (
        np.exp(-18.0 * t) * 0.72 + np.exp(-14.0 * np.abs(t - 0.14)) * 0.44
    )[:, None]
    # 3. High pneumatic slide inflation hiss (3.8-11.2 kHz)
    hiss_env = (1.0 - np.exp(-42.0 * t)) * np.exp(-2.1 * t) * (1.0 - _smoothstep_arr(1.10, 1.45, t))
    hi_hiss = _butter(st, "band", (3800.0, 11200.0), order=3) * hiss_env[:, None] * 0.56

    out = _pan_const_power(sub, -0.32) + mid_pop + hi_hiss
    return (out * _env_ad(n, 0.002, 1.05)[:, None]).astype(np.float32)


# ── Master SFX Stem Assembly ─────────────────────────────────────────────────

def build_sfx_stem() -> np.ndarray:
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # 1. Continuous Pressurized Cabin Ambience Bed (0.0–30.0s)
    bus += synth_cabin_ambience_bed()

    # 2. Beat 1 (0.0–5.0s): Seatbelt chime, storm thunder, handle grab & desperate yanks
    _add(bus, synth_seatbelt_chime(), 0.08, gain=0.52)
    _add(bus, synth_storm_thunder(heavy=True, pan=-0.48), _f2s(C.EV["lightning_1"]), gain=0.68)
    _add(bus, synth_handle_grab(), _f2s(C.EV["handle_grab"]), gain=0.66)
    _add(bus, synth_handle_yank(intensity=1.00, pan=-0.26), _f2s(C.EV["handle_yank_1"]), gain=0.80)
    _add(bus, synth_storm_thunder(heavy=False, pan=-0.42), _f2s(C.EV["lightning_2"]), gain=0.62)
    _add(bus, synth_handle_yank(intensity=1.18, pan=-0.28), _f2s(C.EV["handle_yank_2"]), gain=0.88)
    # Subtle distant storm rumble on Beat 1 tail lightning flash (f=268 = 4.47s)
    _add(bus, synth_storm_thunder(heavy=False, pan=-0.52), _f2s(268), gain=0.34)

    # 3. Beat 2 (5.0–10.0s): X-Ray sweep + 12 cascading titanium stop pings
    _add(bus, synth_whoosh(0.32, -0.58, +0.58, 1900.0, 520.0, 0.36), 4.92, gain=0.38)
    _add(bus, synth_xray_sweep_and_stops(), _f2s(C.EV["xray_sweep_start"]), gain=0.78)

    # 4. Beat 3 (10.0–15.0s): 8.2 PSI Pressure Surge + 3 MASSIVE Stainless-Steel Cybertruck Slam-Locks
    _add(bus, synth_whoosh(0.30, +0.55, -0.55, 1650.0, 480.0, 0.34), 9.94, gain=0.34)
    _add(bus, synth_pressure_surge(), _f2s(C.EV["pressure_surge"]), gain=0.72)

    cybertruck_events = (
        ("truck_lock_1", 0.00),   # 11.13s (f=668): Lower Hero Cybertruck nose-first at door
        ("truck_lock_2", -0.52),  # 11.77s (f=706): Mid-aft left Cybertruck
        ("truck_lock_3", +0.52),  # 12.40s (f=744): Top crown right Cybertruck (20,529 lbs locked!)
    )
    for idx, (ev_key, pan_val) in enumerate(cybertruck_events):
        _add(bus, synth_cybertruck_slam_lock(idx, pan_val), _f2s(C.EV[ev_key]), gain=0.86)

    # 5. Beat 4 (15.0–20.0s): Controversy Re-Hook Cloud Dive, Cybertruck Shatter, Outflow Valve Hiss
    _add(bus, synth_whoosh(0.62, -0.82, +0.82, 2350.0, 260.0, 0.62), _f2s(C.EV["rehook_whoosh"]), gain=0.78)
    # Offset by -0.14s so the brief pre-suction culminates in the explosive metallic+crystalline shatter at EXACT 16.53s!
    _add(bus, synth_cybertruck_shatter(), _f2s(C.EV["truck_shatter"]) - 0.14, gain=0.86)
    _add(bus, synth_outflow_valve_hiss(), _f2s(C.EV["outflow_hiss"]), gain=0.74)

    # 6. Beat 5 CLIMAX PANIC ERUPTION (20.0–25.5s): 180° Snap + Door BOOM + Swirling Wind + Rattles + Whips + Triple-Chime!
    _add(bus, synth_whoosh(0.32, +0.52, -0.52, 1750.0, 420.0, 0.34), 19.95, gain=0.34)
    # Offset by -0.095s so the 5 rapid ratchet teeth lead straight into the deadbolt CLACK at exact 21.40s!
    _add(bus, synth_handle_unlock_snap(), _f2s(C.EV["handle_unlock_snap"]) - 0.095, gain=0.98)
    # MASSIVE pneumatic unseal BOOM at exact 21.60s (`door_pop_open`) right as BGM resumes!
    _add(bus, synth_door_pop_open_boom(), _f2s(C.EV["door_pop_open"]), gain=1.08)
    # Hurricane wind-shear roars + overhead-bin metallic rattling + whipping mask/curtain snaps + triple-chime alarm!
    _add(bus, synth_hurricane_windstorm(), _f2s(C.EV["door_pop_open"]), gain=0.90)

    # 7. Beat 6 (25.5–30.0s): Slide Deploy Pop + Runway Approach + Seamless Loop Whip-Whoosh
    _add(bus, synth_whoosh(0.34, -0.62, +0.62, 1850.0, 480.0, 0.36), 25.44, gain=0.36)
    _add(bus, synth_slide_deploy_pop(), _f2s(C.EV["slide_deploy_pop"]), gain=0.76)
    _add(bus, synth_whoosh(0.48, +0.68, -0.68, 1200.0, 2600.0, 0.44), _f2s(C.EV["loop_whip_start"]), gain=0.56)

    # Gentle musical peak protection (preserves huge climax dynamics while guaranteeing clean headroom)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.90:
        bus *= 0.90 / peak

    # Clean 8 ms edge fades to prevent any boundary click
    micro = int(round(0.008 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    return bus.astype(np.float32)


def generate_sfx(out_path: Path | str | None = None) -> Path:
    """Build and write `sfx_stem.wav` (48000 Hz Stereo PCM_16, exact 30.000 s / 1,440,000 samples)."""
    target = Path(out_path) if out_path is not None else SFX_STEM_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    stem = build_sfx_stem()
    assert stem.shape == (TOTAL_SAMPLES, CHANNELS), f"Unexpected SFX shape: {stem.shape}"
    assert np.all(np.isfinite(stem)), "Non-finite (NaN/Inf) samples detected in SFX stem!"
    sf.write(str(target), stem, SR, subtype="PCM_16")

    with wave.open(str(target), "rb") as wf:
        assert wf.getframerate() == SR, f"Sample rate mismatch: {wf.getframerate()}"
        assert wf.getnchannels() == CHANNELS, f"Channel mismatch: {wf.getnchannels()}"
        assert wf.getnframes() == TOTAL_SAMPLES, f"Frame count mismatch: {wf.getnframes()}"

    peak = float(np.max(np.abs(stem)))
    peak_db = 20.0 * math.log10(max(peak, 1e-9))
    rms = float(np.sqrt(np.mean(stem ** 2)))
    rms_db = 20.0 * math.log10(max(rms, 1e-9))
    print(
        f"[SFX] Verified {target.name}: {SR} Hz {CHANNELS}ch PCM_16, "
        f"{TOTAL_SAMPLES:,} samples ({DURATION_S:.3f} s) | "
        f"Finite=OK | Peak={peak:.4f} ({peak_db:.2f} dBFS) | RMS={rms_db:.2f} dBFS"
    )
    return target


def main() -> None:
    path = generate_sfx()
    # Print per-beat & upgraded milestone diagnostic breakdown
    data, sr = sf.read(str(path), dtype="float32")
    assert sr == SR and len(data) == TOTAL_SAMPLES and data.shape[1] == CHANNELS
    assert np.all(np.isfinite(data)), "Readback WAV contains NaN/Inf!"
    windows = [
        ("Beat 1 (0.0–5.0s)", 0.0, 5.0),
        ("Beat 2 (5.0–10.0s)", 5.0, 10.0),
        ("Beat 3 Cybertrucks (10.0–15.0s)", 10.0, 15.0),
        ("Beat 4 Shatter+Desc (15.0–20.0s)", 15.0, 20.0),
        ("Climax Snap+Boom (21.30–22.10s)", 21.30, 22.10),
        ("Panic Eruption Peak (22.10–25.50s)", 22.10, 25.50),
        ("Beat 6 (25.5–30.0s)", 25.5, 30.0),
    ]
    for label, t0, t1 in windows:
        seg = data[int(t0 * SR) : int(t1 * SR)]
        pk = 20.0 * math.log10(max(float(np.max(np.abs(seg))), 1e-9))
        rm = 20.0 * math.log10(max(float(np.sqrt(np.mean(seg ** 2))), 1e-9))
        print(f"  {label:<36s} Peak={pk:6.2f} dBFS | RMS={rm:6.2f} dBFS")

    # Verify exact ±1f peak alignment on upgraded contract milestones
    print("[SFX] Key Milestone Sync Audit (±1f = ±16.7ms):")
    for ev_key in ("truck_lock_1", "truck_lock_2", "truck_lock_3", "truck_shatter", "handle_unlock_snap", "door_pop_open", "panic_closeup"):
        t_ev = _f2s(C.EV[ev_key])
        i0 = max(0, int((t_ev - 0.05) * SR))
        i1 = min(TOTAL_SAMPLES, int((t_ev + 0.15) * SR))
        seg = data[i0:i1]
        pk = 20.0 * math.log10(max(float(np.max(np.abs(seg))), 1e-9))
        pk_idx = i0 + int(np.argmax(np.max(np.abs(seg), axis=1)))
        dt_ms = (pk_idx / float(SR) - t_ev) * 1000.0
        print(f"  {ev_key:<20s} @ {t_ev:6.3f}s (f={C.EV[ev_key]:4d}) | Peak={pk:6.2f} dBFS | PeakOffset={dt_ms:+6.1f} ms")


if __name__ == "__main__":
    main()
