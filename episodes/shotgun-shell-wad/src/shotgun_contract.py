"""shotgun_contract.py — Episode #4 Pure-Python SSOT for `shotgun-shell-wad` (ZERO `bpy`, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "shotgun-shell-wad"
AUDIO_VERSION = "v4_shotgun_ragdoll"
FPS, TOTAL_FRAMES = 60, 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "spas12_blendkit_id": "5b52071b-f6c1-40da-a316-99ec940176b5",
    "spas12_blendkit_query": "SPAS-12 Tactical Shotgun",
    "actor_blendkit_id": "a748124d-1a85-41f8-859f-77b2f457ac05",
    "hdri_sky": "autumn_field", "pbr_metal": "metal_plate",
    "pbr_wood": "wood_plank_wall", "pbr_ground": "brown_mud_leaves_01",
}

# Verified Blendkit SPAS-12 native bounds & world map (+X muzzle, -Y camera-facing right side, +Z up)
SPAS12_NATIVE_MIN, SPAS12_NATIVE_MAX = (-0.0373, -0.4239, -0.1080), (0.0373, 0.4239, 0.1080)
SPAS12_NATIVE_SIZE = (0.0746, 0.8478, 0.2160)
SPAS12_ALIGN_EULER_DEG, SPAS12_WORLD_OFFSET = (0.0, 0.0, 90.0), (0.0261, 0.0, -0.0580)

GUN_REAR_X, BREECH_X, MUZZLE_X = -0.398, -0.080, 0.450
CHAMBER_START_X, CHAMBER_END_X = -0.080, -0.010
BARREL_START_X, CHOKE_START_X = -0.010, 0.415
BORE_Y, BORE_Z = 0.0, 0.0
BORE_RADIUS, CHOKE_RADIUS, BARREL_OUTER_R = 0.009265, 0.008815, 0.0128

# 12-Gauge 70mm 00-Buckshot Shell, Articulated Wad & 9 Pellets (exact real dimensions)
SHELL_LEN, SHELL_RADIUS, BRASS_HEAD_LEN = 0.070, 0.01025, 0.016
PRIMER_X, PRIMER_RADIUS = -0.080, 0.0031
PIN_COCKED_X, PIN_STRIKE_X, PIN_REST_X = -0.102, -0.0795, -0.0835
WAD_START_X, WAD_SEAL_LEN, WAD_CUSHION_LEN = -0.052, 0.005, 0.011
WAD_CUP_LEN, WAD_RADIUS, WAD_CUP_FLOOR_X, WAD_CUP_INNER_R = 0.025, 0.00910, 0.0004, 0.00856
PETAL_ANGLES_DEG: tuple[float, float, float, float] = (45.0, 135.0, 225.0, 315.0)
PELLET_COUNT, PELLET_DIAMETER, PELLET_RADIUS, PELLET_RING_R = 9, 0.00750, 0.00375, 0.00442

# Downrange Character Target (Beat 4 Comedy Ballistic Ragdoll — chest center aligned on bore Z=0)
FLOOR_Z, TARGET_YAW_DEG, TARGET_COM_Z_LOCAL = -1.33, -72.0, 0.98
TARGET_STAND_POS: tuple[float, float, float] = (1.82, 0.04, FLOOR_Z)

# In-World 3D Branding & Lower-Receiver Cutaway FCG Pivots
BRAND_MARK, BRAND_RECEIVER_POS, BRAND_HEADSTAMP_POS = "GOYAL S MO 12GA", (-0.055, -0.0260, -0.0178), (-0.080, 0.0, 0.0)
TRIGGER_PIVOT, SEAR_PIVOT, HAMMER_PIVOT = (-0.128, 0.0, -0.044), (-0.110, 0.0, -0.030), (-0.133, 0.0, -0.034)

BEATS: dict[str, tuple[int, int]] = {
    "B1_PIN_IGNITE": (1, 240), "B2_WAD_BARREL": (241, 480),
    "B3_PARACHUTE_EXIT": (481, 740), "B4_SWARM_FINALE": (741, 960),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_onetake_pin_ignite", 1, 240), ("2_onetake_wad_barrel", 241, 480),
    ("3_onetake_parachute_exit", 481, 740), ("4_onetake_swarm_finale", 741, 960),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

EV: dict[str, int] = {
    "pin_strike": 148, "primer_flash": 156, "powder_ignite": 195, "wad_compress": 255,
    "barrel_mid": 385, "muzzle_exit": 515, "petals_peel": 565, "bgm_silence_start": 735,
    "bgm_resume": 755, "pellet_spread": 760, "wad_tumble": 790,
    "target_impact_start": 808, "target_impact_peak": 822, "ragdoll_launch": 835, "ragdoll_flop": 915,
}

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1_pin_ignite", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
     "text": "Pull a shotgun trigger, and one red shell packs nine steel pellets."},
    {"id": "b2_wad_barrel", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
     "text": "Blazing powder slams a plastic wad, launching every pellet down the barrel."},
    {"id": "b3_parachute_exit", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
     "text": "Past the muzzle, air rips four plastic petals open like a parachute."},
    {"id": "b4_swarm_finale", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
     "text": "The empty cup drops away while nine pellets spread into impact."},
)
SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62,
    "margin_v": 390, "outline_px": 4, "shadow_px": 2, "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (24, 156, 258, 522, 635, 795, 822, 875, 935)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def trigger_angle_deg(f: float) -> float:
    if f <= 18.0: return 0.0
    if f <= 118.0: return 26.0 * (0.82 * smoothstep(18.0, 108.0, f) + 0.18 * smoothstep(102.0, 118.0, f))
    if f <= 126.0: return lerp(26.0, 28.0, smoothstep(118.0, 126.0, f))
    return lerp(28.0, 18.0, smoothstep(225.0, 270.0, f))


def sear_angle_deg(f: float) -> float:
    if f <= 112.0: return 0.0
    if f <= 118.0: return lerp(0.0, -3.5, smoothstep(112.0, 118.0, f))
    if f <= 128.0: return lerp(-3.5, -24.0, smoothstep(118.0, 128.0, f))
    return lerp(-24.0, -20.0, smoothstep(128.0, 146.0, f))


def hammer_angle_deg(f: float) -> float:
    if f <= 120.0: return -56.0
    if f <= 146.0:
        u = (f - 120.0) / 26.0
        return lerp(-56.0, 2.0, 0.20 * u + 0.80 * u * u)
    if f <= 152.0: return lerp(2.0, 38.0, smoothstep(146.0, 152.0, f))
    return lerp(38.0, 31.0, smoothstep(152.0, 190.0, f))


def shot_pin_x(f: float) -> float:
    if f <= 145.5: return PIN_COCKED_X
    if f <= 148.5:
        u = smoothstep(145.5, 148.5, f)
        return lerp(PIN_COCKED_X, PIN_STRIKE_X, u * u)
    if f <= 152.0: return PIN_STRIKE_X + 0.0004 * math.sin(math.pi * clamp((f - 148.5) / 3.5, 0.0, 1.0))
    return lerp(PIN_STRIKE_X, PIN_REST_X, smoothstep(152.0, 190.0, f))


def wad_cushion_scale(f: float) -> float:
    if f <= 198.0: return 1.0
    if f <= 255.0: return lerp(1.0, 0.42, smoothstep(198.0, 255.0, f))
    if f <= 430.0: return lerp(0.42, 0.56, smoothstep(255.0, 430.0, f))
    if f <= 555.0: return lerp(0.56, 0.94, smoothstep(430.0, 555.0, f))
    return 0.94


def wad_x(f: float) -> float:
    if f <= 205.0: return WAD_START_X
    if f <= 515.0:
        u = (f - 205.0) / 310.0
        return lerp(WAD_START_X, 0.432, 0.52 * (u * u) + 0.48 * u)
    u = clamp((f - 515.0) / 445.0, 0.0, 1.0)
    return 0.432 + 0.265 * (1.0 - math.exp(-2.30 * u)) / (1.0 - math.exp(-2.30))


def wad_tumble_pose(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    wx = wad_x(f)
    if f <= 700.0: return ((wx, BORE_Y, BORE_Z), (0.0, 0.0, 0.0))
    t = clamp((f - 700.0) / 260.0, 0.0, 1.0)
    u = t * t
    return ((wx, BORE_Y + 0.018 * u, BORE_Z - 0.042 * u), (1.65 * u, -2.85 * (t * (0.4 + 0.6 * t)), 1.95 * u))


def petal_open_angle(f: float) -> float:
    if f <= 515.0: return 0.0
    if f <= 525.0: return 4.0 * smoothstep(515.0, 525.0, f)
    if f <= 575.0: return lerp(4.0, 78.0, smoothstep(525.0, 575.0, f))
    if f <= 720.0: return lerp(78.0, 114.0, smoothstep(575.0, 720.0, f))
    return 114.0 + 2.4 * math.sin((f - 720.0) * 0.14) * smoothstep(720.0, 760.0, f)


_PELLET_SPECS: tuple[tuple[float, float, float, float, float], ...] = (
    (0.0049,   0.0, -0.018,  0.054,  0.008), (0.0051, 120.0, -0.014, -0.034,  0.072), (0.0053, 240.0, -0.015, -0.036, -0.068),
    (0.0128,  60.0,  0.003,  0.032,  0.068), (0.0130, 180.0,  0.000, -0.054,  0.004), (0.0132, 300.0,  0.005,  0.034, -0.066),
    (0.0207,  30.0,  0.020,  0.046,  0.048), (0.0209, 150.0,  0.015, -0.044,  0.052), (0.0211, 270.0,  0.018,  0.004, -0.078),
)
# 9 chest/vest hit specs (impact_f, x_lr, y_fwd, z_above_com) flush on outer plate carrier front (y=-0.160)
_PELLET_HIT_SPECS: tuple[tuple[float, float, float, float], ...] = (
    (820.0, -0.092, -0.160, 0.355), (822.0,  0.068, -0.162, 0.425), (824.0,  0.072, -0.164, 0.240),
    (814.0, -0.062, -0.162, 0.420), (816.0,  0.098, -0.158, 0.348), (818.0, -0.066, -0.164, 0.245),
    (808.0, -0.086, -0.160, 0.400), (810.0,  0.084, -0.160, 0.405), (812.0, -0.008, -0.166, 0.232),
)


def pellet_impact_frame(idx: int) -> float:
    return _PELLET_HIT_SPECS[int(idx) % PELLET_COUNT][0]


def pellet_hit_local(idx: int) -> tuple[float, float, float]:
    _, lx, ly, lz = _PELLET_HIT_SPECS[int(idx) % PELLET_COUNT]
    return (lx, ly, lz)


def target_ragdoll_state(f: float) -> dict[str, Any]:
    """Deterministic Beat-4 comedic ballistic ragdoll: stand -> chest jolt -> airborne launch -> bounce flop."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    com_z0, com_z_floor = FLOOR_Z + TARGET_COM_Z_LOCAL, FLOOR_Z + 0.255
    if ff <= 808.0:
        cx, cy, cz, pb, yw, rl = TARGET_STAND_POS[0], TARGET_STAND_POS[1], com_z0, 0.0, TARGET_YAW_DEG, 0.0
    elif ff <= 835.0:
        r = smoothstep(808.0, 835.0, ff)
        cx, cy, cz = TARGET_STAND_POS[0] + 0.11 * r, TARGET_STAND_POS[1], com_z0 - 0.02 * r
        pb, yw, rl = 16.0 * r, TARGET_YAW_DEG + 3.0 * r, -2.0 * r
    elif ff <= 915.0:
        u, us = (ff - 835.0) / 80.0, smoothstep(835.0, 915.0, ff)
        cx, cy = lerp(1.93, 2.78, 0.35 * u + 0.65 * us), lerp(0.04, 0.08, us)
        cz = lerp(-0.37, com_z_floor, u * u) + 0.695 * math.sin(math.pi * u) * (1.0 - 0.30 * u)
        pb, yw = lerp(16.0, 88.5, smoothstep(835.0, 912.0, ff)), lerp(-69.0, -56.0, us)
        rl = -2.0 - 6.0 * math.sin(math.pi * u) - 2.0 * us
    else:
        dt, sl = ff - 915.0, smoothstep(915.0, 945.0, ff)
        bounce = 0.085 * abs(math.sin(math.pi * dt / 22.0)) * math.exp(-dt / 16.0) * (1.0 - smoothstep(32.0, 44.0, dt))
        cx, cy, cz = 2.78 + 0.065 * sl, 0.08, com_z_floor + bounce
        pb = 88.5 - 5.0 * math.sin(math.pi * clamp(dt / 22.0, 0.0, 1.0)) * math.exp(-dt / 16.0) - 1.5 * sl
        yw, rl = -56.0 + 3.0 * sl, -3.5
    return {
        "com": (cx, cy, cz), "pitch_back_deg": pb, "yaw_deg": yw, "roll_deg": rl,
        "euler_rad": (-math.radians(pb), math.radians(rl), math.radians(yw)),
        "shock_t": smoothstep(775.0, 818.0, ff), "launch_t": smoothstep(835.0, 915.0, ff),
        "flop_t": smoothstep(915.0, 945.0, ff),
    }


def target_local_to_world(f: float, pt_rel_com: tuple[float, float, float]) -> tuple[float, float, float]:
    """Transform COM-relative point to world XYZ in exact Blender XYZ Euler order (Rz @ Ry @ Rx)."""
    st = target_ragdoll_state(f)
    rx, ry, rz = st["euler_rad"]
    x, y, z = pt_rel_com
    cx, sx = math.cos(rx), math.sin(rx)
    y1, z1 = y * cx - z * sx, y * sx + z * cx
    cy, sy = math.cos(ry), math.sin(ry)
    x2, z2 = x * cy + z1 * sy, -x * sy + z1 * cy
    cz, sz = math.cos(rz), math.sin(rz)
    ox, oy, oz = st["com"]
    return (ox + x2 * cz - y1 * sz, oy + x2 * sz + y1 * cz, oz + z2)


def _pellet_pos_b13(f: float, idx: int) -> tuple[float, float, float]:
    dx_cup, theta_deg, dvx, dvy, dvz = _PELLET_SPECS[int(idx) % PELLET_COUNT]
    th = math.radians(theta_deg)
    cup_floor = wad_x(f) + WAD_SEAL_LEN + WAD_CUSHION_LEN * wad_cushion_scale(f)
    choke_pinch = 1.0 - 0.012 * smoothstep(CHOKE_START_X, MUZZLE_X, cup_floor + dx_cup) * (1.0 - smoothstep(515.0, 526.0, f))
    r0 = PELLET_RING_R * choke_pinch
    y0, z0 = r0 * math.cos(th), r0 * math.sin(th)
    if f <= 515.0:
        return (cup_floor + dx_cup, y0, z0)
    exit_floor = 0.432 + WAD_SEAL_LEN + WAD_CUSHION_LEN * wad_cushion_scale(515.0)
    u = clamp((f - 515.0) / 445.0, 0.0, 1.0)
    glide = (1.0 - math.exp(-1.25 * u)) / (1.0 - math.exp(-1.25))
    flight_x = exit_floor + dx_cup + (0.435 + dvx) * glide
    spread = clamp((f - 568.0) / 392.0, 0.0, 1.0) * smoothstep(568.0, 618.0, f)
    return (flight_x, y0 + dvy * spread, z0 + dvz * spread)


def pellet_pos(f: float, idx: int) -> tuple[float, float, float]:
    """World XYZ of buckshot pellet `idx`: bit-for-bit untouched f<=700 -> crisp slow-mo approach -> vest ricochet."""
    if f <= 700.0:
        return _pellet_pos_b13(f, idx)
    hit_f, lx, ly, lz = _PELLET_HIT_SPECS[int(idx) % PELLET_COUNT]
    if f >= hit_f:
        ph = target_local_to_world(hit_f, (lx, ly, lz))
        t_b = clamp((f - hit_f) / 68.0, 0.0, 1.0)
        rest = (2.34 + 0.14 * ((idx % 3) - 1), -0.22 + 0.16 * (idx // 3), FLOOR_Z + 0.008)
        arc_x = lerp(ph[0], rest[0], t_b) - 0.24 * math.sin(math.pi * min(1.0, t_b * 1.45)) * (1.0 - t_b)
        arc_y = lerp(ph[1], rest[1], t_b) - (0.14 + 0.04 * (idx % 3)) * math.sin(math.pi * t_b)
        arc_z = max(FLOOR_Z + 0.008, lerp(ph[2], rest[2], t_b * t_b) + (0.18 + 0.05 * (idx % 3)) * math.sin(math.pi * t_b))
        return (arc_x, arc_y, arc_z)
    p0, p1 = _pellet_pos_b13(700.0, idx), target_local_to_world(hit_f, (lx, ly, lz))
    u = clamp((f - 700.0) / max(1.0, hit_f - 700.0), 0.0, 1.0)
    s = 0.72 * u + 0.28 * (u * u)  # crisp readable velocity at f=795 (ZERO motion-blur white streaks!)
    return (lerp(p0[0], p1[0], s), lerp(p0[1], p1[1], s), lerp(p0[2], p1[2], s))


def gas_cloud_state(f: float) -> dict[str, Any]:
    return {
        "primer_flash": smoothstep(154.0, 158.0, f) * (1.0 - smoothstep(192.0, 232.0, f)),
        "powder_burn": smoothstep(190.0, 224.0, f) * (1.0 - smoothstep(380.0, 545.0, f)),
        "bore_fill_x0": CHAMBER_START_X + 0.012, "bore_fill_x1": clamp(wad_x(f), CHAMBER_START_X + 0.014, MUZZLE_X),
        "muzzle_blast": smoothstep(512.0, 524.0, f) * (1.0 - smoothstep(540.0, 572.0, f)),
        "muzzle_radius_m": lerp(0.012, 0.068, smoothstep(514.0, 572.0, f)),
        "pellet_trails": smoothstep(535.0, 620.0, f) * (1.0 - smoothstep(705.0, 740.0, f)),
    }
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   (-0.098, -0.545, -0.004), (-0.091, 0.0, -0.032), 38.0, 5.8,  1.2),
    (95.0,  (-0.095, -0.525, -0.006), (-0.090, 0.0, -0.031), 39.0, 6.0,  0.6),
    (156.0, (-0.091, -0.505, -0.008), (-0.088, 0.0, -0.028), 39.5, 6.2, -0.1),
    (195.0, (-0.068, -0.440, -0.002), (-0.066, 0.0, -0.016), 44.0, 6.4, -0.9),
    (255.0, ( 0.018, -0.305,  0.012), ( 0.012, 0.0,  0.000), 52.0, 6.6, -1.8),
    (385.0, ( 0.205, -0.305,  0.010), ( 0.186, 0.0,  0.000), 54.0, 6.8, -2.4),
    (515.0, ( 0.560, -0.295,  0.016), ( 0.452, 0.0,  0.000), 52.0, 6.6,  0.6),
    (635.0, ( 0.855, -0.295,  0.024), ( 0.618, 0.0,  0.000), 50.0, 6.4,  2.0),
    (745.0, ( 1.075, -0.365,  0.030), ( 0.708, 0.0, -0.005), 48.0, 6.2,  1.2),
)
_CAM_B4_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (700.0, ( 0.992, -0.333,  0.028), ( 0.671, 0.00,  0.001), 48.8, 6.3,  1.6),
    (745.0, ( 1.040, -4.350, -0.020), ( 1.320, 0.00, -0.040), 68.0, 2.0,  0.8),
    (795.0, ( 1.460, -5.050, -0.020), ( 1.660, 0.00, -0.050), 75.0, 1.9,  0.4),
    (822.0, ( 1.240, -5.220, -0.060), ( 1.850, 0.00, -0.120), 74.0, 1.9,  0.0),
    (875.0, ( 1.800, -7.850, -0.840), ( 2.340, 0.00, -0.340), 72.0, 1.9, -0.8),
    (935.0, ( 1.960, -6.750,  0.220), ( 2.740, 0.00, -0.920), 72.0, 1.9, -0.4),
    (960.0, ( 2.020, -6.800,  0.180), ( 2.800, 0.00, -0.930), 72.0, 1.9,  0.0),
)
def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
def _eval_knots(knots: tuple[Any, ...], f: float, f_lo: float = 5.6, f_hi: float = 7.1) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]:
    seg = len(knots) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    return loc, tgt, _catmull(k0[3], k1[3], k2[3], k3[3], t), clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), f_lo, f_hi), _catmull(k0[5], k1[5], k2[5], k3[5], t)
def _swarm_wad_centroid(f: float) -> tuple[float, float, float]:
    wloc, _ = wad_tumble_pose(f)
    pts = [_pellet_pos_b13(f, i) for i in range(PELLET_COUNT)]
    pc = tuple(sum(p[j] for p in pts) / float(PELLET_COUNT) for j in range(3))
    return (0.45 * (wloc[0] + 0.014) + 0.55 * pc[0], clamp(0.45 * wloc[1] + 0.55 * pc[1], -0.005, 0.002), 0.45 * wloc[2] + 0.55 * pc[2])


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous SPAS-12 One-Take Camera (f<=700 unchanged -> Beat 4 shallow f/2.6 target reveal & comedic flop)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    if f <= 700.0:
        loc, tgt_k, lens, fstop, roll = _eval_knots(_CAM_KNOTS, f, 5.6, 7.1)
        w_dyn = smoothstep(500.0, 560.0, f)
        tgt = tuple(lerp(tgt_k[j], _swarm_wad_centroid(f)[j], w_dyn) for j in range(3)) if w_dyn > 0.0 else tgt_k
        return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}
    loc, tgt, lens, fstop, roll = _eval_knots(_CAM_B4_KNOTS, f, 1.8, 6.8)
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    if f <= 240.0:
        v, wx = smoothstep(180.0, 240.0, f), wad_x(f)
        return ((lerp(-0.172, wx - 0.045, v), -0.028, lerp(-0.095, -0.032, v)),
                (lerp(-0.008, wx + 0.075, v), 0.028, lerp(0.024, 0.032, v)))
    if f <= 480.0:
        wx = wad_x(f)
        return ((wx - 0.045, -0.022, -0.032), (wx + 0.075, 0.022, 0.032))
    if f <= 700.0:
        wloc, _ = wad_tumble_pose(f)
        pts = [pellet_pos(f, i) for i in range(PELLET_COUNT)]
        xs = [p[0] for p in pts] + [wloc[0] - 0.012, wloc[0] + 0.032]
        ys = [p[1] for p in pts] + [wloc[1] - 0.024, wloc[1] + 0.024]
        zs = [p[2] for p in pts] + [wloc[2] - 0.026, wloc[2] + 0.026]
        return ((min(xs) - 0.008, min(ys) - 0.008, min(zs) - 0.008), (max(xs) + 0.008, max(ys) + 0.008, max(zs) + 0.008))
    pts = [pellet_pos(f, i) for i in range(PELLET_COUNT)]
    key_local = ((0.0, 0.0, 0.76), (0.0, -0.14, 0.34), (0.0, 0.0, -0.10)) if f <= 825.0 else (
        (0.0, 0.0, 0.78), (0.0, -0.38, 0.35), (0.0, 0.0, 0.0), (0.0, -0.24, -0.78),
    )
    pts.extend(target_local_to_world(f, lp) for lp in key_local)
    return ((min(p[0] for p in pts) - 0.16, min(p[1] for p in pts) - 0.16, min(p[2] for p in pts) - 0.10),
            (max(p[0] for p in pts) + 0.16, max(p[1] for p in pts) + 0.16, max(p[2] for p in pts) + 0.14))
