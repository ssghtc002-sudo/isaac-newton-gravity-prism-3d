"""mg_contract.py — Pure-Python SSOT for `how-machine-gun-works` (ZERO `bpy`, ZERO cuts, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-machine-gun-works"
AUDIO_VERSION = "v1_mg240_openbolt_30s"
FPS = 60
TOTAL_FRAMES = 1800
DURATION_S = TOTAL_FRAMES / float(FPS)  # 30.00 s
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "ammo_blendkit_id": "833be23b-62ea-4ebb-8659-e3a642166907",
    "ammo_blendkit_query": "7.62mm brass cartridge",
    "hdri_sky": "kloppenheim_06_puresky",
    "pbr_metal": "parkerized_steel_proc",
    "pbr_desert": "aerial_rocks_04",
    "pbr_burlap": "hessian_230",
}

# Canonical World Coordinates: MG-240 bore points +X along (Y=0, Z=0); Up=+Z; Camera side=-Y.
# Belt feeds across from +Y ammo supply; spent 7.62mm brass & M13 links eject out -Y / bottom chutes.
STOCK_REAR_X, RECEIVER_REAR_X, RECEIVER_FRONT_X = -0.440, -0.200, 0.160
CHAMBER_REAR_X, CHAMBER_FRONT_X = 0.065, 0.138
BARREL_START_X, BARREL_END_X, MUZZLE_X = 0.138, 0.760, 0.812
BARREL_OUTER_R, BARREL_BORE_R = 0.0145, 0.0039

# Open-Bolt Carrier, Sear Catch, Drive Spring & Under-Barrel Long-Stroke Gas Piston
BOLT_OPEN_X, BOLT_LOCK_X = -0.135, 0.025  # 0.160 m stroke
SEAR_PIVOT_POS: tuple[float, float, float] = (-0.138, 0.0, -0.054)
DRIVE_SPRING_REAR_X = -0.220
GAS_PORT_X, GAS_TUBE_Z = 0.470, -0.034
PISTON_FWD_X, PISTON_REAR_X = 0.455, 0.295
FEED_TRAY_X, FEED_TRAY_Z = 0.056, 0.031

# Tripod, Desert Range Deck & Ejection Chutes
DECK_Z, MOUNT_PIVOT_X = -0.560, 0.040
MUZZLE_FIRE_POS: tuple[float, float, float] = (MUZZLE_X, 0.0, 0.0)
EJECT_PORT_POS: tuple[float, float, float] = (0.030, -0.044, -0.024)
LINK_EJECT_POS: tuple[float, float, float] = (0.054, -0.046, 0.018)

# Official In-World 3D Branding Plate (opaque CNC steel plate on -Y receiver outside cutaway)
BRANDING_TEXT = "GOYAL S MO MG-240"
BRANDING_PLATE_POS: tuple[float, float, float] = (-0.028, -0.0448, -0.047)

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 1800 frames = 30.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_OPEN_BOLT_FIRE": (1, 600), "B2_GAS_PISTON_EJECT": (601, 1068),
    "B3_BELT_LOOP_BURST": (1069, 1548), "B4_OPEN_BOLT_COOL": (1549, 1800),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_sear_openbolt_slam_fire", 1, 600), ("2_slowmo_gas_piston_eject", 601, 1068),
    ("3_belt_lever_10rds_burst", 1069, 1548), ("4_openbolt_lock_cool_finale", 1549, 1800),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (LOCKED & Synced +/- 1f to Spoken Words & CC0 Foley)
EV: dict[str, int] = {
    "trigger_pull": 63, "sear_drop": 147, "bolt_slam_start": 262, "round_strip": 311,
    "bolt_lock_shut": 487, "shot_1_fire": 536, "muzzle_exit_1": 548,
    "gas_port_bleed": 744, "piston_kick": 867, "bolt_unlock": 932, "brass_eject_1": 996,
    "feed_lever_pull": 1135, "belt_link_snap": 1187, "drive_spring_loop": 1299,
    "bgm_silence_start": 1356, "bgm_resume": 1374,  # Exact 300.0 ms (18f) true digital BGM silence
    "burst_start": 1377, "burst_end": 1551,         # 30 full-auto rounds @ exact 10 rds/sec (6f/rd)
    "trigger_release": 1554, "bolt_lock_open": 1618, "chamber_cool_hiss": 1692,
}

# Firing Schedule: Single slow-mo demonstration shot (f=536) + 30 full-auto rounds @ 10 rds/sec (every 6f)
BURST_SHOT_FRAMES: tuple[int, ...] = tuple(range(1377, 1552, 6))
SHOT_FRAMES: tuple[int, ...] = (EV["shot_1_fire"],) + BURST_SHOT_FRAMES

# Exact Director-Approved Verbatim Voiceover (92 words, rate="+0%", natural atempo=1.000, +0.66s outro)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_sear", "start_s": 0.08, "max_end_s": 3.28, "rate": "+0%",
     "text": "Hold a machine gun's trigger down, and a metal catch drops away."},
    {"id": "s2_bolt", "start_s": 3.35, "max_end_s": 6.65, "rate": "+0%",
     "text": "A heavy open bolt slams forward, stripping a round from the belt."},
    {"id": "s3_fire", "start_s": 6.72, "max_end_s": 10.02, "rate": "+0%",
     "text": "It shoves the cartridge home, locks shut, and fires instantly."},
    {"id": "s4_gas", "start_s": 10.50, "max_end_s": 13.75, "rate": "+0%",
     "text": "As the bullet speeds away, hot gas bleeds through a barrel port."},
    {"id": "s5_piston", "start_s": 13.92, "max_end_s": 17.72, "rate": "+0%",
     "text": "That gas kicks a piston back, unlocking the bolt and flinging brass clear."},
    {"id": "s6_lever", "start_s": 17.90, "max_end_s": 20.70, "rate": "+0%",
     "text": "Meanwhile, a lever pulls the next belt link across."},
    {"id": "s7_burst", "start_s": 20.88, "max_end_s": 23.95, "rate": "+0%",
     "text": "A drive spring loops this nonstop, ten rounds a second."},
    {"id": "s8_cool", "start_s": 25.80, "max_end_s": 29.55, "rate": "+0%",
     "text": "Let go, and the catch locks the bolt open so the hot chamber cools."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (150, 315, 538, 750, 895, 1165, 1445, 1695)
# Active spoken QA subtitle check frames (f=1445 sits in intentional 2.05s pure-gunfire burst showcase)
QA_SUB_FRAMES: tuple[int, ...] = (538, 1395)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def trigger_pull_01(f: float) -> float:
    """Normalized trigger squeeze [0..1]: pulled on f=63..1554, cleanly released at f=1554."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    return smoothstep(54.0, 94.0, ff) * (1.0 - smoothstep(1552.0, 1574.0, ff))


def sear_drop_01(f: float) -> float:
    """Normalized sear catch drop [0..1]: 0=raised blocking open bolt, 1=dropped clear."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    return smoothstep(125.0, 150.0, ff) * (1.0 - smoothstep(1558.0, 1584.0, ff))


def bolt_progress_01(f: float) -> float:
    """Open-bolt position [0=rear locked open on sear, 1=forward locked in battery]."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff < 258.0:
        return 0.0
    if ff < 296.0:
        return 0.753 * smoothstep(258.0, 296.0, ff)
    if ff < 322.0:
        return lerp(0.753, 0.848, smoothstep(296.0, 322.0, ff))
    if ff < 490.0:
        return lerp(0.848, 1.0, smoothstep(322.0, 487.0, ff))
    if ff < 867.0:
        return 1.0
    # Crisp long-stroke recoil stroke across f=867..924 (halfway open + ejecting brass at f=895!)
    if ff < 936.0:
        return 1.0 - smoothstep(867.0, 924.0, ff)
    if ff < 1299.0:
        return 0.0
    if ff < 1377.0:
        return smoothstep(1299.0, 1377.0, ff)
    if ff <= 1554.0:
        cyc = ((ff - 1377.0) % 6.0) / 6.0
        return 0.5 * (1.0 + math.cos(math.tau * cyc))
    if ff <= 1618.0:
        return (1.0 - smoothstep(1554.0, 1610.0, ff)) * 0.55 + 0.04 * math.sin(math.pi * smoothstep(1610.0, 1618.0, ff))
    return 0.0  # Locked OPEN on raised sear catch so hot chamber cools in desert air


def bolt_x(f: float) -> float:
    """Axial world X (m) of heavy open bolt carrier."""
    return lerp(BOLT_OPEN_X, BOLT_LOCK_X, bolt_progress_01(f))


def piston_x(f: float) -> float:
    """Axial world X (m) of under-barrel long-stroke steel gas piston head."""
    return lerp(PISTON_REAR_X, PISTON_FWD_X, bolt_progress_01(f))


def drive_spring_compression_01(f: float) -> float:
    """Normalized coil drive-spring compression [0=extended forward, 1=compressed rearward]."""
    return clamp(1.0 - bolt_progress_01(f), 0.0, 1.0)


def feed_lever_angle_rad(f: float) -> float:
    """Top-cover belt-feed lever yaw angle (rad): sweeps across on f=1135..1187 & every burst cycle."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff < 1120.0:
        return -0.26
    if ff < 1260.0:
        return lerp(-0.26, 0.26, smoothstep(1130.0, 1192.0, ff))
    if ff < 1377.0:
        return lerp(0.26, -0.26, smoothstep(1290.0, 1368.0, ff))
    if ff <= 1554.0:
        return 0.26 * math.sin(math.tau * ((ff - 1377.0) / 6.0))
    return lerp(0.14, -0.26, smoothstep(1554.0, 1608.0, ff))


def belt_advance_step(f: float) -> float:
    """Continuous belt link index pulled across feed tray (0=first round, +1 per fired cartridge)."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff < 1130.0:
        return 0.0
    if ff < 1377.0:
        return smoothstep(1130.0, 1192.0, ff)
    if ff <= 1554.0:
        return 1.0 + (ff - 1377.0) / 6.0
    return 1.0 + (1554.0 - 1377.0) / 6.0


def bullet_b1_x(f: float) -> float | None:
    """Slow-mo world X (m) of Shot #1 7.62mm copper bullet racing past gas port (+0.470 @ f=744, +0.515 @ f=750)."""
    ff = float(f)
    if ff < 536.0 or ff > 832.0:
        return None
    if ff <= 744.0:
        return lerp(0.098, GAS_PORT_X, smoothstep(536.0, 744.0, ff))
    # Smooth acceleration past gas port so bullet is crystal clear at X=+0.515 on f=750 inside cutaway bore
    u = clamp((ff - 744.0) / 88.0, 0.0, 1.0)
    return lerp(GAS_PORT_X, 1.65, u * (0.50 + 0.50 * u))


def gas_port_jet_01(f: float) -> float:
    """Fiery pressurized combustion gas intensity [0..1] bleeding through barrel gas port into piston."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    slow_jet = smoothstep(739.0, 748.0, ff) * (1.0 - smoothstep(884.0, 932.0, ff))
    burst_jet = math.exp(-((ff - 1377.0) % 6.0) / 2.1) * 0.94 if 1377.0 <= ff <= 1562.0 else 0.0
    return clamp(max(slow_jet, burst_jet), 0.0, 1.0)


def chamber_heat_01(f: float) -> float:
    """Chamber throat thermal glow [0..1]: zero on single-shot B1/B2, climbs in 30-rd burst, cools in B4."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff < 1377.0:
        return 0.0
    if ff <= 1551.0:
        return clamp(0.95 * smoothstep(1377.0, 1551.0, ff), 0.0, 0.95)
    return clamp(0.95 * math.exp(-(ff - 1551.0) / 360.0), 0.24, 0.95)


def casing_eject_poses(f: float) -> list[dict[str, Any]]:
    """Deterministic tumbling 7.62mm brass casings ejected in a lively diagonal 3D spinning arc."""
    ff = float(f)
    out: list[dict[str, Any]] = []
    if 876.0 <= ff <= 1066.0:
        t = (ff - 876.0) / 180.0
        dt = t - (19.0 / 180.0)
        out.append({
            "shot_idx": 0, "is_link": False,
            "pos": (
                EJECT_PORT_POS[0] + 0.55 * t,
                EJECT_PORT_POS[1] - 0.95 * t,
                EJECT_PORT_POS[2] + 0.04 * t - 0.85 * t * t,
            ),
            "rot": (0.55 + 14.0 * dt, -0.45 - 16.5 * dt, 0.72 + 11.0 * dt),
        })
    for idx, sf in enumerate(BURST_SHOT_FRAMES):
        age = ff - (float(sf) + 2.0)
        if 0.0 <= age <= 48.0:
            t = age / 48.0
            ph = idx * 1.618
            out.append({
                "shot_idx": idx + 1, "is_link": False,
                "pos": (
                    EJECT_PORT_POS[0] - (0.30 + 0.11 * math.sin(ph)) * t,
                    EJECT_PORT_POS[1] - (0.48 + 0.10 * math.cos(ph)) * t,
                    EJECT_PORT_POS[2] + (0.28 + 0.07 * math.sin(ph * 2.1)) * t - 0.88 * t * t,
                ),
                "rot": (
                    0.55 + ph + (18.0 + 4.5 * math.sin(ph)) * t,
                    -0.75 + ph * 0.7 - (23.0 + 5.5 * math.cos(ph)) * t,
                    0.95 + ph * 1.3 + (16.5 + 3.5 * math.sin(ph * 1.7)) * t,
                ),
            })
    return out


# Continuous 4-Beat One-Take 9:16 Camera Knots: (frame, loc, tgt, lens, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    ( 0.42, -1.35,  0.14), ( 0.18, 0.00, -0.02), 24.0, 5.8, -1.0),
    (150.0,  (-0.10, -0.58, -0.01), (-0.09, 0.00, -0.03), 36.0, 6.2,  0.4),
    (315.0,  ( 0.00, -0.58,  0.02), ( 0.01, 0.00,  0.00), 36.0, 6.4,  0.6),
    (538.0,  ( 0.14, -0.68,  0.04), ( 0.11, 0.00,  0.00), 34.0, 6.2, -0.6),
    (750.0,  ( 0.45, -0.46, -0.01), ( 0.46, 0.00, -0.02), 42.0, 6.6,  0.2),
    (895.0,  ( 0.20, -0.88,  0.02), ( 0.18, 0.00, -0.02), 28.0, 6.4,  0.6),
    (1165.0, ( 0.16, -0.44,  0.30), ( 0.05, 0.00,  0.03), 34.0, 6.4, -1.2),
    (1380.0, ( 2.06, -1.04, -0.02), ( 0.24,-0.02, -0.16), 26.0, 5.8, -1.2),
    (1445.0, ( 2.12, -0.98, -0.04), ( 0.24,-0.02, -0.16), 26.5, 5.8, -1.4),
    (1545.0, ( 2.08, -1.02, -0.03), ( 0.24,-0.02, -0.16), 26.2, 5.8, -1.0),
    (1695.0, (-0.02, -0.60,  0.03), ( 0.00, 0.00, -0.01), 35.0, 6.2,  0.5),
    (1800.0, ( 0.24, -1.02,  0.10), ( 0.10, 0.00, -0.02), 26.0, 5.8, -0.6),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous One-Take MG-240 Camera (ZERO cuts, Catmull-Rom arc, f/5.8..f/6.6)."""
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


def _lerp_aabb(a: tuple[tuple[float, float, float], tuple[float, float, float]], b: tuple[tuple[float, float, float], tuple[float, float, float]], t: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return ((lerp(a[0][0], b[0][0], t), lerp(a[0][1], b[0][1], t), lerp(a[0][2], b[0][2], t)), (lerp(a[1][0], b[1][0], t), lerp(a[1][1], b[1][1], t), lerp(a[1][2], b[1][2], t)))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smoothly blended hero MG-240 receiver / gas-block / full-gun+flash AABB for 9:16 framing QA."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    wide = ((-0.36, -0.10, -0.26), (0.94, 0.10, 0.14))
    recv = ((-0.20, -0.07, -0.12), (0.18, 0.07, 0.10))
    gas = ((0.22, -0.06, -0.09), (0.62, 0.06, 0.08))
    if ff < 100.0: return _lerp_aabb(wide, recv, smoothstep(20.0, 100.0, ff))
    if ff < 620.0: return recv
    if ff < 720.0: return _lerp_aabb(recv, gas, smoothstep(620.0, 720.0, ff))
    if ff < 840.0: return gas
    if ff < 900.0: return _lerp_aabb(gas, recv, smoothstep(840.0, 900.0, ff))
    if ff < 1310.0: return recv
    if ff < 1380.0: return _lerp_aabb(recv, wide, smoothstep(1310.0, 1380.0, ff))
    if ff < 1560.0: return wide
    if ff < 1640.0: return _lerp_aabb(wide, recv, smoothstep(1560.0, 1640.0, ff))
    return _lerp_aabb(recv, wide, smoothstep(1710.0, 1795.0, ff))
