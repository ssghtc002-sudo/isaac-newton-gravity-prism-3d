"""ak47_contract.py — Episode #1 Bullet-Time One-Take Pure-Python SSOT (ZERO `bpy`, <= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "ak47-mud-piston"
AUDIO_VERSION = "v3_mud_sync"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X = 1080
RES_Y = 1920

ASSET_IDS: dict[str, str] = {
    "ak47_blendkit_id": "a4a305b4-4537-4298-b2cf-e9e7cdb13cba",
    "ak47_blendkit_query": "AK-47",
    "ammo_blendkit_id": "4f000bdf-e84f-4f94-a880-c105f9ad4560",
    "ammo_blendkit_query": "7.62x39mm",
    "hdri_sky": "forest_slope",
    "pbr_metal": "metal_plate",
    "pbr_wood": "wood_plank_wall",
    "pbr_mud": "brown_mud_leaves_01",
}

# Blendkit AK-47 native bounds (12 parts, native -Y=muzzle, +X=up, +Z=right side).
# World map: native (-y, -z, +x) -> (+X, -Y, +Z) via XYZ Euler (+90, -90, 0) deg + bore Z shift.
AK47_NATIVE_MIN = (-0.1069, -0.4349, -0.0327)
AK47_NATIVE_MAX = (0.1069, 0.4349, 0.0327)
AK47_NATIVE_SIZE = (0.2138, 0.8698, 0.0654)
AK47_ALIGN_EULER_DEG = (90.0, -90.0, 0.0)
AK47_BORE_Z_SHIFT = -0.0520

# Canonical World Coordinates: Rifle upright along +X; Bore at Y=0, Z=0; Right/Eject side faces -Y.
STOCK_REAR_X, MUZZLE_X, RIFLE_LENGTH_M = -0.435, 0.435, 0.870
CHAMBER_X, GAS_PORT_X, GAS_TUBE_Z = -0.020, 0.235, 0.032
BORE_Y, BORE_Z = 0.0, 0.0
EJECT_PORT_POS = (-0.015, -0.018, 0.010)
PISTON_HEAD_X0, PISTON_STROKE_M, BOLT_UNLOCK_DEG = 0.228, -0.105, 35.0
RECOIL_SPRING_REAR_X = -0.192
BRAND_MARK = "GOYAL S MO AK-47"
BRAND_POS = (0.017, -0.0142, -0.0152)

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_BORE_RACE": (1, 230),
    "B2_GAS_PISTON": (231, 480),
    "B3_BOLT_MUD_EJECT": (481, 730),
    "B4_SPRING_CHAMBER": (731, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_onetake_bore_race", 1, 230),
    ("2_onetake_gas_piston", 231, 480),
    ("3_onetake_bolt_mud_eject", 481, 730),
    ("4_onetake_spring_reveal", 731, 960),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "trigger_pull": 14,
    "trigger_break": 26,
    "shot_fire": 28,
    "gas_port_hit": 235,
    "piston_slam": 290,
    "bolt_unlock": 450,
    "casing_eject": 460,
    "mud_burst": 520,
    "bgm_silence_start": 735,
    "bgm_resume": 755,
    "spring_snap": 760,
    "fresh_round_feed": 815,
    "bolt_clack_shut": 875,
}

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_bore_race", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
        "text": "When an AK-47 fires in thick mud, the bullet rips down the barrel.",
    },
    {
        "id": "b2_gas_piston", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
        "text": "Blazing gas shoots up the port, slamming a heavy steel piston straight back.",
    },
    {
        "id": "b3_bolt_mud_eject", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
        "text": "Oversized rails shatter packed mud chunks, blasting wet grit straight out the side.",
    },
    {
        "id": "b4_spring_chamber", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
        "text": "A brutal spring slams forward—reloading cleanly in the filthiest trenches.",
    },
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 390,
    "outline_px": 4,
    "shadow_px": 2,
    "max_words": 3,
    "max_chars": 22,
    "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (32, 85, 248, 325, 495, 555, 790, 910)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def _damped_kick(f: float, f0: float, peak_dt: float, dur: float) -> float:
    dt = f - f0
    if dt <= 0.0 or dt >= dur: return 0.0
    if dt <= peak_dt: return math.sin(0.5 * math.pi * (dt / peak_dt))
    u = (dt - peak_dt) / (dur - peak_dt)
    return math.exp(-3.4 * u) * math.cos(math.pi * 1.15 * u) * (1.0 - smoothstep(0.75, 1.0, u))

def rifle_recoil_offset(f: float) -> tuple[float, float]:
    """Physical AK-47 receiver recoil kick `(dx_m, pitch_deg)` on fire, piston slam & bolt clack."""
    k1, k2, k3 = _damped_kick(f, 28.0, 7.0, 82.0), _damped_kick(f, 290.0, 6.0, 52.0), _damped_kick(f, 875.0, 5.0, 42.0)
    return (-0.0095 * k1 - 0.0040 * k2 + 0.0036 * k3, 1.15 * k1 + 0.45 * k2 - 0.40 * k3)

def trigger_pull_deg(f: float) -> float:
    """AK trigger squeeze f=14..26 (0 -> 18 deg), smooth release f=26..62."""
    if f <= 14.0 or f >= 62.0: return 0.0
    return 18.0 * smoothstep(14.0, 26.0, f) if f <= 26.0 else 18.0 * (1.0 - smoothstep(26.0, 62.0, f))

def hammer_angle_deg(f: float) -> float:
    """Internal AK hammer: cocked (-52 deg) -> strike (0 deg @ f=28) -> recocked (f=345..465)."""
    if f <= 24.0: return -52.0
    if f <= 28.0: return lerp(-52.0, 0.0, smoothstep(24.0, 28.0, f))
    if f <= 345.0: return 0.0
    return lerp(0.0, -52.0, smoothstep(345.0, 465.0, f)) if f <= 465.0 else -52.0


def bullet_x(f: float) -> float:
    """7.62mm copper bullet X: chamber (-0.020) -> gas port (+0.235 @ f=235) -> muzzle (+0.435 @ f=378)."""
    if f <= 28.0:
        return CHAMBER_X
    if f <= 235.0:
        u = (f - 28.0) / 207.0
        return lerp(CHAMBER_X, GAS_PORT_X, 0.28 * (u * u) + 0.72 * u)
    if f <= 378.0:
        return lerp(GAS_PORT_X, MUZZLE_X, (f - 235.0) / 143.0)
    return MUZZLE_X + (f - 378.0) * 0.00165


def gas_tube_fill(f: float) -> float:
    """Normalized [0..1] superheated gas blasting up port (Z=0 -> +0.032) & into gas tube."""
    if f <= 233.0:
        return 0.0
    if f <= 282.0:
        return smoothstep(233.0, 282.0, f)
    if f <= 520.0:
        return lerp(1.0, 0.76, smoothstep(282.0, 520.0, f))
    return max(0.0, 0.76 * (1.0 - smoothstep(520.0, 860.0, f)))


def piston_offset_x(f: float) -> float:
    """Long-stroke steel piston & bolt carrier offset dx: explosive slam -> spring snap back to 0."""
    if f <= 266.0:
        return 0.0
    if f <= 290.0:
        u = smoothstep(266.0, 290.0, f)
        return -0.016 * (u * u)
    if f <= 468.0:
        u = clamp((f - 290.0) / 178.0, 0.0, 1.0)
        return lerp(-0.016, PISTON_STROKE_M, 1.0 - (1.0 - u) * (1.0 - u) * (1.0 - 0.35 * u))
    if f <= 496.0:
        u = (f - 468.0) / 28.0
        return PISTON_STROKE_M + 0.0045 * math.sin(math.pi * u)
    if f <= 760.0:
        return lerp(PISTON_STROKE_M, -0.099, smoothstep(560.0, 760.0, f))
    if f <= 875.0:
        u = clamp((f - 760.0) / 115.0, 0.0, 1.0)
        return lerp(-0.099, 0.0, u * u * (2.2 - 1.2 * u))
    if f <= 889.0:
        u = (f - 875.0) / 14.0
        return -0.0014 * math.sin(math.pi * u) * (1.0 - u)
    return 0.0


def bolt_rot_deg(f: float) -> float:
    """Rotating 2-lug bolt twist: 0 deg locked -> 35 deg unlocked -> 0 deg locked @ f=875."""
    if f <= 310.0:
        return 0.0
    if f <= 455.0:
        return BOLT_UNLOCK_DEG * smoothstep(310.0, 455.0, f)
    if f <= 838.0:
        return BOLT_UNLOCK_DEG
    if f <= 875.0:
        return BOLT_UNLOCK_DEG * (1.0 - smoothstep(838.0, 875.0, f))
    return 0.0


def casing_eject_pose(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Spent 7.62mm brass casing: seated -> extracted -> spinning out open port (f=460..626)."""
    rx, _ = rifle_recoil_offset(f)
    seat = (CHAMBER_X - 0.014 + rx, 0.0, 0.0)
    if f < 1.0 or f > 626.0:
        return (False, seat, (0.0, 0.0, 0.0))
    if f <= 315.0:
        return (True, seat, (0.0, 0.0, 0.0))
    p0 = (EJECT_PORT_POS[0] - 0.032, -0.016, 0.008)
    if f <= 460.0:
        u = smoothstep(315.0, 460.0, f)
        return (True, lerp3(seat, p0, u), (0.18 * u, -0.50 * u, 0.38 * u))
    t = clamp((f - 460.0) / 155.0, 0.0, 1.06)
    loc = (p0[0] - 0.056 * t + 0.028 * t * t, p0[1] - 0.165 * t, p0[2] + 0.115 * t - 0.155 * t * t)
    return (True, loc, (0.18 + 4.4 * t, -0.50 - 11.8 * t, 0.38 + 6.2 * t))


def fresh_round_pose(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Fresh shiny brass 7.62mm round stripped from magazine lips into chamber (f=760..875)."""
    rx, _ = rifle_recoil_offset(f)
    mag_top, chambered = (CHAMBER_X - 0.006 + rx, 0.0, -0.035), (CHAMBER_X - 0.006 + rx, 0.0, 0.0)
    if f < 720.0:
        return (True, mag_top, (0.0, -0.14, 0.0))
    if f <= 875.0:
        u = smoothstep(764.0, 872.0, f)
        loc = (lerp(mag_top[0], chambered[0], u), 0.0, lerp(mag_top[2], chambered[2], math.sin(u * math.pi * 0.5)))
        return (True, loc, (0.0, lerp(-0.16, 0.0, smoothstep(0.32, 1.0, u)), 0.0))
    return (True, chambered, (0.0, 0.0, 0.0))


# 24 dark wet espresso mud globs (varied sizes 1.2mm..5.4mm, ZERO uniform coffee beans) tucked inside AK rail groove -> dynamic Beat 3 spray
_MUD_SEEDS: tuple[tuple[float, float, float, float, float, float, float, float], ...] = (
    (486.0,  0.016, -0.0144, 0.0058,  0.072, -0.215, 0.125, 0.0046),
    (490.0,  0.002, -0.0146, 0.0062,  0.038, -0.238, 0.140, 0.0020),
    (494.0, -0.012, -0.0146, 0.0055, -0.034, -0.256, 0.098, 0.0052),
    (498.0, -0.028, -0.0144, 0.0066, -0.068, -0.242, 0.152, 0.0016),
    (502.0, -0.044, -0.0146, 0.0054, -0.092, -0.268, 0.088, 0.0042),
    (506.0, -0.060, -0.0145, 0.0064, -0.054, -0.224, 0.132, 0.0014),
    (510.0, -0.076, -0.0146, 0.0058, -0.105, -0.278, 0.082, 0.0054),
    (514.0, -0.092, -0.0145, 0.0065, -0.078, -0.236, 0.156, 0.0022),
    (518.0, -0.034, -0.0148, 0.0052,  0.026, -0.295, 0.076, 0.0038),
    (520.0, -0.018, -0.0146, 0.0062,  0.056, -0.310, 0.148, 0.0015),
    (521.0, -0.050, -0.0148, 0.0056, -0.052, -0.322, 0.118, 0.0048),
    (522.0, -0.066, -0.0146, 0.0066, -0.020, -0.288, 0.165, 0.0018),
    (524.0, -0.106, -0.0144, 0.0058, -0.118, -0.222, 0.108, 0.0032),
    (526.0,  0.010, -0.0142, 0.0064,  0.094, -0.252, 0.154, 0.0013),
    (528.0, -0.082, -0.0146, 0.0054, -0.072, -0.270, 0.070, 0.0044),
    (531.0, -0.122, -0.0144, 0.0058, -0.132, -0.206, 0.096, 0.0019),
    (534.0, -0.004, -0.0144, 0.0066,  0.066, -0.246, 0.160, 0.0028),
    (537.0, -0.044, -0.0146, 0.0050, -0.024, -0.282, 0.062, 0.0014),
    (540.0, -0.096, -0.0146, 0.0062, -0.096, -0.230, 0.130, 0.0036),
    (543.0, -0.138, -0.0142, 0.0058, -0.116, -0.194, 0.106, 0.0012),
    (547.0, -0.022, -0.0144, 0.0068,  0.048, -0.256, 0.170, 0.0024),
    (551.0, -0.062, -0.0146, 0.0054, -0.060, -0.260, 0.066, 0.0015),
    (556.0, -0.114, -0.0144, 0.0064, -0.106, -0.214, 0.136, 0.0030),
    (562.0,  0.022, -0.0142, 0.0062,  0.098, -0.226, 0.122, 0.0013),
)


def mud_chunk_burst(f: float) -> list[dict[str, Any]]:
    """24 dark wet espresso mud clods tucked inside AK rail gap then spraying dynamically (f=486..735)."""
    rx, _ = rifle_recoil_offset(f)
    chunks: list[dict[str, Any]] = []
    for idx, (f0, x0, y0, z0, vx, vy, vz, scale) in enumerate(_MUD_SEEDS):
        if f < f0:
            vib = (0.0008 * math.sin((f - 290.0) * 0.34 + idx * 1.7)) if f > 290.0 else 0.0
            chunks.append({"id": idx, "active": True, "flying": False, "loc": (x0 + rx + vib, y0, z0),
                           "rot_rad": (0.0, 0.0, 0.0), "scale": scale})
            continue
        t = (f - f0) / 145.0
        if t > 1.18:
            chunks.append({"id": idx, "active": False, "flying": True, "loc": (x0 + vx, y0 + vy, z0 - 0.16),
                           "rot_rad": (0.0, 0.0, 0.0), "scale": scale})
            continue
        loc = (x0 + vx * t, y0 + vy * t, z0 + vz * t - 0.21 * t * t)
        rot = (idx * 0.6 + 8.4 * t, idx * 0.9 - 10.2 * t, idx * 0.5 + 6.8 * t)
        chunks.append({"id": idx, "active": True, "flying": True, "loc": loc, "rot_rad": rot, "scale": scale})
    return chunks


# Wider Beat 1-4 Hero AK-47 Cutaway (Beat 1 panned left so golden hammer/sear + bullet + brand are cleanly framed).
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   (-0.086, -0.442, -0.014), (-0.044, 0.0, -0.010), 37.5, 6.2,  2.0),
    (32.0,  (-0.070, -0.432, -0.011), (-0.036, 0.0, -0.007), 38.0, 6.2,  1.0),
    (85.0,  ( 0.008, -0.374, -0.005), ( 0.030, 0.0, -0.002), 41.5, 6.4, -1.6),
    (175.0, ( 0.148, -0.295,  0.006), ( 0.165, 0.0,  0.008), 49.0, 6.6, -4.4),
    (242.0, ( 0.208, -0.278,  0.020), ( 0.202, 0.0,  0.016), 49.5, 6.8, -4.2),
    (345.0, ( 0.146, -0.285,  0.036), ( 0.128, 0.0,  0.020), 50.0, 6.8, -2.8),
    (495.0, (-0.032, -0.352,  0.030), (-0.018, 0.0,  0.008), 41.5, 6.4,  2.4),
    (585.0, (-0.048, -0.395,  0.024), (-0.026, 0.0,  0.004), 38.5, 6.2,  3.0),
    (755.0, (-0.082, -0.458,  0.018), (-0.048, 0.0,  0.002), 37.5, 6.2,  1.2),
    (855.0, (-0.072, -0.495,  0.016), (-0.038, 0.0, -0.004), 38.5, 6.0,  0.5),
    (960.0, (-0.042, -0.605,  0.016), (-0.016, 0.0, -0.010), 38.0, 5.8,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous AK-47 Bullet-Time One-Take Camera (Catmull-Rom, fstop 5.6..6.8)."""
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
    """Active mechanical focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 230.0:
        bx = clamp(bullet_x(f), CHAMBER_X, GAS_PORT_X)
        return ((bx - 0.095, -0.032, -0.055), (bx + 0.095, 0.032, 0.045))
    if f <= 480.0:
        mx = 0.210 + 1.95 * piston_offset_x(f)
        return ((mx - 0.115, -0.032, -0.025), (min(GAS_PORT_X + 0.025, mx + 0.115), 0.032, 0.055))
    if f <= 730.0:
        return ((-0.165, -0.048, -0.042), (0.050, 0.032, 0.052))
    u = smoothstep(731.0, 880.0, f)
    return ((lerp(-0.205, -0.220, u), -0.036, lerp(-0.055, -0.095, u)), (lerp(0.035, 0.180, u), 0.036, 0.055))
