"""
sfx_stage3.py — Beat 6 Payoff & Camera Cut Foley Synthesis for `how-bulletproof-vest-works`:
Blunt vest ribcage punch, leather glove reach, metallic slug pluck,
martial-arts wrist flick + coin-zip Doppler ping, finale bass swell, and transition whooshes.
"""
from __future__ import annotations

import math

import numpy as np

from sfx_dsp import (
    SR,
    butter_sos,
    make_env,
    pan_dynamic,
    pan_stereo,
    safe_pow,
    soft_sat,
    stereo_widen,
    swept_sine,
)


def synth_ribcage_vest_punch(rng: np.random.Generator) -> np.ndarray:
    """Heavy blunt ribcage vest punch (`defender_punch=1272`) + sharp tactical breath/cloth jolt."""
    dur = 0.50
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    sub = (
        swept_sine(112.0, 42.0, dur, curve=0.26) * np.exp(-t / 0.098) * 1.18
        + butter_sos(rng.standard_normal(n), "band", (40.0, 98.0), order=3) * np.exp(-t / 0.078) * 0.70
    )

    chest_res = np.sin(2.0 * math.pi * 168.0 * t) * np.exp(-t / 0.048) * 0.36
    mid = chest_res + butter_sos(rng.standard_normal(n), "band", (175.0, 820.0), order=3) * np.exp(-t / 0.044) * 0.92

    cloth_hit = butter_sos(rng.standard_normal(n), "band", (1900.0, 8200.0), order=2) * np.exp(-t / 0.025) * 0.48
    rustle_t = np.maximum(0.0, t - 0.085)
    rustle_mask = (t >= 0.085).astype(np.float64)
    rustle = (
        butter_sos(rng.standard_normal(n), "band", (850.0, 5200.0), order=2)
        * rustle_mask
        * np.exp(-rustle_t / 0.15)
        * 0.28
    )

    mono = soft_sat((sub + mid + cloth_hit + rustle) * 1.18, drive=1.65) * make_env(n, 0.0008, 0.10)
    return pan_stereo(mono, pan=0.12)


def synth_leather_glove_reach(rng: np.random.Generator) -> np.ndarray:
    """Tactile matte-leather tactical glove creak & sleeve reach rustle (`slug_reach_start=1345`)."""
    dur = 0.72
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / dur, 0.0, 1.0)
    env = safe_pow(np.sin(math.pi * u), 1.35)

    cloth = butter_sos(rng.standard_normal(n), "band", (520.0, 3600.0), order=2) * env * 0.22

    creak = np.zeros(n, dtype=np.float64)
    for k in range(9):
        tk = 0.10 + k * 0.055 + rng.uniform(-0.01, 0.01)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.024 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_c = 540.0 + k * 48.0
            creak[ik : ik + wlen] += np.sin(2.0 * math.pi * f_c * tw) * np.exp(-tw / 0.008) * 0.14

    mono = (cloth + butter_sos(creak, "band", (400.0, 2400.0), order=2)) * make_env(n, 0.04, 0.08)
    return pan_stereo(mono.astype(np.float32), pan=0.14)


def synth_slug_pluck_plink(rng: np.random.Generator) -> np.ndarray:
    """Crisp metallic copper pinch *plink* (`slug_pluck=1400`)."""
    dur = 0.32
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    pop = swept_sine(155.0, 88.0, dur, curve=0.45) * np.exp(-t / 0.018) * 0.44
    grip = butter_sos(rng.standard_normal(n), "band", (520.0, 3100.0), order=3) * np.exp(-t / 0.020) * 0.68
    tug_t = np.maximum(0.0, t - 0.015)
    tug_mask = (t >= 0.015).astype(np.float64)
    unhook = butter_sos(rng.standard_normal(n), "band", (1500.0, 5800.0), order=3) * tug_mask * np.exp(-tug_t / 0.010) * 0.74

    cu_t = np.maximum(0.0, t - 0.014)
    cu_mask = (t >= 0.014).astype(np.float64)
    copper_plink = cu_mask * (
        np.sin(2.0 * math.pi * 3280.0 * cu_t) * np.exp(-cu_t / 0.048) * 0.52
        + np.sin(2.0 * math.pi * 5460.0 * cu_t) * np.exp(-cu_t / 0.032) * 0.38
        + np.sin(2.0 * math.pi * 8120.0 * cu_t) * np.exp(-cu_t / 0.020) * 0.24
        + np.sin(2.0 * math.pi * 10640.0 * cu_t) * np.exp(-cu_t / 0.012) * 0.14
    )
    plink_tick = butter_sos(rng.standard_normal(n), "band", (5200.0, 12500.0), order=3) * cu_mask * np.exp(-cu_t / 0.0030) * 0.56

    mono = soft_sat((pop + grip + unhook + copper_plink + plink_tick) * 1.18, drive=1.45) * make_env(n, 0.0008, 0.045)
    return pan_stereo(mono, pan=0.18)


def synth_slug_flick_coin_zip(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 6C Heroic Flick (`slug_flick=1460`, 24.32s):
    Sharp martial-arts wrist-snap whoosh + spinning metallic coin-zip *ping* (`+0.25 -> -0.95` Doppler).
    """
    dur = 0.74
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / dur, 0.0, 1.0)

    wrist_sub = swept_sine(165.0, 54.0, dur, curve=0.30) * np.exp(-t / 0.052) * 0.68
    wrist_whip_env = safe_pow(np.sin(math.pi * np.clip(u / 0.42, 0.0, 1.0)), 1.35) * (u <= 0.42)
    wrist_whoosh = (
        butter_sos(rng.standard_normal(n), "band", (280.0, 3800.0), order=3) * wrist_whip_env * 0.92
        + butter_sos(rng.standard_normal(n), "band", (1800.0, 7600.0), order=3) * np.exp(-t / 0.009) * 0.80
    )

    coin_ping = (
        np.sin(2.0 * math.pi * 4480.0 * t) * np.exp(-t / 0.058) * 0.56
        + np.sin(2.0 * math.pi * 7120.0 * t) * np.exp(-t / 0.038) * 0.40
        + np.sin(2.0 * math.pi * 10280.0 * t) * np.exp(-t / 0.022) * 0.24
    )

    spin_mod = 0.55 + 0.45 * np.sin(2.0 * math.pi * np.cumsum(34.0 - 12.0 * u) / SR)
    flyby_bell = safe_pow(np.sin(math.pi * np.clip(u / 0.85, 0.0, 1.0)), 1.15) * (u <= 0.85) * np.exp(-t / 0.34)
    doppler_curve = 1.0 / (1.0 + np.exp((t - 0.18) / 0.055))
    f_zip1 = 2350.0 + 2450.0 * doppler_curve
    f_zip2 = 3650.0 + 3650.0 * doppler_curve
    p_zip1 = 2.0 * math.pi * np.cumsum(f_zip1) / SR
    p_zip2 = 2.0 * math.pi * np.cumsum(f_zip2) / SR
    coin_zip = (
        0.34 * np.sin(p_zip1)
        + 0.20 * np.sin(p_zip2)
        + 0.32 * butter_sos(rng.standard_normal(n), "band", (2800.0, 11200.0), order=2)
    ) * spin_mod * flyby_bell

    mono = soft_sat((wrist_sub + wrist_whoosh + coin_ping + coin_zip) * 1.18, drive=1.5) * make_env(n, 0.0005, 0.08)
    pan_curve = 0.25 + (-0.95 - 0.25) * safe_pow(np.clip(u / 0.68, 0.0, 1.0), 0.78)
    return pan_dynamic(mono, pan_curve)


def synth_heroic_closeup_boom(rng: np.random.Generator, dur_s: float = 0.85) -> np.ndarray:
    """Subtle heroic cinema bass boom rise on the final close-up (`EV['slug_flick'] + 45` = f=1505, 25.07s)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    swell = safe_pow(np.sin(math.pi * safe_pow(u, 0.62)), 1.35) * np.exp(-t / max(0.55, dur_s * 0.72))
    sub_boom = (
        swept_sine(49.0, 73.42, dur_s, curve=0.65) * 0.48
        + np.sin(2.0 * math.pi * 55.0 * t) * np.exp(-t / min(0.55, dur_s * 0.50)) * 0.34
    ) * swell
    air_warmth = butter_sos(rng.standard_normal(n), "band", (55.0, 240.0), order=2) * swell * 0.20

    mono = soft_sat((sub_boom + air_warmth) * 0.95, drive=1.25) * make_env(
        n, min(0.08, dur_s * 0.14), min(0.32, dur_s * 0.40)
    )
    return stereo_widen(pan_stereo(mono, pan=0.0), width=1.18, haas_ms=0.0)


def synth_transition_whoosh(
    rng: np.random.Generator,
    dur_s: float = 0.28,
    pan_from: float = -0.35,
    pan_to: float = 0.35,
) -> np.ndarray:
    """Clean, subtle camera-cut air polish whoosh."""
    n = max(4, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    env = safe_pow(np.sin(math.pi * u), 1.6)
    air = butter_sos(rng.standard_normal(n), "band", (220.0, 1750.0), order=2) * env * 0.30
    return pan_dynamic(air, np.linspace(pan_from, pan_to, n, dtype=np.float64))


def synth_cheeky_wink_sparkle(rng: np.random.Generator) -> np.ndarray:
    """Crisp crystalline wink twinkle + subtle blink pop on Beat 6C close-up (`f=1506`, 25.08s)."""
    dur = 0.42
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    pop = swept_sine(680.0, 1280.0, dur, curve=0.35) * np.exp(-t / 0.016) * 0.28
    # D-major crystalline high fifth shimmer (D6=1174.7Hz -> A6=1760Hz -> F#7=2960Hz)
    shimmer = (
        np.sin(2.0 * math.pi * 1174.66 * t) * np.exp(-t / 0.14) * 0.36
        + np.sin(2.0 * math.pi * 1760.00 * t) * np.exp(-t / 0.11) * 0.30
        + np.sin(2.0 * math.pi * 2959.96 * t) * np.exp(-t / 0.075) * 0.24
        + np.sin(2.0 * math.pi * 4698.64 * t) * np.exp(-t / 0.045) * 0.16
    )
    air_tick = butter_sos(rng.standard_normal(n), "band", (4200.0, 11500.0), order=2) * np.exp(-t / 0.006) * 0.20
    mono = soft_sat((pop + shimmer + air_tick) * 1.05, drive=1.15) * make_env(n, 0.002, 0.09)
    return pan_stereo(mono, pan=0.16)
