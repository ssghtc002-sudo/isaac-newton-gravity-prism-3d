"""
sfx_stage1.py — Beat 1–2 Foley Synthesis for `how-bulletproof-vest-works`:
Glock/P320 trigger sear click, hybrid real-WAV 9mm gunshot, slide rack,
brass shell clink, whip-pan whoosh, supersonic Doppler bullet spin,
and direct POLICE vest chest impact.
"""
from __future__ import annotations

import math

import numpy as np

from sfx_dsp import (
    SR,
    add_event,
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


def synth_steel_sear_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp 3-layer tactical P320 steel sear release & striker click (`trigger_pull=30`)."""
    dur = 0.052
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    sub = np.sin(2.0 * math.pi * 135.0 * t) * np.exp(-t / 0.0075) * 0.28
    noise_m = butter_sos(rng.standard_normal(n), "band", (950.0, 2600.0), order=3)
    mid = noise_m * np.exp(-t / 0.0042) * 0.82

    noise_h = butter_sos(rng.standard_normal(n), "band", (4800.0, 11500.0), order=3)
    pre_env = np.exp(-t / 0.0016)
    main_t = np.maximum(0.0, t - 0.0065)
    main_env = np.where(t >= 0.0065, np.exp(-main_t / 0.0026), 0.0)
    ping = (
        np.sin(2.0 * math.pi * 6120.0 * main_t) * 0.50
        + np.sin(2.0 * math.pi * 9240.0 * main_t) * 0.34
    ) * main_env
    high = (noise_h * (0.45 * pre_env + 1.00 * main_env) + ping) * 0.88

    mono = soft_sat((sub + mid + high) * 1.25, drive=1.55)
    mono *= make_env(n, 0.0003, 0.010)
    return pan_stereo(mono, pan=-0.24)


def synth_hybrid_gunshot_9mm(rng: np.random.Generator) -> np.ndarray:
    """
    Theater-grade hybrid 9mm gunshot (`EV["gunshot"]=33`, 0.533s):
      - Real `pd_gunshot_a.wav` (tight transient-aligned core punch)
      - Real `pd_gunshot_b.wav` (stereo-widened explosive tail & room slap)
      - Procedural 55 Hz chest sub-punch + supersonic muzzle crack transient
    """
    dur = 0.82
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    sub_chest = (
        swept_sine(138.0, 52.0, dur, curve=0.28) * np.exp(-t / 0.072) * 0.92
        + np.sin(2.0 * math.pi * 55.0 * t) * np.exp(-t / 0.095) * 0.55
        + butter_sos(rng.standard_normal(n), "band", (42.0, 110.0), order=3) * np.exp(-t / 0.058) * 0.48
    )

    mid_snap = butter_sos(rng.standard_normal(n), "band", (280.0, 2600.0), order=3) * np.exp(-t / 0.028) * 0.85
    supersonic_crack = (
        butter_sos(rng.standard_normal(n), "band", (4500.0, 13500.0), order=3) * np.exp(-t / 0.0075) * 1.35
        + butter_sos(rng.standard_normal(n), "band", (3200.0, 9800.0), order=2) * np.exp(-t / 0.052) * 0.36
    )

    proc_core = pan_stereo((mid_snap + supersonic_crack).astype(np.float32), pan=-0.20)
    proc_sub = pan_stereo(sub_chest.astype(np.float32), pan=0.0)

    out = np.zeros((n, 2), dtype=np.float32)
    add_event(out, proc_sub, 0.0, gain=0.90)
    add_event(out, proc_core, 0.0, gain=0.82)

    wav_a = load_sample_wav("pd_gunshot_a.wav", align_transient=True)
    na = min(n, len(wav_a))
    ta = np.arange(na, dtype=np.float64) / SR
    wav_a_shaped = butter_sos(wav_a[:na], "high", 65.0, order=2)
    wav_a_mono = np.mean(wav_a_shaped, axis=1)
    wav_a_panned = pan_stereo(wav_a_mono, pan=-0.18) * (np.exp(-ta / 0.28)[:, None].astype(np.float32))
    add_event(out, wav_a_panned, 0.0, gain=0.88)

    wav_b = load_sample_wav("pd_gunshot_b.wav", align_transient=True)
    nb = min(n, len(wav_b))
    tb = np.arange(nb, dtype=np.float64) / SR
    wav_b_hi = butter_sos(wav_b[:nb], "band", (160.0, 9500.0), order=2)
    wav_b_wide = stereo_widen(wav_b_hi, width=1.65, haas_ms=4.5)
    tail_env = make_env(nb, 0.003, 0.16) * np.exp(-tb / 0.36)
    add_event(out, wav_b_wide * tail_env[:, None].astype(np.float32), 0.004, gain=0.62)

    out = soft_sat(out * 1.18, drive=1.75)
    out *= make_env(n, 0.0003, 0.12)[:, None].astype(np.float32)
    return out


def synth_slide_rack(rng: np.random.Generator, is_return: bool = False) -> np.ndarray:
    """Sharp metallic P320 steel slide blowback stop (`slide_max_back=38`) & battery lock (`slide_return=46`)."""
    dur = 0.125 if not is_return else 0.105
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    rail = butter_sos(rng.standard_normal(n), "band", (1900.0, 7400.0), order=3)
    rail_env = make_env(n, 0.004, dur * 0.70) * np.exp(-t / 0.036)

    if not is_return:
        modes = [(2560.0, 0.018, 0.52), (4890.0, 0.014, 0.45), (7820.0, 0.010, 0.34)]
        sub_f = 162.0
    else:
        modes = [(3240.0, 0.015, 0.55), (6020.0, 0.011, 0.42), (9180.0, 0.008, 0.30)]
        sub_f = 198.0

    steel = np.zeros(n, dtype=np.float64)
    for freq, tau, amp in modes:
        steel += amp * np.sin(2.0 * math.pi * freq * t) * np.exp(-t / tau)

    sub = np.sin(2.0 * math.pi * sub_f * t) * np.exp(-t / 0.014) * 0.38
    clack = butter_sos(rng.standard_normal(n), "band", (1200.0, 5600.0), order=2) * np.exp(-t / 0.008) * 0.68

    mono = soft_sat((sub + clack + 0.58 * rail * rail_env + 0.85 * steel) * 1.18, drive=1.55)
    mono *= make_env(n, 0.0004, 0.022)
    return pan_stereo(mono, pan=-0.24)


def synth_brass_shell_eject(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Bright ringing 9mm brass casing extractor ping + slow-mo tumbling shimmer (`shell_eject_start=35..140`)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR

    f_modes = [(5480.0, 0.58), (8120.0, 0.44), (11100.0, 0.28), (13650.0, 0.16)]

    ping = np.zeros(n, dtype=np.float64)
    for f, a in f_modes:
        ping += a * np.sin(2.0 * math.pi * f * t) * np.exp(-t / 0.072)
    ping_click = butter_sos(rng.standard_normal(n), "band", (5600.0, 13000.0), order=3) * np.exp(-t / 0.0038) * 0.50

    spin_rate = np.where(t < 0.32, 26.0, 7.5)
    spin_phase = 2.0 * math.pi * np.cumsum(spin_rate) / SR
    flutter = 0.52 + 0.48 * np.sin(spin_phase)
    shimmer_env = make_env(n, 0.015, dur_s * 0.42) * np.exp(-t / 1.05)
    shimmer = np.zeros(n, dtype=np.float64)
    for f, a in f_modes[:3]:
        wobble_phase = 2.0 * math.pi * np.cumsum(f + 30.0 * np.sin(spin_phase)) / SR
        shimmer += a * 0.25 * np.sin(wobble_phase)
    shimmer *= flutter * shimmer_env

    clink = np.zeros(n, dtype=np.float64)
    for hit_t, amp in ((max(0.18, dur_s - 0.44), 0.48), (max(0.28, dur_s - 0.26), 0.28)):
        dt = np.maximum(0.0, t - hit_t)
        mask = (t >= hit_t).astype(np.float64)
        for f, a in f_modes:
            clink += mask * amp * a * np.sin(2.0 * math.pi * (f * 1.025) * dt) * np.exp(-dt / 0.046)

    mono = (0.76 * ping + 0.44 * ping_click + 0.56 * shimmer + 0.62 * clink).astype(np.float64)
    pan_curve = np.linspace(-0.28, -0.64, n, dtype=np.float64)
    return pan_dynamic(mono * make_env(n, 0.0008, 0.07), pan_curve)


def synth_camera_whip_whoosh(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Punchy banking camera whip-whoosh (`f=55..92`, 0.90s..1.52s) swinging behind bullet tail."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    bell = safe_pow(np.sin(math.pi * safe_pow(u, 0.72)), 1.45)
    sub = swept_sine(142.0, 54.0, dur_s, curve=0.55) * bell * 0.68
    swept_air_lo = butter_sos(rng.standard_normal(n), "band", (220.0, 1250.0), order=3) * bell * 0.75
    swept_air_hi = (
        butter_sos(rng.standard_normal(n), "band", (1100.0, 4800.0), order=3)
        * safe_pow(bell, 1.8)
        * 0.58
    )

    mono = soft_sat((sub + swept_air_lo + swept_air_hi) * 1.22, drive=1.5) * make_env(n, 0.015, 0.08)
    pan_curve = np.linspace(-0.72, 0.38, n, dtype=np.float64)
    return pan_dynamic(mono, pan_curve)


def synth_supersonic_bullet_spin_chase(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Menacing rhythmic 3D rifling spin Doppler pulse (`f=55..254`, 0.90s..4.22s)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    crescendo = (0.36 + 0.64 * safe_pow(u, 1.25)) * make_env(n, 0.14, 0.025)
    spin_hz = 13.5 + 8.5 * safe_pow(u, 1.35)
    spin_phase = 2.0 * math.pi * np.cumsum(spin_hz) / SR
    pulse = 0.52 + 0.48 * safe_pow(0.5 + 0.5 * np.sin(spin_phase), 1.75)

    sub_wave = swept_sine(74.0, 52.0, dur_s, curve=1.1) * (0.45 + 0.35 * pulse) * crescendo * 0.56
    sub_air = butter_sos(rng.standard_normal(n), "band", (46.0, 120.0), order=3) * pulse * crescendo * 0.42

    doppler_f1 = swept_sine(135.0, 88.0, dur_s, curve=1.08)
    doppler_f2 = swept_sine(270.0, 176.0, dur_s, curve=1.08)
    doppler_f3 = swept_sine(405.0, 264.0, dur_s, curve=1.08)
    rifling_core = soft_sat(
        (0.62 * doppler_f1 + 0.34 * doppler_f2 + 0.16 * doppler_f3) * pulse * crescendo * 1.25,
        drive=1.45,
    )

    mid_wake = butter_sos(rng.standard_normal(n), "band", (220.0, 1350.0), order=3) * pulse * crescendo * 0.52
    hiss_boost = 0.45 + 0.55 * safe_pow(u, 2.0)
    air_hiss = (
        butter_sos(rng.standard_normal(n), "band", (2200.0, 8400.0), order=2)
        * (0.65 + 0.35 * np.sin(spin_phase + 0.8))
        * crescendo
        * hiss_boost
        * 0.28
    )

    orbit_width = 0.52 * (1.0 - 0.55 * u)
    pan_curve = 0.12 * u + orbit_width * np.sin(2.0 * math.pi * np.cumsum(3.2 + 2.4 * u) / SR)

    rot_mono = (rifling_core + mid_wake + air_hiss).astype(np.float64)
    stereo = pan_dynamic(rot_mono, pan_curve)
    stereo += pan_stereo((sub_wave + sub_air).astype(np.float32), pan=0.04)
    return stereo.astype(np.float32)


def synth_vest_chest_hit_hybrid(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 2B direct POLICE vest chest impact (`EV["vest_chest_hit"]=255`, 4.23s):
    Heavy ballistic Kevlar chest slam + `pd_gunshot_c.wav` body punch + spark + tactical rattle.
    """
    dur = 0.68
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    sub_slam = (
        swept_sine(126.0, 43.0, dur, curve=0.24) * np.exp(-t / 0.095) * 1.18
        + butter_sos(rng.standard_normal(n), "band", (40.0, 105.0), order=3) * np.exp(-t / 0.072) * 0.74
    )

    wav_c = load_sample_wav("pd_gunshot_c.wav", align_transient=True)
    nc = min(n, len(wav_c))
    tc = np.arange(nc, dtype=np.float64) / SR
    wav_c_body = butter_sos(wav_c[:nc], "band", (85.0, 1650.0), order=3)
    wav_c_mono = np.mean(wav_c_body, axis=1) * np.exp(-tc / 0.14)

    kevlar_smack = butter_sos(rng.standard_normal(n), "band", (240.0, 2100.0), order=3) * np.exp(-t / 0.038) * 0.92
    copper_thock = (
        swept_sine(1240.0, 540.0, dur, curve=0.52) * np.exp(-t / 0.025) * 0.38
        + swept_sine(2260.0, 1120.0, dur, curve=0.58) * np.exp(-t / 0.017) * 0.24
    )

    spark_crack = butter_sos(rng.standard_normal(n), "band", (4200.0, 12800.0), order=3) * np.exp(-t / 0.011) * 1.15
    spark_ping = (
        np.sin(2.0 * math.pi * 6580.0 * t) * np.exp(-t / 0.014) * 0.34
        + np.sin(2.0 * math.pi * 9460.0 * t) * np.exp(-t / 0.009) * 0.26
    )

    rattle_l = np.zeros(n, dtype=np.float64)
    rattle_r = np.zeros(n, dtype=np.float64)
    for k in range(12):
        tk = 0.026 + k * 0.024 + rng.uniform(0.0, 0.010)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(rng.uniform(0.012, 0.028) * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_gear = rng.uniform(1450.0, 3200.0) if (k % 2 == 0) else rng.uniform(4200.0, 8400.0)
            clack = (
                0.55 * rng.standard_normal(wlen)
                + 0.45 * np.sin(2.0 * math.pi * f_gear * tw)
            ) * np.exp(-tw / rng.uniform(0.004, 0.010)) * (0.42 * (0.88 ** k))
            if k % 2 == 0:
                rattle_l[ik : ik + wlen] += clack
            else:
                rattle_r[ik : ik + wlen] += clack

    core_mono = np.zeros(n, dtype=np.float64)
    core_mono += sub_slam + kevlar_smack + copper_thock + spark_crack + spark_ping
    core_mono[:nc] += wav_c_mono * 1.15
    core = soft_sat(core_mono * 1.15, drive=1.75) * make_env(n, 0.0003, 0.12)

    stereo = pan_stereo(core, pan=0.12)
    stereo[:, 0] += butter_sos(rattle_l, "band", (900.0, 9800.0), order=2) * 0.65
    stereo[:, 1] += butter_sos(rattle_r, "band", (900.0, 9800.0), order=2) * 0.65
    return stereo.astype(np.float32)
