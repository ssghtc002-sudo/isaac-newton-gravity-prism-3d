"""
sfx_stage2.py — Beat 3–5 Foley Synthesis for `how-bulletproof-vest-works`:
Pneumatic 6-layer split, 4 HUD label ticks, lock settle, progressive Kevlar fiber rips,
`cc0_sub_braam` copper mushroom crush, catch-net cable groan, trauma foam whoomp & dead stop.
"""
from __future__ import annotations

import math

import numpy as np

from sfx_dsp import (
    SR, add_event, butter_sos, load_sample_wav, make_env, pan_stereo, safe_pow, soft_sat, swept_sine,
)


def synth_layers_pneumatic_split(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Precision pneumatic servo slide + 6-layer ballistic fabric fan-out (`306..385`)."""
    total_dur = dur_s + 0.28
    n = max(4, int(round(total_dur * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    stereo = np.zeros((n, 2), dtype=np.float32)

    valve_puff = butter_sos(rng.standard_normal(n), "band", (1600.0, 7800.0), order=2) * np.exp(-t / 0.065) * 0.34
    servo_env = safe_pow(np.sin(math.pi * np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)), 1.25) * (t <= dur_s)
    servo_whir = (
        swept_sine(210.0, 460.0, total_dur, curve=0.72) * 0.20
        + swept_sine(420.0, 920.0, total_dur, curve=0.72) * 0.11
    ) * servo_env
    add_event(stereo, pan_stereo((valve_puff + servo_whir).astype(np.float32), pan=0.0), 0.0, gain=0.75)

    n_layers = 6
    for i in range(n_layers):
        t0 = (i / float(n_layers)) * (dur_s * 0.44)
        seg_dur = dur_s * 0.56 + 0.16
        ns = max(4, int(round(seg_dur * SR)))
        ts = np.arange(ns, dtype=np.float64) / SR
        us = ts / max(seg_dur, 1e-6)

        env = safe_pow(np.sin(math.pi * np.clip(us, 0.0, 1.0)), 1.45)
        f_lo = 280.0 + i * 60.0
        f_hi = 1280.0 + i * 260.0
        glide = butter_sos(rng.standard_normal(ns), "band", (f_lo, f_hi), order=3) * env * 0.50
        sheen = butter_sos(rng.standard_normal(ns), "band", (4000.0, 9200.0), order=2) * env * 0.18
        body = swept_sine(115.0 + i * 18.0, 178.0 + i * 24.0, seg_dur, curve=0.8) * env * 0.16

        detent_t = seg_dur * 0.80
        dt = np.maximum(0.0, ts - detent_t)
        mask = (ts >= detent_t).astype(np.float64)
        detent = mask * (
            np.sin(2.0 * math.pi * (880.0 + i * 155.0) * dt) * np.exp(-dt / 0.015) * 0.26
            + butter_sos(rng.standard_normal(ns), "band", (2200.0, 5800.0), order=2) * np.exp(-dt / 0.007) * 0.22
        )

        pan_val = -0.56 + (i / 5.0) * 1.12
        ev = pan_stereo((glide + sheen + body + detent).astype(np.float32), pan=pan_val)
        add_event(stereo, ev, t0, gain=0.72)

    stereo *= make_env(n, 0.02, 0.12)[:, None].astype(np.float32)
    return stereo


def synth_hud_label_ticks(rng: np.random.Generator, n_labels: int = 4) -> np.ndarray:
    """4 crisp staggered crystalline tech ticks (`labels_appear=355` + `0, 55, 110, 165 ms`)."""
    spacing_s = 0.055
    tail_s = 0.16
    dur = spacing_s * max(1, n_labels - 1) + tail_s
    n = max(4, int(round(dur * SR)))
    stereo = np.zeros((n, 2), dtype=np.float32)

    base_freqs = (1174.66, 1479.98, 1760.00, 2349.32)
    for i in range(n_labels):
        t0 = i * spacing_s
        seg_dur = 0.11
        ns = int(round(seg_dur * SR))
        ts = np.arange(ns, dtype=np.float64) / SR
        f0 = base_freqs[i % len(base_freqs)]

        pop_body = swept_sine(360.0 + i * 45.0, 620.0 + i * 60.0, seg_dur, curve=0.45) * np.exp(-ts / 0.0065) * 0.34
        tick = butter_sos(rng.standard_normal(ns), "band", (4600.0, 12200.0), order=3) * np.exp(-ts / 0.0020) * 0.55
        crystal = (
            np.sin(2.0 * math.pi * f0 * ts) * np.exp(-ts / 0.026) * 0.42
            + np.sin(2.0 * math.pi * (f0 * 2.0) * ts) * np.exp(-ts / 0.012) * 0.20
            + np.sin(2.0 * math.pi * (f0 * 3.0) * ts) * np.exp(-ts / 0.006) * 0.09
        )
        mono = (pop_body + tick + crystal) * make_env(ns, 0.0004, 0.025)
        pan_val = -0.48 + (i / max(1, n_labels - 1)) * 0.96
        add_event(stereo, pan_stereo(mono.astype(np.float32), pan=pan_val), t0, gain=0.88)

    return stereo


def synth_layers_lock_settle(rng: np.random.Generator, slide_dur_s: float) -> np.ndarray:
    """Precision pneumatic slide-in (`f=540..582`) + crisp mechanical detent lock at `layers_settle_impact=582`."""
    total_dur = slide_dur_s + 0.16
    n = max(4, int(round(total_dur * SR)))
    t = np.arange(n, dtype=np.float64) / SR

    u_slide = np.clip(t / max(slide_dur_s, 1e-6), 0.0, 1.0)
    slide_env = safe_pow(np.sin(math.pi * u_slide), 1.35) * (t <= slide_dur_s)
    air_glide = butter_sos(rng.standard_normal(n), "band", (240.0, 1550.0), order=3) * slide_env * 0.42
    servo_down = swept_sine(390.0, 210.0, total_dur, curve=0.8) * slide_env * 0.16

    dt = np.maximum(0.0, t - slide_dur_s)
    mask = (t >= slide_dur_s).astype(np.float64)
    lock_sub = mask * swept_sine(165.0, 62.0, total_dur, curve=0.4) * np.exp(-dt / 0.028) * 0.52
    lock_clack = mask * (
        np.sin(2.0 * math.pi * 1380.0 * dt) * np.exp(-dt / 0.012) * 0.30
        + np.sin(2.0 * math.pi * 3420.0 * dt) * np.exp(-dt / 0.007) * 0.22
        + butter_sos(rng.standard_normal(n), "band", (1800.0, 7200.0), order=2) * np.exp(-dt / 0.006) * 0.44
    )

    mono = soft_sat((air_glide + servo_down + lock_sub + lock_clack) * 1.15, drive=1.4) * make_env(n, 0.02, 0.05)
    return pan_stereo(mono, pan=0.0)


def synth_layer_tear(
    rng: np.random.Generator,
    layer_idx: int,
    dur_s: float,
    pan: float,
) -> np.ndarray:
    """3 escalating high-tension ballistic fiber rip/snap bursts (`hit_l1=628`, `hit_l2=706`, `hit_l3=786`)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    sub_f0 = {1: 98.0, 2: 88.0, 3: 78.0}[layer_idx]
    sub_f1 = {1: 56.0, 2: 48.0, 3: 41.0}[layer_idx]
    sub_amp = {1: 0.62, 2: 0.80, 3: 0.98}[layer_idx]
    sub = (
        swept_sine(sub_f0, sub_f1, dur_s, curve=0.40) * np.exp(-t / (0.065 + 0.028 * layer_idx)) * sub_amp
        + butter_sos(rng.standard_normal(n), "band", (42.0, 95.0), order=3) * np.exp(-t / 0.065) * (0.25 * layer_idx)
    )

    rip_env = make_env(n, 0.005, dur_s * 0.36) * np.exp(-t / (dur_s * 0.64))
    n_strands = {1: 18, 2: 26, 3: 34}[layer_idx]
    strand_impulses = np.zeros(n, dtype=np.float64)
    for k in range(n_strands):
        tk = (k / float(n_strands)) ** 1.20 * (dur_s * 0.78) + rng.uniform(0.0, 0.010)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(rng.uniform(0.005, 0.016) * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_snap = rng.uniform(580.0 + layer_idx * 220.0, 2200.0 + layer_idx * 480.0)
            burst = (
                rng.standard_normal(wlen) * 0.62
                + np.sin(2.0 * math.pi * f_snap * tw) * 0.38
            ) * np.exp(-tw / rng.uniform(0.0028, 0.0085))
            strand_impulses[ik : ik + wlen] += burst * rng.uniform(0.55, 1.05)

    mid_band = {1: (540.0, 2700.0), 2: (620.0, 3100.0), 3: (700.0, 3500.0)}[layer_idx]
    mid_base = butter_sos(rng.standard_normal(n), "band", mid_band, order=3) * rip_env * 0.62
    mid_strands = butter_sos(strand_impulses, "band", (420.0, 4200.0), order=2) * 1.02
    mid = mid_base + mid_strands

    hi_band = {1: (3800.0, 10500.0), 2: (4200.0, 11500.0), 3: (4600.0, 12600.0)}[layer_idx]
    hi_mod = 0.62 + 0.38 * np.sin(2.0 * math.pi * (34.0 + 5.0 * layer_idx) * t)
    high = butter_sos(rng.standard_normal(n), "band", hi_band, order=3) * rip_env * hi_mod * (0.58 + 0.08 * layer_idx)

    copper_bite = np.zeros(n, dtype=np.float64)
    if layer_idx == 3:
        bite_env = safe_pow(np.sin(math.pi * u), 1.5)
        copper_bite = (
            swept_sine(2580.0, 1680.0, dur_s, curve=0.85) * 0.22
            + swept_sine(3840.0, 2580.0, dur_s, curve=0.85) * 0.14
        ) * bite_env

    mono = soft_sat((sub + mid + high + copper_bite) * 1.22, drive=1.65)
    mono *= make_env(n, 0.0015, 0.055)
    return pan_stereo(mono, pan=pan)


def synth_copper_mushroom_climax(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    Beat 4C Hero Climax (`hit_l4_mushroom_start=858..mushroom_peak=936`) inside BGM mute (`844..864`):
    Real `cc0_sub_braam.wav` + heavy malleable copper-on-Kevlar anvil crunch + grain crackles.
    """
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    braam = load_sample_wav("cc0_sub_braam.wav", align_transient=True)
    nb = min(n, len(braam))
    tb = np.arange(nb, dtype=np.float64) / SR
    braam_sub = butter_sos(braam[:nb], "low", 190.0, order=3)
    braam_growl = butter_sos(braam[:nb], "band", (190.0, 950.0), order=2) * 0.45
    braam_env = make_env(nb, 0.003, min(0.38, dur_s * 0.35)) * np.exp(-tb / 0.62)
    braam_layer = (braam_sub + braam_growl) * braam_env[:, None].astype(np.float32)

    sub_drop = (
        swept_sine(118.0, 38.0, dur_s, curve=0.24) * np.exp(-t / 0.22) * 1.12
        + butter_sos(rng.standard_normal(n), "band", (38.0, 88.0), order=3) * np.exp(-t / 0.14) * 0.68
    )

    squash_env = make_env(n, 0.002, dur_s * 0.28) * np.exp(-t / (dur_s * 0.55))
    anvil_strike = (
        np.sin(2.0 * math.pi * 640.0 * t) * np.exp(-t / 0.032) * 0.48
        + np.sin(2.0 * math.pi * 1480.0 * t) * np.exp(-t / 0.020) * 0.36
    )
    cu_m1 = swept_sine(840.0, 395.0, dur_s, curve=0.62) * 0.44
    cu_m2 = swept_sine(1420.0, 750.0, dur_s, curve=0.68) * 0.30
    cu_m3 = swept_sine(2240.0, 1220.0, dur_s, curve=0.74) * 0.18
    metal_squash = soft_sat((anvil_strike + (cu_m1 + cu_m2 + cu_m3) * squash_env) * 1.50, drive=1.95)

    crunch_raw = butter_sos(rng.standard_normal(n), "band", (260.0, 2100.0), order=3)
    crunch_env = np.exp(-t / 0.062) * 0.95 + safe_pow(np.sin(math.pi * u), 1.45) * 0.38
    mid = 0.82 * metal_squash + 0.76 * crunch_raw * crunch_env

    snap = butter_sos(rng.standard_normal(n), "band", (4200.0, 12200.0), order=3) * np.exp(-t / 0.016) * 0.98
    crackle_l = np.zeros(n, dtype=np.float64)
    crackle_r = np.zeros(n, dtype=np.float64)
    for k in range(28):
        tk = (k / 28.0) * (dur_s * 0.82) + rng.uniform(0.0, 0.014)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.0075 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            grain = (
                np.sin(2.0 * math.pi * rng.uniform(3200.0, 8400.0) * tw)
                * np.exp(-tw / 0.0026)
                * rng.uniform(0.28, 0.68)
            )
            if k % 2 == 0:
                crackle_l[ik : ik + wlen] += grain
            else:
                crackle_r[ik : ik + wlen] += grain

    center = (0.88 * sub_drop + mid + snap).astype(np.float32)
    stereo = np.stack([center + crackle_l * 0.58, center + crackle_r * 0.58], axis=-1).astype(np.float32)
    stereo[:nb] += braam_layer * 0.82
    stereo = soft_sat(stereo * 1.12, drive=1.75)
    stereo *= make_env(n, 0.0008, 0.12)[:, None].astype(np.float32)
    return stereo


def synth_kevlar_net_stretch(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """High-tension braided Kevlar rope-cable groan (`hit_l5_net_start=960..net_stretch_peak=1128`)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    tension_env = safe_pow(np.clip(u / 0.86, 0.0, 1.0), 0.72) * make_env(n, 0.035, 0.22)
    sub = (
        swept_sine(44.0, 68.0, dur_s, curve=1.15) * 0.56
        + butter_sos(rng.standard_normal(n), "band", (42.0, 90.0), order=3) * 0.40
    ) * tension_env

    slip_rate = 28.0 - 12.0 * u
    slip_phase = 2.0 * math.pi * np.cumsum(slip_rate) / SR
    stick_slip = 0.50 + 0.50 * safe_pow(0.5 + 0.5 * np.sin(slip_phase), 2.3)

    groan = (
        swept_sine(168.0, 340.0, dur_s, curve=1.22) * 0.44
        + swept_sine(336.0, 680.0, dur_s, curve=1.22) * 0.28
        + swept_sine(510.0, 1020.0, dur_s, curve=1.28) * 0.16
    ) * stick_slip * tension_env

    cord_noise = butter_sos(rng.standard_normal(n), "band", (320.0, 2100.0), order=3) * stick_slip * tension_env * 0.46
    mid = soft_sat((groan + cord_noise) * 1.25, drive=1.5)

    hi_l = butter_sos(rng.standard_normal(n), "band", (3200.0, 8800.0), order=3) * stick_slip * tension_env * 0.26
    hi_r = butter_sos(rng.standard_normal(n), "band", (3200.0, 8800.0), order=3) * stick_slip * tension_env * 0.26

    spread_l = np.zeros(n, dtype=np.float64)
    spread_r = np.zeros(n, dtype=np.float64)
    for k in range(22):
        tk = 0.08 + (k / 22.0) * (dur_s * 0.84)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.048 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_twang = 460.0 + k * 44.0 + rng.uniform(-18.0, 18.0)
            twang = np.sin(2.0 * math.pi * f_twang * tw) * np.exp(-tw / 0.016) * 0.22
            if k % 2 == 0:
                spread_l[ik : ik + wlen] += twang
            else:
                spread_r[ik : ik + wlen] += twang

    left = (0.84 * sub + 0.80 * mid + hi_l + spread_l).astype(np.float32)
    right = (0.84 * sub + 0.80 * mid + hi_r + spread_r).astype(np.float32)
    return np.stack([left, right], axis=-1)


def synth_foam_air_whoomp(rng: np.random.Generator) -> np.ndarray:
    """Deep memory-foam air-compression *whoomp* (`foam_cushion_peak=1170`)."""
    dur = 0.54
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    sub = swept_sine(92.0, 38.0, dur, curve=0.42) * np.exp(-t / 0.145) * 1.12
    mid = butter_sos(rng.standard_normal(n), "band", (130.0, 520.0), order=3) * make_env(n, 0.012, 0.26) * np.exp(-t / 0.11) * 0.64
    air_puff = (
        butter_sos(rng.standard_normal(n), "band", (580.0, 2400.0), order=2)
        * make_env(n, 0.018, 0.30)
        * np.exp(-t / 0.13)
        * 0.32
    )

    mono = soft_sat((sub + mid + air_puff) * 1.18, drive=1.4) * make_env(n, 0.006, 0.12)
    return pan_stereo(mono, pan=0.03)


def synth_bullet_dead_stop(rng: np.random.Generator) -> np.ndarray:
    """Crisp damped kinetic dead-stop thud (`bullet_dead_stop=1192`)."""
    dur = 0.32
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    thud_sub = swept_sine(82.0, 46.0, dur, curve=0.45) * np.exp(-t / 0.052) * 0.78
    thud_mid = (
        np.sin(2.0 * math.pi * 285.0 * t) * np.exp(-t / 0.022) * 0.32
        + butter_sos(rng.standard_normal(n), "band", (420.0, 2200.0), order=3) * np.exp(-t / 0.035) * 0.38
    )
    lock_tick = butter_sos(rng.standard_normal(n), "band", (2400.0, 6400.0), order=2) * np.exp(-t / 0.012) * 0.24

    mono = soft_sat((thud_sub + thud_mid + lock_tick) * 1.15, drive=1.35) * make_env(n, 0.002, 0.08)
    return pan_stereo(mono, pan=0.0)
