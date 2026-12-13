"""minigun_contract.py — Pure-Python SSOT for `minigun-6000-rpm` (ZERO `bpy`, ZERO cuts, <= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "minigun-6000-rpm"
AUDIO_VERSION = "v3_brrrt_sync"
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
HOUSING_WALL_T, CAM_TRACK_R = 0.0090, 0.0585
BOLT_REAR_X, BOLT_LOCK_X = -0.096, 0.002

BARREL_COUNT = 6
R_BARREL = 0.038
BARREL_START_X, BARREL_END_X, BARREL_LEN = 0.08, 0.64, 0.56
BARREL_OUTER_R, BARREL_BORE_R = 0.0115, 0.0039
CLAMP_DISC_XS: tuple[float, float] = (0.34, 0.60)
CLAMP_DISC_R = 0.056

# Heavy Grounded Military Tripod, Deck & Downrange Armored AR500 Steel Target Plate
DECK_Z = -0.56
MOUNT_PIVOT_X = 0.015
TARGET_X = 1.08
TARGET_IMPACT_POS: tuple[float, float, float] = (TARGET_X - 0.016, 0.0, R_BARREL)

FIRING_ANGLE_DEG = 90.0
FIRING_ANGLE_RAD = math.pi * 0.5
MUZZLE_FIRE_POS: tuple[float, float, float] = (BARREL_END_X, 0.0, R_BARREL)
BREECH_FIRE_POS: tuple[float, float, float] = (0.044, 0.0, R_BARREL)
EJECT_CHUTE_POS: tuple[float, float, float] = (-0.036, -0.056, -0.022)
BRANDING_TEXT = "GOYAL S MO M134"
# Dedicated opaque CNC dark-gunmetal nameplate mounted cleanly OUTSIDE & BELOW sapphire housing (ZERO blue glass behind!)
BRANDING_PLATE_POS: tuple[float, float, float] = (-0.028, -0.086, -0.072)

# 4 Seamless Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_RAPID_FIRE": (1, 240), "B2_MOTOR_GEARS": (241, 480),
    "B3_CAM_CUTAWAY": (481, 740), "B4_COOL_FINALE": (741, 960),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_rapid_6000rpm_steel_impact", 1, 240),
    ("2_slowmo_motor_gears_barrels", 241, 480),
    ("3_sapphire_cam_bolts_eject", 481, 740),
    ("4_thermal_cooling_burst_finale", 741, 960),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (LOCKED & Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "motor_spinup": 18, "shot_1": 90, "shot_2": 210, "cam_lock": 300,
    "shot_3": 340, "shot_4": 480, "shot_5": 620,
    "bgm_silence_start": 716, "bgm_resume": 736, "burst_finale": 740,
}

# Firing schedules: Beat 1 blazing 6,000 RPM -> Beats 2-3 slow-mo mechanism -> Beat 4 rapid finale
RAPID_B1_SHOTS: tuple[int, ...] = tuple(range(12, 198, 6))
SLOW_SHOTS: tuple[int, ...] = (210, 340, 480, 620)
RAPID_B4_SHOTS: tuple[int, ...] = (
    740, 764, 784, 802, 818, 832, 844, 854, 864, 872, 880, 888, 896, 904, 912, 920, 928, 936, 944, 952,
)
SHOT_FRAMES: tuple[int, ...] = tuple(sorted(set(RAPID_B1_SHOTS + SLOW_SHOTS + RAPID_B4_SHOTS)))
TRACER_LIFE_RAPID = 10.0
TRACER_LIFE_SLOW = 46.0
TRACER_LIFE_FRAMES = 46.0

# Direct Word-1 Hook Voiceover Script (LOCKED — DO NOT MODIFY!)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
     "text": "A minigun unleashes one hundred bullets every second—shredding solid steel on impact."},
    {"id": "b2", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
     "text": "Slow it down, and an electric motor spins six barrels in unison."},
    {"id": "b3", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
     "text": "Inside the housing, a curved cam locks each bolt, fires, and ejects."},
    {"id": "b4", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
     "text": "Five barrels cool in open air while the sixth fires nonstop."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (36, 126, 280, 360, 482, 622, 765, 905)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# Monotone PCHIP knots (frame, barrel_step_k):
#   Beat 1 (f=12..192): super-fast high-RPM spin (k=0 -> 30, 5 full revs!)
#   f=192..245: dramatic bullet-time deceleration (k=30 -> 32)
#   Beats 2-3 (f=245..740): crisp slow-mo (integer k locks active barrel strictly at 12 o'clock on 340, 480, 620, 740)
#   Beat 4 (f=740..960): thermal showcase -> unstoppable rapid-fire burst (k=36 -> 58)
_ROTOR_KNOTS: tuple[tuple[float, float], ...] = (
    (1.0, -1.2), (12.0, 0.0), (90.0, 13.0), (192.0, 30.0), (210.0, 31.0),
    (245.0, 32.0), (340.0, 33.0), (480.0, 34.0), (620.0, 35.0),
    (740.0, 36.0), (802.0, 39.0), (864.0, 45.0), (912.0, 51.0), (960.0, 58.0),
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
    """Realistic per-barrel thermal heat [0..1]: cool dark steel in Beats 2-3; deep cherry-red muzzle glow in B1 & B4."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    ang = barrel_angle_rad(ff, barrel_idx)
    lag = (ang - FIRING_ANGLE_RAD) % math.tau
    orbit_cool = math.exp(-lag / 0.88)
    near_top_pre = 0.85 * math.exp(-((math.tau - lag) / 0.36) ** 2)
    orbit_profile = clamp(max(orbit_cool, near_top_pre), 0.0, 1.0)

    if ff <= 215.0:
        ramp = smoothstep(8.0, 34.0, ff)
        return clamp(ramp * (0.20 + 0.72 * orbit_profile), 0.0, 0.92)
    if ff <= 732.0:
        # Cool down rapidly into slow-mo Beats 2-3 so NO neon barrel distracts from CNC cutaway!
        cooldown = (1.0 - smoothstep(215.0, 265.0, ff)) * (0.12 + 0.35 * orbit_profile)
        pulse = 0.0
        for sf in SLOW_SHOTS:
            if sf <= ff <= sf + 32.0:
                dist_top = abs(((barrel_angle_rad(sf, barrel_idx) - FIRING_ANGLE_RAD + math.pi) % math.tau) - math.pi)
                if dist_top < 0.35:
                    pulse = max(pulse, 0.16 * math.exp(-(ff - sf) / 14.0))
        return clamp(max(cooldown, pulse), 0.0, 0.45)
    # Beat 4: sharp cooling contrast — 12 o'clock firing barrel glows deep cherry-red, 5 barrels cool dark steel!
    b4_env = smoothstep(732.0, 748.0, ff)
    b4_hot = clamp(max(math.exp(-lag / 0.95), 0.92 * math.exp(-((math.tau - lag) / 0.48) ** 2)), 0.0, 1.0)
    return clamp(b4_env * (0.95 * (b4_hot ** 1.35)), 0.0, 0.95)


def target_gouge_heat(f: float) -> float:
    """Normalized molten impact crater glow [0..1] on the downrange AR500 steel target plate."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    b1 = smoothstep(14.0, 34.0, ff) * (1.0 - 0.85 * smoothstep(200.0, 290.0, ff))
    b4 = smoothstep(744.0, 775.0, ff)
    return clamp(max(b1 * 0.95, b4 * 0.98), 0.0, 1.0)


def shot_life_frames(sf: int) -> float:
    return TRACER_LIFE_SLOW if (205 <= sf <= 730) else TRACER_LIFE_RAPID


def active_tracers(f: float) -> list[dict[str, Any]]:
    """Active glowing 7.62mm copper tracer rounds streaking from 12 o'clock muzzle into AR500 target plate."""
    ff = float(f)
    tracers: list[dict[str, Any]] = []
    span_m = (TARGET_X - 0.025) - (BARREL_END_X + 0.015)
    for idx, sf in enumerate(SHOT_FRAMES):
        life = shot_life_frames(sf)
        age = ff - float(sf)
        if age < 0.0 or age > life:
            continue
        u = age / life
        x = BARREL_END_X + 0.015 + span_m * u
        y = 0.0035 * math.sin(idx * 2.3) * u
        z = R_BARREL + 0.0030 * math.cos(idx * 1.7) * u - 0.003 * (u * u)
        tracers.append({
            "shot_idx": idx, "barrel_idx": idx % BARREL_COUNT, "fire_frame": sf, "age_f": age,
            "pos": (x, y, z), "vel_x": span_m * (FPS / life),
            "intensity": clamp(1.0 - 0.25 * u, 0.35, 1.0), "impacted": u >= 0.92,
        })
    return tracers


def casing_eject_poses(f: float) -> list[dict[str, Any]]:
    """Deterministic cascading brass casings ejected from 3 o'clock chute (-Y) after each shot."""
    ff = float(f)
    casings: list[dict[str, Any]] = []
    for idx, sf in enumerate(SHOT_FRAMES):
        is_slow = 205 <= sf <= 730
        delay = 30.0 if is_slow else 4.0
        life = 88.0 if is_slow else 30.0
        age = ff - (float(sf) + delay)
        if age < 0.0 or age > life:
            continue
        t = age / life
        pos = (
            EJECT_CHUTE_POS[0] - 0.055 * t + 0.014 * math.sin(idx * 1.9) * t,
            EJECT_CHUTE_POS[1] - 0.190 * t - 0.022 * (idx % 3) * t,
            EJECT_CHUTE_POS[2] + 0.032 * t - 0.440 * (t * t),
        )
        rot = (0.4 + 10.5 * t + idx * 0.7, -0.6 - 12.2 * t, 0.3 + 6.4 * t)
        casings.append({"shot_idx": idx, "pos": pos, "rot": rot, "age_f": age})
    return casings


# Continuous 4-Beat One-Take Camera Knots: (frame, loc, tgt, lens, fstop, roll_deg)
#   B1 (1..240): Wide action 3/4 showcasing full tripod-mounted M134 + blazing tracers + erupting AR500 steel plate
#   B2 (241..480): Smooth push-in on 28V electric drive motor, meshed spur gears, nameplate & 6 spinning barrels
#   B3 (481..740): Macro sapphire cutaway on helical gold cam track, 6 bolts, chamber flash & ejecting brass
#   B4 (741..960): Barrel cluster thermal contrast (1 hot vs 5 cooling) -> dramatic pull-back full mounted finale
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.78, -0.98,  0.14), ( 0.40, 0.0, -0.02), 20.5, 5.8, -2.0),
    (68.0,  ( 0.62, -1.00,  0.13), ( 0.40, 0.0, -0.02), 20.0, 5.8, -1.6),
    (132.0, ( 0.08, -1.08,  0.11), ( 0.42, 0.0, -0.02), 18.5, 5.8, -1.0),
    (220.0, (-0.12, -1.06,  0.08), ( 0.14, 0.0, -0.03), 25.0, 6.0,  0.4),
    (310.0, (-0.12, -1.04,  0.06), ( 0.06, 0.0, -0.02), 30.0, 6.4,  1.6),
    (430.0, (-0.08, -0.80,  0.05), ( 0.02, 0.0, -0.02), 34.0, 6.6,  1.2),
    (520.0, (-0.03, -0.58,  0.04), (-0.02, 0.0, -0.015), 38.0, 6.8, 0.6),
    (645.0, ( 0.05, -0.58,  0.04), ( 0.00, 0.0, -0.012), 38.0, 6.6, -0.6),
    (765.0, ( 0.78, -0.88,  0.11), ( 0.42, 0.0,  0.00), 21.5, 6.0, -2.0),
    (885.0, ( 0.14, -1.08,  0.12), ( 0.42, 0.0, -0.02), 18.5, 5.8, -1.0),
    (960.0, ( 0.24, -1.06,  0.13), ( 0.42, 0.0, -0.02), 19.0, 5.6, -0.4),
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
    """Smoothly blended hero M134 + tripod + target assembly AABB for 8-corner 9:16 framing QA."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    b1 = ((-0.22, -0.120, -0.320), (1.06, 0.120, 0.160))
    b2 = ((-0.28, -0.095, -0.180), (0.32, 0.095, 0.110))
    b3 = ((-0.16, -0.090, -0.140), (0.14, 0.090, 0.105))
    b4 = ((-0.20, -0.120, -0.320), (1.06, 0.120, 0.160))
    if ff < 195.0:
        return b1
    if ff < 275.0:
        return _lerp_aabb(b1, b2, smoothstep(195.0, 275.0, ff))
    if ff < 450.0:
        return b2
    if ff < 515.0:
        return _lerp_aabb(b2, b3, smoothstep(450.0, 515.0, ff))
    if ff < 710.0:
        return b3
    if ff < 790.0:
        return _lerp_aabb(b3, b4, smoothstep(710.0, 790.0, ff))
    return b4
