"""bullet_contract.py — Episode #02 Pure-Python SSOT for `how-bullet-works` (ZERO `bpy`, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG, AUDIO_VERSION = "how-bullet-works", "v1_bullet_works_26s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1560, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 26.00 s

# Real Curated Asset & PBR IDs (Mode A — Dark Teal Gunsmith Cyclorama, ZERO diamond-plate fallback)
ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09", "pbr_metal": "Metal009",
    "pbr_steel": "Metal046A", "pbr_brass": "Metal048A", "pbr_copper": "Metal047A",
}
CYC_TEAL_LINEAR: tuple[float, float, float] = (0.016, 0.210, 0.286)

# Real 9x19mm Parabellum Physical Specs & 10x Macro Studio Scale (1 mm physical = 0.010 m world)
HERO_SCALE, REAL_COAL_MM, REAL_CASE_LEN_MM, REAL_BULLET_DIA_MM = 10.0, 29.69, 19.15, 9.02
PEAK_CHAMBER_PSI, PEAK_SPIN_RPM = 35000.0, 80000.0

# Canonical World Coordinates (+X muzzle direction, bore axis Y=0, Z=0, camera strictly Y < 0)
PIN_COCKED_X, PIN_REST_X, PIN_STRIKE_X, PIN_RADIUS = -0.2540, -0.1912, -0.1816, 0.0082
CASE_BASE_X, CASE_MOUTH_X, CASE_LEN = -0.1915, 0.0000, 0.1915
CASE_OUTER_R, CASE_WALL_THICK = 0.0498, 0.0040
CASE_INNER_R = CASE_OUTER_R - CASE_WALL_THICK
CHAMBER_INNER_R, CHAMBER_OUTER_R = 0.0524, 0.0780
BRASS_MAX_SWELL_M = CHAMBER_INNER_R - CASE_OUTER_R  # +0.0026 m flush radial obturation seal

PRIMER_POCKET_END_X, PRIMER_RADIUS = -0.1610, 0.02225
PELLET_X0, PELLET_X1 = -0.1800, -0.1710
ANVIL_X0, ANVIL_X1 = -0.1710, -0.1610
FLASH_HOLE_X0, FLASH_HOLE_X1, FLASH_HOLE_RADIUS = -0.1610, -0.1460, 0.0100
POWDER_X0, POWDER_X1 = -0.1460, -0.0466

BULLET_START_BASE_X, BULLET_LEN, BULLET_RADIUS = -0.0466, 0.1520, 0.0451
BARREL_START_X, BARREL_END_X, BARREL_OUTER_R = 0.0200, 0.9200, 0.0740
BARREL_LEN = BARREL_END_X - BARREL_START_X  # 0.900 m cutaway rifled barrel
RIFLING_LANDS, RIFLING_TURNS = 6, 2.0
MUZZLE_X, FLIGHT_END_X = BARREL_END_X, 1.5500

# 100% In-World 3D Diegetic Channel Branding (ZERO 2D overlay, ZERO edge clipping)
HEADSTAMP_TEXT, HEADSTAMP_POS = "GOYAL S MO 9MM", (CASE_BASE_X - 0.0001, 0.0, 0.0)
COLLAR_BRAND_TEXT, COLLAR_BRAND_POS = "GOYAL S MO • 9MM", (-0.0720, -0.00018, -0.0662)

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 1560 frames = 26.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_PRIMER_IGNITION": (1, 460), "B2_POWDER_COMBUSTION": (461, 868),
    "B3_PRESSURE_SEAL": (869, 1308), "B4_RIFLING_EXIT": (1309, 1560),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_headstamp_primer_spark", 1, 460), ("2_flash_hole_powder_swell", 461, 868),
    ("3_35k_psi_seal_shove", 869, 1308), ("4_80k_rpm_rifling_exit", 1309, 1560),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voice Waveform & Real Foley)
EV: dict[str, int] = {
    "pin_cock": 24, "pin_strike": 59, "primer_crush": 114, "pellet_pinch": 322,
    "primer_spark": 412, "flash_jet": 484, "powder_ignite": 604, "gas_roar": 674,
    "brass_swell": 788, "seal_lock": 904, "pressure_peak": 988, "bullet_shove": 1142,
    "rifling_enter": 1274, "rifling_bite": 1348, "spin_80k": 1418,
    "bgm_silence_start": 1468, "muzzle_exit": 1485, "bgm_resume": 1486, "flight_cruise": 1500,
}

# Exact Director-Approved Verbatim 79-Word Script (en-US-BrianNeural, rate=+12%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1a_pin_primer", "start_s": 0.08, "max_end_s": 2.98, "rate": "+12%",
     "text": "When a firing pin hits a cartridge, it crushes the soft primer."},
    {"id": "b1b_anvil_spark", "start_s": 3.08, "max_end_s": 7.62, "rate": "+12%",
     "text": "Inside, a tiny explosive pellet gets pinched against a metal anvil, sparking instantly."},
    {"id": "b2a_flash_hole", "start_s": 7.72, "max_end_s": 10.48, "rate": "+12%",
     "text": "Flame shoots through a flash hole into packed smokeless powder."},
    {"id": "b2b_brass_swell", "start_s": 10.56, "max_end_s": 14.44, "rate": "+12%",
     "text": "That powder burns rapidly into blistering gas, swelling the brass case outward."},
    {"id": "b3a_psi_seal", "start_s": 14.54, "max_end_s": 18.02, "rate": "+12%",
     "text": "The tight seal blocks thirty-five thousand PSI from leaking backward."},
    {"id": "b3b_bullet_shove", "start_s": 18.12, "max_end_s": 21.72, "rate": "+12%",
     "text": "Trapped pressure shoves the copper-jacketed bullet into spiral barrel grooves."},
    {"id": "b4_rifling_exit", "start_s": 21.86, "max_end_s": 25.42, "rate": "+12%",
     "text": "Those grooves bite deep, spinning it eighty thousand RPM to fly straight."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (28, 120, 420, 620, 840, 916, 988, 1185, 1380, 1492)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def firing_pin_x(f: float) -> float:
    """Hardened-steel firing pin lunges at `pin_strike=59` and stays 100% flush inside primer dent."""
    f = float(f)
    if f <= EV["pin_cock"]:
        return PIN_COCKED_X
    if f <= EV["pin_strike"]:
        return lerp(PIN_COCKED_X, PIN_REST_X, smoothstep(EV["pin_cock"], EV["pin_strike"], f))
    return lerp(PIN_REST_X, PIN_STRIKE_X, primer_crush_depth(f))


def primer_crush_depth(f: float) -> float:
    """Normalized `[0.0, 1.0]` soft brass primer cup indentation & pellet compression against anvil."""
    f = float(f)
    stage1 = 0.72 * smoothstep(EV["pin_strike"], EV["primer_crush"], f)
    stage2 = 0.28 * smoothstep(EV["pellet_pinch"], EV["primer_spark"], f)
    return clamp(stage1 + stage2, 0.0, 1.0)


def primer_spark_energy(f: float) -> float:
    """Blinding anvil spark intensity `[0.0, 1.0]` peaking right at `primer_spark=416`."""
    f = float(f)
    if f < EV["primer_spark"] - 4:
        return 0.0
    rise = smoothstep(EV["primer_spark"] - 4, EV["primer_spark"] + 8, f)
    decay = 1.0 - 0.85 * smoothstep(EV["flash_jet"] + 18, EV["powder_ignite"] + 45, f)
    return clamp(rise * decay, 0.0, 1.0)


def flash_jet_progress(f: float) -> float:
    """Normalized `[0.0, 1.0]` flame jet propagation through the `2.0 mm` flash hole into powder."""
    return smoothstep(EV["flash_jet"] - 6, EV["powder_ignite"] + 12, float(f))


def powder_burn_progress(f: float) -> float:
    """Normalized `[0.0, 1.0]` rapid deflagration of packed smokeless powder into blistering gas."""
    return smoothstep(EV["powder_ignite"] - 8, EV["pressure_peak"] + 20, float(f))


def chamber_psi(f: float) -> float:
    """Deterministic internal chamber pressure curve peaking at `35,000 PSI` (`EV['pressure_peak']`)."""
    f = float(f)
    if f < EV["powder_ignite"]:
        return 1200.0 * flash_jet_progress(f)
    rise = smoothstep(EV["powder_ignite"], EV["pressure_peak"], f) ** 1.15
    drop = 1.0 - 0.42 * smoothstep(EV["bullet_shove"], EV["muzzle_exit"], f)
    vent = 1.0 - 0.92 * smoothstep(EV["muzzle_exit"], EV["muzzle_exit"] + 42, f)
    return clamp(PEAK_CHAMBER_PSI * rise * drop * vent, 0.0, PEAK_CHAMBER_PSI)


def brass_swell_radius(f: float) -> float:
    """Radial brass case obturation expansion `[0.0, BRASS_MAX_SWELL_M]` sealing steel chamber wall."""
    f = float(f)
    swell = smoothstep(EV["brass_swell"] - 14, EV["seal_lock"] + 6, f)
    springback = 1.0 - 0.24 * smoothstep(EV["muzzle_exit"], EV["muzzle_exit"] + 48, f)
    return BRASS_MAX_SWELL_M * clamp(swell * springback, 0.0, 1.0)


def bullet_pose(f: float) -> tuple[float, float]:
    """Return `(base_x, spin_rad)` with exact zero-slip helical rifling lock (`2.0` turns / `0.90 m`)."""
    f = float(f)
    rad_per_m = (2.0 * math.pi * RIFLING_TURNS) / BARREL_LEN
    if f <= EV["bullet_shove"]:
        x = BULLET_START_BASE_X
    elif f <= EV["rifling_enter"]:
        u = clamp((f - EV["bullet_shove"]) / max(1.0, EV["rifling_enter"] - EV["bullet_shove"]), 0.0, 1.0)
        x = lerp(BULLET_START_BASE_X, BARREL_START_X, 0.25 * u + 0.75 * (u * u))
    elif f <= EV["muzzle_exit"]:
        u = clamp((f - EV["rifling_enter"]) / max(1.0, EV["muzzle_exit"] - EV["rifling_enter"]), 0.0, 1.0)
        x = lerp(BARREL_START_X, MUZZLE_X, 0.18 * u + 0.82 * (u ** 1.60))
    else:
        u = clamp((f - EV["muzzle_exit"]) / max(1.0, float(TOTAL_FRAMES) - EV["muzzle_exit"]), 0.0, 1.0)
        x = lerp(MUZZLE_X, FLIGHT_END_X, u)
    return (x, rad_per_m * max(0.0, x - BARREL_START_X))


def spin_rpm_at(f: float) -> float:
    """Physical bullet spin rate: `0 -> 80,000 RPM` across rifled barrel, constant in free flight."""
    x, _ = bullet_pose(f)
    if x <= BARREL_START_X:
        return 0.0
    return PEAK_SPIN_RPM * (clamp((x - BARREL_START_X) / BARREL_LEN, 0.0, 1.0) ** 0.75)


def muzzle_flash_scale(f: float) -> float:
    """Supersonic muzzle crown fireball & gas bloom `[0.0, 1.0]` erupting right at `muzzle_exit=1484`."""
    f = float(f)
    if f < EV["muzzle_exit"] - 4 or f > TOTAL_FRAMES:
        return 0.0
    if f <= EV["muzzle_exit"] + 6:
        return smoothstep(EV["muzzle_exit"] - 4, EV["muzzle_exit"] + 6, f)
    return max(0.0, 1.0 - smoothstep(EV["muzzle_exit"] + 6, TOTAL_FRAMES, f)) ** 1.45


# Continuous One-Take Gunsmith Macro Camera Knots: (frame, loc, tgt, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    (-0.510, -0.390,  0.055), (-0.190, 0.0,  0.000), 58.0, 3.6,  2.5),
    (62.0,   (-0.460, -0.365,  0.042), (-0.188, 0.0,  0.000), 62.0, 4.0,  1.5),
    (180.0,  (-0.330, -0.365,  0.014), (-0.176, 0.0, -0.008), 63.0, 5.2, -1.0),
    (416.0,  (-0.175, -0.365, -0.008), (-0.170, 0.0, -0.034), 59.0, 5.8, -2.0),
    (520.0,  (-0.140, -0.365,  0.000), (-0.145, 0.0, -0.012), 60.0, 5.8, -1.5),
    (684.0,  (-0.085, -0.435,  0.018), (-0.095, 0.0, -0.004), 54.0, 5.6,  0.0),
    (840.0,  (-0.074, -0.436, -0.014), (-0.092, 0.0, -0.002), 54.0, 5.8,  2.6),
    (960.0,  (-0.092, -0.416, -0.022), (-0.098, 0.0, -0.002), 56.0, 6.0,  3.8),
    (1180.0, ( 0.042, -0.436, -0.012), (-0.012, 0.0,  0.000), 53.5, 6.0, -3.2),
    (1344.0, ( 0.285, -0.580, -0.018), ( 0.195, 0.0,  0.000), 44.0, 5.8, -6.5),
    (1450.0, ( 0.760, -0.600,  0.012), ( 0.660, 0.0,  0.000), 42.0, 5.4, -5.0),
    (1490.0, ( 1.052, -0.785,  0.048), ( 1.022, 0.0,  0.000), 43.5, 4.4, -2.0),
    (1560.0, ( 1.690, -0.580,  0.070), ( 1.540, 0.0,  0.000), 44.0, 3.6,  2.5),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def camera_pose_at(f: float) -> dict[str, Any]:
    """Continuous gunsmith one-take camera with smooth bullet tracking from `rifling_enter` to exit."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS
    seg = len(knots) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)

    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = clamp(_catmull(k0[3], k1[3], k2[3], k3[3], t), 38.0, 72.0)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 3.2, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)

    bx, _ = bullet_pose(f)
    track = smoothstep(EV["rifling_enter"] - 20, EV["rifling_bite"] + 12, f)
    if track > 0.0:
        lead = lerp(0.115, 0.080, smoothstep(EV["spin_80k"], EV["muzzle_exit"], f))
        lead = lerp(lead, 0.095, smoothstep(EV["muzzle_exit"] - 2, EV["flight_cruise"], f))
        tgt_bias = lerp(0.085, 0.048, smoothstep(EV["spin_80k"] + 25, EV["muzzle_exit"] + 4, f))
        tgt = (lerp(tgt[0], bx + tgt_bias, track), tgt[1], tgt[2])
        loc = (lerp(loc[0], bx + lead, track), loc[1], loc[2])

    ss = SUBSHOTS[0][0]
    for name, f0, f1 in SUBSHOTS:
        if f0 <= f <= f1:
            ss = name
            break
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def _lerp_aabb(
    a: tuple[tuple[float, float, float], tuple[float, float, float]],
    b: tuple[tuple[float, float, float], tuple[float, float, float]],
    t: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (lerp3(a[0], b[0], t), lerp3(a[1], b[1], t))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smoothly blended active focal hero AABB for 9:16 8-corner framing & subtitle-clearance QA."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    bx, _ = bullet_pose(f)
    b_primer = ((-0.235, -0.055, -0.055), (-0.140, 0.055, 0.055))
    b_powder = ((-0.195, -0.062, -0.062), ( 0.010, 0.062, 0.062))
    b_seal = ((-0.198, -0.072, -0.072), ( 0.065, 0.072, 0.072))
    b_bullet = ((bx - 0.040, -0.058, -0.058), (bx + 0.165, 0.058, 0.058))
    b_muzzle = ((bx - 0.065, -0.085, -0.085), (bx + 0.175, 0.085, 0.085))

    if f <= 464.0:
        return b_primer
    if f <= 796.0:
        return _lerp_aabb(b_primer, b_powder, smoothstep(464.0, 560.0, f))
    if f <= 1150.0:
        return _lerp_aabb(b_powder, b_seal, smoothstep(796.0, 908.0, f))
    if f <= 1468.0:
        return _lerp_aabb(b_seal, b_bullet, smoothstep(1150.0, 1290.0, f))
    return _lerp_aabb(b_bullet, b_muzzle, smoothstep(1468.0, 1492.0, f))
