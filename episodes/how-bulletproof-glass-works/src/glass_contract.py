"""glass_contract.py — Episode #11 V2 Pure-Python SSOT for `how-bulletproof-glass-works` (ZERO `bpy`, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG, AUDIO_VERSION = "how-bulletproof-glass-works", "v1_bulletproof_glass_26s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1560, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 26.00 s (IMMUTABLE — synced to approved voiceover)

ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09", "pbr_steel": "Metal009", "pbr_frame": "Metal009",
    "pbr_copper": "Metal048B", "pbr_bench": "concrete_floor_02",
    "pistol_glb": "pistol_glock_9mm.glb", "cartridge_glb": "cartridge_9mm_parabellum.glb",
    "bullet_glb": "bullet_9mm_parabellum.glb", "bullet_stl": "bullet_9mm_cad.stl",
    "clamp_stl": "heavy_c_clamp.stl", "vise_glb": "machinist_bench_vise.glb",
    "camera_glb": "high_speed_camera.glb", "tripod_glb": "lab_tripod_full.glb", "flood_glb": "studio_flood_light.glb",
}
CYC_TEAL_LINEAR: tuple[float, float, float] = (0.016, 0.210, 0.286)

HERO_SCALE, STACK_THICK_MM, REAL_BULLET_DIA_MM, REAL_BULLET_LEN_MM = 10.0, 30.0, 9.02, 15.20
HERTZIAN_HALF_ANGLE_DEG = 48.0

# Coaxial Firing Pistol Rig (true-scale 9mm Glock in Ransom ballistic rest aimed +X at Y=0, Z=0)
PISTOL_MUZZLE_X, PISTOL_MACRO_SCALE = -0.5600, 2.850
PISTOL_ALIGN_EULER_DEG = (90.0, -90.0, 0.0)
PISTOL_SLIDE_STROKE_M, PISTOL_EJECT_PORT_POS = -0.1150, (-0.9850, -0.0320, 0.0280)
PISTOL_FIRE_START, PISTOL_MUZZLE_EXIT, PISTOL_FIRE_END = 14, 18, 32

BULLET_SPAWN_X, BULLET_IMPACT_X, BULLET_STOP_X = PISTOL_MUZZLE_X, 0.0000, 0.2850
BULLET_RADIUS, BULLET_LEN = 0.0195, 0.0660
BULLET_MUSHROOM_RAD_MAX, BULLET_MUSHROOM_LEN_MIN = 1.85, 0.50

# Architecturally Legible 7-Ply Laminated Stack: sleek 16mm PVB (~22-25% of glass slabs), total 300.0mm
LAYERS: tuple[tuple[str, str, float, float], ...] = (
    ("L1_outer_glass", "glass_hard", 0.0000, 0.0720),
    ("L2_pvb_1",       "pvb",        0.0720, 0.0880),
    ("L3_mid_glass",   "glass_core", 0.0880, 0.1600),
    ("L4_pvb_2",       "pvb",        0.1600, 0.1760),
    ("L5_inner_glass", "glass_back", 0.1760, 0.2400),
    ("L6_pvb_3",       "pvb",        0.2400, 0.2560),
    ("L7_polycarb",    "polycarb",   0.2560, 0.3000),
)
GLASS_X0, GLASS_X1 = 0.0000, 0.3000
PANEL_HALF_Z, PANEL_Y0, PANEL_Y1 = 0.2400, 0.0000, 0.3800
FRAME_X0, FRAME_X1, FRAME_RAIL_H = -0.0220, 0.3240, 0.0580
POLYCARB_MAX_BULGE_M, POLYCARB_REST_BULGE_M = 0.0640, 0.0520
CONE_MAX_RADIUS_M = 0.2050

# 100% In-World 3D Diegetic Channel Branding (ZERO 2D overlay)
FRAME_BRAND_TEXT, FRAME_BRAND_POS = "BALLISTIC LAB // GOYAL S MO", (0.1500, -0.0020, PANEL_HALF_Z + 0.0285)
CLAMP_STAMP_TEXT, CLAMP_STAMP_POS = "GOYAL S MO • UL-752", (0.1500, -0.0012, -PANEL_HALF_Z - 0.0285)

BEATS: dict[str, tuple[int, int]] = {
    "B1_OUTER_SHATTER_MUSHROOM": (1, 476), "B2_HERTZIAN_CONE": (477, 732),
    "B3_PVB_STRETCH": (733, 992), "B4_POLYCARBONATE_TRAMPOLINE": (993, 1560),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_outer_shatter_mushroom", 1, 476), ("2_hertzian_cone_spread", 477, 732),
    ("3_pvb_plastic_stretch", 733, 992), ("4_polycarb_trampoline_trap", 993, 1560),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# IMMUTABLE Event Dictionary (synced +/- 1f to Voice Waveform & Foley)
EV: dict[str, int] = {
    "bullet_whiz": 36, "outer_impact": 66, "outer_shatter": 203, "tip_crunch": 300,
    "tip_flatten": 318, "mushroom_peak": 440, "crack_start": 521, "cone_spread": 561,
    "cone_peak": 700, "pvb_engage": 798, "pvb_stretch": 890, "pvb_soak_peak": 950,
    "polycarb_engage": 1068, "polycarb_bow": 1169, "trampoline_peak": 1228,
    "bgm_silence_start": 1260, "slug_dead_stop": 1276, "bgm_resume": 1278,
    "slug_trapped": 1337, "shards_held": 1433, "safe_payoff": 1487,
}
L5_CRACK_START = 692  # Strictly after bullet/shockwave crosses L4 PVB into L5 (ZERO cracks in L5 at f=620)

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1a_outer_shatter", "start_s": 0.08, "max_end_s": 4.64, "rate": "+0%",
     "text": "When a speeding bullet hits bulletproof glass, the hard outer layer shatters on purpose."},
    {"id": "b1b_blunt_mushroom", "start_s": 4.74, "max_end_s": 7.92, "rate": "+0%",
     "text": "That crunch flattens the soft metal tip into a blunt mushroom."},
    {"id": "b2_hertzian_cone", "start_s": 8.04, "max_end_s": 12.18, "rate": "+0%",
     "text": "Next, the cracked glass spreads that deadly punch outward in a wide cone."},
    {"id": "b3_pvb_stretch", "start_s": 12.30, "max_end_s": 16.44, "rate": "+0%",
     "text": "Behind it, tough plastic layers between the glass stretch to soak up the force."},
    {"id": "b4a_polycarb_bow", "start_s": 16.64, "max_end_s": 21.18, "rate": "+0%",
     "text": "Finally, a flexible polycarbonate sheet on the back bows outward like a trampoline."},
    {"id": "b4b_safe_trap", "start_s": 21.30, "max_end_s": 25.44, "rate": "+0%",
     "text": "It traps the flattened slug and every razor-sharp shard completely safely."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (24, 36, 72, 218, 444, 620, 900, 1245, 1450)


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


def pistol_trigger_deg(f: float) -> float:
    f = float(f)
    return 24.0 * smoothstep(2.0, 14.0, f) * (1.0 - 0.65 * smoothstep(46.0, 68.0, f))


def pistol_slide_dx(f: float) -> float:
    f = float(f)
    if f < 28.0 or f > 72.0:
        return 0.0
    if f <= 42.0:
        return PISTOL_SLIDE_STROKE_M * (smoothstep(28.0, 42.0, f) ** 0.78)
    return PISTOL_SLIDE_STROKE_M * (1.0 - smoothstep(42.0, 68.0, f))


def casing_pose(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    f = float(f)
    p0 = (-0.9850, -0.0200, 0.0220)
    if f <= 29.0:
        return (p0, (0.0, 0.0, 0.0))
    t = (f - 29.0) / float(FPS)
    return ((p0[0] + 0.30 * t, p0[1] - 0.36 * t, p0[2] + 1.52 * t - 2.20 * t * t), (t * 32.0, t * 48.0, t * 22.0))


def outer_shatter_progress(f: float) -> float:
    f = float(f)
    return clamp(0.34 * smoothstep(EV["outer_impact"], EV["outer_shatter"] - 10, f) + 0.66 * smoothstep(EV["outer_shatter"] - 6, EV["tip_crunch"] + 16, f), 0.0, 1.0)


def mushroom_factor(f: float) -> float:
    f = float(f)
    return clamp(0.22 * smoothstep(EV["outer_impact"] + 8, EV["tip_crunch"], f) + 0.78 * smoothstep(EV["tip_crunch"] - 6, EV["mushroom_peak"] + 12, f), 0.0, 1.0)


def hertzian_cone_progress(f: float) -> float:
    f = float(f)
    return clamp(0.18 * smoothstep(EV["mushroom_peak"] + 6, EV["crack_start"] + 14, f) + 0.82 * smoothstep(EV["crack_start"] + 4, EV["cone_peak"] + 18, f), 0.0, 1.0)


def pvb_stretch_factor(f: float) -> float:
    f = float(f)
    return clamp(smoothstep(EV["pvb_engage"] - 24, EV["pvb_soak_peak"] + 28, f) * (1.0 - 0.10 * smoothstep(EV["slug_dead_stop"], EV["slug_trapped"] + 40, f)), 0.0, 1.0)


def polycarb_bulge_m(f: float) -> float:
    f = float(f)
    if f < EV["polycarb_engage"] - 18:
        return 0.0
    if f <= EV["slug_dead_stop"]:
        return POLYCARB_MAX_BULGE_M * (smoothstep(EV["polycarb_engage"] - 18, EV["slug_dead_stop"], f) ** 1.08)
    dt = (f - EV["slug_dead_stop"]) / float(FPS)
    return clamp(POLYCARB_REST_BULGE_M + (POLYCARB_MAX_BULGE_M - POLYCARB_REST_BULGE_M) * math.exp(-dt * 3.6) * math.cos(dt * 12.2), 0.0, POLYCARB_MAX_BULGE_M)


def bullet_pose(f: float) -> tuple[float, float, float, float]:
    """Return `(nose_x, rad_scale, len_scale, spin_rad)` from pistol muzzle exit (`f=16`) to trapped dead stop."""
    f = float(f)
    mf = mushroom_factor(f)
    rad_s, len_s = lerp(1.0, BULLET_MUSHROOM_RAD_MAX, mf), lerp(1.0, BULLET_MUSHROOM_LEN_MIN, mf)
    if f <= 16.0:
        return (PISTOL_MUZZLE_X - 0.025, 1.0, 1.0, 0.0)
    if f <= EV["outer_impact"]:
        u = clamp((f - 16.0) / float(EV["outer_impact"] - 16), 0.0, 1.0)
        return (lerp(PISTOL_MUZZLE_X - 0.015, BULLET_IMPACT_X, u ** 0.96), rad_s, len_s, u * 16.0)
    if f <= EV["mushroom_peak"]:
        u = smoothstep(EV["outer_impact"], EV["mushroom_peak"], f)
        return (lerp(0.0000, 0.0880, u ** 0.78), rad_s, len_s, 16.0 + 4.2 * (1.0 - (1.0 - u) ** 2))
    if f <= EV["cone_peak"]:
        u = smoothstep(EV["mushroom_peak"], EV["cone_peak"], f)
        return (lerp(0.0880, 0.1750, u), rad_s, len_s, 20.2 + 1.4 * u)
    if f <= EV["pvb_soak_peak"]:
        u = smoothstep(EV["cone_peak"], EV["pvb_soak_peak"], f)
        return (lerp(0.1750, 0.2500, u), rad_s, len_s, 21.6 + 0.5 * u)
    if f <= EV["slug_dead_stop"]:
        u = smoothstep(EV["pvb_soak_peak"], EV["slug_dead_stop"], f)
        return (lerp(0.2500, BULLET_STOP_X + 0.0200, u ** 0.86), rad_s, len_s, 22.1 + 0.15 * u)
    dt = (f - EV["slug_dead_stop"]) / float(FPS)
    return (BULLET_STOP_X + 0.0200 * math.exp(-dt * 4.0) * math.cos(dt * 12.2), rad_s, len_s, 22.25)


def ply_bulge_displacements(f: float) -> dict[str, float]:
    """Rigid brittle glass (`L1=0`, `L3<=1.8mm`, `L5<=3.0mm`) vs monotonic permanently-bowed PVB (`L2/L4/L6`) & smooth L7 dome."""
    ff = float(f)
    sh, cn, pvb = outer_shatter_progress(ff), hertzian_cone_progress(ff), pvb_stretch_factor(ff)
    pb = clamp(polycarb_bulge_m(ff) / max(1e-6, POLYCARB_MAX_BULGE_M), 0.0, 1.0)
    pvb_pre_l6 = 0.0185 * pvb * smoothstep(float(EV["pvb_engage"] - 20), float(EV["pvb_stretch"] + 10), ff)
    d1 = 0.0
    # L2 permanently bows forward visibly by f=444 (17.5mm) and stays stretched at 22mm across f=620..1560 (zero snap-back)
    d2 = clamp(0.0175 * smoothstep(285.0, 440.0, ff) + 0.0045 * smoothstep(440.0, 560.0, ff), 0.0, 0.0220)
    d3 = clamp(0.0006 * sh + 0.0012 * cn, 0.0, 0.0018)
    # L4 bows early by f=620, stretches deeply to 26mm by f=900, and stays permanently bowed through f=1560
    d4 = clamp(0.0095 * smoothstep(540.0, 660.0, ff) + 0.0165 * smoothstep(660.0, 895.0, ff), 0.0, 0.0260)
    d5 = clamp(0.0010 * cn + 0.0020 * pvb, 0.0, 0.0030)
    d7 = clamp(max(POLYCARB_MAX_BULGE_M * pb, pvb_pre_l6 * 0.78), 0.0, POLYCARB_MAX_BULGE_M)
    d6 = clamp(max(d7, pvb_pre_l6), 0.0, POLYCARB_MAX_BULGE_M)
    return {
        "L1_outer_glass": d1, "L2_pvb_1": d2, "L3_mid_glass": d3, "L4_pvb_2": d4,
        "L5_inner_glass": d5, "L6_pvb_3": d6, "L7_polycarb": d7,
    }


# Dynamic 3-Speed One-Take 9:16 Camera Knots: (frame, loc, tgt, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    (-2.960, -1.140, -0.020), (-0.750, 0.0, -0.220), 55.5, 3.2,  0.3),
    (24.0,   (-2.940, -1.140, -0.020), (-0.740, 0.0, -0.220), 56.0, 3.0,  0.2),
    (36.0,   (-2.450, -1.300, -0.020), (-0.370, 0.0, -0.200), 59.5, 2.8,  0.1),
    (44.0,   (-1.950, -1.480,  0.020), (-0.180, 0.0, -0.140), 62.5, 2.6, -0.1),
    (66.0,   (-0.340, -1.490,  0.105), ( 0.090, 0.0, -0.002), 73.5, 2.1, -0.6),
    (140.0,  (-0.340, -1.520,  0.105), ( 0.100, 0.0, -0.002), 75.5, 2.1, -0.7),
    (218.0,  (-0.340, -1.520,  0.105), ( 0.105, 0.0, -0.002), 75.5, 2.1, -0.8),
    (360.0,  (-0.260, -1.520,  0.100), ( 0.115, 0.0, -0.015), 76.0, 2.2, -0.5),
    (476.0,  (-0.160, -1.520,  0.095), ( 0.128, 0.0, -0.025), 76.5, 2.2,  0.2),
    (620.0,  (-0.020, -1.580,  0.100), ( 0.148, 0.0, -0.034), 76.0, 2.3,  0.7),
    (732.0,  ( 0.140, -1.620,  0.105), ( 0.154, 0.0,  0.004), 75.0, 2.3,  0.5),
    (890.0,  ( 0.355, -1.650,  0.112), ( 0.160, 0.0,  0.018), 74.6, 2.3, -0.4),
    (1068.0, ( 0.780, -1.600,  0.132), ( 0.195, 0.0, -0.022), 66.0, 2.4, -0.8),
    (1245.0, ( 1.045, -1.565,  0.146), ( 0.232, 0.0, -0.026), 60.5, 2.4, -0.9),
    (1278.0, ( 1.050, -1.585,  0.146), ( 0.226, 0.0, -0.032), 59.5, 2.4, -0.7),
    (1450.0, ( 0.900, -1.660,  0.145), ( 0.165, 0.0, -0.095), 52.0, 2.8,  0.3),
    (1560.0, ( 0.840, -1.760,  0.140), ( 0.155, 0.0, -0.100), 50.0, 3.0,  0.4),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """Continuous 9:16 ballistics cinema camera: 3/4 Glock establish -> tight crater macro -> cross-section -> rear trampoline -> wide payoff."""
    f, knots = clamp(float(f), 1.0, float(TOTAL_FRAMES)), _CAM_KNOTS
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
    lens = clamp(_catmull(k0[3], k1[3], k2[3], k3[3], t), 38.0, 90.0)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 5.6)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def _lerp_aabb(a: tuple[tuple[float, float, float], tuple[float, float, float]], b: tuple[tuple[float, float, float], tuple[float, float, float]], t: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (lerp3(a[0], b[0], t), lerp3(a[1], b[1], t))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smoothly blended focal hero AABB for 9:16 8-corner framing & subtitle-clearance QA."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    b_gun = ((-1.25, -0.05, -0.44), (0.24, 0.08, 0.22))
    b_whiz = ((-0.80, -0.04, -0.26), (0.16, 0.08, 0.18))
    b_impact = ((-0.05, -0.02, -0.14), (0.14, 0.08, 0.14))
    b_mush = ((-0.02, -0.02, -0.14), (0.18, 0.08, 0.14))
    b_cone = ((0.00, -0.02, -0.18), (0.28, 0.10, 0.18))
    b_pvb = ((0.04, -0.02, -0.18), (0.31, 0.10, 0.18))
    b_poly = ((0.14, -0.02, -0.18), (0.36, 0.10, 0.18))
    b_wide = ((-0.02, -0.02, -0.28), (0.36, 0.14, 0.28))
    if f <= 26.0:
        return b_gun
    if f <= 46.0:
        return _lerp_aabb(b_gun, b_whiz, smoothstep(26.0, 36.0, f))
    if f <= 80.0:
        return _lerp_aabb(b_whiz, b_impact, smoothstep(46.0, 66.0, f))
    if f <= 476.0:
        return _lerp_aabb(b_impact, b_mush, smoothstep(200.0, 360.0, f))
    if f <= 732.0:
        return _lerp_aabb(b_mush, b_cone, smoothstep(476.0, 580.0, f))
    if f <= 992.0:
        return _lerp_aabb(b_cone, b_pvb, smoothstep(732.0, 840.0, f))
    if f <= 1360.0:
        return _lerp_aabb(b_pvb, b_poly, smoothstep(992.0, 1140.0, f))
    return _lerp_aabb(b_poly, b_wide, smoothstep(1360.0, 1480.0, f))
