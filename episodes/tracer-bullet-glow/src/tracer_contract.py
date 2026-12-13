"""tracer_contract.py — Episode #9 Nocturnal Tracer Bullet + X-Ray Head Pass-Through SSOT (ZERO `bpy`, <= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG, AUDIO_VERSION = "tracer-bullet-glow", "v4_tracer_hook"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 960, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS

ASSET_IDS: dict[str, str] = {
    "cart50_blendkit_id": "833be23b-62ea-4ebb-8659-e3a642166907",
    "cart50_blendkit_query": ".50 BMG Cartridge",
    "actor_blendkit_id": "a748124d-1a85-41f8-859f-77b2f457ac05",
    "hdri_sky": "courtyard_night",
    "hdri_file": "courtyard_night_4k.exr",
    "pbr_metal": "metal_plate",
    "pbr_ground": "aerial_rocks_04",
}

CART50_RAW_SIZE = (0.0214, 0.0214, 0.1378)
CART50_BULLET_R, CART50_CASING_R = 0.0065, 0.0107
CART50_BULLET_LEN, CART50_CASING_LEN = 0.0404, 0.1005

# Precision Half-Cutaway M17 Red Tracer .50 BMG Bullet (48-seg copper jacket, 58.7mm length, 12.95mm dia).
TRACER_SEGMENTS, TRACER_BULLET_LEN, TRACER_BULLET_R = 48, 0.0587, 0.0065
JACKET_WALL_M, CAVITY_R, ORIFICE_R = 0.0010, 0.0048, 0.0020
BASE_DISC_U, SUB_IGNITER_U = (0.0000, 0.0012), (0.0012, 0.0092)
STRONTIUM_U, LEAD_CORE_U, RED_TIP_U = (0.0092, 0.0320), (0.0320, 0.0525), (0.0445, 0.0587)

# Canonical World Coordinates: Heavy fluted midnight-steel rifle along +X; Bore at (Y=0, Z=0); Cutaway faces -Y.
BREECH_START_X, BREECH_END_X = -0.225, -0.070
CASING_BASE_X, CASING_LEN, BULLET_SEAT_X = -0.195, 0.0991, -0.115
BARREL_START_X, BARREL_END_X, BARREL_OUTER_R = -0.070, 0.520, 0.0220
BARREL_FLUTES, RIFLING_LANDS, RIFLING_TWIST_M = 8, 8, 0.381
RIFLING_RAD_PER_M = (2.0 * math.pi) / RIFLING_TWIST_M
MUZZLE_BRAKE_START_X, MUZZLE_EXIT_X = 0.520, 0.620
FLIGHT_SLOWMO_END_X, FLIGHT_FINAL_X = 1.720, 5.200
BORE_Y, BORE_Z = 0.0, 0.0

# Beat 5 Climax: Midnight Watchpost Tactical Target & Anatomical Skull Pass-Through ("Aar Par") Coordinates
HEAD_CENTER_X, HEAD_CENTER_Y, HEAD_CENTER_Z = 3.740, 0.000, 0.000
HELMET_ENTRY_X, SKULL_ENTRY_X = 3.608, 3.635
SKULL_EXIT_X, HELMET_EXIT_X = 3.845, 3.872
TARGET_ACTOR_POS, TARGET_ACTOR_YAW_DEG = (3.663, -0.014, -1.744), -80.0
HEAD_CENTER = (HEAD_CENTER_X, HEAD_CENTER_Y, HEAD_CENTER_Z)

# Mode D Nocturnal Tactical Firing Range Palette & In-World 3D Branding (ZERO 2D overlay)
SKY_SRGB, MOON_RIM_KELVIN = (6, 10, 22), 6500
STRONTIUM_FLARE_RGB, STRONTIUM_CORE_RGB, PROPELLANT_GAS_RGB = (1.0, 0.08, 0.04), (1.0, 0.96, 0.92), (1.0, 0.56, 0.04)
BRAND_MARK, HEADSTAMP_BRAND_POS, MUZZLE_BRAND_POS = "GOYAL S MO .50 TRACER", (-0.196, 0.000, 0.000), (0.570, -0.024, 0.000)

# Seamless One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00s; Beats 1-4 f=1..760 100% LOCKED!)
BEATS: dict[str, tuple[int, int]] = {
    "B1_TAIL_REVEAL": (1, 240), "B2_IGNITER_LAUNCH": (241, 480),
    "B3_STRONTIUM_ERUPT": (481, 740), "B4_LASER_NIGHT_ARC": (741, 960),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_explosive_night_tracer", 1, 135), ("1b_breech_cutaway_dive", 136, 240),
    ("2_chamber_igniter_launch", 241, 480), ("3_strontium_eruption_jet", 481, 740),
    ("4a_night_streak_approach", 741, 814), ("4b_head_impact_xray_exit", 815, 960),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "opening_shot": 9, "chamber_lock": 172, "powder_ignite": 256, "sub_igniter_lit": 296,
    "barrel_travel": 335, "muzzle_exit": 472, "delay_burn_end": 528, "strontium_eruption": 548,
    "bgm_silence_start": 735, "bgm_resume": 755, "laser_streak_peak": 815,
    "impact_entry": 825, "xray_peak": 855, "exit_burst": 875, "night_arc_finale": 910,
}

# LOCKED Direct Word-1 Hook Script (DO NOT MODIFY — synced to approved v4_tracer_hook voice & subtitles)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1_tail_reveal", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
     "text": "A tracer bullet rips through midnight air like a blazing red laser."},
    {"id": "b2_igniter_launch", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
     "text": "Exploding gunpowder ignites a tiny chemical fuse packed inside the hollow base."},
    {"id": "b3_strontium_erupt", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
     "text": "Fifty meters out, strontium and magnesium erupt into a blazing crimson flame."},
    {"id": "b4_laser_night_arc", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
     "text": "Spinning at supersonic speed, it paints a red laser to steer aim."},
)
SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (28, 185, 296, 468, 562, 665, 825, 855, 905)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)

def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

def smoothstep(e0: float, e1: float, x: float) -> float:
    t = 1.0 if e1 == e0 and x >= e1 else (0.0 if e1 == e0 else clamp((x - e0) / (e1 - e0), 0.0, 1.0))
    return t * t * (3.0 - 2.0 * t)

def smootherstep(e0: float, e1: float, x: float) -> float:
    t = 1.0 if e1 == e0 and x >= e1 else (0.0 if e1 == e0 else clamp((x - e0) / (e1 - e0), 0.0, 1.0))
    return t * t * t * (t * (6.0 * t - 15.0) + 10.0)

def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))

def opening_tracer_x(f: float) -> float:
    u = clamp((float(f) - 1.0) / 134.0, 0.0, 1.0)
    return lerp(0.78, 4.65, 0.34 * u + 0.66 * u * u)

def opening_flash_intensity(f: float) -> float:
    ff = float(f)
    if ff > 62.0:
        return 0.0
    return clamp(0.84 + 0.16 * math.sin(ff * 0.38), 0.0, 1.0) if ff <= 26.0 else 1.0 - smoothstep(26.0, 62.0, ff)

def b1_tail_highlight(f: float) -> float:
    ff = float(f)
    return 0.0 if (ff < 150.0 or ff > 246.0) else smoothstep(150.0, 178.0, ff) * (1.0 - smoothstep(218.0, 246.0, ff))


def bullet_x(f: float) -> float:
    """M17 .50 BMG base X (m): f<=760 LOCKED; f=825 helmet entry (tip 3.612); f=855 mid-skull; f=875 exit; f=960 streak."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 145.0:
        return BULLET_SEAT_X - 0.003
    if f <= float(EV["chamber_lock"]):
        return lerp(BULLET_SEAT_X - 0.003, BULLET_SEAT_X, smoothstep(145.0, float(EV["chamber_lock"]), f))
    if f <= 256.0:
        return BULLET_SEAT_X
    if f <= 472.0:
        u = (f - 256.0) / 216.0
        return lerp(BULLET_SEAT_X, MUZZLE_EXIT_X, 0.38 * u * u + 0.62 * u)
    if f <= 740.0:
        return lerp(MUZZLE_EXIT_X, FLIGHT_SLOWMO_END_X, (f - 472.0) / 268.0)
    if f <= 760.0:
        u = (f - 740.0) / 220.0
        return lerp(FLIGHT_SLOWMO_END_X, FLIGHT_FINAL_X, 0.74 * u * u + 0.26 * u)
    x760 = 1.8235371900826447
    if f <= 825.0:
        u = (f - 760.0) / 65.0
        return lerp(x760, 3.553, 1.0 - ((1.0 - u) ** 1.65))
    if f <= 875.0:
        return lerp(3.553, 3.829, (f - 825.0) / 50.0)
    u = (f - 875.0) / 85.0
    return lerp(3.829, 4.680, 0.42 * u + 0.58 * u * u)


def bullet_spin_rad(f: float) -> float:
    return max(0.0, bullet_x(f) - BULLET_SEAT_X) * RIFLING_RAD_PER_M


def sub_igniter_glow(f: float) -> float:
    f = float(f)
    if f < 274.0:
        return 0.0
    if f <= 300.0:
        return smoothstep(274.0, 300.0, f)
    if f <= 528.0:
        return clamp(0.92 + 0.06 * math.sin(f * 0.42), 0.0, 1.0)
    if f <= 568.0:
        return lerp(0.94, 0.20, smoothstep(528.0, 568.0, f))
    return 0.20 * (1.0 - smoothstep(568.0, 620.0, f))


def strontium_flame_len(f: float) -> float:
    """Rearward (-X) 2000C crimson strontium flare length (m); f<=760 LOCKED; tight fiery plume in skull -> exit flare."""
    f = float(f)
    if f < 528.0:
        return 0.0
    if f < 548.0:
        return 0.055 * smoothstep(528.0, 548.0, f)
    if f <= 740.0:
        base = lerp(0.055, 0.235, smoothstep(548.0, 574.0, f))
        flicker = 0.014 * math.sin(f * 0.65) + 0.007 * math.cos(f * 1.13)
        return max(0.055, base + flicker * smoothstep(548.0, 570.0, f))
    if f <= 760.0:
        return lerp(0.235, 0.920, smoothstep(740.0, 865.0, f))
    fl760 = lerp(0.235, 0.920, smoothstep(740.0, 865.0, 760.0))
    if f <= 825.0:
        return lerp(fl760, 0.420, smoothstep(760.0, 825.0, f))
    if f <= 875.0:
        return lerp(0.420, 0.340, smoothstep(825.0, 845.0, f))
    return lerp(0.340, 0.640, smoothstep(875.0, 925.0, f))


def streak_intensity(f: float) -> float:
    f = float(f)
    if f < 535.0:
        return 0.0
    if f <= 582.0:
        return 0.52 * smoothstep(535.0, 582.0, f)
    if f <= 740.0:
        return lerp(0.52, 0.64, smoothstep(582.0, 740.0, f))
    if f <= 815.0:
        return lerp(0.64, 1.00, smoothstep(740.0, 815.0, f))
    return clamp(0.97 + 0.03 * math.sin(f * 0.35), 0.0, 1.0)


def cutaway_open_factor(f: float) -> float:
    return 1.0 - smoothstep(732.0, 770.0, float(f))


def impact_xray_factor(f: float) -> float:
    """Clean @zackdfilms X-ray silhouette factor: 0.0 opaque @ f<=831, 1.0 peak skull @ f=844..882, 0.62 semi-X-ray exit."""
    ff = float(f)
    if ff <= 831.0:
        return 0.0
    if ff <= 882.0:
        return smoothstep(831.0, 844.0, ff)
    return lerp(1.0, 0.62, smoothstep(882.0, 916.0, ff))


def target_recoil_t(f: float) -> float:
    """Restrained slow-mo head recoil [0..1]: steady through skull traverse, crisp rearward jolt after exit burst."""
    ff = float(f)
    return 0.0 if ff <= 824.0 else clamp(0.28 * smoothstep(825.0, 875.0, ff) + 0.72 * smoothstep(875.0, 945.0, ff), 0.0, 1.0)


def powder_gas_intensity(f: float) -> float:
    f = float(f)
    if f < 252.0 or f > 520.0:
        return 0.0
    if f <= 274.0:
        return smoothstep(252.0, 274.0, f)
    if f <= 345.0:
        return lerp(1.0, 0.68, smoothstep(274.0, 345.0, f))
    muzzle_pop = 0.55 * math.exp(-((f - 476.0) / 14.0) ** 2)
    return clamp(lerp(0.68, 0.0, smoothstep(345.0, 515.0, f)) + muzzle_pop, 0.0, 1.0)


_COMPANION_SPECS: tuple[tuple[float, float, float, float], ...] = ((-0.78, 0.48, 0.34, 0.96), (-1.42, 0.84, -0.26, 0.92))


def companion_tracer_pos(f: float, idx: int) -> tuple[bool, tuple[float, float, float]]:
    if f < 735.0 or idx not in (0, 1):
        return (False, (MUZZLE_EXIT_X, 0.0, 0.0))
    dx0, dy0, dz0, smul = _COMPANION_SPECS[idx]
    bx, u = bullet_x(f), clamp((f - 735.0) / 225.0, 0.0, 1.0)
    cx = MUZZLE_EXIT_X + max(0.0, (bx - MUZZLE_EXIT_X) * smul + dx0 * (1.0 - 0.15 * u))
    return (True, (cx, dy0 * (0.45 + 0.55 * u), dz0 * (0.35 + 0.65 * u) - 0.030 * u * u))


# LOCKED Beats 1-4 Camera Knots (f <= 760 evaluated BIT-FOR-BIT identically to approved V3!)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.215, -1.340,  0.090), ( 0.805, 0.0,  0.015), 27.0,  6.3, -2.2),
    (55.0,  ( 0.315, -1.310,  0.082), ( 0.925, 0.0,  0.022), 27.5,  6.5, -1.8),
    (112.0, ( 0.215, -1.080,  0.056), ( 0.615, 0.0,  0.008), 31.0,  7.6, -0.6),
    (154.0, ( 0.045, -0.620,  0.028), ( 0.075, 0.0, -0.002), 36.8,  9.2,  0.9),
    (185.0, (-0.015, -0.425,  0.018), (-0.008, 0.0, -0.004), 40.0, 10.0,  1.4),
    (240.0, (-0.055, -0.430,  0.024), (-0.008, 0.0, -0.004), 40.0, 10.0,  0.6),
    (315.0, ( 0.048, -0.445, -0.040), ( 0.006, 0.0, -0.005), 39.0,  9.5, -3.2),
    (468.0, ( 0.098, -0.470, -0.048), ( 0.008, 0.0, -0.006), 38.0,  9.5, -3.8),
    (550.0, (-0.125, -0.660,  0.054), (-0.088, 0.0, -0.006), 35.0,  9.0, -1.4),
    (665.0, (-0.205, -0.760,  0.032), (-0.095, 0.0, -0.008), 34.0,  8.0,  2.0),
    (745.0, (-0.265, -0.840,  0.036), (-0.125, 0.0, -0.008), 32.0,  7.1,  2.2),
    (835.0, (-0.540, -2.140,  0.240), (-0.365, 0.0,  0.012), 29.0,  5.6,  1.0),
    (960.0, (-0.720, -2.520,  0.420), (-0.420, 0.0,  0.024), 28.0,  5.6,  0.0),
)

# Beat 5 World-Space Slow-Mo 3/4 Side-Profile Macro Knots on Target Head/Helmet (f=815..960, tack-sharp f/8.0-10.0)
_IMPACT_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (815.0, (3.44, -1.16, 0.026), (3.695, 0.0, -0.078), 42.0,  8.0, -1.2),
    (825.0, (3.46, -1.10, 0.022), (3.685, 0.0, -0.075), 44.0,  8.0, -1.5),
    (855.0, (3.58, -0.96, 0.020), (3.735, 0.0, -0.075), 48.0, 10.0, -0.6),
    (880.0, (3.72, -1.08, 0.028), (3.790, 0.0, -0.072), 44.0,  8.5,  0.8),
    (905.0, (3.82, -1.24, 0.044), (3.845, 0.0, -0.068), 41.0,  8.0,  1.4),
    (960.0, (3.94, -1.42, 0.070), (3.910, 0.0, -0.062), 38.0,  7.1,  0.8),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def _eval_knots(knots: tuple[Any, ...], f: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]:
    seg = len(knots) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    v1 = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    v2 = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    return v1, v2, _catmull(k0[3], k1[3], k2[3], k3[3], t), _catmull(k0[4], k1[4], k2[4], k3[4], t), _catmull(k0[5], k1[5], k2[5], k3[5], t)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous One-Take Camera: f<=760 BIT-FOR-BIT LOCKED; f=760..815 whip-swoop into Beat 5 slow-mo head macro."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    if f <= 760.0:
        bx = bullet_x(f)
        lr, tr, lens, fstop, roll = _eval_knots(_CAM_KNOTS, f)
        return {"subshot": ss, "loc": (bx + lr[0], lr[1], lr[2]), "tgt": (bx + tr[0], tr[1], tr[2]),
                "lens": clamp(lens, 24.0, 52.0), "fstop": clamp(fstop, 5.6, 10.0), "roll_deg": roll}
    if f < 815.0:
        bx = bullet_x(f)
        lr, tr, l_b, fs_b, r_b = _eval_knots(_CAM_KNOTS, 760.0)
        loc_a = (bx + lr[0], lr[1] - 0.14 * smoothstep(760.0, 795.0, f), lr[2])
        tgt_a = (bx + tr[0], tr[1], tr[2])
        loc_i, tgt_i, l_i, fs_i, r_i = _IMPACT_CAM_KNOTS[0][1:]
        w = smootherstep(760.0, 815.0, f)
        return {"subshot": ss, "loc": lerp3(loc_a, loc_i, w), "tgt": lerp3(tgt_a, tgt_i, w),
                "lens": clamp(lerp(l_b, l_i, w), 24.0, 52.0), "fstop": clamp(lerp(fs_b, fs_i, w), 5.6, 10.0), "roll_deg": lerp(r_b, r_i, w)}
    loc, tgt, lens, fstop, roll = _eval_knots(_IMPACT_CAM_KNOTS, f)
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": clamp(lens, 24.0, 52.0), "fstop": clamp(fstop, 5.6, 10.0), "roll_deg": roll}


def _lerp_aabb(a: tuple[tuple[float, float, float], tuple[float, float, float]], b: tuple[tuple[float, float, float], tuple[float, float, float]], t: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (lerp3(a[0], b[0], t), lerp3(a[1], b[1], t))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active mechanical, pyrotechnic & Beat 5 tactical head/skull hero AABB for 8-corner 9:16 framing QA."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    bx, fl, ox = bullet_x(f), strontium_flame_len(f), min(1.24, opening_tracer_x(f))
    b_open = ((0.38, -0.055, -0.220), (max(1.02, ox + 0.06), 0.055, 0.250))
    b_tail = ((bx - 0.068, -0.020, -0.052), (bx + 0.056, 0.020, 0.052))
    b_bore = ((bx - 0.058, -0.024, -0.056), (bx + 0.068, 0.024, 0.056))
    b_erupt = ((bx - max(0.095, 0.90 * fl), -0.032, -0.105), (bx + 0.058, 0.032, 0.105))
    b_head_entry = ((3.53, -0.12, -0.21), (3.88, 0.12, 0.12))
    b_head_xray = ((3.60, -0.11, -0.20), (3.88, 0.11, 0.11))
    b_head_exit = ((3.60, -0.13, -0.21), (min(4.18, max(3.96, bx + 0.08)), 0.13, 0.12))
    if f <= 95.0:
        return b_open
    if f <= 160.0:
        return _lerp_aabb(b_open, b_tail, smoothstep(95.0, 160.0, f))
    if f <= 260.0:
        return b_tail
    if f <= 485.0:
        return _lerp_aabb(b_tail, b_bore, smoothstep(260.0, 315.0, f))
    if f <= 740.0:
        return _lerp_aabb(b_bore, b_erupt, smoothstep(485.0, 565.0, f))
    if f <= 815.0:
        return _lerp_aabb(b_erupt, b_head_entry, smoothstep(760.0, 815.0, f))
    if f <= 875.0:
        return _lerp_aabb(b_head_entry, b_head_xray, smoothstep(825.0, 855.0, f))
    return _lerp_aabb(b_head_xray, b_head_exit, smoothstep(875.0, 910.0, f))
