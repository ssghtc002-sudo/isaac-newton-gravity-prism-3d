"""minigun_contract.py — Pure-Python SSOT for `minigun-6000-rpm` (ZERO `bpy`, ZERO cuts, <= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "minigun-6000-rpm"
AUDIO_VERSION = "v1_minigun_6000rpm_16s"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = 16.0
RES_X = 1080
RES_Y = 1920

ASSET_IDS: dict[str, str] = {
    "ammo_blendkit_id": "833be23b-62ea-4ebb-8659-e3a642166907",
    "ammo_blendkit_query": "7.62mm brass cartridge",
    "hdri_sky": "industrial_sunset_02",
    "pbr_metal": "metal_plate",
    "pbr_concrete": "concrete_floor_worn_001",
}

# Canonical World Coordinates: Minigun muzzle points +X; rotor axis = (X, 0, 0); Up = +Z; Camera side = -Y.
# Rotor angle theta around +X: y = R * cos(theta), z = R * sin(theta).
#   -90 deg (6 o'clock, z=-R) = feed/load  |   0 deg (9 o'clock, y=+R) = chamber
#   +90 deg (12 o'clock, z=+R) = lock/FIRE | 180 deg (3 o'clock, y=-R) = extract/eject
MOTOR_START_X, MOTOR_END_X, MOTOR_OUTER_R = -0.28, -0.14, 0.054
HOUSING_START_X, HOUSING_END_X, HOUSING_OUTER_R = -0.14, 0.08, 0.068
HOUSING_WALL_T, CAM_TRACK_R = 0.0045, 0.056
BOLT_REAR_X, BOLT_LOCK_X = -0.108, 0.052

BARREL_COUNT = 6
R_BARREL = 0.038
BARREL_START_X, BARREL_END_X, BARREL_LEN = 0.08, 0.64, 0.56
BARREL_OUTER_R, BARREL_BORE_R = 0.0115, 0.0039
CLAMP_DISC_XS: tuple[float, float] = (0.34, 0.60)
CLAMP_DISC_R = 0.056

FIRING_ANGLE_DEG = 90.0
FIRING_ANGLE_RAD = math.pi * 0.5
MUZZLE_FIRE_POS: tuple[float, float, float] = (BARREL_END_X, 0.0, R_BARREL)
BREECH_FIRE_POS: tuple[float, float, float] = (0.04, 0.0, R_BARREL)
EJECT_CHUTE_POS: tuple[float, float, float] = (-0.04, -HOUSING_OUTER_R, -0.006)
BRANDING_TEXT = "GOYAL S MO • M134"
BRANDING_PLATE_POS: tuple[float, float, float] = (-0.03, -HOUSING_OUTER_R - 0.002, -0.022)

# 4 Seamless Bullet-Time One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_SPINUP": (1, 230), "B2_CAM_BREECH": (231, 480),
    "B3_MUZZLE_COOL": (481, 730), "B4_SUNSET_HERO": (731, 960),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_onetake_spinup_cluster", 1, 230),
    ("2_onetake_sapphire_breech", 231, 480),
    ("3_onetake_muzzle_cooling", 481, 730),
    ("4_onetake_sunset_doorway", 731, 960),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "motor_spinup": 18, "shot_1": 90, "shot_2": 210, "cam_lock": 300,
    "shot_3": 340, "shot_4": 480, "shot_5": 620,
    "bgm_silence_start": 716, "bgm_resume": 736, "burst_finale": 740,
}

# Firing frames: each aligns barrel `idx % 6` strictly at 12 o'clock (+90 deg)
SHOT_FRAMES: tuple[int, ...] = (90, 210, 340, 480, 620, 740, 805, 870, 935)
TRACER_LIFE_FRAMES = 55.0

# Direct Word-1 Hook Voiceover Script (58 words, 16.0 s)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1_spinup", "start_s": 0.10, "max_end_s": 3.85, "rate": "+6%",
     "text": "Fire six thousand rounds a minute through one barrel, and solid steel melts in seconds."},
    {"id": "b2_cam_breech", "start_s": 3.95, "max_end_s": 7.90, "rate": "+4%",
     "text": "Instead, an electric motor spins six barrels together inside a rotary housing."},
    {"id": "b3_muzzle_cool", "start_s": 8.05, "max_end_s": 12.15, "rate": "+7%",
     "text": "As each barrel hits the top, a cam track locks a bolt, fires a round, and ejects the brass."},
    {"id": "b4_sunset_hero", "start_s": 12.50, "max_end_s": 15.85, "rate": "+3%",
     "text": "The other five barrels cool down in the air—keeping it firing nonstop."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 4, "max_chars": 24, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (22, 110, 260, 360, 500, 625, 760, 905)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# Monotone PCHIP knots (frame, barrel_step_k); integer k locks barrel `k % 6` at exact 12 o'clock (+pi/2)
_ROTOR_KNOTS: tuple[tuple[float, float], ...] = (
    (1.0, -0.45), (18.0, -0.42), (90.0, 0.0), (210.0, 1.0),
    (340.0, 2.0), (480.0, 3.0), (620.0, 4.0), (740.0, 5.0),
    (805.0, 6.0), (870.0, 7.0), (935.0, 8.0), (960.0, 8.38),
)


def _pchip_eval(knots: tuple[tuple[float, float], ...], x: float) -> float:
    """Fritsch-Carlson monotone cubic Hermite interpolation (strictly non-reversing C1)."""
    if x <= knots[0][0]:
        return knots[0][1]
    if x >= knots[-1][0]:
        return knots[-1][1]
    n = len(knots)
    hs = [knots[i + 1][0] - knots[i][0] for i in range(n - 1)]
    ds = [(knots[i + 1][1] - knots[i][1]) / hs[i] for i in range(n - 1)]
    ms = [0.0] * n
    ms[0], ms[-1] = ds[0], ds[-1]
    for i in range(1, n - 1):
        if ds[i - 1] * ds[i] > 0.0:
            w1, w2 = 2.0 * hs[i] + hs[i - 1], hs[i] + 2.0 * hs[i - 1]
            ms[i] = (w1 + w2) / (w1 / ds[i - 1] + w2 / ds[i])
    seg = next((i for i in range(n - 1) if x <= knots[i + 1][0]), n - 2)
    h = hs[seg]
    t = (x - knots[seg][0]) / h
    t2, t3 = t * t, t * t * t
    return (
        (2.0 * t3 - 3.0 * t2 + 1.0) * knots[seg][1]
        + (t3 - 2.0 * t2 + t) * h * ms[seg]
        + (-2.0 * t3 + 3.0 * t2) * knots[seg + 1][1]
        + (t3 - t2) * h * ms[seg + 1]
    )


def rotor_angle_rad(f: float) -> float:
    """Continuous +X rotor angle (rad); integer steps align active barrel strictly at 12 o'clock (+pi/2)."""
    k = _pchip_eval(_ROTOR_KNOTS, clamp(float(f), 1.0, float(TOTAL_FRAMES)))
    return FIRING_ANGLE_RAD + k * (math.pi / 3.0)


def barrel_angle_rad(f: float, barrel_idx: int) -> float:
    """Instantaneous angular position (rad) of `barrel_idx` (0..5) around +X axis."""
    return rotor_angle_rad(f) - (int(barrel_idx) % BARREL_COUNT) * (math.pi / 3.0)


def barrel_pos_yz(f: float, barrel_idx: int) -> tuple[float, float]:
    """World (Y, Z) center of `barrel_idx` at frame `f`."""
    ang = barrel_angle_rad(f, barrel_idx)
    return (R_BARREL * math.cos(ang), R_BARREL * math.sin(ang))


def bolt_cam_x(angle_rad: float) -> float:
    """Helical cam-track axial X (m): rear feed at 6 o'clock (-pi/2), locked firing dwell at 12 o'clock (+pi/2)."""
    u = 0.5 * (1.0 + math.sin(float(angle_rad)))
    u_dwell = clamp(u + 0.12 * math.sin(math.pi * u) * (2.0 * u - 1.0), 0.0, 1.0)
    return lerp(BOLT_REAR_X, BOLT_LOCK_X, u_dwell)


def barrel_heat(f: float, barrel_idx: int) -> float:
    """Normalized thermal glow [0.0..1.0]: cherry-red hot at 12 o'clock firing, cooling to gunmetal blue resting."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    idx = int(barrel_idx) % BARREL_COUNT
    heat = 0.06
    if idx == 0 and ff < 140.0:
        heat = max(heat, 0.72 * (1.0 - smoothstep(95.0, 140.0, ff)) + 0.16 * smoothstep(1.0, 88.0, ff))
    for s_idx, sf in enumerate(SHOT_FRAMES):
        if s_idx % BARREL_COUNT != idx or ff < sf - 4.0:
            continue
        rise = smoothstep(sf - 4.0, sf + 2.0, ff)
        tau = 220.0 if sf < 700 else 165.0
        cool = math.exp(-max(0.0, ff - sf) / tau)
        heat = max(heat, rise * (0.08 + 0.92 * cool))
    return clamp(heat, 0.0, 1.0)


def active_tracers(f: float) -> list[dict[str, Any]]:
    """Active glowing 7.62mm copper tracer rounds streaking from 12 o'clock muzzle along +X."""
    ff = float(f)
    tracers: list[dict[str, Any]] = []
    for idx, sf in enumerate(SHOT_FRAMES):
        age = ff - float(sf)
        if age < 0.0 or age > TRACER_LIFE_FRAMES:
            continue
        u = age / TRACER_LIFE_FRAMES
        span_m = 0.92 if sf < 700 else 1.25
        x = BARREL_END_X + 0.015 + span_m * u
        y = 0.0012 * math.sin(idx * 2.1) * u
        z = R_BARREL + 0.0010 * math.cos(idx * 1.7) * u - 0.004 * (u * u)
        tracers.append({
            "shot_idx": idx, "barrel_idx": idx % BARREL_COUNT, "fire_frame": sf, "age_f": age,
            "pos": (x, y, z), "vel_x": span_m * (FPS / TRACER_LIFE_FRAMES),
            "intensity": clamp(1.0 - 0.35 * u, 0.25, 1.0),
        })
    return tracers


def casing_eject_poses(f: float) -> list[dict[str, Any]]:
    """Deterministic cascading brass casings ejected downward from 3 o'clock chute (-Y) after each shot."""
    ff = float(f)
    casings: list[dict[str, Any]] = []
    for idx, sf in enumerate(SHOT_FRAMES):
        age = ff - (float(sf) + 34.0)
        if age < 0.0 or age > 95.0:
            continue
        t = age / 95.0
        pos = (
            EJECT_CHUTE_POS[0] - 0.045 * t + 0.008 * math.sin(idx * 1.9) * t,
            EJECT_CHUTE_POS[1] - 0.145 * t - 0.015 * (idx % 3) * t,
            EJECT_CHUTE_POS[2] + 0.025 * t - 0.340 * (t * t),
        )
        rot = (0.4 + 9.2 * t + idx * 0.7, -0.6 - 11.4 * t, 0.3 + 5.8 * t)
        casings.append({"shot_idx": idx, "pos": pos, "rot": rot, "age_f": age})
    return casings


# Continuous Rotary-Cannon One-Take Camera Knots: (frame, loc, tgt, lens, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.92, -0.46, -0.02), ( 0.34, 0.0,  0.008), 38.0, 5.8, -4.0),
    (120.0, ( 0.64, -0.52,  0.03), ( 0.24, 0.0,  0.012), 42.0, 6.0, -2.0),
    (230.0, ( 0.20, -0.46,  0.04), ( 0.03, 0.0,  0.006), 45.0, 6.4,  1.2),
    (335.0, (-0.08, -0.40,  0.04), (-0.03, 0.0,  0.004), 48.0, 6.8,  3.0),
    (455.0, ( 0.14, -0.42,  0.03), ( 0.08, 0.0,  0.008), 48.0, 6.8,  1.5),
    (565.0, ( 0.44, -0.48,  0.04), ( 0.34, 0.0,  0.012), 46.0, 6.4, -2.8),
    (680.0, ( 0.86, -0.50,  0.05), ( 0.46, 0.0,  0.016), 44.0, 6.0, -4.5),
    (815.0, ( 0.78, -0.96,  0.13), ( 0.18, 0.0, -0.012), 34.0, 5.8, -2.0),
    (960.0, ( 0.68, -1.24,  0.16), ( 0.16, 0.0, -0.020), 29.0, 5.6,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1) + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous One-Take Rotary-Cannon Camera (ZERO cuts, smooth Catmull-Rom arc, f/5.6..f/6.8)."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS
    seg = next((i for i in range(len(knots) - 1) if ff <= knots[i + 1][0]), len(knots) - 2)
    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 5.6, 6.8)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= ff <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def _lerp_aabb(
    a: tuple[tuple[float, float, float], tuple[float, float, float]],
    b: tuple[tuple[float, float, float], tuple[float, float, float]],
    t: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (
        (lerp(a[0][0], b[0][0], t), lerp(a[0][1], b[0][1], t), lerp(a[0][2], b[0][2], t)),
        (lerp(a[1][0], b[1][0], t), lerp(a[1][1], b[1][1], t), lerp(a[1][2], b[1][2], t)),
    )


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smoothly blended hero M134 assembly AABB (min_xyz, max_xyz) for 8-corner 9:16 framing QA."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    b1 = ((0.06, -0.072, -0.100), (0.64, 0.072, 0.095))
    b2 = ((-0.18, -0.072, -0.115), (0.12, 0.072, 0.105))
    b3 = ((0.14, -0.072, -0.100), (0.66, 0.072, 0.100))
    b4 = ((-0.28, -0.090, -0.220), (0.64, 0.090, 0.160))
    if ff < 190.0:
        return b1
    if ff < 270.0:
        return _lerp_aabb(b1, b2, smoothstep(190.0, 270.0, ff))
    if ff < 440.0:
        return b2
    if ff < 520.0:
        return _lerp_aabb(b2, b3, smoothstep(440.0, 520.0, ff))
    if ff < 700.0:
        return b3
    if ff < 780.0:
        return _lerp_aabb(b3, b4, smoothstep(700.0, 780.0, ff))
    return b4
