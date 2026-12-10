"""tracer_contract.py — Episode #9 Nocturnal Tracer Bullet One-Take Pure-Python SSOT (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "tracer-bullet-glow"
AUDIO_VERSION = "v1_tracer_bullet_glow_16s"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X = 1080
RES_Y = 1920

ASSET_IDS: dict[str, str] = {
    "cart50_blendkit_id": "833be23b-62ea-4ebb-8659-e3a642166907",
    "cart50_blendkit_query": ".50 BMG Cartridge",
    "hdri_sky": "courtyard_night",
    "hdri_file": "courtyard_night_4k.exr",
    "pbr_metal": "metal_plate",
    "pbr_ground": "aerial_rocks_04",
}

# Verified Blendkit .50 BMG Cartridge bounds (native +Z = 0.1378m; rotated +90 deg Y -> +X bore axis).
CART50_RAW_SIZE = (0.0214, 0.0214, 0.1378)
CART50_BULLET_R, CART50_CASING_R = 0.0065, 0.0107
CART50_BULLET_LEN, CART50_CASING_LEN = 0.0404, 0.1005

# Precision Half-Cutaway M17 Red Tracer .50 BMG Bullet (48-seg copper jacket, 58.7mm length, 12.95mm dia).
# Local u_x measured from bullet tail base (0.0) to crimson spire tip (+0.0587m).
TRACER_SEGMENTS = 48
TRACER_BULLET_LEN, TRACER_BULLET_R = 0.0587, 0.0065
JACKET_WALL_M, CAVITY_R, ORIFICE_R = 0.0010, 0.0048, 0.0020
BASE_DISC_U = (0.0000, 0.0012)      # Perforated copper base closure disc
SUB_IGNITER_U = (0.0012, 0.0092)    # Stage-1 rear sub-igniter / dim-delay pellet (8.0mm)
STRONTIUM_U = (0.0092, 0.0320)      # Stage-2 strontium nitrate + magnesium flare charge (22.8mm)
LEAD_CORE_U = (0.0320, 0.0525)      # Solid front lead-antimony / steel nose core
RED_TIP_U = (0.0445, 0.0587)        # Signature M17 crimson-painted spire tip

# Canonical World Coordinates: Heavy fluted midnight-steel rifle along +X; Bore at (Y=0, Z=0); Cutaway faces -Y.
BREECH_START_X, BREECH_END_X = -0.225, -0.070
CASING_BASE_X, CASING_LEN, BULLET_SEAT_X = -0.195, 0.0991, -0.115
BARREL_START_X, BARREL_END_X, BARREL_OUTER_R = -0.070, 0.520, 0.0220
BARREL_FLUTES, RIFLING_LANDS = 8, 8
RIFLING_TWIST_M = 0.381             # Authentic .50 BMG 1:15" twist (1 rev per 0.381m)
RIFLING_RAD_PER_M = (2.0 * math.pi) / RIFLING_TWIST_M
MUZZLE_BRAKE_START_X, MUZZLE_EXIT_X = 0.520, 0.620
FLIGHT_SLOWMO_END_X, FLIGHT_FINAL_X = 1.720, 5.200
BORE_Y, BORE_Z = 0.0, 0.0

# Mode D Nocturnal Tactical Firing Range Palette & In-World 3D Branding (ZERO 2D overlay)
SKY_SRGB, MOON_RIM_KELVIN = (6, 10, 22), 6500
STRONTIUM_FLARE_RGB = (1.0, 0.08, 0.04)
STRONTIUM_CORE_RGB = (1.0, 0.96, 0.92)
PROPELLANT_GAS_RGB = (1.0, 0.56, 0.04)
BRAND_MARK = "GOYAL S MO .50 TRACER"
HEADSTAMP_BRAND_POS = (-0.196, 0.000, 0.000)
MUZZLE_BRAND_POS = (0.570, -0.024, 0.000)

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_TAIL_REVEAL": (1, 240),
    "B2_IGNITER_LAUNCH": (241, 480),
    "B3_STRONTIUM_ERUPT": (481, 740),
    "B4_LASER_NIGHT_ARC": (741, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_midnight_tail_cutaway", 1, 240),
    ("2_chamber_igniter_launch", 241, 480),
    ("3_strontium_eruption_jet", 481, 740),
    ("4_nocturnal_laser_arcs", 741, 960),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "chamber_lock": 28,
    "powder_ignite": 256,
    "sub_igniter_lit": 296,
    "barrel_travel": 335,
    "muzzle_exit": 472,
    "delay_burn_end": 528,
    "strontium_eruption": 548,
    "bgm_silence_start": 735,
    "bgm_resume": 755,
    "laser_streak_peak": 815,
    "night_arc_finale": 910,
}

# Direct Word-1 Hook Script (~58 words, calibrated for en-US-BrianNeural atempo <= 1.08, 16.0s)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_tail_reveal", "start_s": 0.08, "max_end_s": 3.88, "rate": "+5%",
        "text": "Tracer bullets streak across the night like red lasers—each hides a tiny flare in its tail.",
    },
    {
        "id": "b2_igniter_launch", "start_s": 3.98, "max_end_s": 7.90, "rate": "+6%",
        "text": "When gunpowder explodes, scorching gas lights a chemical igniter packed inside its hollow base.",
    },
    {
        "id": "b3_strontium_erupt", "start_s": 8.02, "max_end_s": 12.20, "rate": "+8%",
        "text": "Fifty meters out, that delay burns strontium and magnesium into a two-thousand-degree crimson flame.",
    },
    {
        "id": "b4_laser_night_arc", "start_s": 12.60, "max_end_s": 15.85, "rate": "+4%",
        "text": "Spinning at supersonic speed, it paints a red streak so gunners steer their aim.",
    },
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 4, "max_chars": 24, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (28, 155, 296, 468, 562, 665, 815, 920)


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
    """M17 .50 BMG tracer base X (m): chamber (-0.115) -> muzzle (+0.620 @ 472) -> slow-mo (+1.720) -> arc (+5.200)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 28.0:
        return lerp(BULLET_SEAT_X - 0.003, BULLET_SEAT_X, smoothstep(1.0, 28.0, f))
    if f <= 256.0:
        return BULLET_SEAT_X
    if f <= 472.0:
        u = (f - 256.0) / 216.0
        return lerp(BULLET_SEAT_X, MUZZLE_EXIT_X, 0.38 * u * u + 0.62 * u)
    if f <= 740.0:
        return lerp(MUZZLE_EXIT_X, FLIGHT_SLOWMO_END_X, (f - 472.0) / 268.0)
    u = (f - 740.0) / 220.0
    return lerp(FLIGHT_SLOWMO_END_X, FLIGHT_FINAL_X, 0.74 * u * u + 0.26 * u)


def bullet_spin_rad(f: float) -> float:
    """Continuous rifling-locked axial spin (rad) around +X (1:15\" twist = 16.49 rad/m)."""
    return max(0.0, bullet_x(f) - BULLET_SEAT_X) * RIFLING_RAD_PER_M


def sub_igniter_glow(f: float) -> float:
    """Normalized [0..1] glow of Stage-1 rear sub-igniter pellet (lit @ 296, burns through @ 528)."""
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
    """Rearward (-X) 2000°C crimson strontium+magnesium flare jet length (m); erupts @ f=548."""
    f = float(f)
    if f < 528.0:
        return 0.0
    if f < 548.0:
        return 0.055 * smoothstep(528.0, 548.0, f)
    if f <= 740.0:
        base = lerp(0.055, 0.235, smoothstep(548.0, 574.0, f))
        flicker = 0.014 * math.sin(f * 0.65) + 0.007 * math.cos(f * 1.13)
        return max(0.055, base + flicker * smoothstep(548.0, 570.0, f))
    return lerp(0.235, 0.920, smoothstep(740.0, 865.0, f))


def streak_intensity(f: float) -> float:
    """Normalized [0..1] nocturnal red laser persistence streak luminance."""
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
    """Half-cutaway visibility: 1.0 in Beats 1-3, smoothly sealed to 0.0 before exterior finale."""
    return 1.0 - smoothstep(732.0, 770.0, float(f))


def powder_gas_intensity(f: float) -> float:
    """Normalized [0..1] golden smokeless chamber propellant flash (f=256..515)."""
    f = float(f)
    if f < 252.0 or f > 520.0:
        return 0.0
    if f <= 274.0:
        return smoothstep(252.0, 274.0, f)
    if f <= 345.0:
        return lerp(1.0, 0.68, smoothstep(274.0, 345.0, f))
    muzzle_pop = 0.55 * math.exp(-((f - 476.0) / 14.0) ** 2)
    return clamp(lerp(0.68, 0.0, smoothstep(345.0, 515.0, f)) + muzzle_pop, 0.0, 1.0)


# 2 staggered nocturnal companion tracer trajectories for Beat 4 wide laser-arc finale: (dx_off, dy_off, dz_off, speed_mul)
_COMPANION_SPECS: tuple[tuple[float, float, float, float], ...] = (
    (-0.78, 0.42,  0.34, 0.96),
    (-1.42, 0.78, -0.26, 0.92),
)


def companion_tracer_pos(f: float, idx: int) -> tuple[bool, tuple[float, float, float]]:
    """Deterministic world XYZ for Beat 4 companion tracer rounds (`idx` in {0, 1})."""
    if f < 735.0 or idx not in (0, 1):
        return (False, (MUZZLE_EXIT_X, 0.0, 0.0))
    dx0, dy0, dz0, smul = _COMPANION_SPECS[idx]
    bx = bullet_x(f)
    u = clamp((f - 735.0) / 225.0, 0.0, 1.0)
    cx = MUZZLE_EXIT_X + max(0.0, (bx - MUZZLE_EXIT_X) * smul + dx0 * (1.0 - 0.15 * u))
    cy = dy0 * (0.45 + 0.55 * u)
    cz = dz0 * (0.35 + 0.65 * u) - 0.030 * u * u
    return (True, (cx, cy, cz))


# Unique Nocturnal One-Take Camera Knots (relative to bullet_x(f) for zero-drift tracking):
# (frame, (dx_cam, cam_y, cam_z), (dx_tgt, tgt_y, tgt_z), lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.060, -0.425, -0.024), (-0.006, 0.0, -0.005), 39.0, 10.0,  2.8),
    (120.0, (-0.012, -0.425,  0.018), (-0.008, 0.0, -0.004), 40.0, 10.0,  1.6),
    (240.0, (-0.055, -0.430,  0.024), (-0.008, 0.0, -0.004), 40.0, 10.0,  0.6),
    (315.0, ( 0.048, -0.445, -0.040), ( 0.006, 0.0, -0.005), 39.0,  9.5, -3.2),
    (468.0, ( 0.098, -0.470, -0.048), ( 0.008, 0.0, -0.006), 38.0,  9.5, -3.8),
    (550.0, (-0.125, -0.660,  0.054), (-0.088, 0.0, -0.006), 35.0,  9.0, -1.4),
    (665.0, (-0.205, -0.760,  0.032), (-0.095, 0.0, -0.008), 34.0,  8.0,  2.0),
    (745.0, (-0.265, -0.840,  0.036), (-0.125, 0.0, -0.008), 32.0,  7.1,  2.2),
    (835.0, (-0.540, -2.140,  0.240), (-0.365, 0.0,  0.012), 29.0,  5.6,  1.0),
    (960.0, (-0.720, -2.520,  0.420), (-0.420, 0.0,  0.024), 28.0,  5.6,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous Nocturnal Tracer One-Take Camera (Catmull-Rom relative to bullet_x, ZERO cuts)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots, seg = _CAM_KNOTS, len(_CAM_KNOTS) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)

    bx = bullet_x(f)
    loc_rel = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt_rel = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    loc = (bx + loc_rel[0], loc_rel[1], loc_rel[2])
    tgt = (bx + tgt_rel[0], tgt_rel[1], tgt_rel[2])
    lens = clamp(_catmull(k0[3], k1[3], k2[3], k3[3], t), 24.0, 48.0)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 5.6, 10.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def _lerp_aabb(
    a: tuple[tuple[float, float, float], tuple[float, float, float]],
    b: tuple[tuple[float, float, float], tuple[float, float, float]],
    t: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (lerp3(a[0], b[0], t), lerp3(a[1], b[1], t))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active mechanical & pyrotechnic hero AABB per beat for 8-corner 9:16 framing QA."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    bx = bullet_x(f)
    fl = strontium_flame_len(f)
    b_tail = ((bx - 0.068, -0.020, -0.052), (bx + 0.056, 0.020, 0.052))
    b_bore = ((bx - 0.058, -0.024, -0.056), (bx + 0.068, 0.024, 0.056))
    b_erupt = ((bx - max(0.095, 0.90 * fl), -0.032, -0.105), (bx + 0.058, 0.032, 0.105))
    b_arc = ((bx - 0.860, -0.100, -0.340), (bx + 0.110, 0.360, 0.420))
    if f <= 260.0:
        return b_tail
    if f <= 485.0:
        return _lerp_aabb(b_tail, b_bore, smoothstep(260.0, 315.0, f))
    if f <= 740.0:
        return _lerp_aabb(b_bore, b_erupt, smoothstep(485.0, 565.0, f))
    return _lerp_aabb(b_erupt, b_arc, smoothstep(755.0, 855.0, f))
