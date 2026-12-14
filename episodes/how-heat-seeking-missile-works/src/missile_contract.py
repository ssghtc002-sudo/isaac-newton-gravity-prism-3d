"""missile_contract.py — Episode #06 `how-heat-seeking-missile-works` Pure-Python SSOT (ZERO `bpy`, <= 310 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-heat-seeking-missile-works"
AUDIO_VERSION = "v1_heat_seeking_missile_34s"
FPS = 60
TOTAL_FRAMES = 2040
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "kloppenheim_06_puresky",
    "hdri_specular": "studio_small_09",
    "pbr_titanium": "Metal051A",
    "pbr_airframe": "PaintedMetal012",
    "pbr_nozzle_char": "rusty_metal_02",
    "glb_missile": "assets/aim9x_sidewinder.glb",
    "glb_dome": "assets/aim9_seeker_dome.glb",
    "glb_target_jet": "assets/f16_fighter_jet.glb",
}

# Real AIM-9X Block II Sidewinder Dimensions (missile-local X: -1.51m tail -> +1.51m clear sapphire dome apex)
MISSILE_LEN_M, MISSILE_RADIUS_M = 3.020, 0.0635
NOSE_APEX_X, DOME_BASE_X, SEEKER_EYE_X, CRYO_COOLER_X = 1.510, 1.446, 1.434, 1.250
LASER_FUSE_X, WARHEAD_X, FIN_REAR_X, JVC_VANE_X, NOZZLE_EXIT_X = 0.860, 0.520, -1.280, -1.502, -1.510
TAIL_IMPACT_LOCAL_X = -2.050
BRAND_MARK, BRAND_LOCAL_POS = "GOYAL S MO AIM-9X", (1.120, -0.0641, 0.002)

# 4 Cinematic Beats (60 fps, 2040 frames = 34.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_SEEKER_CRYO": (1, 510),
    "B2_IR_THERMAL_LOCK": (511, 942),
    "B3_DECOY_FLARE_REJECT": (943, 1428),
    "B4_50G_LASER_BLAST": (1429, 2040),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_sapphire_nose_cryo_macro", 1, 510),
    ("2_ir_seeker_wing_shape_lock", 511, 942),
    ("3_decoy_flare_salvo_reject", 943, 1428),
    ("4_fins_vanes_flutter_chase", 1429, 1697),
    ("5_50g_turn_laser_tail_blast", 1698, 2040),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (599, 1428)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voice & Real CC0/PD Foley)
EV: dict[str, int] = {
    "nose_cutaway_open": 95, "ir_eye_reveal": 194, "cryo_cooler_start": 290, "cryo_frost_chill": 332,
    "seeker_scan_start": 518, "ir_vision_enter": 600, "thermal_map_sweep": 773, "wing_shape_lock": 887,
    "flare_pop_1": 992, "flare_pop_2": 1014, "flare_pop_3": 1036,
    "flare_pop_4": 1058, "flare_pop_5": 1080, "flare_pop_6": 1102,
    "fake_dots_tagged": 1145, "flare_reject_lock": 1315,
    "nose_cutaway_close": 1434, "servo_fins_start": 1482, "vanes_vector_surge": 1556,
    "bgm_silence_start": 1680, "bgm_resume": 1698,
    "turn_50g_snap": 1698, "rocket_shriek_peak": 1740, "laser_fuse_ping": 1876,
    "tail_blast": 1922, "debris_scatter": 1952,
}

# Exact Director-Approved Verbatim Voiceover (95 words, en-US-BrianNeural @ +0%, atempo <= 1.06)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_ir_eye", "start_s": 0.08, "max_end_s": 4.15, "rate": "+0%",
     "text": "Inside a heat-seeking missile's clear nose sits an ice-cold infrared eye."},
    {"id": "s2_cryo_cooler", "start_s": 4.30, "max_end_s": 8.35, "rate": "+0%",
     "text": "A tiny cryo-cooler chills that sensor so its own heat never blinds it."},
    {"id": "s3_scan_plume", "start_s": 8.60, "max_end_s": 11.82, "rate": "+0%",
     "text": "Scanning ahead, it sees more than just one hot exhaust plume."},
    {"id": "s4_wing_shape", "start_s": 11.95, "max_end_s": 15.60, "rate": "+0%",
     "text": "Its thermal camera maps the target jet's exact glowing wing shape."},
    {"id": "s5_decoy_flares", "start_s": 15.85, "max_end_s": 20.05, "rate": "+0%",
     "text": "When the drone dumps blinding decoy flares, the missile spots the fake dots."},
    {"id": "s6_ignores_flares", "start_s": 20.15, "max_end_s": 23.70, "rate": "+0%",
     "text": "It ignores every flare and stays locked onto the real aircraft."},
    {"id": "s7_fins_vanes", "start_s": 23.95, "max_end_s": 27.98, "rate": "+0%",
     "text": "Its computer adjusts fins and exhaust vanes dozens of times each second."},
    {"id": "s8_50g_laser_blast", "start_s": 28.30, "max_end_s": 33.30, "rate": "+0%",
     "text": "Pulling fifty-G turns no human could survive, its laser fuse blasts the tail."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (96, 340, 620, 880, 1080, 1300, 1560, 1892, 1944)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def cutaway_open_factor(f: float) -> float:
    """Nose cutaway panel [0=sealed..1=open]: opens smoothly f=95..152, seals 100% flush before climax f=1410..1434."""
    if f <= 95.0: return 0.0
    if f <= 152.0: return smoothstep(95.0, 152.0, f)
    if f <= 1410.0: return 1.0
    if f <= 1434.0: return 1.0 - smoothstep(1410.0, 1434.0, f)
    return 0.0


def cryo_chill_factor(f: float) -> float:
    """Stirling cryo-cooler frost chill [0=ambient..1=77K ice-cold] reaching full frost by f=336."""
    if f <= 290.0: return 0.12
    return clamp(0.12 + 0.88 * smoothstep(290.0, 336.0, f), 0.0, 1.0)


def ir_vision_blend(f: float) -> float:
    """Diegetic Infrared Focal-Plane Vision weight [0=Mode C sunlit sky .. 1=LWIR thermal view] (f=600..1428)."""
    if f < 596.0 or f > 1428.0: return 0.0
    if f <= 624.0: return smoothstep(596.0, 624.0, f)
    if f <= 1396.0: return 1.0
    return 1.0 - smoothstep(1396.0, 1428.0, f)


def _rot_x_axis(rot_rad: tuple[float, float, float], x_val: float) -> tuple[float, float, float]:
    """Rotate local `(x_val, 0, 0)` by Blender XYZ Euler `(rx, ry, rz)` (pure Python)."""
    _, ry, rz = rot_rad
    cy = math.cos(ry)
    return (x_val * cy * math.cos(rz), x_val * cy * math.sin(rz), -x_val * math.sin(ry))


def drone_tail_impact_world(f: float = float(EV["tail_blast"])) -> tuple[float, float, float]:
    """Exact world coordinate of QF-16 glowing exhaust nozzle / aft tail impact point (`local X = -2.05m`)."""
    dp = drone_pose(f)
    off = _rot_x_axis(dp["rot_rad"], TAIL_IMPACT_LOCAL_X)
    return (dp["loc"][0] + off[0], dp["loc"][1] + off[1], dp["loc"][2] + off[2])


def missile_nose_world(f: float) -> tuple[float, float, float]:
    """World coordinate of AIM-9X sapphire nose apex (`loc + R @ (+1.510, 0, 0)`)."""
    mp = missile_pose(f)
    off = _rot_x_axis(mp["rot_rad"], NOSE_APEX_X)
    return (mp["loc"][0] + off[0], mp["loc"][1] + off[1], mp["loc"][2] + off[2])


def missile_pose(f: float) -> dict[str, Any]:
    """Deterministic AIM-9X world position & orientation (pitch/yaw/roll rad) through 50-G dead-center tail hit."""
    if f <= 1428.0:
        u = clamp(f / 1428.0, 0.0, 1.0)
        loc = (lerp(0.0, 14.0, u), 0.12 * math.sin(u * 4.5), 0.08 * math.cos(u * 3.8))
        return {"loc": loc, "rot_rad": (0.04 * math.sin(u * 5.0), -0.015 * math.sin(u * 3.8), 0.018 * math.cos(u * 4.5)),
                "g_load": 1.2 + 1.8 * smoothstep(942.0, 1428.0, f)}
    if f <= 1698.0:
        u = clamp((f - 1428.0) / 270.0, 0.0, 1.0)
        loc = (lerp(14.0, 22.8, u), lerp(0.08, 0.85, smoothstep(0.0, 1.0, u)), lerp(0.05, 0.45, smoothstep(0.0, 1.0, u)))
        return {"loc": loc, "rot_rad": (math.radians(18.0 * u), math.radians(-5.0 * u), math.radians(8.0 * u)),
                "g_load": lerp(3.0, 14.0, u)}
    # 50-G thrust-vectored cubic Hermite intercept: nose converges dead-center onto QF-16 exhaust (-2.05m) at f=1922
    f_hit = float(EV["tail_blast"])
    u = clamp((f - 1698.0) / (f_hit - 1698.0), 0.0, 1.30)
    rot0 = (math.radians(18.0), math.radians(-5.0), math.radians(8.0))
    d0 = _rot_x_axis(rot0, 1.0)
    p0 = (22.8 + NOSE_APEX_X * d0[0], 0.85 + NOSE_APEX_X * d0[1], 0.45 + NOSE_APEX_X * d0[2])
    p1 = drone_tail_impact_world(f_hit)
    d_jet = _rot_x_axis(drone_pose(f_hit)["rot_rad"], 1.0)
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ch_l = max(1e-6, math.sqrt(dx * dx + dy * dy + dz * dz))
    bx, by, bz = 0.55 * d_jet[0] + 0.45 * (dx / ch_l), 0.55 * d_jet[1] + 0.45 * (dy / ch_l), 0.55 * d_jet[2] + 0.45 * (dz / ch_l)
    bl = max(1e-6, math.sqrt(bx * bx + by * by + bz * bz))
    m0 = (10.8 * d0[0], 10.8 * d0[1], 10.8 * d0[2])
    m1 = (12.2 * bx / bl, 12.2 * by / bl, 12.2 * bz / bl)
    if u <= 1.0:
        u2, u3 = u * u, u * u * u
        h00, h10, h01, h11 = 2.0 * u3 - 3.0 * u2 + 1.0, u3 - 2.0 * u2 + u, -2.0 * u3 + 3.0 * u2, u3 - u2
        d00, d10, d01, d11 = 6.0 * u2 - 6.0 * u, 3.0 * u2 - 4.0 * u + 1.0, -6.0 * u2 + 6.0 * u, 3.0 * u2 - 2.0 * u
        nose = tuple(h00 * p0[i] + h10 * m0[i] + h01 * p1[i] + h11 * m1[i] for i in range(3))
        vel = tuple(d00 * p0[i] + d10 * m0[i] + d01 * p1[i] + d11 * m1[i] for i in range(3))
    else:
        du = u - 1.0
        nose, vel = tuple(p1[i] + du * m1[i] for i in range(3)), m1
    vl = max(1e-6, math.sqrt(vel[0] * vel[0] + vel[1] * vel[1] + vel[2] * vel[2]))
    td = (vel[0] / vl, vel[1] / vl, vel[2] / vl)
    roll = math.radians(18.0 + 48.0 * smoothstep(0.0, 0.45, min(u, 1.0)))
    pitch = -math.asin(clamp(td[2], -1.0, 1.0))
    yaw = math.atan2(td[1], td[0])
    loc = (nose[0] - NOSE_APEX_X * td[0], nose[1] - NOSE_APEX_X * td[1], nose[2] - NOSE_APEX_X * td[2])
    g_wave = max(0.0, math.sin(math.pi * clamp(min(u, 1.0) / 0.85, 0.0, 1.0)))
    return {"loc": loc, "rot_rad": (roll, pitch, yaw), "g_load": 14.0 + 36.5 * (g_wave ** 1.25)}


def drone_pose(f: float) -> dict[str, Any]:
    """Supersonic QF-16 target drone evasive high-G break-turn trajectory ahead of missile; tail hit @ f=1922."""
    u = clamp(f / 1922.0, 0.0, 1.15)
    t = min(u, 1.0)
    x = lerp(24.0, 35.8, t) + max(0.0, u - 1.0) * 7.2
    y = 0.25 + 6.90 * (smoothstep(0.46, 1.0, t) ** 1.35) + max(0.0, u - 1.0) * 5.2
    z = 0.30 + 4.35 * (smoothstep(0.46, 1.0, t) ** 1.30) + max(0.0, u - 1.0) * 2.4
    bank = smoothstep(960.0, 1680.0, f)
    hit = smoothstep(1922.0, 2040.0, f)
    rot = (math.radians(52.0 * bank + 38.0 * hit), math.radians(-12.0 * bank + 18.0 * hit), math.radians(26.0 * bank - 14.0 * hit))
    return {"loc": (x, y, z), "rot_rad": rot, "tail_damaged": f >= EV["tail_blast"]}


def seeker_gimbal_rad(f: float) -> tuple[float, float]:
    """2-axis IR seeker gimbal (yaw_rad, pitch_rad): scans ahead in B1/B2 -> tracks real drone wing lock in B3/B4."""
    if f <= 518.0:
        u = f / 60.0
        return (math.radians(10.0 * math.sin(u * 1.4)), math.radians(6.0 * math.cos(u * 1.1)))
    if f <= 887.0:
        u = clamp((f - 518.0) / 369.0, 0.0, 1.0)
        amp = 1.0 - smoothstep(0.55, 1.0, u)
        return (math.radians(22.0 * math.sin(u * 7.5) * amp + 4.0 * (1.0 - amp)),
                math.radians(11.0 * math.cos(u * 5.8) * amp + 2.5 * (1.0 - amp)))
    mp, dp = missile_pose(f)["loc"], drone_pose(f)["loc"]
    dx, dy, dz = max(0.5, dp[0] - mp[0]), dp[1] - mp[1], dp[2] - mp[2]
    return (clamp(math.atan2(dy, dx), -0.68, 0.68), clamp(math.atan2(dz, math.hypot(dx, dy)), -0.52, 0.52))


def flare_poses(f: float) -> list[dict[str, Any]]:
    """8 staggered MTV decoy flares (2 salvos) with lateral spread, wind-drift curl & -2.8*dt^2 drag-damped gravity."""
    pop_frames = (EV["flare_pop_1"], EV["flare_pop_2"] + 4, EV["flare_pop_3"] + 8, EV["flare_pop_4"] + 12,
                  1158, 1192, 1224, 1252)
    out: list[dict[str, Any]] = []
    for idx, f0 in enumerate(pop_frames):
        if f < f0 or f > f0 + 300:
            out.append({"id": idx, "visible": False, "loc": (0.0, 0.0, -50.0), "intensity": 0.0, "rejected": False})
            continue
        dt = (f - f0) / float(FPS)
        dt_drag = dt / (1.0 + 0.58 * dt)
        origin = drone_pose(float(f0))["loc"]
        side = -1.0 if idx % 2 == 0 else 1.0
        lane = (idx // 2) % 2
        spread = 1.15 + 0.48 * lane + 0.18 * (idx % 3)
        curl = 0.34 * math.sin(dt * 2.2 + idx * 1.4) * dt_drag
        loc = (
            origin[0] - 1.10 - (1.75 + 0.35 * lane) * dt_drag - 0.45 * dt_drag * dt_drag,
            origin[1] + side * (0.52 + spread * dt_drag) + curl,
            origin[2] - 0.44 - (0.48 + 0.16 * lane) * dt_drag - 2.25 * dt_drag * dt_drag,
        )
        intensity = clamp((1.0 - math.exp(-dt / 0.04)) * math.exp(-dt / 3.2), 0.0, 1.0)
        tag_f = max(f0 + 14, EV["fake_dots_tagged"] + (idx % 4) * 10)
        out.append({"id": idx, "visible": True, "loc": loc, "intensity": intensity, "rejected": f >= tag_f})
    return out


def control_deflections_rad(f: float) -> dict[str, float]:
    """High-frequency electromechanical rear fins & tungsten-copper JVC exhaust vanes (dozens of adjustments/sec)."""
    t = f / float(FPS)
    active = smoothstep(1440.0, 1490.0, f) * (1.0 - smoothstep(1922.0, 1950.0, f))
    turn = smoothstep(1690.0, 1745.0, f) * (1.0 - smoothstep(1922.0, 1950.0, f))
    flutter = math.sin(2.0 * math.pi * 16.0 * t + 0.72) * 0.55 + math.sin(2.0 * math.pi * 27.0 * t + 0.45) * 0.45
    fin_pitch = math.radians(14.0 * active * flutter + 16.0 * turn)
    fin_yaw = math.radians(12.0 * active * math.cos(2.0 * math.pi * 19.0 * t + 0.35) + 18.0 * turn)
    vane_deflect = math.radians(18.0 * active * flutter + 24.0 * turn)
    return {"fin_pitch_rad": fin_pitch, "fin_yaw_rad": fin_yaw, "vane_deflect_rad": vane_deflect}


def laser_and_blast_state(f: float) -> dict[str, float]:
    """Active optical laser fuse fan intensity (f=1876..1922) & localized tail blast radius (<=1.65m @ f=1944)."""
    laser = 0.0
    if 1872.0 <= f <= 1926.0:
        laser = smoothstep(1872.0, 1884.0, f) * (1.0 - smoothstep(1920.0, 1926.0, f))
    blast_u = clamp((f - EV["tail_blast"]) / 96.0, 0.0, 1.0) if f >= EV["tail_blast"] else 0.0
    blast_glow = (1.0 - math.exp(-blast_u * 14.0)) * math.exp(-blast_u * 2.2) if blast_u > 0.0 else 0.0
    radius_m = 0.28 + 2.05 * (blast_u ** 0.55) if blast_u > 0.0 else 0.28
    return {"laser_intensity": laser, "blast_progress": blast_u, "blast_radius_m": radius_m, "blast_glow": blast_glow}


# 9:16 Cinema Camera Knots (frame, cam_offset_from_anchor, tgt_offset_from_anchor, lens_mm, fstop, roll_deg, anchor)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float, str], ...] = (
    (1.0,    ( 1.96, -0.78, -0.10), ( 1.32, 0.00, 0.00), 68.0, 2.8, -18.5, "missile"),
    (150.0,  ( 1.66, -0.74, -0.02), ( 1.30, 0.00, 0.00), 74.0, 3.2, -14.5, "missile"),
    (340.0,  ( 1.26, -0.74,  0.04), ( 1.26, 0.00, 0.00), 78.0, 3.4,  -1.5, "missile"),
    (522.0,  ( 1.80, -0.82,  0.08), ( 1.38, 0.00, 0.00), 64.0, 3.6,  -2.0, "missile"),
    (599.0,  ( 1.98, -0.44,  0.06), ( 1.44, 0.00, 0.00), 52.0, 4.0,   0.0, "missile"),
    (600.0,  (-9.60, -3.50,  1.15), ( 0.00, 0.00, 0.00), 46.0, 5.6,  -2.5, "drone"),
    (880.0,  (-8.40, -3.20,  1.05), ( 0.00, 0.00, 0.00), 54.0, 5.6,  -1.2, "drone"),
    (1080.0, (-10.8, -4.80,  1.20), (-1.20, 0.00,-1.10), 40.0, 5.6,   1.8, "drone"),
    (1300.0, (-11.6, -5.20,  1.10), (-1.40, 0.00,-1.35), 36.0, 5.6,   1.0, "drone"),
    (1428.0, (-8.80, -3.40,  0.90), ( 0.00, 0.00, 0.00), 50.0, 5.6,   0.0, "drone"),
    (1429.0, (-2.85, -1.05,  0.14), (-0.65, 0.00, 0.00), 40.0, 4.2,  -3.5, "missile"),
    (1560.0, (-2.75, -0.82,  0.10), (-0.58, 0.04,-0.04), 38.0, 4.4,  -4.5, "missile"),
    (1698.0, (-3.40, -1.55,  0.26), (-0.15, 0.25, 0.12), 36.0, 4.6,  -6.5, "missile"),
    (1810.0, (-4.30, -2.50,  0.55), ( 0.85, 0.70, 0.45), 36.0, 5.0,  -8.0, "missile"),
    (1892.0, (-6.60, -9.60,  1.70), (-0.90,-0.25,-0.10), 38.0, 5.6,  -3.5, "drone"),
    (1944.0, (-9.50, -6.20,  1.80), (-0.55, 0.00, 0.08), 40.0, 5.6,  -2.5, "drone"),
    (2040.0, (-10.8, -6.80,  2.10), (-0.85, 0.00, 0.05), 38.0, 5.6,   0.0, "drone"),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting IR dive @ 600 & aft-chase cut @ 1429)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS[0:5] if f <= 599.0 else (_CAM_KNOTS[5:10] if f <= 1428.0 else _CAM_KNOTS[10:])
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    anc = drone_pose(f)["loc"] if k1[6] == "drone" else missile_pose(f)["loc"]
    loc = tuple(anc[j] + _catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(anc[j] + _catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.4, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll, "anchor": k1[6]}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA."""
    mp, dp = missile_pose(f)["loc"], drone_pose(f)["loc"]
    if f <= 599.0:
        return ((mp[0] + 1.02, mp[1] - 0.11, mp[2] - 0.11), (mp[0] + 1.54, mp[1] + 0.11, mp[2] + 0.11))
    if f <= 1428.0:
        return ((dp[0] - 2.4, dp[1] - 1.9, dp[2] - 0.9), (dp[0] + 2.4, dp[1] + 1.9, dp[2] + 1.1))
    if f <= 1850.0:
        return ((mp[0] - 1.55, mp[1] - 0.28, mp[2] - 0.28), (mp[0] + 0.35, mp[1] + 0.28, mp[2] + 0.28))
    return ((dp[0] - 2.6, dp[1] - 1.8, dp[2] - 0.8), (dp[0] + 2.4, dp[1] + 1.8, dp[2] + 1.1))
