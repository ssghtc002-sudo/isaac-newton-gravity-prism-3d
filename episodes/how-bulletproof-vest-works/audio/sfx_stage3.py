"""
sfx_stage3.py — Beat 6 Comedy Payoff & Camera Cut Foley Synthesis for `how-bulletproof-vest-works`:
Blunt vest ribcage punch, leather glove reach, metallic slug pluck, comedic dry-throat bullet gulp,
muffled internal belly blast, comical mouth smoke puff, quirky puzzled smile sting, and whooshes.
"""
from __future__ import annotations

import math

import numpy as np

from sfx_dsp import (
    SR,
    butter_sos,
    load_sample_wav,
    make_env,
    pan_dynamic,
    pan_stereo,
    safe_pow,
    soft_sat,
    stereo_widen,
    swept_sine,
)


def synth_ribcage_vest_punch(rng: np.random.Generator) -> np.ndarray:
    """Heavy blunt ribcage vest punch (`defender_punch=1218`) + sharp tactical breath/cloth jolt."""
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
    """Tactile matte-leather tactical glove creak & sleeve reach rustle (`slug_reach_start=1288`)."""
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
    """Crisp metallic copper pinch *plink* (`slug_pluck=1336`)."""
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


def synth_bullet_swallow_gulp(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 6B Comedic Dry-Throat Bullet Gulp (`slug_swallow=1404`, 23.38s):
    Two-stage vocal-tract formant sweep (`420 -> 180 Hz`) + wet palate/glottal click + resonant throat thump.
    """
    dur = 0.42
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Stage 1 (0.00..0.13s): brief pre-swallow glottal squeeze up into 420 Hz
    s1_env = np.exp(-((t - 0.055) / 0.036) ** 2)
    f_s1 = 270.0 + 150.0 * np.clip(t / 0.085, 0.0, 1.0)
    p_s1 = 2.0 * math.pi * np.cumsum(f_s1) / SR
    stage1 = (0.55 * np.sin(p_s1) + 0.28 * np.sin(2.0 * p_s1 + 0.4)) * s1_env

    # Stage 2 (0.10..0.34s): unmistakable comedic resonant GULP formant drop (420 -> 180 Hz)
    g_t = np.maximum(0.0, t - 0.095)
    g_mask = (t >= 0.095).astype(np.float64)
    g_u = np.clip(g_t / 0.23, 0.0, 1.0)
    f_form1 = 420.0 - 240.0 * safe_pow(g_u, 0.62)
    f_form2 = 860.0 - 520.0 * safe_pow(g_u, 0.58)
    f_form3 = 1420.0 - 820.0 * safe_pow(g_u, 0.55)
    p1 = 2.0 * math.pi * np.cumsum(f_form1) / SR
    p2 = 2.0 * math.pi * np.cumsum(f_form2) / SR
    p3 = 2.0 * math.pi * np.cumsum(f_form3) / SR
    g_env = g_mask * safe_pow(np.sin(math.pi * np.clip(g_u, 0.0, 1.0)), 0.85) * np.exp(-g_t / 0.145)
    stage2 = (0.86 * np.sin(p1) + 0.44 * np.sin(p2) + 0.20 * np.sin(p3)) * g_env

    # Resonant heavy-slug throat thump dropping down the gullet
    th_t = np.maximum(0.0, t - 0.135)
    th_mask = (t >= 0.135).astype(np.float64)
    thump_f = 158.0 - 80.0 * np.clip(th_t / 0.11, 0.0, 1.0)
    thump = np.sin(2.0 * math.pi * np.cumsum(thump_f) / SR) * th_mask * np.exp(-th_t / 0.052) * 0.72

    # Wet epiglottis / saliva clicks + micro-bubbles
    clicks = np.zeros(n, dtype=np.float64)
    for tk, fc, tau, amp in (
        (0.042, 1680.0, 0.0055, 0.42),
        (0.105, 2450.0, 0.0045, 0.64),
        (0.158, 1920.0, 0.0050, 0.48),
        (0.215, 2860.0, 0.0040, 0.28),
    ):
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.022 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            burst = (
                np.sin(2.0 * math.pi * fc * tw) * 0.65
                + butter_sos(rng.standard_normal(wlen), "band", (1100.0, 4200.0), order=2) * 0.55
            )
            clicks[ik : ik + wlen] += burst * np.exp(-tw / tau) * amp

    throat_air = butter_sos(rng.standard_normal(n), "band", (320.0, 1650.0), order=3) * (s1_env * 0.22 + g_env * 0.34)
    mono = soft_sat((stage1 + stage2 + thump + clicks + throat_air) * 1.15, drive=1.45) * make_env(n, 0.004, 0.055)
    return pan_stereo(mono, pan=0.06)


def synth_internal_belly_blast(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 6C Iconic Muffled Internal Belly *THOOM-BWOOM!* (`belly_blast=1434`, 23.88s):
    Deep lowpassed `45-160 Hz` internal torso explosion thump + heavily-muffled `cc0_sub_braam`
    + quick muted Kevlar vest fabric/gear bulge rattle (strictly muffled INSIDE his body!).
    """
    dur = 0.86
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # 1. Deep internal pressure *THOOM-BWOOM!* dual-pulse body cavity thump (45-160 Hz)
    thoom = swept_sine(148.0, 46.0, dur, curve=0.22) * np.exp(-t / 0.145) * 1.22
    b2_t = np.maximum(0.0, t - 0.048)
    b2_mask = (t >= 0.048).astype(np.float64)
    bwoom_f = 104.0 - 52.0 * safe_pow(np.clip(b2_t / 0.34, 0.0, 1.0), 0.45)
    bwoom = np.sin(2.0 * math.pi * np.cumsum(bwoom_f) / SR) * b2_mask * np.exp(-b2_t / 0.21) * 0.86
    cavity_res = np.sin(2.0 * math.pi * 116.0 * t) * np.exp(-t / 0.088) * 0.42
    blast_low = butter_sos(rng.standard_normal(n), "band", (45.0, 160.0), order=4) * np.exp(-t / 0.13) * 1.15

    # 2. Heavily muffled internal detonation body (rolled off hard above 340 Hz -> INSIDE body!)
    muffled_mid = butter_sos(rng.standard_normal(n), "band", (130.0, 340.0), order=4) * np.exp(-t / 0.072) * 0.46

    # 3. Quick muted tactical vest fabric bulge & buckle rattle on torso expansion
    v_t = np.maximum(0.0, t - 0.022)
    v_mask = (t >= 0.022).astype(np.float64)
    vest_bulge = butter_sos(rng.standard_normal(n), "band", (520.0, 2400.0), order=3) * v_mask * np.exp(-v_t / 0.068) * 0.22
    rattle = np.zeros(n, dtype=np.float64)
    for tk, fc in ((0.045, 1650.0), (0.092, 2120.0), (0.148, 1480.0)):
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.018 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            rattle[ik : ik + wlen] += (
                butter_sos(rng.standard_normal(wlen), "band", (1200.0, 3200.0), order=2) * 0.6
                + np.sin(2.0 * math.pi * fc * tw) * 0.35
            ) * np.exp(-tw / 0.006) * 0.16

    mono = (thoom + bwoom + cavity_res + blast_low + muffled_mid + vest_bulge + rattle).astype(np.float32)
    stereo = stereo_widen(pan_stereo(mono, pan=0.02), width=1.16, haas_ms=0.0)

    # 4. Subtle heavily-lowpassed `cc0_sub_braam.wav` internal rumble (strictly <= 165 Hz!)
    braam = load_sample_wav("cc0_sub_braam.wav", align_transient=True)
    nb = min(n, len(braam))
    tb = np.arange(nb, dtype=np.float64) / SR
    braam_muffled = butter_sos(braam[:nb], "low", 165.0, order=4)
    braam_env = make_env(nb, 0.004, min(0.24, dur * 0.30)) * np.exp(-tb / 0.26)
    stereo[:nb] += (braam_muffled * braam_env[:, None].astype(np.float32)) * 0.52

    stereo = soft_sat(stereo * 1.12, drive=1.70) * make_env(n, 0.002, 0.14)[:, None].astype(np.float32)
    return stereo


def synth_mouth_smoke_puff(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 6C Comical Little Airy *pffft* Lip Smoke Puff (`smoke_puff=1444`, 24.05s):
    Soft lip-plosive release + bandpassed `900-4500 Hz` airy breath with quick comedic pitch drop.
    """
    dur = 0.38
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / dur, 0.0, 1.0)

    # Soft labial *p-* lip release pop
    lip_pop = (
        swept_sine(350.0, 135.0, dur, curve=0.32) * np.exp(-t / 0.013) * 0.34
        + butter_sos(rng.standard_normal(n), "band", (580.0, 2300.0), order=2) * np.exp(-t / 0.011) * 0.42
    )

    # Main comical airy *ffft* breath stream (900-4500 Hz)
    puff_env = safe_pow(np.clip(u / 0.12, 0.0, 1.0), 0.65) * np.exp(-t / 0.092)
    air_puff = butter_sos(rng.standard_normal(n), "band", (900.0, 4500.0), order=3) * puff_env * 0.96

    # Subtle comical falling-pitch breath whistle (`1620 -> 710 Hz`) with delicate lip flutter
    flutter = 0.86 + 0.14 * np.sin(2.0 * math.pi * 29.0 * t)
    whistle = swept_sine(1620.0, 710.0, dur, curve=0.68) * puff_env * flutter * 0.19

    mono = soft_sat((lip_pop + air_puff + whistle) * 1.15, drive=1.18) * make_env(n, 0.0025, 0.070)
    return pan_stereo(mono, pan=0.10)


def synth_confused_smile_sting(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 6D Playful Quirky Puzzled Chord Resolve (`confused_smile=1505`, 25.07s):
    Subtle plucked marimba/pizzicato `Dmaj7(sus2)` staggered comedic resolve (`D4 -> E4 -> A4 -> C#5/E5`).
    """
    dur = 0.96
    n = int(round(dur * SR))
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # Staggered quirky D-major-7th / sus2 puzzled-eyebrow arpeggio (fits D-major BGM seamlessly)
    notes = (
        (0.000, 293.66, 0.34, -0.24, 0.42, False),  # D4 root
        (0.064, 329.63, 0.36, -0.08, 0.44, False),  # E4 quirky sus2 tension
        (0.128, 440.00, 0.38, +0.10, 0.40, False),  # A4 bright fifth
        (0.208, 554.37, 0.56, +0.24, 0.48, True),   # C#5 playful maj7 eyebrow tilt!
        (0.224, 659.25, 0.52, +0.14, 0.30, True),   # E5 airy sus2 top shimmer
    )
    for t0, f_hz, tau, pan, amp, bend_up in notes:
        i0 = int(round(t0 * SR))
        if i0 >= n:
            continue
        wlen = n - i0
        tw = np.arange(wlen, dtype=np.float64) / SR
        if bend_up:
            # Tiny playful upward eyebrow-raise pitch scoop (-1.6% -> 0% over 26ms)
            f_inst = f_hz * (1.0 - 0.016 * np.exp(-tw / 0.018))
            ph = 2.0 * math.pi * np.cumsum(f_inst) / SR
        else:
            ph = 2.0 * math.pi * f_hz * tw

        # Warm woody marimba + pizzicato string pluck body
        body = (
            1.00 * np.sin(ph) * np.exp(-tw / tau)
            + 0.30 * np.sin(2.0 * ph + 0.2) * np.exp(-tw / (tau * 0.38))
            + 0.14 * np.sin(3.0 * ph) * np.exp(-tw / (tau * 0.16))
        )
        pluck_snap = (
            butter_sos(rng.standard_normal(wlen), "band", (1800.0, 6200.0), order=2)
            * np.exp(-tw / 0.0045)
            * 0.24
        )
        note_sig = (body + pluck_snap) * make_env(wlen, 0.0018, 0.08) * amp
        ang = (pan + 1.0) * (math.pi * 0.25)
        left[i0:] += note_sig * math.cos(ang)
        right[i0:] += note_sig * math.sin(ang)

    stereo = np.stack([left, right], axis=-1).astype(np.float32)
    stereo = soft_sat(stereo * 1.08, drive=1.15) * make_env(n, 0.002, 0.18)[:, None].astype(np.float32)
    return stereo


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
