"""hollowpoint_contract.py — Episode #6 Ballistic Gel One-Take Pure-Python SSOT (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "hollow-point-mushroom"
AUDIO_VERSION = "v1_hollow_point_mushroom_16s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 960, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS

ASSET_IDS: dict[str, str] = {
    "bullet_blendkit_id": "4f000bdf-e84f-4f94-a880-c105f9ad4560",
    "bullet_blendkit_query": "9mm JHP hollow point",
    "hdri_studio": "studio_small_09",
    "pbr_table_steel": "metal_plate",
    "pbr_copper_jacket": "metal_plate",
    "pbr_lead_core": "rough_plasterbrick_05",
}

# Real 9x19mm JHP spec & hero macro scale (axis along +X, Y=0, Z=0).
CALIBER_TRUE_MM, EXPANSION_RATIO, MUZZLE_VEL_MS = 9.02, 2.00, 360.0
HERO_DISPLAY_SCALE = 1.45
BULLET_RADIUS_M, BULLET_LENGTH_M = 0.0065, 0.0220  # 13 mm dia -> 26 mm 6-petal copper rose
HOLLOW_CAVITY_DEPTH_M, HOLLOW_CAVITY_MOUTH_R = 0.0072, 0.0034
PETAL_COUNT, PETAL_MAX_CURL_DEG = 6, 105.0

# Canonical World Coordinates: Bullet flies +X along (Y=0, Z=0); Camera strictly Y < 0 looking +Y.
BORE_Y, BORE_Z = 0.0, 0.0
BULLET_START_X, GEL_ENTRY_X, GEL_EXIT_X, BULLET_STOP_X = -0.240, -0.120, 0.260, 0.110
GEL_SIZE = (0.380, 0.160, 0.160)   # 0.38 m FBI 10% ordnance gelatin block (X: -0.12 -> +0.26)
GEL_CENTER = (0.070, 0.0, 0.0)
GEL_IOR, CAVITY_MAX_RADIUS_M = 1.38, 0.058

# Mode A/B High-Speed Phantom Ballistics Lab: Table, Laser Grid Backdrop & Dual Strobes.
TABLE_TOP_Z, BACKDROP_Y, BACKDROP_HEX, LASER_GRID_STEP_M = -0.080, 0.420, "#0d1822", 0.010
STROBE_CYAN_POS = (0.060, 0.240, 0.220)
STROBE_AMBER_POS = (-0.080, 0.220, -0.020)

# 100% In-World Channel Branding (ZERO floating plaques, ZERO 2D watermark)
CASING_BRAND_MARK = "GOYAL S MO 9MM JHP"
RAIL_BRAND_MARK = "GOYAL S MO LAB-06"
RAIL_BRAND_POS = (0.045, -0.096, -0.086)
BRAND_MARK, BRAND_POS = RAIL_BRAND_MARK, RAIL_BRAND_POS

# 4 Seamless High-Speed Phantom One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_NOSE_MACRO": (1, 240),
    "B2_GEL_HYDRAULIC": (241, 480),
    "B3_MUSHROOM_BLOOM": (481, 740),
    "B4_CAVITY_STOP": (741, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_phantom_nose_macro", 1, 240),
    ("2_gel_entry_hydraulic", 241, 480),
    ("3_six_petal_mushroom", 481, 740),
    ("4_collapse_dead_stop", 741, 960),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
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
}

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_nose_macro", "start_s": 0.08, "max_end_s": 3.92, "rate": "+6%",
        "text": "Look closely at the tip of a hollow-point bullet — that tiny scooped-out nose hides six razor-thin copper cuts.",
    },
    {
        "id": "b2_gel_hydraulic", "start_s": 4.05, "max_end_s": 7.90, "rate": "+5%",
        "text": "The instant it hits soft gel, intense fluid pressure rushes inside the hollow nose like a hydraulic wedge.",
    },
    {
        "id": "b3_mushroom_bloom", "start_s": 8.05, "max_end_s": 12.22, "rate": "+6%",
        "text": "From the inside out, all six copper petals peel violently backward, doubling the bullet's diameter into a jagged mushroom.",
    },
    {
        "id": "b4_cavity_stop", "start_s": 12.60, "max_end_s": 15.88, "rate": "+5%",
        "text": "That huge surface area acts like a parachute, dumping all its energy inside and stopping dead without passing through.",
    },
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 4, "max_chars": 24, "ndc_y_center": -0.562,
}

# 8 Hero QA Frames: Macro Mute Test, Nose Lock, Gel Entry, Hydraulic Fill, 35% Peel, 100% Mushroom, Collapse, Stop
QA_HERO_FRAMES: tuple[int, ...] = (24, 115, 264, 370, 540, 670, 762, 910)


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


def bullet_x(f: float) -> float:
    """C1-smooth 9mm JHP trajectory: -0.240 m -> gel entry -0.120 m @ f=260 -> drag stop +0.110 m @ f=860."""
    f = float(f)
    if f <= 1.0:
        return BULLET_START_X
    if f <= 260.0:
        u = (f - 1.0) / 259.0
        return BULLET_START_X + (GEL_ENTRY_X - BULLET_START_X) * (0.45 * u + 0.55 * u * u)
    if f <= 860.0:
        u = (f - 260.0) / 600.0
        return GEL_ENTRY_X + (BULLET_STOP_X - GEL_ENTRY_X) * (1.0 - (max(0.0, 1.0 - u) ** 1.873))
    return BULLET_STOP_X


def bullet_vel_x(f: float) -> float:
    """Instantaneous longitudinal velocity (m/frame) matching bullet_x(f) for motion blur & fluid drag."""
    f = float(f)
    if f <= 1.0 or f >= 860.0:
        return 0.0
    if f <= 260.0:
        u = (f - 1.0) / 259.0
        return ((GEL_ENTRY_X - BULLET_START_X) / 259.0) * (0.45 + 1.10 * u)
    u = (f - 260.0) / 600.0
    return ((BULLET_STOP_X - GEL_ENTRY_X) / 600.0) * 1.873 * (max(0.0, 1.0 - u) ** 0.873)


def bullet_spin_rad(f: float) -> float:
    """Right-hand rifling spin around +X (rad): steady in air, damped to 0 as copper petals bite gel."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    omega0 = 0.048
    if f <= 260.0:
        return omega0 * (f - 1.0)
    u = clamp((f - 260.0) / 600.0, 0.0, 1.0)
    return omega0 * 259.0 + omega0 * (600.0 / 3.4) * (1.0 - (max(0.0, 1.0 - u) ** 3.4))


def hydraulic_wedge_t(f: float) -> float:
    """Normalized [0..1] pressurized gel fluid packing into hollow nose cavity (f=260..560)."""
    f = float(f)
    if f <= 260.0:
        return 0.0
    if f <= 390.0:
        return smoothstep(260.0, 390.0, f)
    if f <= 560.0:
        return lerp(1.0, 0.85, smoothstep(390.0, 560.0, f))
    return max(0.0, 0.85 * (1.0 - smoothstep(560.0, 740.0, f)))


def petal_bloom_t(f: float) -> float:
    """Normalized [0..1] 6-petal copper expansion: 0.0 intact -> ~0.35 @ f=540 -> 1.0 full 105 deg curl @ f=670."""
    f = float(f)
    if f <= 410.0:
        return 0.0
    if f <= 485.0:
        return 0.06 * smoothstep(410.0, 485.0, f)
    if f <= 670.0:
        u = (f - 485.0) / 185.0
        eased = u * u * (3.0 - 2.0 * u)
        return lerp(0.06, 1.0, 0.50 * eased + 0.50 * (max(0.0, u) ** 0.72))
    return 1.0


def petal_curl_deg(f: float) -> float:
    """Physical outward curl angle (deg) of each scored copper petal: 0 deg -> 105 deg."""
    return PETAL_MAX_CURL_DEG * petal_bloom_t(f)


def lead_mushroom_t(f: float) -> float:
    """Normalized [0..1] soft lead core radial flattening inside opening copper petals."""
    return smoothstep(470.0, 680.0, float(f))


def cavity_radius(f: float) -> float:
    """Translucent temporary stretch cavity radius (m): 0.0 -> 0.058 m peak @ f=670 -> collapse @ f=760."""
    f = float(f)
    if f <= 260.0:
        return 0.0
    if f <= 485.0:
        return lerp(0.004, 0.024, smoothstep(260.0, 485.0, f))
    if f <= 670.0:
        return lerp(0.024, CAVITY_MAX_RADIUS_M, smoothstep(485.0, 670.0, f))
    if f <= 735.0:
        return lerp(CAVITY_MAX_RADIUS_M, 0.054, smoothstep(670.0, 735.0, f))
    if f <= 768.0:
        return lerp(0.054, 0.011, smoothstep(735.0, 768.0, f))
    if f <= 804.0:
        return lerp(0.011, 0.021, smoothstep(768.0, 804.0, f))
    if f <= 855.0:
        return lerp(0.021, 0.012, smoothstep(804.0, 855.0, f))
    return 0.012


def cavity_flash_intensity(f: float) -> float:
    """Normalized [0..1] cavitation implosion shock flash peaking at EV['cavity_collapse']=760."""
    f = float(f)
    if f <= 746.0 or f >= 792.0:
        return 0.0
    return smoothstep(746.0, 760.0, f) if f <= 760.0 else (1.0 - smoothstep(760.0, 792.0, f))


def gel_ripple_t(f: float) -> float:
    """Normalized [0..1] concentric surface shock ripple progression across gel entry face (X=-0.120 m)."""
    f = float(f)
    if f <= 260.0:
        return 0.0
    u = clamp((f - 260.0) / 180.0, 0.0, 1.0)
    return 1.0 - (max(0.0, 1.0 - u) ** 1.65)


def gel_ripple_amp(f: float) -> float:
    """Damped amplitude envelope [0..1] of gel entry face concentric ripples (peaks f=268, decays by f=520)."""
    f = float(f)
    if f <= 260.0 or f >= 520.0:
        return 0.0
    if f <= 268.0:
        return smoothstep(260.0, 268.0, f)
    u = (f - 268.0) / 252.0
    return math.exp(-3.2 * u) * (1.0 - u)


# Deterministic cavitation micro-bubbles trailing inside collapsed gel channel: (f_spawn, x, y, z, r_max)
CAVITY_BUBBLES: tuple[tuple[float, float, float, float, float], ...] = (
    (310.0, -0.095, -0.008,  0.007, 0.0038), (355.0, -0.068,  0.009, -0.006, 0.0044),
    (410.0, -0.036, -0.011, -0.008, 0.0050), (465.0, -0.002,  0.010,  0.011, 0.0056),
    (525.0,  0.026, -0.014,  0.009, 0.0064), (585.0,  0.052,  0.015, -0.012, 0.0072),
    (645.0,  0.074, -0.012, -0.014, 0.0068), (710.0,  0.088,  0.011,  0.013, 0.0060),
    (755.0,  0.045, -0.006,  0.005, 0.0055), (762.0,  0.064,  0.007, -0.005, 0.0052),
    (768.0,  0.082, -0.005,  0.006, 0.0048), (778.0,  0.096,  0.004, -0.004, 0.0042),
)

# Unique Phantom Ballistics Lab One-Take Camera (Y < 0 strictly):
# 90mm Nose Macro Orbit -> Gel Impact Side-3/4 -> Front-3/4 Copper Rose Money-Shot -> Lab Crane Reveal.
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   (-0.180, -0.228,  0.008), (-0.240, 0.0, -0.004), 88.0, 5.6, -2.0),
    (96.0,  (-0.152, -0.222,  0.006), (-0.212, 0.0, -0.004), 92.0, 5.8, -1.4),
    (195.0, (-0.125, -0.240,  0.010), (-0.160, 0.0, -0.005), 82.0, 6.0,  0.4),
    (260.0, (-0.098, -0.285,  0.014), (-0.124, 0.0, -0.006), 74.0, 6.2,  1.6),
    (370.0, (-0.012, -0.320,  0.016), (-0.052, 0.0, -0.008), 66.0, 6.3,  2.2),
    (485.0, ( 0.068, -0.375,  0.018), ( 0.006, 0.0, -0.010), 60.0, 6.4,  1.8),
    (575.0, ( 0.116, -0.455,  0.020), ( 0.036, 0.0, -0.012), 54.0, 6.4,  1.1),
    (670.0, ( 0.156, -0.505,  0.022), ( 0.062, 0.0, -0.015), 50.0, 6.5,  0.5),
    (760.0, ( 0.140, -0.555,  0.024), ( 0.070, 0.0, -0.016), 47.0, 6.2,  0.2),
    (860.0, ( 0.114, -0.635,  0.026), ( 0.072, 0.0, -0.020), 43.0, 6.0,  0.0),
    (960.0, ( 0.088, -0.720,  0.028), ( 0.070, 0.0, -0.024), 40.0, 5.8,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous Phantom High-Speed Ballistics Lab One-Take Camera (Catmull-Rom, Y < 0)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots, seg = _CAM_KNOTS, len(_CAM_KNOTS) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 5.6, 6.8)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smoothly evolving ballistic focus AABB across all 4 beats for 8-corner 9:16 framing QA."""
    f = float(f)
    bx = bullet_x(f)
    u_ent = smoothstep(220.0, 300.0, f)
    u_cav = smoothstep(450.0, 620.0, f)
    u_rev = smoothstep(745.0, 930.0, f)
    rear_dx = lerp(lerp(0.014, 0.024, u_ent), 0.056, u_cav)
    front_dx = lerp(0.011, 0.020, u_cav)
    r_lat = max(lerp(0.008, 0.016, u_ent), cavity_radius(f))
    x0 = lerp(bx - rear_dx, -0.045, u_rev)
    x1 = lerp(bx + front_dx, 0.185, u_rev)
    ry = lerp(r_lat, 0.072, u_rev)
    rz = lerp(r_lat, 0.078, u_rev)
    return ((x0, -ry, -rz), (x1, ry, rz))
