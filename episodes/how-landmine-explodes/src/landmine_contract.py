"""landmine_contract.py — Episode #07 `how-landmine-explodes` Pure-Python SSOT (ZERO `bpy`, <= 310 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-landmine-explodes"
AUDIO_VERSION = "v3_landmine_explodes_24s"
FPS = 60
TOTAL_FRAMES = 1446
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_mine_steel": "Metal048B",
    "pbr_pot_rust": "rusty_metal_02",
    "pbr_trench_dirt": "aerial_rocks_04",
    "pbr_sandbag": "hessian_230",
    "actor_blendkit_id": "a748124d-1a85-41f8-859f-77b2f457ac05",
    "glb_mine_ozm72": "assets/bounding_mine_ozm72.glb",
    "glb_mine_prom1": "assets/bounding_mine_prom1.glb",
    "glb_sandbags": "assets/sandbags_barricade.glb",
}

# Canonical World Coordinates (Valmara-69 / OZM-72 Bounding Mine centered at X=0, Y=0; ground Z=0; cutaway faces -Y)
GROUND_Z = 0.000
POT_OUTER_R_M, POT_BOTTOM_Z = 0.065, -0.190
CANISTER_OUTER_R_M, CANISTER_HEIGHT_M = 0.057, 0.165
CANISTER_BURIED_Z, CANISTER_APEX_Z = -0.092, 0.914  # 3.00 ft waist height
PRONG_TIP_Z, BRASS_PIN_Z = 0.042, -0.022
STRIKER_ARMED_Z, STRIKER_PRIMER_Z = -0.024, -0.082
LIFT_CHARGE_Z, TETHER_ANCHOR_Z = -0.160, -0.182
TETHER_LEN_M = 0.914
SANDBAG_BERM_X, DUMMY_START_X, DUMMY_LAND_X, HELMET_LAND_X = 2.120, 0.880, 2.860, 2.420
BRAND_MARK, BRAND_LOCAL_POS = "GOYAL S MO\nV-69", (0.000, -0.058, -0.031)

# 4 Cinematic Beats (60 fps, 1446 frames = 24.10 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_BOOT_PRONG_PIN": (1, 396),
    "B2_LIFTING_CHARGE_LAUNCH": (397, 822),
    "B3_TETHER_YANK_AIRBURST": (823, 1392),
    "B4_DIRECT_IMPACT_PAYOFF": (1393, 1446),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_boot_prong_brass_pin", 1, 225),
    ("2_cutaway_spring_striker", 226, 396),
    ("3_lifting_charge_waist_launch", 397, 822),
    ("4_steel_tether_yank_detonator", 823, 1170),
    ("5_midair_360_direct_impact", 1171, 1392),
    ("6_fast_impact_helmet_payoff", 1393, 1446),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (1187,)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Verified Voice & Real Foley)
EV: dict[str, int] = {
    "boot_step_crunch": 34, "prong_bend": 52, "pin_snap": 184,
    "spring_release": 253, "striker_slam": 271, "primer_pop": 363,
    "lifting_charge_fire": 595, "dirt_burst": 651, "waist_height_apex": 774,
    "tether_zip": 850, "tether_yank": 964, "detonator_click": 1115,
    "bgm_silence_start": 1170, "bgm_resume": 1188,
    "airburst_boom": 1188, "blast_torso_hit": 1204, "shrapnel_ring": 1284,
    "dummy_launch": 1393, "dummy_thud_1": 1418, "dummy_thud_2": 1426, "helmet_clatter": 1428,
}

# Verified V2 Voiceover (73 words, en-US-BrianNeural @ +6%; 23.2-24.1s super-fast real-time impact payoff)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_boot_prong_pin", "start_s": 0.08, "max_end_s": 3.68, "rate": "+6%",
     "text": "When a heavy boot bends a buried landmine prong, a brass pin snaps."},
    {"id": "s2_spring_striker", "start_s": 3.75, "max_end_s": 6.58, "rate": "+6%",
     "text": "A coiled spring slams a striker straight into the primer."},
    {"id": "s3_lifting_charge", "start_s": 6.68, "max_end_s": 10.55, "rate": "+6%",
     "text": "Instead of exploding underground where dirt blocks it, a small charge fires."},
    {"id": "s4_waist_launch", "start_s": 10.65, "max_end_s": 13.56, "rate": "+6%",
     "text": "It launches the steel canister three feet up to waist height."},
    {"id": "s5_tether_snap", "start_s": 13.72, "max_end_s": 16.84, "rate": "+6%",
     "text": "Trailing below, an anchored steel wire suddenly snaps tight."},
    {"id": "s6_midair_detonator", "start_s": 16.90, "max_end_s": 19.48, "rate": "+6%",
     "text": "That sharp yank triggers the internal detonator mid-air."},
    {"id": "s7_circle_erupt", "start_s": 19.80, "max_end_s": 23.18, "rate": "+6%",
     "text": "Instantly, the hovering canister erupts outward in a full circle."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (60, 192, 363, 651, 880, 1115, 1215, 1414, 1422, 1434)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def boot_pose(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Heavy combat boot heel & sole stepping onto buried landmine prong (f=1..220), then stepping back."""
    if f <= 34.0:
        u = smoothstep(1.0, 34.0, f)
        return (lerp3((-0.14, 0.02, 0.24), (0.01, 0.00, 0.041), u), lerp3((0.0, -0.22, 0.0), (0.0, -0.05, 0.0), u))
    if f <= 184.0:
        u = clamp((f - 34.0) / 150.0, 0.0, 1.0)
        e = 1.0 - (1.0 - u) ** 3.4
        return ((lerp(0.01, 0.00, e), 0.00, lerp(0.041, 0.022, e)), (0.0, lerp(-0.05, 0.02, e), 0.0))
    if f <= 396.0:
        u = smoothstep(235.0, 396.0, f)
        return (lerp3((0.00, 0.00, 0.022), (0.42, 0.04, 0.010), u), (0.0, lerp(0.02, 0.14, u), 0.0))
    return ((0.42, 0.04, 0.010), (0.0, 0.14, 0.0))


def prong_bend_deg(f: float) -> float:
    """5-prong spider deflection (0 -> ~9 deg @ f=60 -> 26 deg as boot weight snaps shear pin @ f=184)."""
    if f <= 38.0: return 0.0
    if f <= 184.0:
        u = clamp((f - 38.0) / 146.0, 0.0, 1.0)
        return 26.0 * (1.0 - (1.0 - u) ** 2.6)
    if f <= 200.0:
        u = (f - 184.0) / 16.0
        return 26.0 + 4.5 * math.sin(math.pi * u) * (1.0 - u)
    return 26.0


def brass_pin_shear(f: float) -> float:
    """Normalized [0..1] brass shear pin fracture & ejection separation (snaps sharply @ f=184)."""
    if f < 180.0: return 0.0
    return smoothstep(180.0, 193.0, f)


def striker_z(f: float) -> float:
    """Coiled-spring striker Z inside canister: armed (-0.024m) -> slams into primer (-0.082m @ f=271..363)."""
    if f <= 253.0: return STRIKER_ARMED_Z
    if f <= 363.0:
        u = clamp((f - 253.0) / 110.0, 0.0, 1.0)
        return lerp(STRIKER_ARMED_Z, STRIKER_PRIMER_Z, u * u * (2.3 - 1.3 * u))
    if f <= 378.0:
        u = (f - 363.0) / 15.0
        return STRIKER_PRIMER_Z + 0.003 * math.sin(math.pi * u) * (1.0 - u)
    return STRIKER_PRIMER_Z


def lifting_flash_intensity(f: float) -> float:
    """Bottom black-powder lifting charge flash pulse (f=595..688)."""
    if f < 593.0 or f > 690.0: return 0.0
    return smoothstep(593.0, 608.0, f) if f <= 608.0 else max(0.0, 1.0 - smoothstep(608.0, 690.0, f))


def canister_z(f: float) -> float:
    """Steel fragmentation canister center Z: buried (-0.092m) -> blasts out (f=651) -> waist apex (+0.914m @ f=774..1188)."""
    if f <= 595.0: return CANISTER_BURIED_Z
    if f <= 774.0:
        u = clamp((f - 595.0) / 179.0, 0.0, 1.0)
        return lerp(CANISTER_BURIED_Z, CANISTER_APEX_Z, 1.0 - (1.0 - u) ** 2.25)
    if f <= 964.0:
        u = clamp((f - 774.0) / 190.0, 0.0, 1.0)
        return CANISTER_APEX_Z + 0.028 * math.sin(math.pi * u)
    if f <= 1004.0:
        u = (f - 964.0) / 40.0
        return CANISTER_APEX_Z - 0.022 * math.sin(math.pi * u) * (1.0 - 0.6 * u)
    return CANISTER_APEX_Z


def tether_tension(f: float) -> float:
    """Anchored steel wire tautness [0..1]: slack coil -> uncoiling (f=850) -> SNAPS TAUT (1.0 @ f=964)."""
    if f <= 651.0: return 0.0
    if f <= 954.0: return 0.45 * smoothstep(651.0, 954.0, f)
    if f <= 970.0: return lerp(0.45, 1.0, smoothstep(954.0, 970.0, f))
    return 1.0 if f <= 1192.0 else 0.0


def detonator_pull_mm(f: float) -> float:
    """Internal mid-air detonator firing-pin pull stroke (0 -> 14 mm @ f=964..1115)."""
    if f <= 964.0: return 0.0
    return 14.0 * smoothstep(964.0, 1115.0, f)


def airburst_radius_m(f: float) -> float:
    """360-degree horizontal shrapnel ring & blast wave radius (0 -> 4.8m across f=1188..1392)."""
    if f < 1188.0: return 0.0
    u = clamp((f - 1188.0) / 204.0, 0.0, 1.0)
    return 4.80 * (0.28 * u + 0.72 * (u ** 0.72))


def canister_intact(f: float) -> bool:
    """Canister body remains intact until exact airburst frame f=1188."""
    return f < 1188.0


def dummy_tumble_pose(f: float) -> dict[str, Any]:
    """Visceral waist-height blast slam @ f=1204 -> airborne arc -> grounded back/side dirt skid-roll & foreground helmet."""
    if f < 1196.0:
        x = DUMMY_START_X
        return {"loc": (x, 0.12, 0.0), "pitch_deg": 0.0, "roll_deg": 0.0,
                "helmet_loc": (x, 0.12, 1.72), "helmet_rot_deg": (0.0, 0.0, 0.0)}
    if f < 1245.0:
        u = smoothstep(1196.0, 1245.0, f)
        u_snap = smoothstep(1196.0, 1222.0, f)
        x = lerp(DUMMY_START_X, 1.24, u ** 1.05)
        z = 0.14 * (u ** 1.2) + 0.05 * math.sin(math.pi * u)
        uh = smoothstep(1200.0, 1245.0, f)
        return {"loc": (x, lerp(0.12, 0.11, u), z), "pitch_deg": -22.0 * u_snap - 26.0 * u, "roll_deg": 22.0 * u,
                "helmet_loc": (lerp(DUMMY_START_X, 1.72, uh), lerp(0.12, -0.04, uh), 1.72 + 0.34 * math.sin(math.pi * 0.65 * uh)),
                "helmet_rot_deg": (72.0 * uh, -120.0 * uh, 48.0 * uh)}
    if f < 1393.0:
        u = clamp((f - 1245.0) / 150.0, 0.0, 1.0)
        x = lerp(1.24, 2.08, u)
        z = lerp(0.14, 0.24, u) + 0.34 * math.sin(math.pi * u)
        return {"loc": (x, lerp(0.11, 0.08, u), z), "pitch_deg": lerp(-48.0, -86.0, u), "roll_deg": lerp(22.0, 56.0, u),
                "helmet_loc": (lerp(1.72, 2.58, u), lerp(-0.04, -0.26, u), lerp(2.02, 1.15, u) + 0.20 * math.sin(math.pi * u)),
                "helmet_rot_deg": (lerp(72.0, 140.0, u), lerp(-120.0, -175.0, u), lerp(48.0, 96.0, u))}
    if f <= 1418.0:
        u = clamp((f - 1393.0) / 25.0, 0.0, 1.0)
        u_acc = u ** 1.25
        x = lerp(2.069, 2.52, u_acc)
        z = lerp(0.253, 0.00, u * u) + 0.02 * math.sin(math.pi * u)
        return {"loc": (x, lerp(0.080, -0.16, u), z), "pitch_deg": lerp(-85.5, -89.5, u), "roll_deg": lerp(55.5, 25.0, u),
                "helmet_loc": (lerp(2.569, 2.26, u) - 0.40 * math.sin(math.pi * (u ** 1.4)),
                               lerp(-0.257, -0.86, u ** 1.48),
                               lerp(1.170, 0.075, u ** 5.6)),
                "helmet_rot_deg": (lerp(139.1, 28.0, u), lerp(-174.3, -22.0, u), lerp(95.4, 126.0, u))}
    if f <= 1428.0:
        u = clamp((f - 1418.0) / 10.0, 0.0, 1.0)
        x = lerp(2.52, 2.75, u)
        z = 0.022 * math.sin(math.pi * u) * (1.0 - 0.35 * u)
        return {"loc": (x, lerp(-0.16, -0.18, u), z), "pitch_deg": -89.5, "roll_deg": lerp(25.0, 20.0, u),
                "helmet_loc": (lerp(2.26, 2.38, u), lerp(-0.86, -0.92, u), 0.056 + 0.036 * math.sin(math.pi * u)),
                "helmet_rot_deg": (lerp(28.0, 17.0, u), lerp(-22.0, -15.0, u), lerp(126.0, 140.0, u))}
    u = clamp((f - 1428.0) / 18.0, 0.0, 1.0)
    x = lerp(2.75, DUMMY_LAND_X, 1.0 - math.exp(-3.8 * u))
    hx = lerp(2.38, HELMET_LAND_X, 1.0 - math.exp(-3.6 * u))
    hb = 0.010 * math.sin(math.pi * min(1.0, u * 2.5)) * max(0.0, 1.0 - u * 2.5)
    return {"loc": (x, -0.18, 0.0), "pitch_deg": -89.5, "roll_deg": lerp(20.0, 18.0, u),
            "helmet_loc": (hx, -0.94, 0.056 + hb), "helmet_rot_deg": (16.0, -14.0, 140.0 + 8.0 * u)}


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
# Continuous tight 2.3-3.0m 3/4 tracking shot ramping into blazing real-time whip-track impact (f=1188..1446)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    (-0.26, -0.78,  0.16), ( 0.00, 0.00,  0.02),  68.0, 5.0,  1.2),
    (72.0,   (-0.18, -0.66,  0.10), ( 0.00, 0.00,  0.00),  72.0, 5.0,  0.6),
    (189.0,  (-0.11, -0.58, -0.005), ( 0.00, 0.00, -0.036), 72.0, 5.2,  0.0),
    (297.0,  (-0.08, -0.54, -0.04), ( 0.00, 0.00, -0.06),  78.0, 5.4, -0.5),
    (396.0,  (-0.10, -0.56, -0.06), ( 0.00, 0.00, -0.08),  74.0, 5.4, -0.6),
    (606.0,  (-0.15, -0.80, -0.02), ( 0.00, 0.00, -0.03),  56.0, 5.2, -0.8),
    (660.0,  (-0.20, -1.22,  0.34), ( 0.00, 0.00,  0.42),  46.0, 5.0, -1.2),
    (774.0,  (-0.22, -1.28,  0.76), ( 0.00, 0.00,  0.88),  46.0, 5.0, -0.6),
    (846.0,  (-0.22, -1.68,  0.48), ( 0.00, 0.00,  0.46),  38.0, 5.0,  0.8),
    (975.0,  (-0.18, -1.52,  0.56), ( 0.00, 0.00,  0.52),  40.0, 5.0,  1.2),
    (1098.0, (-0.12, -0.64,  0.86), ( 0.00, 0.00,  0.845), 58.0, 5.2,  0.6),
    (1187.0, (-0.14, -0.68,  0.88), ( 0.00, 0.00,  0.855), 56.0, 5.4,  0.0),
    (1188.0, (-0.26, -2.62,  1.03), ( 0.38, 0.05,  0.94),  22.5, 4.2, -1.2),
    (1224.0, (-0.14, -2.54,  1.05), ( 0.48, 0.08,  0.96),  23.0, 4.2, -1.4),
    (1264.0, ( 0.14, -2.48,  1.06), ( 0.72, 0.10,  0.96),  24.0, 4.4, -1.2),
    (1300.0, ( 0.46, -2.44,  1.06), ( 1.04, 0.11,  0.96),  25.0, 4.4, -0.9),
    (1392.0, ( 1.24, -2.36,  1.02), ( 1.92, 0.10,  0.76),  25.5, 4.6,  0.6),
    (1418.0, ( 2.32, -2.86,  0.96), ( 2.52, -0.14, 0.34),  22.0, 4.8, -2.2),
    (1434.0, ( 2.60, -3.00,  1.02), ( 2.78, -0.18, 0.30),  22.6, 4.8,  0.6),
    (1446.0, ( 2.68, -3.02,  0.98), ( 2.82, -0.18, 0.28),  23.2, 4.8,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting single hard cut at f=1187)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS[0:12] if f <= 1187.0 else _CAM_KNOTS[12:]
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.8, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero mechanical/impact focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 396.0: return ((-0.09, -0.09, -0.18), (0.09, 0.09, 0.08))
    if f <= 822.0:
        cz = canister_z(f)
        return ((-0.10, -0.10, cz - 0.12), (0.10, 0.10, cz + 0.12))
    if f <= 1187.0:
        cz = canister_z(f)
        return ((-0.10, -0.10, min(0.25, cz - 0.20)), (0.10, 0.10, cz + 0.12))
    dp = dummy_tumble_pose(f)["loc"]
    if f <= 1255.0:
        return ((-0.25, -0.35, 0.35), (dp[0] + 0.30, 0.35, 1.55))
    if f >= 1418.0:
        return ((dp[0] - 0.90, dp[1] - 0.72, max(0.0, dp[2] - 0.02)), (dp[0] + 0.90, dp[1] + 0.35, dp[2] + 0.45))
    return ((dp[0] - 0.45, dp[1] - 0.30, max(0.0, dp[2] - 0.05)), (dp[0] + 0.45, dp[1] + 0.30, dp[2] + 1.05))
