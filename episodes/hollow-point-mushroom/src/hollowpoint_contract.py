"""hollowpoint_contract.py — Episode #6 Tactical Action & X-Ray Hollow-Point SSOT (ZERO `bpy`, <= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "hollow-point-mushroom"
AUDIO_VERSION = "v3_action_sync"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 960, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS

ASSET_IDS: dict[str, str] = {
    "glock_blendkit_id": "57046a86-0d6b-4253-a105-462afcfe3c26",
    "actor_blendkit_id": "a748124d-1a85-41f8-859f-77b2f457ac05",
    "hdri_action": "courtyard_night",
    "hdri_fallback": "hangar_interior",
    "pbr_floor": "asphalt_pit_lane",
    "pbr_wall": "concrete_floor_worn_001",
    "pbr_steel": "metal_plate",
}

CALIBER_TRUE_MM, EXPANSION_RATIO, MUZZLE_VEL_MS = 9.02, 2.00, 360.0
HERO_DISPLAY_SCALE = 2.25
BULLET_RADIUS_M, BULLET_LENGTH_M = 0.0102, 0.0335
HOLLOW_CAVITY_DEPTH_M, HOLLOW_CAVITY_MOUTH_R = 0.0112, 0.0056
PETAL_COUNT, PETAL_MAX_CURL_DEG = 6, 148.0

# Continuous Action World Coordinates (meters, real human scale; Camera strictly Y < 0 looking +Y)
FLOOR_Z, BORE_Y, BORE_Z = 0.0, 0.0, 1.380
MUZZLE_X, BULLET_START_X = -1.350, -1.362
CHEST_ENTRY_X, CHEST_BACK_X, BULLET_STOP_X = 0.044, 0.300, 0.200
ACTOR_POS, ACTOR_YAW_DEG = (0.064, 0.036, 0.0), -62.0
ACTOR_EYE_WORLD = (-0.020, -0.024, 1.700)
XRAY_CENTER, XRAY_RADIUS_M, CAVITY_MAX_RADIUS_M = (0.148, 0.026, 1.375), 0.255, 0.068
GEL_ENTRY_X, GEL_EXIT_X, GEL_CENTER, TABLE_TOP_Z = CHEST_ENTRY_X, CHEST_BACK_X, XRAY_CENTER, FLOOR_Z

# 100% In-World Channel Branding (ZERO floating plaques, ZERO 2D watermark)
GLOCK_BRAND_MARK = "GOYAL S MO 9MM"
WALL_BRAND_MARK, WALL_BRAND_POS = "GOYAL S MO RANGE-06", (-0.550, 2.750, 1.780)
BRAND_MARK, BRAND_POS = GLOCK_BRAND_MARK, (MUZZLE_X - 0.132, -0.018, BORE_Z + 0.012)

BEATS: dict[str, tuple[int, int]] = {
    "B1_GLOCK_NOSE_MACRO": (1, 240),
    "B2_IMPACT_XRAY_HYDRAULIC": (241, 480),
    "B3_MUSHROOM_BLOOM": (481, 740),
    "B4_ENERGY_DUMP_STOP": (741, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_glock_fire_muzzle", 1, 52),
    ("2_bullet_time_nose", 53, 220),
    ("3_actor_chest_impact", 221, 295),
    ("4_xray_hydraulic_fill", 296, 480),
    ("5_six_petal_mushroom", 481, 740),
    ("6_energy_dump_stop", 741, 960),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# LOCKED Event Dictionary (+/- 1f synced to v3_action_sync Audio & Foley)
EV: dict[str, int] = {
    "bullet_spin_approach": 12,
    "nose_macro_lock": 96,
    "gel_impact": 260,
    "hydraulic_fill": 340,
    "petals_start_peel": 485,
    "cavity_peak": 670,
    "bgm_silence_start": 735,
    "bgm_resume": 755,
    "cavity_collapse": 760,
    "bullet_stop": 860,
    "ragdoll_floor_thud": 915,
}

# LOCKED Voice Segments (`v3_action_sync` — DO NOT MODIFY!)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1_nose_macro", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
     "text": "A 9mm hollow-point fires from the barrel hiding six razor-thin nose cuts."},
    {"id": "b2_gel_hydraulic", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
     "text": "The instant it strikes the target, hydraulic pressure floods the scooped-out tip."},
    {"id": "b3_mushroom_bloom", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
     "text": "Inside, all six copper petals peel violently backward into a jagged mushroom."},
    {"id": "b4_cavity_stop", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
     "text": "Doubling its width dumps all its energy—stopping dead without passing through."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (18, 115, 262, 370, 540, 660, 762, 910)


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


def muzzle_flash_t(f: float) -> float:
    """Blazing AgX muzzle flash envelope [0..1] erupting at f=12."""
    f = float(f)
    if f < 11.0 or f > 28.0:
        return 0.0
    return smoothstep(11.0, 15.0, f) if f <= 15.0 else max(0.0, 1.0 - smoothstep(15.0, 28.0, f))


def slide_recoil_x(f: float) -> float:
    """Glock 19 mechanical slide blowback along -X (m): locked crisp through f=20, peaks -0.044m @ f=28, locks @ f=48."""
    f = float(f)
    if f <= 20.0 or f >= 48.0:
        return 0.0
    return -0.044 * (smoothstep(20.0, 28.0, f) if f <= 28.0 else (1.0 - smoothstep(28.0, 48.0, f)))


def gun_recoil_pitch_deg(f: float) -> float:
    """Damped spring muzzle-flip kick (deg) starting at f=20 after bullet clears barrel & engraving reads crisp."""
    f = float(f)
    if f <= 20.0 or f >= 76.0:
        return 0.0
    dt = f - 20.0
    return 8.5 * math.exp(-dt / 12.0) * math.sin(min(dt / 4.5, 4.0 * math.pi))


def bullet_x(f: float) -> float:
    """C1-smooth bullet-time trajectory: muzzle -1.350m @ f=12 -> chest crater +0.044m @ f=260 -> sternum @ f=370 -> stop +0.200m @ f=860."""
    f = float(f)
    if f <= 12.0:
        return lerp(BULLET_START_X, MUZZLE_X, smoothstep(8.0, 12.0, f))
    if f <= 260.0:
        u = (f - 12.0) / 248.0
        warp = 0.50 * u + 0.50 * (u - 0.135 * math.sin(2.0 * math.pi * u))
        return lerp(MUZZLE_X, CHEST_ENTRY_X, clamp(warp, 0.0, 1.0))
    if f <= 860.0:
        u = (f - 260.0) / 600.0
        prog = 0.20 * (1.0 - (max(0.0, 1.0 - u) ** 2.0)) + 0.80 * (u * u * (3.0 - 2.0 * u))
        return lerp(CHEST_ENTRY_X, BULLET_STOP_X, clamp(prog, 0.0, 1.0))
    return BULLET_STOP_X


def bullet_spin_rad(f: float) -> float:
    """Right-hand rifling spin around +X (rad): steady in air, damped to 0 as copper petals bite tissue."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 12.0:
        return 0.0
    omega0 = 0.056
    if f <= 260.0:
        return omega0 * (f - 12.0)
    u = clamp((f - 260.0) / 600.0, 0.0, 1.0)
    return omega0 * 248.0 + omega0 * (600.0 / 3.5) * (1.0 - (max(0.0, 1.0 - u) ** 3.5))


def actor_recoil_t(f: float) -> float:
    """Somatic chest recoil jolt [0..1] triggered cleanly at EV['gel_impact']=260."""
    f = float(f)
    if f <= 259.0:
        return 0.0
    if f <= 274.0:
        return smoothstep(259.0, 274.0, f)
    return lerp(1.0, 0.32, smoothstep(274.0, 414.0, f))


def xray_window_t(f: float) -> float:
    """Seamless spatial X-ray torso window opening [0..1] on f=285..355 and fading cleanly to 0.0 on f=802..824."""
    ff = float(f)
    return smoothstep(285.0, 355.0, ff) * (1.0 - smoothstep(802.0, 824.0, ff))


def hydraulic_wedge_t(f: float) -> float:
    """Normalized [0..1] pressurized hydraulic fluid flooding scooped-out hollow tip (f=260..740)."""
    f = float(f)
    if f <= 260.0:
        return 0.0
    if f <= 390.0:
        return smoothstep(260.0, 390.0, f)
    if f <= 560.0:
        return lerp(1.0, 0.86, smoothstep(390.0, 560.0, f))
    return max(0.0, 0.86 * (1.0 - smoothstep(560.0, 740.0, f)))


def petal_bloom_t(f: float) -> float:
    """Normalized [0..1] 6-petal copper expansion: 0.0 intact -> ~0.35 @ f=540 -> 1.0 full 148 deg curl @ f=665."""
    f = float(f)
    if f <= 420.0:
        return 0.0
    if f <= 485.0:
        return 0.06 * smoothstep(420.0, 485.0, f)
    if f <= 665.0:
        u = (f - 485.0) / 180.0
        eased = u * u * (3.0 - 2.0 * u)
        return lerp(0.06, 1.0, 0.50 * eased + 0.50 * (max(0.0, u) ** 0.72))
    return 1.0


def petal_curl_deg(f: float) -> float:
    return PETAL_MAX_CURL_DEG * petal_bloom_t(f)

def lead_mushroom_t(f: float) -> float:
    return smoothstep(470.0, 675.0, float(f))

def cavity_radius(f: float) -> float:
    """Translucent cavitation stretch radius (m) inside X-ray torso: peak 0.068m @ f=670 -> collapse @ f=760."""
    f = float(f)
    if f <= 260.0:
        return 0.0
    if f <= 485.0:
        return lerp(0.006, 0.028, smoothstep(260.0, 485.0, f))
    if f <= 670.0:
        return lerp(0.028, CAVITY_MAX_RADIUS_M, smoothstep(485.0, 670.0, f))
    if f <= 735.0:
        return lerp(CAVITY_MAX_RADIUS_M, 0.062, smoothstep(670.0, 735.0, f))
    if f <= 768.0:
        return lerp(0.062, 0.016, smoothstep(735.0, 768.0, f))
    if f <= 808.0:
        return lerp(0.016, 0.026, smoothstep(768.0, 808.0, f))
    return lerp(0.026, 0.016, smoothstep(808.0, 860.0, f)) if f <= 860.0 else 0.016

def cavity_flash_intensity(f: float) -> float:
    """Normalized [0..1] kinetic energy dump & cavitation collapse amber-gold flash peaking @ f=760."""
    f = float(f)
    if f <= 746.0 or f >= 835.0:
        return 0.0
    return smoothstep(746.0, 760.0, f) if f <= 760.0 else (1.0 - smoothstep(760.0, 835.0, f))

def impact_ripple_t(f: float) -> float:
    if float(f) <= 259.0:
        return 0.0
    u = clamp((float(f) - 259.0) / 80.0, 0.0, 1.0)
    return 1.0 - (max(0.0, 1.0 - u) ** 1.75)

def impact_ripple_amp(f: float) -> float:
    f = float(f)
    if f <= 259.0 or f >= 345.0:
        return 0.0
    if f <= 264.0:
        return smoothstep(259.0, 264.0, f)
    u = (f - 264.0) / 81.0
    return math.exp(-2.8 * u) * (1.0 - u)


CAVITY_BUBBLES: tuple[tuple[float, float, float, float, float], ...] = (
    (310.0, 0.024, -0.008, BORE_Z + 0.008, 0.0040), (355.0, 0.046,  0.009, BORE_Z - 0.007, 0.0048),
    (410.0, 0.072, -0.012, BORE_Z - 0.009, 0.0054), (465.0, 0.098,  0.011, BORE_Z + 0.012, 0.0060),
    (525.0, 0.122, -0.015, BORE_Z + 0.010, 0.0068), (585.0, 0.145,  0.016, BORE_Z - 0.013, 0.0074),
    (645.0, 0.165, -0.013, BORE_Z - 0.015, 0.0070), (710.0, 0.178,  0.012, BORE_Z + 0.014, 0.0062),
    (755.0, 0.132, -0.007, BORE_Z + 0.006, 0.0058), (762.0, 0.154,  0.008, BORE_Z - 0.006, 0.0054),
    (768.0, 0.172, -0.006, BORE_Z + 0.007, 0.0048), (778.0, 0.186,  0.005, BORE_Z - 0.005, 0.0044),
)

# Continuous Action-Cinema One-Take Camera (Y < 0 strictly):
# (frame, cam_dx_from_tgt, cam_y, cam_z, tgt_x_override_or_None, tgt_z, lens, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, float, float, float, float | None, float, float, float, float], ...] = (
    (1.0,    0.040, -0.740, 1.385, -1.425, 1.352, 46.0, 4.4, -1.5),
    (18.0,   0.045, -0.760, 1.388, -1.405, 1.356, 46.0, 4.5, -1.2),
    (26.0,   0.048, -0.720, 1.388, -1.365, 1.365, 48.0, 4.8, -0.9),
    (40.0,   0.055, -0.375, 1.386, None,   1.378, 62.0, 5.4, -0.6),
    (65.0,   0.068, -0.335, 1.386, None,   1.378, 68.0, 5.8, -0.3),
    (115.0,  0.072, -0.325, 1.386, None,   1.378, 68.0, 6.0, -0.2),
    (185.0,  0.058, -0.345, 1.390, None,   1.380, 65.0, 5.8,  0.4),
    (232.0, -0.155, -1.140, 1.460,  0.070, 1.455, 44.0, 4.6,  1.2),
    (262.0, -0.150, -1.100, 1.458,  0.075, 1.455, 44.0, 4.8,  1.4),
    (296.0, -0.075, -0.840, 1.425,  0.085, 1.418, 48.0, 5.6,  0.9),
    (370.0, -0.055, -0.365, 1.388, None,   1.380, 64.0, 6.2,  0.5),
    (485.0, -0.056, -0.355, 1.388, None,   1.380, 64.0, 6.4,  0.3),
    (565.0, -0.054, -0.365, 1.390, None,   1.380, 64.0, 6.4,  0.2),
    (660.0, -0.046, -0.375, 1.392, None,   1.380, 63.0, 6.4,  0.1),
    (762.0, -0.036, -0.375, 1.394,  0.184, 1.382, 62.5, 6.3,  0.0),
    (792.0, -0.044, -0.450, 1.395,  0.196, 1.380, 59.0, 5.6,  0.0),
    (832.0, -0.140, -1.560, 1.375,  0.290, 1.240, 38.0, 3.0, -0.8),
    (872.0, -1.250, -2.080, 1.560,  0.260, 0.780, 44.0, 2.8, -0.8),
    (912.0, -2.180, -2.140, 2.020,  0.200, 0.190, 50.0, 2.8, -0.5),
    (942.0, -2.350, -2.020, 2.180,  0.150, 0.140, 52.0, 2.8, -0.4),
    (960.0, -2.350, -2.020, 2.180,  0.150, 0.140, 52.0, 2.8, -0.3),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def _knot_tgt_x(k: tuple[Any, ...]) -> float:
    return float(k[4]) if k[4] is not None else bullet_x(float(k[0]))


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous Action-Cinema One-Take Camera (Catmull-Rom, bullet-locked during flight, Y < 0)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots, seg = _CAM_KNOTS, len(_CAM_KNOTS) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    dx = _catmull(k0[1], k1[1], k2[1], k3[1], t)
    cy = _catmull(k0[2], k1[2], k2[2], k3[2], t)
    cz = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    tz = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    lens = _catmull(k0[6], k1[6], k2[6], k3[6], t)
    fstop = clamp(_catmull(k0[7], k1[7], k2[7], k3[7], t), 2.0, 6.8)
    roll = _catmull(k0[8], k1[8], k2[8], k3[8], t)
    tx = bullet_x(f) if (k1[4] is None and k2[4] is None) else _catmull(_knot_tgt_x(k0), _knot_tgt_x(k1), _knot_tgt_x(k2), _knot_tgt_x(k3), t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": (tx + dx, cy, cz), "tgt": (tx, 0.0, tz), "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smoothly evolving action-focus AABB across Glock fire -> bullet-time -> character impact -> X-ray mushroom."""
    f = float(f)
    bx = bullet_x(f)
    if f <= 38.0:
        u = smoothstep(20.0, 38.0, f)
        return (
            (lerp(-1.535, bx - 0.028, u), lerp(-0.022, -0.016, u), lerp(1.275, BORE_Z - 0.016, u)),
            (lerp(-1.315, bx + 0.024, u), lerp( 0.022,  0.016, u), lerp(1.425, BORE_Z + 0.016, u)),
        )
    if f <= 205.0:
        return ((bx - 0.028, -0.016, BORE_Z - 0.016), (bx + 0.024, 0.016, BORE_Z + 0.016))
    if f <= 315.0:
        w = smoothstep(205.0, 238.0, f) * (1.0 - smoothstep(282.0, 315.0, f))
        return (
            (lerp(bx - 0.028, -0.030, w), -lerp(0.018, 0.105, w), lerp(BORE_Z - 0.018, 1.255, w)),
            (lerp(bx + 0.024,  0.220, w),  lerp(0.018, 0.105, w), lerp(BORE_Z + 0.018, 1.710, w)),
        )
    if f <= 795.0:
        u_bloom, r_b = petal_bloom_t(f), lerp(0.018, 0.028, petal_bloom_t(f))
        return ((bx - lerp(0.028, 0.038, u_bloom), -r_b, BORE_Z - r_b), (bx + 0.022, r_b, BORE_Z + r_b))
    u_st, u_fl = smoothstep(795.0, 862.0, f), smoothstep(860.0, 915.0, f)
    x0 = lerp(lerp(bx - 0.038, 0.08, u_st), 0.10, u_fl)
    x1 = lerp(lerp(bx + 0.022, 0.62, u_st), 1.24, u_fl)
    y0, y1 = lerp(-0.028, 0.04, u_fl), lerp(lerp(0.028, 0.32, u_st), 0.72, u_fl)
    z0 = lerp(lerp(BORE_Z - 0.028, 0.76, u_st), 0.01, u_fl)
    z1 = lerp(lerp(BORE_Z + 0.028, 1.58, u_st), 0.38, u_fl)
    return ((x0, y0, z0), (x1, y1, z1))
