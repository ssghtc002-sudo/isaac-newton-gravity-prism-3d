"""
Cinema Foley & Nuclear Engineering SFX Engine for Episode:
"How a Hole in Your Yard Becomes a Nuclear Power Plant" (15.0 s @ 60 fps, 900 frames).

Generates:
    episodes/backyard-nuclear-plant/audio/output/sfx_stem.wav
        - 48000 Hz, Stereo, PCM_16, exact 15.000 s (720,000 samples)
        - Continuous subtle suburban outdoor room-tone bed (gentle summer breeze + distant soft industrial hum)
        - 3-Layer Foley (Sub 40-80 Hz, Mid 200 Hz-2 kHz, High 4-12 kHz) synced ±1 frame (16 ms)
          to every `nuclear_contract.EV` milestone:
            * rod_drop_start (f=12) -> rod_lock (f=68) -> core_glow_peak (f=78)
            * turbine_spin_up (f=105)
            * pipe_burst_start (f=200) -> pipe_burst_peak (f=225) -> vapor_sealed (f=282)
            * dome_drop_start (f=240) -> dome_slam (f=278)
            * pool_rack_start (f=360) -> pool_splash_glow (f=420) -> cherenkov_peak (f=465)
            * tower_rise_start (f=528) -> tower_lock (f=584) -> steam_plume_full (f=592)
            * gnome_cut (f=631) & pellet_glint (f=665)
            * fence_rise_start (f=742) -> power_pulse_launch (f=768) -> town_power_on (f=818)
        - Optional hybrid layering of shared repo CC0/PD transient WAVs if present (graceful pure-Python fallback)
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
REPO_ROOT = EPISODE_ROOT.parent.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import nuclear_contract as C  # noqa: E402

OUTPUT_DIR = AUDIO_DIR / "output"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"

# Optional shared CC0 / Public-Domain transient samples in the repo
SHARED_SAMPLES_DIR = REPO_ROOT / "episodes" / "underwater-bullets" / "audio" / "samples"
CC0_SUB_BRAAM = SHARED_SAMPLES_DIR / "cc0_sub_braam.wav"
PD_WATER_PLUNGE = SHARED_SAMPLES_DIR / "pd_water_plunge.wav"
PD_WATER_BUBBLES = SHARED_SAMPLES_DIR / "pd_water_bubbles.wav"

SR: int = 48000
CHANNELS: int = 2
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))


def ev_time(key: str) -> float:
    """Convert a 1-indexed contract event frame in `C.EV` to exact seconds."""
    assert key in C.EV, f"Event {key!r} missing from nuclear_contract.EV"
    return float(C.EV[key]) / float(C.FPS)


def frame_time(frame: int) -> float:
    return float(frame) / float(C.FPS)


# ==============================================================================
# DSP & STEREO UTILITIES
# ==============================================================================

def bp_filter(x: np.ndarray, lo_hz: float, hi_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    lo = float(np.clip(lo_hz / nyq, 1e-4, 0.992))
    hi = float(np.clip(hi_hz / nyq, lo + 1e-4, 0.998))
    sos = signal.butter(order, [lo, hi], btype="band", output="sos")
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)


def lp_filter(x: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    sos = signal.butter(order, float(np.clip(cutoff_hz / nyq, 1e-4, 0.998)), btype="low", output="sos")
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)


def hp_filter(x: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    sos = signal.butter(order, float(np.clip(cutoff_hz / nyq, 1e-4, 0.998)), btype="high", output="sos")
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)


def pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Constant-power stereo panning (-1.0 left .. +1.0 right)."""
    p = float(np.clip(pan, -1.0, 1.0))
    angle = (p + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(angle), mono * math.sin(angle)], axis=-1).astype(np.float32)


def pan_sweep_stereo(mono: np.ndarray, pan_curve: np.ndarray) -> np.ndarray:
    """Time-varying constant-power stereo panner."""
    p = np.clip(pan_curve, -1.0, 1.0)
    angle = (p + 1.0) * (math.pi / 4.0)
    return np.stack([mono * np.cos(angle), mono * np.sin(angle)], axis=-1).astype(np.float32)


def add_stereo(bus: np.ndarray, event: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    """Mix a mono or stereo event onto the master stereo bus at exact sample time."""
    if event.ndim == 1:
        event = pan_stereo(event, 0.0)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(event) <= 0:
        return
    src_s = max(0, -idx)
    dst_s = max(0, idx)
    clen = min(len(event) - src_s, len(bus) - dst_s)
    if clen > 0:
        bus[dst_s : dst_s + clen] += event[src_s : src_s + clen] * float(gain)


def env_ad(n: int, att_s: float, dec_s: float, pow_dec: float = 1.8) -> np.ndarray:
    t = np.arange(n, dtype=np.float64) / SR
    att = np.clip(t / max(1e-4, att_s), 0.0, 1.0)
    dec = np.exp(-((np.maximum(0.0, t - att_s) / max(1e-4, dec_s)) ** pow_dec))
    return (att * dec).astype(np.float32)


def env_asr(n: int, att_s: float, rel_s: float) -> np.ndarray:
    """Smooth Attack-Sustain-Release window over exact length `n`."""
    env = np.ones(n, dtype=np.float64)
    na = min(n, max(1, int(round(att_s * SR))))
    nr = min(n, max(1, int(round(rel_s * SR))))
    env[:na] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, na)))
    env[-nr:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, nr)))
    return env.astype(np.float32)


def soft_clip(x: np.ndarray, drive: float = 1.0) -> np.ndarray:
    if drive <= 1e-6:
        return x.astype(np.float32)
    return (np.tanh(x * drive) / math.tanh(drive)).astype(np.float32)


def normalize_peak(x: np.ndarray, target: float = 1.0) -> np.ndarray:
    pk = float(np.max(np.abs(x))) + 1e-8
    return (x * (target / pk)).astype(np.float32)


def load_optional_sample(path: Path, max_dur_s: float) -> np.ndarray | None:
    """Load an optional repo CC0/PD WAV, resample to 48 kHz mono, and fade tail."""
    if not path.is_file():
        return None
    y, sr_in = sf.read(str(path), dtype="float32")
    if y.ndim == 2:
        y = np.mean(y, axis=1)
    if sr_in != SR:
        g = math.gcd(SR, int(sr_in))
        y = signal.resample_poly(y.astype(np.float64), SR // g, int(sr_in) // g).astype(np.float32)
    n_max = int(round(max_dur_s * SR))
    if len(y) > n_max:
        y = y[:n_max].copy()
    fade = min(int(0.14 * SR), max(1, len(y) // 4))
    y[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return normalize_peak(y, 1.0)


def pink_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    """Voss-like spectral 1/f pink noise via FFT shaping."""
    w = rng.standard_normal(n).astype(np.float64)
    spec = np.fft.rfft(w)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = np.ones_like(freqs)
    scale[1:] = 1.0 / np.sqrt(freqs[1:])
    scale[0] = 0.0
    y = np.fft.irfft(spec * scale, n=n)
    return normalize_peak(y, 1.0)


# ==============================================================================
# 0. CONTINUOUS SUBURBAN OUTDOOR ROOM-TONE BED
# ==============================================================================

def synth_suburban_room_tone(rng: np.random.Generator) -> np.ndarray:
    """
    Continuous 15.0s subtle suburban outdoor room-tone bed:
    - Gentle sunlit summer breeze rustling yard grass/foliage (decorrelated L/R pink air)
    - Distant soft industrial/utility low hum (60 Hz / 120 Hz warm neighborhood background)
    - Tiny organic outdoor high-air shimmer so transitions never feel digitally dead
    """
    n = TOTAL_SAMPLES
    t = np.arange(n, dtype=np.float64) / SR

    # Decorrelated stereo summer breeze
    breeze_l = bp_filter(pink_noise(rng, n), 180.0, 1450.0, order=2)
    breeze_r = bp_filter(pink_noise(rng, n), 200.0, 1520.0, order=2)
    air_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 9200.0, order=2)
    air_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 9500.0, order=2)

    gust_l = (0.72 + 0.28 * np.sin(2.0 * math.pi * 0.21 * t + 0.4)).astype(np.float32)
    gust_r = (0.72 + 0.28 * np.sin(2.0 * math.pi * 0.17 * t + 1.9)).astype(np.float32)

    # Distant soft industrial/grid low hum (Sub 58-120 Hz, very unobtrusive)
    sub_hum = (
        0.58 * np.sin(2.0 * math.pi * 60.0 * t)
        + 0.26 * np.sin(2.0 * math.pi * 120.0 * t + 0.7)
        + 0.12 * np.sin(2.0 * math.pi * 48.0 * t + 1.2)
    ).astype(np.float32)
    sub_hum = lp_filter(sub_hum, 150.0, order=2)
    sub_mod = (0.85 + 0.15 * np.sin(2.0 * math.pi * 0.13 * t)).astype(np.float32)

    # Subtle dip in room tone during the BGM silence right before dome_slam for dramatic suction
    silence_dip = np.ones(n, dtype=np.float32)
    i0 = int(round(ev_time("bgm_silence_start") * SR))
    i1 = int(round(ev_time("dome_slam") * SR))
    if i1 > i0:
        dip_len = i1 - i0
        silence_dip[i0:i1] = np.linspace(1.0, 0.35, dip_len, dtype=np.float32)

    left = (0.019 * breeze_l * gust_l + 0.0045 * air_l * gust_l + 0.011 * sub_hum * sub_mod) * silence_dip
    right = (0.019 * breeze_r * gust_r + 0.0045 * air_r * gust_r + 0.011 * sub_hum * sub_mod) * silence_dip

    bed = np.stack([left, right], axis=-1).astype(np.float32)
    bed *= env_asr(n, 0.12, 0.25)[:, None]
    return bed


# ==============================================================================
# 1. BEAT 1A — CONTROL ROD PLUNGE, REACTOR LOCK & CORE HUM (f=12 -> f=68 -> f=78)
# ==============================================================================

def sfx_rod_pneumatic_slide(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    3-Layer Foley for `rod_drop_start` (f=12 -> f=68):
    - Sub (40-80 Hz): Hydraulic/pneumatic cylinder pressure ramp
    - Mid (200 Hz-2 kHz): Precision stainless guide-tube slide + descending servo whine
    - High (4-12 kHz): Crisp pressurized air bleed hiss along rod seals
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(1e-4, dur_s)

    # Sub layer (42 -> 74 Hz pressure body)
    f_sub = 46.0 + 26.0 * (u ** 1.4)
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub) / SR
    sub = np.sin(ph_sub).astype(np.float32) * (0.55 + 0.45 * u).astype(np.float32)
    sub = bp_filter(sub, 40.0, 82.0, order=2)

    # Mid layer (metallic precision sleeve glide + descending actuator tone)
    f_mid = 980.0 - 520.0 * (u ** 0.85)
    ph_mid = 2.0 * math.pi * np.cumsum(f_mid) / SR
    mid_tone = (0.55 * np.sin(ph_mid) + 0.30 * np.sin(2.0 * ph_mid + 0.3)).astype(np.float32)
    mid_fric = bp_filter(rng.standard_normal(n).astype(np.float32), 340.0, 1750.0, order=3)
    mid = 0.45 * mid_tone + 0.55 * mid_fric

    # High layer (pneumatic air seal hiss 4-11 kHz)
    high = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 10800.0, order=3)
    high *= (0.45 + 0.55 * np.sin(math.pi * np.clip(u, 0.0, 1.0))).astype(np.float32)

    env = env_asr(n, 0.035, 0.055)
    mono = (0.46 * sub + 0.40 * mid + 0.24 * high) * env
    # Subtle left-center focus matching RPV_POS X=-1.65
    return pan_stereo(normalize_peak(mono, 0.92), -0.18)


def sfx_rod_lock_clunk_and_core_hum(rng: np.random.Generator, hum_dur_s: float = 1.45) -> np.ndarray:
    """
    3-Layer Foley for `rod_lock` (f=68) -> `core_glow_peak` (f=78):
    - Sub (40-80 Hz): Heavy seated reactor vessel thud (54 Hz punch) + rising sub-bass core hum (48/72 Hz)
    - Mid (200 Hz-2 kHz): Thick forged-steel latch clunk + resonant vessel cavity modes
    - High (4-12 kHz): Sharp titanium/steel lock pin snap + high-frequency fissile energy shimmer
    """
    n = int(round(hum_dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # 1) Immediate heavy metallic reactor lock clunk at t=0 (f=68)
    f_thud = 76.0 * np.exp(-t * 18.0) + 46.0
    ph_thud = 2.0 * math.pi * np.cumsum(f_thud) / SR
    sub_clunk = np.sin(ph_thud).astype(np.float32) * env_ad(n, 0.003, 0.19, 1.5)

    # Metallic modes of thick steel reactor pressure vessel
    modes = [(245.0, 0.16, 1.0), (412.0, 0.13, 0.72), (685.0, 0.09, 0.55), (1180.0, 0.07, 0.38), (1840.0, 0.05, 0.25)]
    mid_clunk = np.zeros(n, dtype=np.float64)
    for freq, dec, amp in modes:
        mid_clunk += amp * np.sin(2.0 * math.pi * freq * t) * np.exp(-t / dec)
    mid_impact = bp_filter(rng.standard_normal(n).astype(np.float32), 260.0, 1950.0, order=3) * env_ad(n, 0.002, 0.065, 1.7)
    mid_layer = 0.55 * mid_clunk.astype(np.float32) + 0.65 * mid_impact

    high_snap = bp_filter(rng.standard_normal(n).astype(np.float32), 4400.0, 11400.0, order=3) * env_ad(n, 0.001, 0.032, 2.0)
    high_ring = (np.sin(2.0 * math.pi * 4920.0 * t) * np.exp(-t / 0.045)).astype(np.float32)
    high_clunk = 0.75 * high_snap + 0.35 * high_ring

    # 2) Rising sub-bass reactor core hum peaking at core_glow_peak (f=78 => +0.167s after f=68)
    peak_offset_s = ev_time("core_glow_peak") - ev_time("rod_lock")
    hum_rise = np.clip(t / max(0.05, peak_offset_s + 0.10), 0.0, 1.0)
    hum_fade = np.clip((hum_dur_s - t) / 0.38, 0.0, 1.0)
    hum_env = (hum_rise ** 1.3 * hum_fade).astype(np.float32)

    sub_hum = (
        0.68 * np.sin(2.0 * math.pi * (48.0 + 6.0 * hum_rise) * t)
        + 0.32 * np.sin(2.0 * math.pi * (72.0 + 9.0 * hum_rise) * t + 0.5)
    ).astype(np.float32) * hum_env
    sub_hum = bp_filter(sub_hum, 38.0, 86.0, order=2)

    mid_hum = (
        0.55 * np.sin(2.0 * math.pi * 240.0 * t)
        + 0.30 * np.sin(2.0 * math.pi * 360.0 * t + 0.8)
    ).astype(np.float32) * hum_env * (0.85 + 0.15 * np.sin(2.0 * math.pi * 6.0 * t)).astype(np.float32)

    high_glow = bp_filter(rng.standard_normal(n).astype(np.float32), 4800.0, 9600.0, order=3) * hum_env * 0.14

    mono = soft_clip(
        0.78 * sub_clunk
        + 0.52 * sub_hum
        + 0.62 * mid_layer
        + 0.18 * mid_hum
        + 0.42 * high_clunk
        + high_glow,
        drive=1.35,
    )
    return pan_stereo(normalize_peak(mono, 0.96), -0.14)


# ==============================================================================
# 2. BEAT 1B — PRESSURIZED BOILING WATER + MULTI-STAGE TURBINE WHINE (f=105)
# ==============================================================================

def sfx_turbine_boil_and_whine(rng: np.random.Generator, dur_s: float = 2.05) -> np.ndarray:
    """
    3-Layer Foley for `turbine_spin_up` (f=105):
    - Sub (40-80 Hz): Deep pressurized primary-loop thermal boil rumble & rotor torque thrum
    - Mid (200 Hz-2 kHz): Boiling water bubbling cavitation + smooth pitch-sweeping multi-stage turbine blades
    - High (4-12 kHz): Superheated steam fizz & high-RPM blade-pass whistle harmonics
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(1e-4, dur_s * 0.62), 0.0, 1.0)
    ramp = u * u * (3.0 - 2.0 * u)  # smoothstep acceleration matching turbine_angle_rad_at

    # Sub layer: pressurized thermal rumble + rotor fundamental (42 -> 74 Hz)
    f_sub = 42.0 + 32.0 * ramp
    sub_tone = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub_boil = bp_filter(rng.standard_normal(n).astype(np.float32), 40.0, 82.0, order=2)
    sub = 0.62 * sub_tone + 0.48 * sub_boil

    # Mid layer: multi-stage turbine harmonic sweep (240->880 Hz, 480->1760 Hz) + boiling cavitation
    f_stage1 = 230.0 + 640.0 * ramp
    f_stage2 = 415.0 + 1120.0 * ramp
    ph1 = 2.0 * math.pi * np.cumsum(f_stage1) / SR
    ph2 = 2.0 * math.pi * np.cumsum(f_stage2) / SR
    turbine_mid = (0.58 * np.sin(ph1) + 0.34 * np.sin(ph2 + 0.4) + 0.16 * np.sin(1.5 * ph1)).astype(np.float32)

    # Pressurized boiling bubble bursts in Mid band
    boil_noise = bp_filter(rng.standard_normal(n).astype(np.float32), 300.0, 1650.0, order=3)
    bubble_mod = (0.55 + 0.45 * np.sin(2.0 * math.pi * (14.0 + 18.0 * ramp) * t)).astype(np.float32)
    # Add discrete randomized micro-bubble pops
    pops = np.zeros(n, dtype=np.float32)
    for _ in range(55):
        pos = int(rng.integers(0, max(1, n - 400)))
        plen = int(rng.integers(140, 360))
        tp = np.arange(plen, dtype=np.float64) / SR
        fp = float(rng.uniform(360.0, 1250.0)) * np.exp(tp * 22.0)
        pops[pos : pos + plen] += (
            np.sin(2.0 * math.pi * np.cumsum(fp) / SR) * np.exp(-tp / 0.0022)
        ).astype(np.float32) * 0.25

    mid = 0.54 * turbine_mid + 0.36 * boil_noise * bubble_mod + 0.40 * pops

    # High layer: superheated steam fizz + sleek turbine blade harmonic (4.2 -> 8.8 kHz)
    f_hi = 4100.0 + 4400.0 * ramp
    ph_hi = 2.0 * math.pi * np.cumsum(f_hi) / SR
    hi_whistle = (np.sin(ph_hi) * (0.25 + 0.75 * ramp)).astype(np.float32)
    hi_fizz = bp_filter(rng.standard_normal(n).astype(np.float32), 4500.0, 11800.0, order=3)
    high = 0.24 * hi_whistle + 0.58 * hi_fizz

    env = env_asr(n, 0.16, 0.42)
    # Pan glides slightly left-to-right from steam generator (X=0.95) toward turbine (X=5.75)
    pan_curve = np.linspace(-0.08, 0.32, n, dtype=np.float64)
    mono = soft_clip((0.46 * sub + 0.48 * mid + 0.32 * high) * env, drive=1.15)
    return pan_sweep_stereo(normalize_peak(mono, 0.90), pan_curve)


# ==============================================================================
# 3. BEAT 1C — PIPE BURST CRACK & STEAM JET (f=200..280) + DOME DROP & SLAM (f=240..278)
# ==============================================================================

def sfx_pipe_burst_and_steam_jet(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `pipe_burst_start` (f=200) -> `pipe_burst_peak` (f=225) -> sealed at `f=282`:
    - Sub (40-80 Hz): Sudden pressure-drop pipe thump + low roaring steam turbulence
    - Mid (200 Hz-2 kHz): Sharp fractured-steel valve crack + high-velocity jet roar
    - High (4-12 kHz): Piercing pressurized hissing steam jet that cuts sharply when dome seals
    """
    t_start = ev_time("pipe_burst_start")
    t_peak = ev_time("pipe_burst_peak")
    t_slam = ev_time("dome_slam")
    t_seal = ev_time("vapor_sealed")
    dur_s = (t_seal - t_start) + 0.18
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Intensity envelope tightly matched to `vapor_burst_factor_at(frame)`
    peak_rel = t_peak - t_start
    slam_rel = t_slam - t_start
    seal_rel = t_seal - t_start
    jet_env = np.zeros(n, dtype=np.float64)
    for i_idx, ti in enumerate(t):
        if ti <= peak_rel:
            u = ti / max(1e-4, peak_rel)
            jet_env[i_idx] = 0.45 + 0.55 * (1.0 - (1.0 - u) ** 3)
        elif ti <= slam_rel:
            jet_env[i_idx] = 1.0
        elif ti <= seal_rel + 0.14:
            u = (ti - slam_rel) / max(1e-4, (seal_rel - slam_rel) + 0.14)
            jet_env[i_idx] = max(0.0, 1.0 - u * u * (3.0 - 2.0 * u))
        else:
            jet_env[i_idx] = 0.0
    jet_env = jet_env.astype(np.float32)

    # Sharp metallic valve crack at t=0 (f=200)
    crack_sub = np.sin(2.0 * math.pi * (68.0 * np.exp(-t * 28.0) + 42.0) * t).astype(np.float32) * env_ad(n, 0.001, 0.09, 1.6)
    crack_mid = (
        bp_filter(rng.standard_normal(n).astype(np.float32), 550.0, 1950.0, order=3) * env_ad(n, 0.001, 0.045, 2.0)
        + (0.5 * np.sin(2.0 * math.pi * 1340.0 * t) + 0.4 * np.sin(2.0 * math.pi * 1920.0 * t)).astype(np.float32)
        * np.exp(-t / 0.032).astype(np.float32)
    )
    crack_hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4600.0, 11800.0, order=3) * env_ad(n, 0.0008, 0.028, 2.2)

    # Continuous high-pressure steam jet (Sub/Mid/High)
    sub_jet = bp_filter(rng.standard_normal(n).astype(np.float32), 45.0, 85.0, order=2) * jet_env
    mid_jet = bp_filter(rng.standard_normal(n).astype(np.float32), 380.0, 1980.0, order=3) * jet_env
    # Dual-channel decorrelated high-pressure hiss for wide stereo steam jet
    hi_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 11800.0, order=3) * jet_env
    hi_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4400.0, 12000.0, order=3) * jet_env

    # Subtle resonant pipe whistle inside the steam jet
    whistle = (np.sin(2.0 * math.pi * (2850.0 + 180.0 * jet_env) * t) * jet_env * 0.10).astype(np.float32)

    core_mono = 0.56 * crack_sub + 0.28 * sub_jet + 0.68 * crack_mid + 0.44 * mid_jet + 0.55 * crack_hi + whistle
    st = pan_stereo(core_mono, 0.05)
    st[:, 0] += 0.42 * hi_l
    st[:, 1] += 0.42 * hi_r
    return normalize_peak(soft_clip(st, drive=1.25), 0.92)


def sfx_dome_drop_whoosh(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `dome_drop_start` (f=240) -> `dome_slam` (f=278):
    Massive 4-foot concrete dome plummeting downward — accelerating air pressure whoosh
    that swells right through the BGM silence (`f=264..278`) into the earth-shaking slam.
    """
    dur_s = (ev_time("dome_slam") - ev_time("dome_drop_start")) + 0.04
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(1e-4, dur_s), 0.0, 1.0)
    accel = u * u  # Matches ease_in_quad in dome_z_offset_at

    # Sub: accelerating downward pressure drop (80 Hz -> 42 Hz)
    f_sub = 78.0 - 36.0 * accel
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * (0.25 + 0.75 * accel).astype(np.float32)

    # Mid: heavy massive object air displacement
    mid_l = bp_filter(pink_noise(rng, n), 200.0, 1350.0, order=3) * (0.18 + 0.82 * accel).astype(np.float32)
    mid_r = bp_filter(pink_noise(rng, n), 220.0, 1420.0, order=3) * (0.18 + 0.82 * accel).astype(np.float32)

    # High: wind shear rushing past concrete edges
    hi_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 9800.0, order=2) * (accel ** 1.3).astype(np.float32)
    hi_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4100.0, 10200.0, order=2) * (accel ** 1.3).astype(np.float32)

    env = env_asr(n, 0.06, 0.035)
    st = np.stack(
        [(0.52 * sub + 0.56 * mid_l + 0.22 * hi_l) * env, (0.52 * sub + 0.56 * mid_r + 0.22 * hi_r) * env],
        axis=-1,
    ).astype(np.float32)
    return normalize_peak(st, 0.88)


def sfx_dome_slam_impact(rng: np.random.Generator, dur_s: float = 1.45) -> np.ndarray:
    """
    HERO CLIMAX IMPACT — 3-Layer Foley for `dome_slam` (f=278):
    - Sub (40-80 Hz): Earth-shaking 45 Hz concrete foundation shockwave + optional CC0 sub-braam reinforcement
    - Mid (200 Hz-2 kHz): Massive reinforced-concrete crunch, rebar ring, and ground seismic thump
    - High (4-12 kHz): Explosive gravel/concrete grit burst + outward dust-plume settle hiss
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # SUB (45 Hz earth-shaking foundation slam with rapid pitch drop from 92 Hz -> 45 Hz -> 38 Hz)
    f_sub = 45.0 + 48.0 * np.exp(-t * 24.0) - 7.0 * np.clip(t / 0.8, 0.0, 1.0)
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub) / SR
    sub_main = np.sin(ph_sub).astype(np.float32) * env_ad(n, 0.002, 0.58, 1.35)
    sub_rumble = bp_filter(rng.standard_normal(n).astype(np.float32), 38.0, 78.0, order=3) * env_ad(n, 0.006, 0.65, 1.5)
    sub_layer = 0.88 * sub_main + 0.45 * sub_rumble

    # Optional CC0 sub-braam hybrid reinforcement (keeps low-end theatrical & authentic)
    braam = load_optional_sample(CC0_SUB_BRAAM, dur_s)
    if braam is not None:
        m = min(n, len(braam))
        sub_braam = lp_filter(braam[:m], 160.0, order=2) * env_ad(m, 0.004, 0.72, 1.5)
        sub_layer[:m] += 0.36 * sub_braam

    # MID (200 Hz - 2 kHz): Concrete crunch + secondary micro-bounce settle (matches 2-frame settle in contract)
    mid_crunch_l = bp_filter(rng.standard_normal(n).astype(np.float32), 200.0, 1850.0, order=3) * env_ad(n, 0.0015, 0.24, 1.65)
    mid_crunch_r = bp_filter(rng.standard_normal(n).astype(np.float32), 215.0, 1920.0, order=3) * env_ad(n, 0.0015, 0.24, 1.65)

    # Secondary concrete settle thud at +0.055s (~3 frames after slam, matching dome_z_offset_at settle bounce)
    settle_t = np.maximum(0.0, t - 0.055)
    settle_mask = (t >= 0.055).astype(np.float32)
    settle_thud = (
        np.sin(2.0 * math.pi * 56.0 * settle_t).astype(np.float32)
        * np.exp(-settle_t / 0.14).astype(np.float32)
        * settle_mask
        * 0.38
    )

    # Granular concrete rock fractures in Mid band
    cracks = np.zeros(n, dtype=np.float32)
    for k in range(18):
        pos = int(rng.integers(int(0.002 * SR), int(0.32 * SR)))
        clen = int(rng.integers(120, 420))
        if pos + clen < n:
            seg = bp_filter(rng.standard_normal(clen).astype(np.float32), 450.0, 1950.0, order=2)
            seg *= env_ad(clen, 0.001, 0.005, 1.8)
            cracks[pos : pos + clen] += seg * float(rng.uniform(0.18, 0.45))

    # HIGH (4 - 12 kHz): Crisp impact snap + billowing dust-cloud settle tail
    hi_snap_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 11800.0, order=3) * env_ad(n, 0.001, 0.085, 2.0)
    hi_snap_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4300.0, 11900.0, order=3) * env_ad(n, 0.001, 0.085, 2.0)

    dust_env = env_ad(n, 0.055, 0.72, 1.4)
    dust_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 10200.0, order=2) * dust_env
    dust_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 10600.0, order=2) * dust_env

    left = 0.96 * sub_layer + settle_thud + 0.66 * mid_crunch_l + 0.42 * cracks + 0.44 * hi_snap_l + 0.24 * dust_l
    right = 0.96 * sub_layer + settle_thud + 0.66 * mid_crunch_r + 0.36 * cracks + 0.44 * hi_snap_r + 0.24 * dust_r

    st = soft_clip(np.stack([left, right], axis=-1), drive=1.55)
    return normalize_peak(st, 0.98)


# ==============================================================================
# 4. BEAT 2 — SPENT FUEL POOL HOIST, UNDERWATER SPLASH & CHERENKOV SHIMMER
#    (f=360 -> f=420 -> f=465..525)
# ==============================================================================

def sfx_pool_hoist(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `pool_rack_start` (f=360 -> f=420):
    Mechanical overhead fuel-bridge hoist lowering uranium fuel rack toward the water.
    """
    dur_s = (ev_time("pool_splash_glow") - ev_time("pool_rack_start")) + 0.12
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Sub: electric hoist motor low hum (64 Hz)
    sub = np.sin(2.0 * math.pi * 64.0 * t).astype(np.float32) * 0.45

    # Mid: precision gantry gear whine (320 Hz + 640 Hz) + rhythmic ratchet ticks every ~95 ms
    mid_whine = (0.55 * np.sin(2.0 * math.pi * 320.0 * t) + 0.30 * np.sin(2.0 * math.pi * 640.0 * t)).astype(np.float32)
    ticks = np.zeros(n, dtype=np.float32)
    step_s = 0.095
    t_tick = 0.03
    while t_tick < dur_s - 0.08:
        idx = int(round(t_tick * SR))
        tlen = int(0.018 * SR)
        if idx + tlen < n:
            seg = bp_filter(rng.standard_normal(tlen).astype(np.float32), 800.0, 1950.0, order=3)
            seg *= env_ad(tlen, 0.001, 0.006, 2.0)
            ticks[idx : idx + tlen] += seg * 0.65
        t_tick += step_s

    # High: steel cable pulley micro-whisper (4-9 kHz)
    high = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 9200.0, order=3) * 0.25

    env = env_asr(n, 0.06, 0.14)
    mono = (0.36 * sub + 0.42 * mid_whine + 0.55 * ticks + 0.26 * high) * env
    return pan_stereo(normalize_peak(mono, 0.80), -0.22)


def sfx_pool_splash_and_cherenkov(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `pool_splash_glow` (f=420) -> `cherenkov_peak` (f=465) -> `f=525`:
    - Deep underwater splash at f=420 (Sub 52 Hz water displacement thump + Mid bubbly turbulence +
      High liquid surface spray, optionally blended with repo PD water plunge & bubbles WAVs)
    - Crystalline harmonic Cherenkov electric-blue shimmer hum (f=420..525, swelling to f=465)
    """
    t_splash = ev_time("pool_splash_glow")
    t_peak = ev_time("cherenkov_peak")
    t_end = frame_time(C.BEATS["B2_CHERENKOV"][1]) + 0.10
    dur_s = t_end - t_splash
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # --- A. Deep Underwater Splash (at t=0, f=420) ---
    f_plunge = 52.0 + 44.0 * np.exp(-t * 16.0)
    sub_splash = np.sin(2.0 * math.pi * np.cumsum(f_plunge) / SR).astype(np.float32) * env_ad(n, 0.008, 0.34, 1.5)
    mid_splash_l = bp_filter(pink_noise(rng, n), 240.0, 1650.0, order=3) * env_ad(n, 0.012, 0.42, 1.45)
    mid_splash_r = bp_filter(pink_noise(rng, n), 260.0, 1720.0, order=3) * env_ad(n, 0.012, 0.42, 1.45)
    hi_spray_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 11400.0, order=3) * env_ad(n, 0.008, 0.26, 1.7)
    hi_spray_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4300.0, 11600.0, order=3) * env_ad(n, 0.008, 0.26, 1.7)

    # Underwater rising bubbles (chirped sine micro-droplets)
    bubbles = np.zeros(n, dtype=np.float32)
    for _ in range(42):
        bpos = int(rng.integers(int(0.03 * SR), int(min(dur_s - 0.08, 1.15) * SR)))
        blen = int(rng.integers(220, 620))
        if bpos + blen < n:
            tb = np.arange(blen, dtype=np.float64) / SR
            f0 = float(rng.uniform(260.0, 780.0))
            fb = f0 * np.exp(tb * float(rng.uniform(18.0, 32.0)))
            seg = np.sin(2.0 * math.pi * np.cumsum(fb) / SR) * np.exp(-tb / 0.0045)
            bubbles[bpos : bpos + blen] += seg.astype(np.float32) * float(rng.uniform(0.14, 0.32))

    # Optional authentic Public-Domain water plunge & bubble samples
    pd_plunge = load_optional_sample(PD_WATER_PLUNGE, min(1.0, dur_s))
    pd_bub = load_optional_sample(PD_WATER_BUBBLES, dur_s)
    extra_water = np.zeros(n, dtype=np.float32)
    if pd_plunge is not None:
        m = min(n, len(pd_plunge))
        extra_water[:m] += 0.42 * bp_filter(pd_plunge[:m], 120.0, 5200.0, order=2) * env_ad(m, 0.008, 0.55, 1.4)
    if pd_bub is not None:
        m = min(n, len(pd_bub))
        extra_water[:m] += 0.24 * bp_filter(pd_bub[:m], 260.0, 3400.0, order=2) * env_asr(m, 0.08, 0.35)

    # --- B. Crystalline Harmonic Cherenkov Electric-Blue Shimmer Hum ---
    peak_rel = max(0.25, t_peak - t_splash)
    swell = np.clip(t / peak_rel, 0.0, 1.0)
    swell = swell * swell * (3.0 - 2.0 * swell)
    tail_fade = np.clip((dur_s - t) / 0.28, 0.0, 1.0)
    cher_env = (swell * tail_fade).astype(np.float32)

    # Deep submerged luminous sub-bass drone (55 Hz + 82.5 Hz fifth)
    cher_sub = (
        0.65 * np.sin(2.0 * math.pi * 55.0 * t)
        + 0.35 * np.sin(2.0 * math.pi * 82.5 * t + 0.5)
    ).astype(np.float32) * cher_env

    # Crystalline glass harmonic chord in Mid (A3=220, E4=329.6, B4=493.9, C#5=554.4, E5=659.3, A5=880 Hz)
    # Slow phase-beating L/R stereo shimmer evokes underwater blue radiation glow
    chord_freqs = [(220.0, 0.34), (329.63, 0.30), (493.88, 0.24), (659.25, 0.22), (880.0, 0.18), (1318.5, 0.14)]
    cher_l = np.zeros(n, dtype=np.float64)
    cher_r = np.zeros(n, dtype=np.float64)
    for k, (cf, amp) in enumerate(chord_freqs):
        detune = 0.55 + 0.18 * k
        shimmer_mod = 0.80 + 0.20 * np.sin(2.0 * math.pi * (1.8 + 0.4 * k) * t + k)
        cher_l += amp * np.sin(2.0 * math.pi * (cf - detune) * t) * shimmer_mod
        cher_r += amp * np.sin(2.0 * math.pi * (cf + detune) * t + 0.35) * shimmer_mod
    cher_mid_l = (cher_l * cher_env).astype(np.float32)
    cher_mid_r = (cher_r * cher_env).astype(np.float32)

    # High (4-11 kHz): delicate electric-blue crystalline overtone sparkle
    hi_shimmer_l = (
        0.38 * np.sin(2.0 * math.pi * 4400.0 * t)
        + 0.28 * np.sin(2.0 * math.pi * 5274.0 * t + 0.8)
        + 0.22 * np.sin(2.0 * math.pi * 6592.5 * t + 1.6)
    ).astype(np.float32) * cher_env * (0.65 + 0.35 * np.sin(2.0 * math.pi * 4.5 * t)).astype(np.float32)
    hi_shimmer_r = (
        0.38 * np.sin(2.0 * math.pi * 4404.0 * t + 0.5)
        + 0.28 * np.sin(2.0 * math.pi * 5279.0 * t + 1.3)
        + 0.22 * np.sin(2.0 * math.pi * 6599.0 * t + 2.1)
    ).astype(np.float32) * cher_env * (0.65 + 0.35 * np.sin(2.0 * math.pi * 4.9 * t + 0.7)).astype(np.float32)

    left = (
        0.72 * sub_splash
        + 0.50 * mid_splash_l
        + 0.44 * hi_spray_l
        + 0.42 * bubbles
        + extra_water
        + 0.38 * cher_sub
        + 0.34 * cher_mid_l
        + 0.14 * hi_shimmer_l
    )
    right = (
        0.72 * sub_splash
        + 0.50 * mid_splash_r
        + 0.44 * hi_spray_r
        + 0.38 * bubbles
        + extra_water
        + 0.38 * cher_sub
        + 0.34 * cher_mid_r
        + 0.14 * hi_shimmer_r
    )
    return normalize_peak(soft_clip(np.stack([left, right], axis=-1), drive=1.18), 0.92)


# ==============================================================================
# 5. BEAT 3A — COOLING TOWER TECTONIC RISE, LOCK & BILLOWING STEAM
#    (f=528 -> f=584 -> f=592)
# ==============================================================================

def sfx_tower_rise_rumble(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `tower_rise_start` (f=528 -> f=584):
    - Sub (40-80 Hz): Deep tectonic concrete rise rumble ascending from underground
    - Mid (200 Hz-2 kHz): Heavy concrete-against-soil tectonic scraping & structural groan
    - High (4-12 kHz): Cascading dirt clods, grass roots tearing & gravel cascade
    """
    dur_s = (ev_time("tower_lock") - ev_time("tower_rise_start")) + 0.08
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(1e-4, dur_s), 0.0, 1.0)
    # ease_out_cubic velocity profile (strongest thrust early, easing smoothly into lock)
    vel = (1.0 - u) ** 1.4 * 0.7 + 0.3

    f_sub = 44.0 + 24.0 * u
    sub_tone = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub_noise = bp_filter(rng.standard_normal(n).astype(np.float32), 40.0, 82.0, order=3)
    sub = (0.58 * sub_tone + 0.62 * sub_noise) * vel.astype(np.float32)

    mid_l = bp_filter(pink_noise(rng, n), 200.0, 1450.0, order=3) * vel.astype(np.float32)
    mid_r = bp_filter(pink_noise(rng, n), 220.0, 1520.0, order=3) * vel.astype(np.float32)

    hi_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 10800.0, order=3) * (vel * 0.65).astype(np.float32)
    hi_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4300.0, 11000.0, order=3) * (vel * 0.65).astype(np.float32)

    env = env_asr(n, 0.06, 0.10)
    # Slight right-bias matching TOWER_POS X=+7.60
    left = (0.64 * sub + 0.42 * mid_l + 0.24 * hi_l) * env * 0.88
    right = (0.64 * sub + 0.42 * mid_r + 0.24 * hi_r) * env * 1.04
    return normalize_peak(soft_clip(np.stack([left, right], axis=-1), drive=1.22), 0.88)


def sfx_tower_lock_and_steam_plume(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `tower_lock` (f=584) -> `steam_plume_full` (f=592..630):
    - Heavy concrete lock seat thud at f=584
    - Soft airy billowing white water-vapor steam rush blooming cleanly at f=592
    """
    t_lock = ev_time("tower_lock")
    t_full = ev_time("steam_plume_full")
    t_cut = ev_time("gnome_cut")
    dur_s = (t_cut - t_lock) + 0.12
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Lock thud at t=0 (f=584)
    sub_lock = np.sin(2.0 * math.pi * (62.0 * np.exp(-t * 16.0) + 42.0) * t).astype(np.float32) * env_ad(n, 0.004, 0.22, 1.5)
    mid_lock = bp_filter(rng.standard_normal(n).astype(np.float32), 200.0, 1200.0, order=3) * env_ad(n, 0.003, 0.11, 1.8)
    hi_lock = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 9200.0, order=2) * env_ad(n, 0.002, 0.045, 2.0)

    # Billowing white cooling-tower steam rush (soft, warm, airy — distinct from sharp high-pressure pipe jet!)
    bloom_t = max(0.06, t_full - t_lock)
    steam_rise = np.clip(t / bloom_t, 0.0, 1.0)
    steam_rise = steam_rise * steam_rise * (3.0 - 2.0 * steam_rise)
    steam_tail = np.clip((dur_s - t) / 0.16, 0.0, 1.0)
    steam_env = (steam_rise * steam_tail).astype(np.float32)
    billow_l = (0.82 + 0.18 * np.sin(2.0 * math.pi * 2.4 * t)).astype(np.float32)
    billow_r = (0.82 + 0.18 * np.sin(2.0 * math.pi * 2.1 * t + 1.3)).astype(np.float32)

    steam_sub = bp_filter(pink_noise(rng, n), 48.0, 90.0, order=2) * steam_env * 0.26
    steam_mid_l = bp_filter(pink_noise(rng, n), 240.0, 1650.0, order=2) * steam_env * billow_l
    steam_mid_r = bp_filter(pink_noise(rng, n), 260.0, 1750.0, order=2) * steam_env * billow_r
    steam_hi_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 10200.0, order=2) * steam_env * billow_l
    steam_hi_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4100.0, 10400.0, order=2) * steam_env * billow_r

    left = (0.72 * sub_lock + 0.42 * mid_lock + 0.24 * hi_lock + steam_sub + 0.56 * steam_mid_l + 0.42 * steam_hi_l) * 0.90
    right = (0.72 * sub_lock + 0.42 * mid_lock + 0.24 * hi_lock + steam_sub + 0.56 * steam_mid_r + 0.42 * steam_hi_r) * 1.06
    return normalize_peak(np.stack([left, right], axis=-1), 0.86)


# ==============================================================================
# 6. BEAT 3B — GNOME MACRO WHIP WHOOSH (f=631) & PELLET CRYSTAL CHIME (f=665)
# ==============================================================================

def sfx_camera_whip_whoosh(rng: np.random.Generator, dur_s: float = 0.24, pan_from: float = 0.55, pan_to: float = -0.45) -> np.ndarray:
    """
    3-Layer crisp camera whip whoosh for `gnome_cut` (f=631) and subtle beat cuts.
    Peak sits at 42% of `dur_s`, so we place start at `ev_time - 0.42 * dur_s`
    locking the kinetic apex directly onto the cut frame (`±1f`).
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(1e-4, dur_s)
    # Asymmetric whip envelope peaking at u=0.42
    apex = 0.42
    env = np.where(
        u <= apex,
        (np.maximum(0.0, u) / apex) ** 1.7,
        np.exp(-((np.maximum(0.0, u - apex) / 0.24) ** 1.6)),
    ).astype(np.float32)

    # Sub air-pocket punch (62 -> 42 Hz)
    f_sub = 66.0 - 24.0 * u
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * env

    # Mid swept wind body
    mid = bp_filter(pink_noise(rng, n), 240.0, 1850.0, order=3) * env

    # High crisp lens-whip air swish
    hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 11400.0, order=3) * (env ** 1.2)

    mono = 0.48 * sub + 0.64 * mid + 0.42 * hi
    pan_curve = np.linspace(pan_from, pan_to, n, dtype=np.float64)
    return pan_sweep_stereo(normalize_peak(mono, 0.84), pan_curve)


def sfx_pellet_crystal_chime(rng: np.random.Generator, dur_s: float = 0.95) -> np.ndarray:
    """
    3-Layer Foley for `pellet_glint` (f=665):
    Clean, magical crystal chime sparkle on the fingertip uranium fuel pellet:
    - Sub (40-80 Hz): Subtle warm resonant bloom (74 Hz) so it feels cinematic, not thin
    - Mid (200 Hz-2 kHz): Pure harmonic bell partials (880, 1318.5, 1760 Hz)
    - High (4-12 kHz): Sparkling crystal glint overtones (4186, 5274, 7040, 8800 Hz) + delicate stardust shimmer
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Sub warmth
    sub = np.sin(2.0 * math.pi * 74.0 * t).astype(np.float32) * env_ad(n, 0.008, 0.26, 1.4)

    # Mid crystal bell body
    mid = (
        0.52 * np.sin(2.0 * math.pi * 880.0 * t) * np.exp(-t / 0.34)
        + 0.44 * np.sin(2.0 * math.pi * 1318.51 * t + 0.2) * np.exp(-t / 0.28)
        + 0.38 * np.sin(2.0 * math.pi * 1760.0 * t + 0.6) * np.exp(-t / 0.24)
    ).astype(np.float32)

    # High crystalline glint sparkle (staggered micro-partials 4.1-9.5 kHz)
    hi_l = np.zeros(n, dtype=np.float64)
    hi_r = np.zeros(n, dtype=np.float64)
    sparkle_partials = [
        (4186.0, 0.000, 0.22, 0.44),
        (5274.0, 0.014, 0.20, 0.38),
        (6271.9, 0.032, 0.18, 0.30),
        (7040.0, 0.052, 0.16, 0.24),
        (8372.0, 0.075, 0.14, 0.18),
    ]
    for k, (freq, delay_s, dec_s, amp) in enumerate(sparkle_partials):
        td = np.maximum(0.0, t - delay_s)
        mask = (t >= delay_s).astype(np.float64)
        e = np.exp(-td / dec_s) * np.clip(td / 0.003, 0.0, 1.0) * mask
        hi_l += amp * np.sin(2.0 * math.pi * (freq - 2.5 * (k % 2)) * td) * e
        hi_r += amp * np.sin(2.0 * math.pi * (freq + 2.5 * ((k + 1) % 2)) * td + 0.4) * e

    glint_air = bp_filter(rng.standard_normal(n).astype(np.float32), 6200.0, 11800.0, order=3) * env_ad(n, 0.004, 0.09, 1.8)

    left = 0.28 * sub + 0.50 * mid + 0.62 * hi_l.astype(np.float32) + 0.14 * glint_air
    right = 0.28 * sub + 0.50 * mid + 0.62 * hi_r.astype(np.float32) + 0.14 * glint_air
    return normalize_peak(np.stack([left, right], axis=-1), 0.86)


# ==============================================================================
# 7. BEAT 4 — FENCE CLACK (f=742), ELECTRIC ARC ZIP (f=768) & TOWN POWER-UP (f=818)
# ==============================================================================

def sfx_fence_metallic_clack(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `fence_rise_start` (f=742):
    Crisp interlocking galvanized steel fence & pylon posts snapping upward into place.
    """
    dur_s = 0.62
    n = int(round(dur_s * SR))
    st = np.zeros((n, 2), dtype=np.float32)

    # 5 rapid staggered steel post lock-clacks sweeping across the yard perimeter
    hits = [
        (0.000, -0.52, 1.00, 1.00),
        (0.082, -0.26, 0.88, 1.08),
        (0.165, 0.04, 0.94, 0.96),
        (0.250, 0.30, 0.86, 1.12),
        (0.340, 0.56, 1.00, 0.92),
    ]
    for offset_s, pan, gain, pitch in hits:
        hlen = int(0.18 * SR)
        th = np.arange(hlen, dtype=np.float64) / SR

        sub_hit = np.sin(2.0 * math.pi * (68.0 * pitch * np.exp(-th * 22.0) + 46.0) * th).astype(np.float32) * env_ad(hlen, 0.002, 0.06, 1.8)
        mid_ring = (
            0.55 * np.sin(2.0 * math.pi * 620.0 * pitch * th) * np.exp(-th / 0.045)
            + 0.42 * np.sin(2.0 * math.pi * 1140.0 * pitch * th) * np.exp(-th / 0.032)
            + 0.30 * np.sin(2.0 * math.pi * 1790.0 * pitch * th) * np.exp(-th / 0.022)
        ).astype(np.float32)
        mid_snap = bp_filter(rng.standard_normal(hlen).astype(np.float32), 420.0, 1950.0, order=3) * env_ad(hlen, 0.001, 0.022, 2.0)
        hi_clink = bp_filter(rng.standard_normal(hlen).astype(np.float32), 4500.0, 11400.0, order=3) * env_ad(hlen, 0.0008, 0.018, 2.2)

        hit_mono = 0.52 * sub_hit + 0.58 * mid_ring + 0.48 * mid_snap + 0.46 * hi_clink
        add_stereo(st, pan_stereo(hit_mono, pan), offset_s, gain=gain)

    return normalize_peak(soft_clip(st, drive=1.2), 0.86)


def sfx_power_pulse_arc_zip(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `power_pulse_launch` (f=768 -> f=818):
    Stereo-panned high-voltage electric arc zip surging along overhead power lines from plant to town:
    - Sub (40-80 Hz): 60 Hz transformer surge pulse
    - Mid (200 Hz-2 kHz): Sweeping sawtooth/corona arc hum + modulated line buzz
    - High (4-12 kHz): Crisp high-voltage crackling plasma zip sweeping across stereo image
    """
    dur_s = (ev_time("town_power_on") - ev_time("power_pulse_launch")) + 0.06
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(1e-4, dur_s), 0.0, 1.0)

    # Sub: 60 Hz electromagnetic surge thump
    sub = np.sin(2.0 * math.pi * (60.0 + 18.0 * u) * t).astype(np.float32) * (0.45 + 0.55 * np.sin(math.pi * u)).astype(np.float32)

    # Mid: sweeping resonant high-voltage zip (300 -> 1850 Hz) + 120 Hz/240 Hz AC buzz
    f_zip = 320.0 * (5.2 ** u)
    ph_zip = 2.0 * math.pi * np.cumsum(f_zip) / SR
    ac_buzz = (
        0.50 * np.sin(2.0 * math.pi * 120.0 * t)
        + 0.35 * np.sin(2.0 * math.pi * 240.0 * t)
        + 0.25 * np.sin(2.0 * math.pi * 360.0 * t)
    ).astype(np.float32)
    zip_tone = soft_clip(np.sin(ph_zip).astype(np.float32), drive=2.2)
    mid = 0.52 * zip_tone + 0.44 * ac_buzz

    # High: sparkling corona arc crackles (4-12 kHz) gated by stochastic bursts
    raw_hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 11800.0, order=3)
    crackle_gate = (0.35 + 0.65 * (np.abs(np.sin(2.0 * math.pi * 48.0 * t + 1.2 * np.sin(2.0 * math.pi * 9.0 * t))) ** 2.2)).astype(np.float32)
    high = raw_hi * crackle_gate

    env = env_asr(n, 0.025, 0.06)
    mono = soft_clip((0.46 * sub + 0.56 * mid + 0.52 * high) * env, drive=1.28)
    # Sweeps decisively across the stereo field from generator/pylon toward suburban town
    pan_curve = np.linspace(-0.68, 0.72, n, dtype=np.float64)
    return pan_sweep_stereo(normalize_peak(mono, 0.90), pan_curve)


def sfx_town_power_up_hum(rng: np.random.Generator) -> np.ndarray:
    """
    3-Layer Foley for `town_power_on` (f=818 -> f=900):
    Warm triumphant substation transformer power-up hum + neighborhood relay switch-on:
    - Sub (40-80 Hz): Authoritative 60 Hz grid lock-in thump & warm bass swell
    - Mid (200 Hz-2 kHz): Breaker relay clunk + warm harmonic transformer chord (120, 180, 240, 300, 360 Hz)
    - High (4-12 kHz): Crisp multi-house streetlight/window switch-on sparkles across stereo L-C-R
    """
    dur_s = max(0.45, DURATION_S - ev_time("town_power_on") - 0.02)
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Relay breaker clunk right at f=818 (t=0)
    clunk_sub = np.sin(2.0 * math.pi * (72.0 * np.exp(-t * 20.0) + 52.0) * t).astype(np.float32) * env_ad(n, 0.003, 0.16, 1.5)
    clunk_mid = bp_filter(rng.standard_normal(n).astype(np.float32), 320.0, 1800.0, order=3) * env_ad(n, 0.002, 0.05, 2.0)
    clunk_hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4400.0, 11200.0, order=3) * env_ad(n, 0.001, 0.025, 2.2)

    # Warm triumphant transformer power-up swell (slight pitch-settle 56 Hz -> 60 Hz as grid synchronizes)
    sync_curve = 1.0 - np.exp(-t / 0.16)
    f_grid = 56.0 + 4.0 * sync_curve
    ph_grid = 2.0 * math.pi * np.cumsum(f_grid) / SR
    hum_env = env_asr(n, 0.08, 0.34)

    sub_hum = np.sin(ph_grid).astype(np.float32) * hum_env
    # Warm major-triad resonant overtones (60, 120, 180, 240, 300 Hz = fundamental, octave, 5th, 2oct, major 3rd!)
    mid_hum_l = (
        0.48 * np.sin(2.0 * ph_grid)
        + 0.34 * np.sin(3.0 * ph_grid + 0.15)
        + 0.26 * np.sin(4.0 * ph_grid + 0.30)
        + 0.22 * np.sin(5.0 * ph_grid + 0.45)
        + 0.14 * np.sin(6.0 * ph_grid + 0.60)
    ).astype(np.float32) * hum_env
    mid_hum_r = (
        0.48 * np.sin(2.0 * ph_grid + 0.08)
        + 0.34 * np.sin(3.0 * ph_grid + 0.28)
        + 0.26 * np.sin(4.0 * ph_grid + 0.44)
        + 0.22 * np.sin(5.0 * ph_grid + 0.62)
        + 0.14 * np.sin(6.0 * ph_grid + 0.80)
    ).astype(np.float32) * hum_env

    # Three suburban houses lighting up (Left, Center, Right) — crisp warm electrical relay sparkles
    st_houses = np.zeros((n, 2), dtype=np.float32)
    house_cues = [
        (0.02, -0.58, 4800.0),
        (0.11, 0.00, 5600.0),
        (0.20, 0.58, 6400.0),
    ]
    for delay_s, pan, sparkle_hz in house_cues:
        slen = int(0.28 * SR)
        ts = np.arange(slen, dtype=np.float64) / SR
        ping = (
            0.55 * np.sin(2.0 * math.pi * sparkle_hz * ts) * np.exp(-ts / 0.085)
            + 0.35 * np.sin(2.0 * math.pi * (sparkle_hz * 1.25) * ts) * np.exp(-ts / 0.065)
            + 0.30 * bp_filter(rng.standard_normal(slen).astype(np.float32), 4500.0, 10800.0, order=3) * env_ad(slen, 0.002, 0.025, 2.0)
        ).astype(np.float32)
        add_stereo(st_houses, pan_stereo(ping, pan), delay_s, gain=0.45)

    left = 0.62 * clunk_sub + 0.52 * clunk_mid + 0.34 * clunk_hi + 0.62 * sub_hum + 0.52 * mid_hum_l + st_houses[:, 0]
    right = 0.62 * clunk_sub + 0.52 * clunk_mid + 0.34 * clunk_hi + 0.62 * sub_hum + 0.52 * mid_hum_r + st_houses[:, 1]
    return normalize_peak(soft_clip(np.stack([left, right], axis=-1), drive=1.18), 0.90)


# ==============================================================================
# MASTER SFX BUS ASSEMBLY & VERIFICATION
# ==============================================================================

def build_sfx_array() -> np.ndarray:
    """Assemble the complete 15.0s 48 kHz stereo SFX stem synced ±1 frame to `C.EV`."""
    rng = np.random.default_rng(20260716)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # 0. Continuous suburban outdoor room-tone bed
    bus += synth_suburban_room_tone(rng)

    # 1. Beat 1A: rod_drop_start (f=12) -> rod_lock (f=68) -> core_glow_peak (f=78)
    rod_slide_dur = (ev_time("rod_lock") - ev_time("rod_drop_start")) + 0.04
    add_stereo(bus, sfx_rod_pneumatic_slide(rng, rod_slide_dur), ev_time("rod_drop_start"), gain=0.68)
    add_stereo(bus, sfx_rod_lock_clunk_and_core_hum(rng, 1.40), ev_time("rod_lock"), gain=0.82)

    # Subtle camera-glide whoosh into Beat 1B (f=91)
    w_1b = sfx_camera_whip_whoosh(rng, dur_s=0.22, pan_from=-0.35, pan_to=0.35)
    add_stereo(bus, w_1b, frame_time(C.BEATS["B1B_TWO_LOOPS"][0]) - 0.09, gain=0.30)

    # 2. Beat 1B: turbine_spin_up (f=105)
    add_stereo(bus, sfx_turbine_boil_and_whine(rng, dur_s=1.95), ev_time("turbine_spin_up"), gain=0.66)

    # 3. Beat 1C: pipe_burst_start (f=200..282), dome_drop_start (f=240) -> dome_slam (f=278)
    add_stereo(bus, sfx_pipe_burst_and_steam_jet(rng), ev_time("pipe_burst_start"), gain=0.76)
    add_stereo(bus, sfx_dome_drop_whoosh(rng), ev_time("dome_drop_start"), gain=0.72)
    add_stereo(bus, sfx_dome_slam_impact(rng, dur_s=1.45), ev_time("dome_slam"), gain=0.96)

    # Subtle transition whoosh into Beat 2 Cherenkov pool (f=346)
    w_b2 = sfx_camera_whip_whoosh(rng, dur_s=0.24, pan_from=0.35, pan_to=-0.45)
    add_stereo(bus, w_b2, frame_time(C.BEATS["B2_CHERENKOV"][0]) - 0.10, gain=0.34)

    # 4. Beat 2: pool_rack_start (f=360) -> pool_splash_glow (f=420) -> cherenkov_peak (f=465..525)
    add_stereo(bus, sfx_pool_hoist(rng), ev_time("pool_rack_start"), gain=0.58)
    add_stereo(bus, sfx_pool_splash_and_cherenkov(rng), ev_time("pool_splash_glow"), gain=0.78)

    # 5. Beat 3A: tower_rise_start (f=528) -> tower_lock (f=584) -> steam_plume_full (f=592)
    add_stereo(bus, sfx_tower_rise_rumble(rng), ev_time("tower_rise_start"), gain=0.74)
    add_stereo(bus, sfx_tower_lock_and_steam_plume(rng), ev_time("tower_lock"), gain=0.72)

    # 6. Beat 3B: gnome_cut (f=631) & pellet_glint (f=665)
    # Peak of 0.24s whip sits at +0.10s, so starting at gnome_cut - 0.10s hits the exact cut frame!
    w_gnome = sfx_camera_whip_whoosh(rng, dur_s=0.24, pan_from=0.60, pan_to=-0.50)
    add_stereo(bus, w_gnome, ev_time("gnome_cut") - 0.10, gain=0.64)
    add_stereo(bus, sfx_pellet_crystal_chime(rng, dur_s=0.95), ev_time("pellet_glint"), gain=0.74)

    # Subtle pullback whoosh into Beat 4 (f=736)
    w_b4 = sfx_camera_whip_whoosh(rng, dur_s=0.22, pan_from=-0.30, pan_to=0.30)
    add_stereo(bus, w_b4, frame_time(C.BEATS["B4_TOWN_GRID"][0]) - 0.09, gain=0.32)

    # 7. Beat 4: fence_rise_start (f=742) -> power_pulse_launch (f=768) -> town_power_on (f=818)
    add_stereo(bus, sfx_fence_metallic_clack(rng), ev_time("fence_rise_start"), gain=0.68)
    add_stereo(bus, sfx_power_pulse_arc_zip(rng), ev_time("power_pulse_launch"), gain=0.76)
    add_stereo(bus, sfx_town_power_up_hum(rng), ev_time("town_power_on"), gain=0.80)

    # Clean sub-sonic high-pass (26 Hz) + peak ceiling guard + 8 ms anti-click micro-fades
    bus = hp_filter(bus, 26.0, order=2)
    pk = float(np.max(np.abs(bus)))
    if pk > 0.88:
        bus *= 0.88 / pk

    micro = int(round(0.008 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    return bus.astype(np.float32)


def verify_sfx(path: Path) -> None:
    info = sf.info(str(path))
    assert info.samplerate == SR, f"Expected {SR} Hz, got {info.samplerate}"
    assert info.channels == CHANNELS, f"Expected {CHANNELS} ch, got {info.channels}"
    assert info.frames == TOTAL_SAMPLES, f"Expected {TOTAL_SAMPLES} frames, got {info.frames}"
    assert info.subtype == "PCM_16", f"Expected PCM_16, got {info.subtype}"
    assert abs(info.duration - DURATION_S) < 1e-6, f"Expected {DURATION_S}s, got {info.duration}"

    with wave.open(str(path), "rb") as wf:
        assert wf.getframerate() == SR and wf.getnchannels() == CHANNELS and wf.getsampwidth() == 2

    y, _ = sf.read(str(path), dtype="float32")
    assert np.isfinite(y).all(), "Non-finite samples detected in sfx_stem.wav"
    pk = float(np.max(np.abs(y)))
    rms = float(np.sqrt(np.mean(y.astype(np.float64) ** 2)))
    assert 0.015 < rms < 0.45 and pk <= 0.92, f"Unexpected level: rms={rms:.4f}, peak={pk:.4f}"
    print(
        f"[SFX] Verified {path.name}: {SR} Hz {CHANNELS}ch PCM_16, "
        f"{TOTAL_SAMPLES} samples ({DURATION_S:.2f}s), rms={rms:.4f}, peak={pk:.4f}"
    )


def build_sfx() -> Path:
    """Build, write, and verify `audio/output/sfx_stem.wav`, returning its Path."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = build_sfx_array()
    sf.write(str(SFX_STEM_PATH), stem, SR, subtype="PCM_16")
    verify_sfx(SFX_STEM_PATH)
    return SFX_STEM_PATH


if __name__ == "__main__":
    build_sfx()
